"""Command-line interface for lead-quality-gate."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
from pathlib import Path

from .core import check_rows, live_ok, value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Reject weak or non-buying leads before outreach.")
    parser.add_argument("input", help="CSV file containing lead rows")
    parser.add_argument("--out", help="write only passing rows to this CSV")
    parser.add_argument("--today", help="override today as YYYY-MM-DD (useful in tests)")
    parser.add_argument("--live", action="store_true", help="reserved for source-page checks")
    args = parser.parse_args(argv)
    path = Path(args.input)
    if not path.is_file():
        print(f"file not found: {path}", file=sys.stderr)
        return 2
    try:
        today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                print("bad input: CSV has no header", file=sys.stderr)
                return 2
            rows = list(reader)
    except (OSError, ValueError, UnicodeError) as exc:
        print(f"bad input: {exc}", file=sys.stderr)
        return 2
    results = check_rows(rows, today=today)
    passed = []
    for row, reasons in results:
        if args.live and not reasons:
            ok, note = live_ok(value(row, "source_url"), value(row, "exact_quote"))
            if not ok:
                reasons.append(note)
        name = value(row, "business", "company", "brand")[:45]
        print(("PASS " if not reasons else "FAIL ") + f"{name:45} " + "; ".join(reasons))
        if not reasons:
            passed.append(row)
    print(f"\nSUMMARY: {len(passed)}/{len(rows)} rows pass the lead-quality gate")
    if args.out:
        with Path(args.out).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=reader.fieldnames)
            writer.writeheader()
            writer.writerows(passed)
    return 0 if len(passed) == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
