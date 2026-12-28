# roundtrip-loss

Find the first visible change when data travels from CSV into a spreadsheet and back. The sample shows how two distinct account IDs can become the same number while the workbook still looks tidy.

Install with **npx skills add pulsarier/roundtrip-loss --skill roundtrip-loss** or extract the release into your agent's skills folder. Ask the agent to audit the three snapshots using record as the matching key and explain which values require the original copy.

## Try the audit

Run from this folder with Python 3.11+. CSV comparisons use the standard library. Install the reader for XLSX.

    python -m pip install -r requirements.txt
    python scripts/audit.py examples/accounts.csv examples/accounts-typed.xlsx examples/accounts-typed.csv --key record
    python scripts/audit.py examples/events.csv examples/events-literal.xlsx examples/events-literal.csv --key record
    python -m unittest -v

Exit 0 means parsed fields matched. Exit 1 means at least one stage changed. Exit 2 means input or dependency errors. The first command after installation intentionally exits 1.

## Five sample conversions

The [fixtures](examples) use fictional data. I used the JavaScript Artifact Tool to import CSV, save XLSX, reopen each saved workbook and serialize its values as quoted UTF-8 CSV with ISO dates. The literal control used CSV fields parsed as strings and explicitly assigned to text cells. The typed examples deliberately model common conversion choices. The counts below describe this pipeline.

| Path | Changed fields entering XLSX | Changed fields on re-export |
| --- | ---: | ---: |
| accounts-text, default CSV import | 0 | 0 |
| accounts-typed, convert postcodes, account IDs and amounts to numbers | 5 | 0 |
| events-auto, default timestamp inference | 2 | 2 |
| events-typed, also map literal NULL to blank | 3 | 2 |
| events-literal, preserve source strings | 0 | 0 |

The typed accounts workbook merged 00123 with 123 and rounded two distinct 19-digit identifiers to 1234567890123456800. Restore those fields from the source by record key. The amounts lost trailing zeros but retained numeric value.

The two event timestamps describe the same instant. Converting them to a common time preserved that instant in this run and discarded the original offset spelling. Exporting as UTC added another representation change. The status conversion merged an empty field and the text NULL. Both controls preserved parsed fields including commas, quotes, Unicode and embedded newlines.

## Your files

Pass two or more files in chronological order. Use --sheet Data for a named worksheet across workbooks. Supply a stable, unique, nonblank key column. Changed keys appear as removed and added records. Review identity before interpreting those results. Duplicate keys, uneven rows and repeated headers stop the audit.

JSON lists each adjacent pair, changes, added and removed rows and columns, and collisions among shared records. A collision means distinct earlier strings now share one string. Reason labels are heuristics. Output includes raw data, so keep it local with sensitive inputs.

Use UTF-8 comma-separated files with headers and simple rectangular XLSX sheets. Comparisons use parsed field strings and ignore row order, column order, CSV quoting, BOM and record terminators. Empty cells compare as empty strings. Workbook cells use their Python string representation, which can differ from displayed formatting. Formula and error cells require manual review. The tool does not infer business types, inspect styling or distinguish quoted empty strings from unquoted blanks. Inspect number formats separately when visible text matters.

MIT license
