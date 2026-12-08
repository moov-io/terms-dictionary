# Contributing

Thank you for helping improve this dictionary. The easiest way to contribute is to add or correct a term in [README.md](README.md) and open a pull request.

Please review our [Code of Conduct](https://github.com/moov-io/ach/blob/master/CODE_OF_CONDUCT.md).

If you plan a large change, such as a new section or a change to the entry format, open a GitHub issue first.

## Entry format

Add each term as a Markdown list item in the matching section, with a blank line before and after the item:

```markdown
- **term (ACRONYM)**<a id="kebab-case"></a>: A short definition. Link related terms like [ACH](#ach).
```

Rules:

- Put the common name first in bold. If the term has an acronym, place the acronym in parentheses after the name, or lead with the acronym when that is the usual name (for example, `ACH (Automated Clearing House)` or `PAN` in `primary account number (PAN)`).
- Place one or more id anchors immediately after the bold term and before the colon. Do not put a space between the bold term and the first `<a id=...>` tag.
- Write the id in lowercase kebab-case (`[a-z0-9]+` with hyphens). The first id should match the term (for example, `card-not-present`, `same-day-ach`, `atm`). Use the lowercase acronym when the id would otherwise be unclear (`pos`, `rdfi`).
- Each id must be unique in the file. You may add a second id as a legacy alias if you rename an id.
- Keep the definition short and consistent with nearby entries. Prefer factual, current wording. When you change a legal or network rule, check a primary source (for example IRS, FinCEN, the Federal Reserve, Nacha, ISO, or PCI SSC) and mention that source in the pull request.
- Link to other terms in this dictionary with `[label](#id)`. Do not link to an id that does not exist.
- Put the term in the section that fits best:
  - **Banking and Payments** for payment, banking, and compliance terms
  - **Sales** for sales and go-to-market terms
  - **Software and Technology** for general software terms
  - **ACH Standard Entry Class Codes** for Nacha SEC codes
  - **Moov's open source projects** for active moov-io repositories

## Ordering

Keep entries in alphabetical order within each section.

The sort key is the leading bold term, compared case-insensitively. Ignore a trailing parenthetical at the end of the term. Treat punctuation as spaces.

Examples:

- `ACH (Automated Clearing House)` comes before `ACH authorization`
- `card not present (CNP)` comes before `card present`
- `value-added reseller (VAR)` comes before `VAN (Virtual Account Number)`

## Checks

From the repository root, run:

```
python3 scripts/check_dictionary.py
```

The script confirms that every term has a unique kebab-case id, that every internal `#` link resolves, and that entries are in order. GitHub Actions runs the same check on each push and pull request.

## License

This dictionary is released under [CC0 1.0](LICENSE). When you contribute, you agree that your contribution is released under CC0 1.0.
