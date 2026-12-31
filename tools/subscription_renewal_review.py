"""Offline, aggregate review of operator-declared recurring subscriptions."""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from fractions import Fraction

MAX_BYTES = 131_072
MAX_ROWS = 512
MAX_AMOUNT = 1_000_000_000_000
PERIODS = {1, 3, 6, 12}


class InvalidEvidence(ValueError):
    pass


def invalid():
    return InvalidEvidence("Invalid sanitized subscription review input; no report generated.")


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise invalid()
        result[key] = value
    return result


def parse_integer(raw):
    if raw.startswith("-") or len(raw) > 13:
        raise invalid()
    value = int(raw)
    if value > MAX_AMOUNT:
        raise invalid()
    return value


def reject_number(_raw):
    raise invalid()


def bounded_int(value, maximum, minimum=0):
    if type(value) is not int or not minimum <= value <= maximum:
        raise invalid()
    return value


def date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise invalid()
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        raise invalid() from None


def fraction(value):
    return {"numerator": value.numerator, "denominator": value.denominator}


def review(raw: bytes):
    if not raw or len(raw) > MAX_BYTES:
        raise invalid()
    try:
        source = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                            parse_int=parse_integer, parse_float=reject_number,
                            parse_constant=reject_number)
    except (UnicodeError, ValueError, RecursionError):
        raise invalid() from None
    if not isinstance(source, dict) or set(source) != {
        "schema_version", "currency", "as_of", "lookahead_days", "unique_scope_confirmed", "subscriptions"
    }:
        raise invalid()
    if type(source["schema_version"]) is not int or source["schema_version"] != 1:
        raise invalid()
    currency = source["currency"]
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise invalid()
    if source["unique_scope_confirmed"] is not True:
        raise invalid()
    as_of = date(source["as_of"])
    days = bounded_int(source["lookahead_days"], 90, 1)
    try:
        cutoff = as_of + dt.timedelta(days=days)
    except OverflowError:
        raise invalid() from None
    entries = source["subscriptions"]
    if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_ROWS:
        raise invalid()

    monthly = Fraction()
    near_total = known_due_count = past = active = inactive = uncertain = 0
    monthly_unknown = due_unknown = 0
    for row in entries:
        if not isinstance(row, dict) or set(row) != {
            "renewal_enabled", "charge_minor_units", "period_months", "next_charge_date"
        }:
            raise invalid()
        enabled = row["renewal_enabled"]
        if enabled is not None and type(enabled) is not bool:
            raise invalid()
        amount = row["charge_minor_units"]
        if amount is not None:
            bounded_int(amount, MAX_AMOUNT)
        period = row["period_months"]
        if period is not None and (type(period) is not int or period not in PERIODS):
            raise invalid()
        next_date = None if row["next_charge_date"] is None else date(row["next_charge_date"])
        if enabled is False:
            inactive += 1
            continue
        if enabled is None:
            uncertain += 1
            monthly_unknown += 1
            # Unknown renewal state is relevant only if a charge could fall in this window.
            if next_date is None or next_date <= cutoff:
                due_unknown += 1
            continue
        active += 1
        if amount is None or period is None:
            monthly_unknown += 1
        else:
            monthly += Fraction(amount, period)
        if next_date is None:
            due_unknown += 1
        elif next_date < as_of:
            past += 1
            # A stale next-charge date cannot establish the next real renewal.
            due_unknown += 1
        elif next_date <= cutoff:
            known_due_count += 1
            if amount is None:
                due_unknown += 1
            else:
                near_total += amount
    return {
        "kind": "offline_subscription_renewal_review",
        "currency": currency,
        "lookahead_days": days,
        "subscription_count": len(entries),
        "renewal_enabled_count": active,
        "renewal_disabled_count": inactive,
        "renewal_unknown_count": uncertain,
        "stale_next_charge_date_count": past,
        "known_next_charges_in_window": known_due_count,
        "monthly_equivalent_minor_units": None if monthly_unknown else fraction(monthly),
        "known_monthly_equivalent_subtotal_minor_units": fraction(monthly),
        "monthly_unknown_rows": monthly_unknown,
        "next_charge_total_minor_units": None if due_unknown else near_total,
        "known_next_charge_subtotal_minor_units": near_total,
        "next_charge_unknown_rows": due_unknown,
        "limitations": [
            "Operator-declared unique subscriptions, one currency and one common minor unit only; no accounting record verification.",
            "Monthly equivalent normalizes declared recurring charge by its interval; it is not actually billed monthly.",
            "Lookahead includes only each explicitly supplied next charge, not later recurring occurrences; both boundaries inclusive.",
            "Past next-charge dates are stale evidence, not overdue-payment findings; unknown data suppresses applicable totals.",
            "No currency conversion, tax or proration estimation, account access, renewal cancellation, notification or payment.",
        ]
    }


def main():
    try:
        result = review(sys.stdin.buffer.read(MAX_BYTES + 1))
    except InvalidEvidence as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
