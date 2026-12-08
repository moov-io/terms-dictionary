#!/usr/bin/env python3
"""Check terms-dictionary README entries for ids, internal links, and order."""

from __future__ import annotations

import re
import sys
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"

ENTRY_START = re.compile(r"^- (?:\*\*|\[\*\*)")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
ID_RE = re.compile(r"<a\s+id\s*=\s*(?:\"([^\"]+)\"|'([^']+)'|([^\s>]+))\s*>", re.I)
HREF_RE = re.compile(r"\]\((#[^)]+)\)")
BOLD_RE = re.compile(r"\*\*(.+?)\*")
KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ID_TAG_RE = re.compile(r"<a\s+id\s*=\s*(?:\"[^\"]+\"|'[^']+'|[^\s>]+)\s*>\s*</a>", re.I)


def github_slug(title: str) -> str:
    s = title.strip().lower().replace("'", "").replace("’", "")
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    s = re.sub(r"\s+", "-", s.strip())
    return s


def sort_key(term: str) -> str:
    """Case-insensitive key for the leading term, ignoring a trailing parenthetical."""
    s = term.strip()
    s = re.sub(r"\s*\([^)]*\)\s*$", "", s)
    s = s.casefold()
    chars = []
    for ch in s:
        if ch.isalnum() or ch.isspace():
            chars.append(ch)
        else:
            chars.append(" ")
    return " ".join("".join(chars).split())


def primary_term(entry_text: str) -> str:
    first = entry_text.splitlines()[0]
    m = BOLD_RE.search(first)
    if not m:
        raise ValueError(f"entry has no bold term: {first[:80]}")
    return m.group(1)


def parse_sections(text: str) -> list[dict]:
    lines = text.splitlines()
    sections: list[dict] = []
    current = {
        "heading": None,
        "level": 0,
        "start": 0,
        "preamble": [],
        "entries": [],
    }

    def close_section(end: int) -> None:
        current["end"] = end
        sections.append(current)

    i = 0
    while i < len(lines):
        line = lines[i]
        hm = HEADING.match(line)
        if hm:
            if current["heading"] is not None or current["preamble"] or current["entries"]:
                close_section(i)
            current = {
                "heading": hm.group(2).strip(),
                "level": len(hm.group(1)),
                "start": i,
                "preamble": [],
                "entries": [],
            }
            i += 1
            continue

        if ENTRY_START.match(line):
            raw_lines = [line]
            i += 1
            while i < len(lines):
                nxt = lines[i]
                if nxt == "":
                    # include a single trailing blank later; don't consume it into the entry
                    break
                if ENTRY_START.match(nxt) or HEADING.match(nxt):
                    break
                raw_lines.append(nxt)
                i += 1
            entry_text = "\n".join(raw_lines)
            ids = []
            for m in ID_RE.finditer(entry_text):
                ids.append(next(g for g in m.groups() if g is not None))
            current["entries"].append(
                {
                    "text": entry_text,
                    "term": primary_term(entry_text),
                    "ids": ids,
                    "line": i - len(raw_lines) + 1,
                }
            )
            if i < len(lines) and lines[i] == "":
                i += 1
            continue

        current["preamble"].append(line)
        i += 1

    close_section(len(lines))
    return sections


def collect_heading_slugs(sections: list[dict]) -> dict[str, str]:
    slugs = {}
    for sec in sections:
        if sec["heading"]:
            slugs[github_slug(sec["heading"])] = sec["heading"]
    return slugs


def iter_term_sections(sections: list[dict]) -> list[dict]:
    skip = {"Dictionary of key terms and acronyms", "Table of Contents"}
    out = []
    for sec in sections:
        if sec["heading"] in skip:
            continue
        if sec["entries"]:
            out.append(sec)
    return out


def check(text: str) -> list[str]:
    errors: list[str] = []
    sections = parse_sections(text)
    heading_slugs = collect_heading_slugs(sections)

    all_ids: dict[str, list[str]] = {}
    for sec in iter_term_sections(sections):
        for entry in sec["entries"]:
            is_project_link = entry["text"].lstrip().startswith("- [")
            if not entry["ids"] and not is_project_link:
                errors.append(
                    f"{sec['heading']}: {entry['term']!r} has no id anchor"
                )
            for ident in entry["ids"]:
                all_ids.setdefault(ident, []).append(entry["term"])
            # Canonical (first) id must be kebab-case. Extra ids may be legacy aliases.
            if entry["ids"] and not KEBAB_RE.fullmatch(entry["ids"][0]):
                errors.append(
                    f"{sec['heading']}: {entry['term']!r} id {entry['ids'][0]!r} is not kebab-case"
                )
            first_line = entry["text"].splitlines()[0]
            # Require normalized <a id="kebab"></a> for every id tag
            for m in re.finditer(r"<a[^>]*>\s*</a>", first_line, flags=re.I):
                if not re.fullmatch(r'<a id="[a-z0-9-]+"></a>', m.group(0)):
                    errors.append(
                        f"{sec['heading']}: {entry['term']!r} has a non-standard id tag: {m.group(0)}"
                    )

    for ident, terms in all_ids.items():
        if len(terms) > 1:
            errors.append(f"duplicate id {ident!r} used by: {', '.join(terms)}")

    known_targets = set(all_ids) | set(heading_slugs)
    for sec in sections:
        for entry in sec.get("entries") or []:
            for hm in HREF_RE.finditer(entry["text"]):
                target = hm.group(1)[1:]
                if target not in known_targets:
                    errors.append(
                        f"{sec['heading']}: {entry['term']!r} links to #{target}, which does not exist"
                    )
        for line in sec.get("preamble") or []:
            for hm in HREF_RE.finditer(line):
                target = hm.group(1)[1:]
                if target not in known_targets:
                    errors.append(
                        f"{sec['heading'] or 'preamble'} links to #{target}, which does not exist"
                    )

    # Also scan the raw file for any remaining internal links (TOC lives in a non-term section)
    for i, line in enumerate(text.splitlines(), 1):
        for hm in HREF_RE.finditer(line):
            target = hm.group(1)[1:]
            if target not in known_targets:
                errors.append(f"line {i}: link to #{target} does not resolve")

    # Deduplicate identical errors
    errors = list(dict.fromkeys(errors))

    for sec in iter_term_sections(sections):
        terms = [e["term"] for e in sec["entries"]]
        keys = [sort_key(t) for t in terms]
        for i in range(1, len(keys)):
            if keys[i] == keys[i - 1]:
                errors.append(
                    f"{sec['heading']}: sort key collision between {terms[i-1]!r} and {terms[i]!r}"
                )
            if keys[i] < keys[i - 1]:
                errors.append(
                    f"{sec['heading']}: {terms[i]!r} should come before {terms[i-1]!r}"
                )

    return errors


def main() -> int:
    if not README.is_file():
        print(f"README not found: {README}", file=sys.stderr)
        return 2
    errors = check(README.read_text(encoding="utf-8"))
    if errors:
        print(f"{len(errors)} problem(s) in README.md:")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("README.md dictionary checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
