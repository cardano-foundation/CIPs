# CPS Validation Rules

This document describes all validation rules applied to Cardano Problem Statement (CPS) documents.

These validations are to be ran automatically via Github workflow using [`/scripts/validate-cps.py`](./scripts/validate-cps.py).

These attempt to codify the guidance described within [CIP-9999 | Cardano Problem Statements](../CIP-9999/README.md).

## File-Level Validations

| Validation | Description |
| ---------- | ----------- |
| File path | Must be in a `CPS-*` directory |
| Directory name | If the `CPS` field has an assigned number (not `"?"`), the directory must be named `CPS-NNNN` where `NNNN` is the CPS number zero-padded to 4 digits (e.g., `CPS: 12` → `CPS-0012/`). Even when the number is unassigned, any directory matching `CPS-<digits>` must be zero-padded to 4 digits (e.g. `CPS-032/` fails; `CPS-0032/` passes). |
| Line endings | Must use UNIX line endings (LF), not Windows (CRLF) or old Mac (CR) |
| Frontmatter | Must have valid YAML frontmatter between `---` delimiters |
| No unquoted `?` values | Header fields must not have a bare `?` value (e.g. `CPS: ?`); it is invalid YAML and breaks GitHub's frontmatter rendering. Use a quoted `CPS: "?"` (or a word placeholder like `unassigned` / `pending` / `TBD`, which needs no quotes) until a number is assigned. |
| No duplicate keys | No header key may be defined twice (e.g. two `Status:` lines, or a repeated label inside a `Discussions` entry). YAML keeps only the last occurrence and silently discards the earlier one(s). |
| No duplicate entries | List fields (`Authors`, `Proposed Solutions`, `Discussions`) must not repeat the same entry. |
| No H1 headings | H1 (`#`) headings are not allowed in the document body |

## Header Field Validations

All 9 fields are **required**,
must appear in order,
and no extra fields are allowed.

| Field | Order | Validation Rules |
| ----- | ----- | ---------------- |
| **CPS** | 1 | Positive integer (`1`, `42`) or a placeholder for unassigned: a single quoted `"?"`, `unassigned`, `pending`, or `TBD` (case-insensitive; `"??"`, `"???"`, or an unquoted `?` all fail — see file-level rules). No leading zeros. |
| **Title** | 2 | 1-100 characters, no backticks (`` ` ``) |
| **Category** | 3 | One of: `Meta`, `Wallets`, `Tokens`, `Metadata`, `Tools`, `Plutus`, `Ledger`, `Consensus`, `Network`, `?` |
| **Status** | 4 | `Open`, `Solved`, or `Inactive` (optionally with reason, e.g., `Inactive (Superseded)`) |
| **Authors** | 5 | Non-empty list, each entry: `Name <email>` |
| **Proposed Solutions** | 6 | List (can be empty), each entry: `Label: URL` |
| **Discussions** | 7 | Non-empty list, each entry: `Label: URL` |
| **Created** | 8 | Date in `YYYY-MM-DD` format |
| **License** | 9 | `CC-BY-4.0` or `Apache-2.0` |

## CIP Label Validation

For the **Proposed Solutions** and **Discussions** fields,
when an entry label matches the `CIP-NNNN` pattern,
extra validation applies:

| Rule | Description |
| ---- | ----------- |
| GitHub URL required | Must be `https://github.com/cardano-foundation/CIPs/...` |
| Valid URL types | `/pull/NNN` (PR) or `/tree/{branch}/CIP-NNNN` or `/blob/{branch}/CIP-NNNN` (merged) |
| `?` suffix for PRs | `CIP-0030?` optionally marks a candidate when linking to a pull request; the plain reference is also accepted |
| No `?` for merged | `CIP-0030` (without `?`) required when linking to a merged CIP |

Non-CIP labels (e.g., `Forum Post`, `Pull Request`) are allowed with any valid URL.

## Required Sections (H2 Headers)

The following sections must exist in this order with **exact capitalization**.

**No other H2 sections are allowed** except the optional sections listed below.

Headings inside HTML comments (`<!-- ... -->`) are ignored for every heading rule (H1 and H2 headings). A `<!--` at the start of a line that is never closed hides the rest of the document.

| Order | Section |
| ----- | ------- |
| 1 | `Abstract` |
| 2 | `Problem` |
| 3 | `Use Cases` |
| 4 | `Goals` |
| 5 | `Open Questions` |
| 6 | `Copyright` |

### Copyright Section Content

The body of the `Copyright` section must name at least one approved license (`CC-BY-4.0` or `Apache-2.0`; naming both is allowed) and must contain the abbreviation declared in the `License` header field (e.g., a `License: CC-BY-4.0` header requires the literal text `CC-BY-4.0` to appear under `## Copyright`). The license must appear as visible text. These do not count: HTML comments; link reference definitions, link destinations and the labels of full reference links; HTML tag markup (such as an `href` or `alt` attribute) and image alt text. Footnote text and the text of a link do count. A license matches only as a whole token (`CC-BY-4.0-NC` is not `CC-BY-4.0`), and only the first `Copyright` section is read.

## Optional Sections

The following sections are allowed with exact capitalization.
They **must** appear after `Open Questions` and before `Copyright`:

- `References`
- `Appendices`
- `Acknowledgments` / `Acknowledgements`

Optional sections appearing before any required section (other than `Copyright`) will cause validation to fail.

## Link Checking (manual)

Dead-link checking is **not** part of the GitHub workflow. See the [Link Checking section of the CIP validation rules](./CIP-VALIDATION.md#link-checking-manual) — the same standalone script covers CPS documents:

```
python3 .github/scripts/check-links.py CPS-0010
```
