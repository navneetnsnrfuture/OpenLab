"""Optional local-only SQLite billing snapshot. No database is created automatically."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sqlite3
from urllib.parse import quote

from .engine import billing_report, parse_billing, MAX_RECORDS
from .model import BillingRecord

SCHEMA = "CREATE TABLE billing_snapshot (ordinal INTEGER PRIMARY KEY, record_json TEXT NOT NULL)"


def save_snapshot(path: Path, records: list[BillingRecord]):
    if not records or len(records) > MAX_RECORDS:
        raise ValueError("Invalid snapshot size.")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    con = sqlite3.connect(path)
    try:
        with con:
            con.execute(SCHEMA)
            con.executemany("INSERT INTO billing_snapshot(ordinal, record_json) VALUES (?, ?)",
                            ((i, record.model_dump_json()) for i, record in enumerate(records)))
    finally:
        con.close()


def load_snapshot(path: Path) -> dict:
    uri = "file:" + quote(str(path.resolve()), safe="/") + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    try:
        con.execute("PRAGMA query_only=ON")
        # Reject unusual or corrupt databases instead of executing any supplied schema.
        schema = con.execute("SELECT type, sql FROM sqlite_schema WHERE name=?", ("billing_snapshot",)).fetchone()
        if schema != ("table", SCHEMA):
            raise ValueError("Not an OpenCostLab billing snapshot.")
        rows = con.execute("SELECT record_json FROM billing_snapshot ORDER BY ordinal LIMIT ?", (MAX_RECORDS + 1,)).fetchall()
        if not rows or len(rows) > MAX_RECORDS:
            raise ValueError("Invalid snapshot size.")
        records = [BillingRecord.model_validate_json(row[0]) for row in rows]
        return billing_report(records)
    finally:
        con.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    save = sub.add_parser("save", help="Create new local snapshot")
    save.add_argument("--csv", required=True, type=Path)
    save.add_argument("--db", required=True, type=Path)
    report = sub.add_parser("report", help="Read saved snapshot and print JSON report")
    report.add_argument("--db", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "save":
            with args.csv.open("rb") as f:
                raw = f.read(1_500_001)
            if len(raw) > 1_500_000:
                raise ValueError("CSV too large.")
            save_snapshot(args.db, parse_billing(raw.decode("utf-8-sig")))
            print("New local snapshot saved. Keep it private; not encrypted at rest.")
        else:
            print(json.dumps(load_snapshot(args.db), ensure_ascii=True, indent=2))
    except (ValueError, OSError, sqlite3.Error):
        parser.exit(1, "Snapshot operation failed. Check input, file path and schema; no report is assumed.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
