"""Compare decoded fields using a stable record key across ordered snapshots."""
import argparse
import csv
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


def workbook_rows(path, sheet):
    import openpyxl
    book = openpyxl.load_workbook(path, read_only=True, data_only=False)
    try:
        if sheet is None and len(book.sheetnames) != 1:
            raise ValueError("Specify --sheet for multiple sheets")
        tab = book[sheet or book.sheetnames[0]]
        for row in tab.rows:
            if any(cell.data_type in ("f", "e") for cell in row):
                raise ValueError("Formula or error cell requires manual review")
            yield ["" if c.value is None else str(c.value) for c in row]
    finally:
        book.close()


def read(path, key, sheet=None):
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream, strict=True))
    elif path.suffix.lower() == ".xlsx":
        rows = list(workbook_rows(path, sheet))
    else:
        raise ValueError("Expected CSV or XLSX")
    if not rows or key not in rows[0]:
        raise ValueError(f"Missing key column in {path.name}")
    headers = rows[0]
    if len(set(headers)) != len(headers) or any(not h.strip() for h in headers):
        raise ValueError("Blank or repeated header")
    records = {}
    for number, row in enumerate(rows[1:], 2):
        if len(row) != len(headers):
            raise ValueError(f"Uneven row {number}")
        record = dict(zip(headers, row))
        identity = record[key]
        if not identity.strip() or identity in records:
            raise ValueError(f"Missing or duplicate key at record {number}")
        records[identity] = record
    return set(headers), records


def classify(old, new):
    if not old or not new:
        return "blank transition"
    if old.isdecimal() and new.isdecimal() and old.lstrip("0") == new.lstrip("0"):
        return "leading zeros"
    try:
        if Decimal(old) == Decimal(new):
            return "numeric representation"
        if old.isdecimal() and len(old) > 15 and Decimal(new).is_finite():
            return "possible precision loss"
    except InvalidOperation:
        pass
    if "T" in old and ("T" in new or " " in new):
        try:
            datetime.fromisoformat(old)
            datetime.fromisoformat(new)
            return "timestamp change"
        except ValueError:
            pass
    return "text change"


def audit(paths, key, sheet=None):
    if len(paths) < 2:
        raise ValueError("Supply at least two snapshots")
    headers, before = read(paths[0], key, sheet)
    stages = []
    for index, path in enumerate(paths[1:], 1):
        columns, after = read(path, key, sheet)
        changes = []
        collisions = []
        for col in sorted(headers & columns):
            groups = {}
            for identity in sorted(before.keys() & after.keys()):
                old = before[identity][col]
                new = after[identity][col]
                groups.setdefault(new, {}).setdefault(old, []).append(identity)
                if old != new:
                    changes.append(dict(record=identity, column=col, before=old,
                                        after=new, reason=classify(old, new)))
            for value, originals in groups.items():
                if len(originals) > 1:
                    collisions.append(dict(column=col, value=value, originals=originals))
        stages.append(dict(stage=index, source=paths[index-1].name, target=path.name,
                           removed_rows=sorted(before.keys() - after.keys()),
                           added_rows=sorted(after.keys() - before.keys()),
                           removed_columns=sorted(headers - columns),
                           added_columns=sorted(columns - headers),
                           changes=changes, collisions=collisions))
        headers, before = columns, after
    return stages


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--key", required=True)
    parser.add_argument("--sheet")
    args = parser.parse_args()
    try:
        report = audit(args.files, args.key, args.sheet)
    except (ValueError, KeyError, OSError, csv.Error, ImportError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
    raise SystemExit(int(any(any(stage[field] for field in ("changes", "removed_rows", "added_rows", "removed_columns", "added_columns")) for stage in report)))

