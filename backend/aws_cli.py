"""Optional local read-only AWS Cost Explorer adapter; never called by HTTP routes."""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

from .engine import amount, billing_csv, MAX_RECORDS
from .model import BillingRecord

OFFICIAL_ENDPOINT = "https://ce.us-east-1.amazonaws.com"


def validate_window(start: date, end: date):
    if not 1 <= (end - start).days <= 31:
        raise ValueError("Use a date range of 1–31 days; end is exclusive.")
    if end > date.today():
        raise ValueError("End date must not be in the future.")


def fetch_records(client, start: date, end: date, max_pages: int) -> list[BillingRecord]:
    """No account discovery, cloud write, or service mutation. Client must be scoped read-only."""
    validate_window(start, end)
    if not 1 <= max_pages <= 5:
        raise ValueError("Page limit must be 1–5.")
    # botocore does not expose a paginator for CE GetCostAndUsage; its documented
    # NextPageToken field supports bounded continuation. Explicit cap prevents extra requests.
    rows = []
    query = {"TimePeriod": {"Start": start.isoformat(), "End": end.isoformat()},
             "Granularity": "DAILY", "Metrics": ["UnblendedCost"],
             "GroupBy": [{"Type": "DIMENSION", "Key": "SERVICE"},
                         {"Type": "DIMENSION", "Key": "REGION"}]}
    seen_tokens = set()
    for index in range(1, max_pages + 1):
        page = client.get_cost_and_usage(**query)
        for period in page["ResultsByTime"]:
            for group in period.get("Groups", []):
                service, region = group["Keys"]
                metric = group["Metrics"]["UnblendedCost"]
                number = Decimal(metric["Amount"])
                if not number.is_finite():
                    raise ValueError("Provider returned a non-finite amount.")
                rows.append(BillingRecord(date=period["TimePeriod"]["Start"], provider="AWS",
                                           service=service, region=region or "not provided",
                                           resource_id="aggregate by service and region",
                                           currency=metric["Unit"], cost=amount(number),
                                           source="AWS CE UnblendedCost (" + ("estimated" if period.get("Estimated") else "reported") + ")"))
                if len(rows) > MAX_RECORDS:
                    raise ValueError("Too many records. Use a shorter date range.")
        # Stop BEFORE another chargeable request if the approved page budget is exhausted.
        token = page.get("NextPageToken")
        if not token:
            break
        if index >= max_pages:
            raise ValueError("Page cap exceeded; no partial CSV written. Choose a shorter date range.")
        if token in seen_tokens:
            raise ValueError("Provider repeated a page token; no partial report written.")
        seen_tokens.add(token)
        query["NextPageToken"] = token
    if not rows:
        raise ValueError("No billing records returned; not a zero-cost result.")
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, help="Existing scoped local AWS CLI/SDK profile (not a root credential).")
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True, help="End date excluded")
    parser.add_argument("--max-pages", type=int, choices=range(1, 6), default=1)
    parser.add_argument("--output", required=True, type=Path, help="New CSV path, opened exclusively with owner-only permissions")
    parser.add_argument("--confirm-read-only", action="store_true")
    parser.add_argument("--accept-api-fees", action="store_true", help="Cost Explorer charges per request/page. Check current official pricing first.")
    args = parser.parse_args(argv)
    if not args.confirm_read_only or not args.accept_api_fees:
        parser.error("Both confirmations required; no AWS call has been made.")
    try:
        validate_window(args.start, args.end)
    except ValueError as exc:
        parser.error(str(exc))
    if args.output.exists():
        parser.error("Output already exists. No AWS call has been made.")
    try:
        import boto3
        from botocore.config import Config
    except ImportError:
        parser.error("Install optional backend/requirements-aws.txt first.")
    try:
        # No credentials in arguments, UI, storage or logs. The SDK resolves the explicit profile.
        session = boto3.Session(profile_name=args.profile, region_name="us-east-1")
        client = session.client("ce", endpoint_url=OFFICIAL_ENDPOINT,
                                config=Config(retries={"total_max_attempts": 1, "mode": "standard"},
                                              connect_timeout=5, read_timeout=20))
        rows = fetch_records(client, args.start, args.end, args.max_pages)
        payload = billing_csv(rows)
        # O_EXCL also prevents overwriting another process's file or following an existing symlink.
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as file:
            file.write(payload)
    except Exception:
        # Avoid logging any account identifiers, URLs, SDK exceptions or credential details.
        print("Export failed. No complete result can be assumed. Check scoped profile, data/fee limits and output path.", file=sys.stderr)
        return 1
    print(f"Exported {len(rows)} aggregate billing records to the requested local file.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
