"""Phase 2 billing intelligence and explicit local CSV mappings. No provider calls."""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, localcontext
import csv
import io
import re
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, ValidationError, field_validator, model_validator

from .model import Input, Text, Currency, DecimalText, BillingRecord
from .engine import BillingError, COLUMNS, REQUIRED, MAX_RECORDS, amount, ratio, billing_report

D = Decimal
MONTH_LIMIT = 120
CURRENCY_LIMIT = 30
GROUP_LIMIT = 100
HOTSPOT_LIMIT = 20
MAX_COLUMNS = 256
Month = Annotated[str, StringConstraints(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")]
CSVText = Annotated[str, Field(min_length=1, max_length=1_500_000)]
ColumnName = Annotated[str, StringConstraints(min_length=1, max_length=240)]
DateFormat = Literal["YYYY-MM-DD", "YYYY-MM", "MM/DD/YYYY", "DD/MM/YYYY"]


def month_number(label: str) -> int:
    year, month = map(int, label.split("-"))
    if not 1 <= year <= 9999 or not 1 <= month <= 12:
        raise ValueError("Invalid month.")
    return (year - 1) * 12 + month - 1


def month_label(number: int) -> str:
    year, month = divmod(number, 12)
    return f"{year + 1:04d}-{month + 1:02d}"


class Budget(Input):
    currency: Currency
    monthly_limit: DecimalText
    warning_percent: DecimalText = "80"

    @field_validator("warning_percent")
    @classmethod
    def warning_range(cls, value):
        if not 0 < D(value) <= 100:
            raise ValueError("warning_percent must be in (0, 100].")
        return value


class IntelligenceRequest(Input):
    records: Annotated[list[BillingRecord], Field(min_length=1, max_length=MAX_RECORDS)]
    budgets: Annotated[list[Budget], Field(max_length=CURRENCY_LIMIT)] = Field(default_factory=list)
    expected_months: Annotated[list[Month], Field(max_length=MONTH_LIMIT)] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_scope(self):
        currencies = {record.currency for record in self.records}
        codes = [budget.currency for budget in self.budgets]
        if len(codes) != len(set(codes)):
            raise ValueError("Provide at most one budget per currency.")
        if len(currencies.union(codes)) > CURRENCY_LIMIT:
            raise ValueError("At most 30 distinct currencies.")
        if len(set(self.expected_months)) != len(self.expected_months):
            raise ValueError("Duplicate expected month.")
        months = {month_number(record.date[:7]) for record in self.records}
        months.update(month_number(m) for m in self.expected_months)
        if max(months) - min(months) + 1 > MONTH_LIMIT:
            raise ValueError("Limit report span to 120 calendar months.")
        return self


@dataclass
class Totals:
    net: Decimal = D(0)
    positive: Decimal = D(0)
    credits: Decimal = D(0)
    count: int = 0

    def add(self, value: Decimal):
        self.net += value
        self.positive += max(value, D(0))
        self.credits += min(value, D(0))
        self.count += 1

    def data(self) -> dict:
        return {"cost": amount(self.net), "positive_cost": amount(self.positive),
                "credits": amount(self.credits), "record_count": self.count}


def ranked_groups(groups: dict, gross: Decimal, limit: int, hotspot=False):
    result = []
    ranked = sorted(groups.items(), key=lambda item: (-item[1].positive, -item[1].net, item[0]))
    if hotspot:
        ranked = [(key, totals) for key, totals in ranked if totals.positive > 0]
    count = len(ranked)
    for key, totals in ranked[:limit]:
        fields = (dict(zip(("provider", "service", "region"), key)) if hotspot else {"name": key})
        result.append(fields | totals.data() | {"share_percent": ratio(totals.positive, gross, 100)})
    return result, count


def budget_measure(totals: Totals | None, budget: Budget | None):
    if budget is None:
        return None, None, None
    limit = D(budget.monthly_limit)
    if totals is None:
        return amount(limit), "unknown", None
    used = ratio(totals.net, limit, 100)
    if totals.net > limit:
        status = "over"
    elif totals.net == limit:
        status = "at_limit"
    elif limit > 0 and totals.net >= limit * D(budget.warning_percent) / 100:
        status = "near_limit"
    else:
        status = "within"
    return amount(limit), status, used


def intelligence(data: IntelligenceRequest) -> dict:
    with localcontext() as ctx:
        ctx.prec = 60
        grouped = defaultdict(list)
        for record in data.records:
            grouped[record.currency].append(record)
        budgets = {budget.currency: budget for budget in data.budgets}
        all_currencies = sorted(set(grouped).union(budgets))
        observed_months = {record.date[:7] for record in data.records}
        month_numbers = [month_number(label) for label in observed_months.union(data.expected_months)]
        months = [month_label(n) for n in range(min(month_numbers), max(month_numbers) + 1)]
        currencies = []
        for currency in all_currencies:
            lines = grouped.get(currency, [])
            total = Totals()
            by_provider = defaultdict(Totals)
            by_service = defaultdict(Totals)
            by_region = defaultdict(Totals)
            by_hotspot = defaultdict(Totals)
            monthly = defaultdict(Totals)
            source_counts = Counter()
            missing_sources = 0
            for line in lines:
                value = D(line.cost)
                total.add(value)
                by_provider[line.provider].add(value)
                by_service[line.service].add(value)
                by_region[line.region].add(value)
                by_hotspot[(line.provider, line.service, line.region)].add(value)
                monthly[line.date[:7]].add(value)
                if line.source is None:
                    missing_sources += 1
                else:
                    source_counts[line.source] += 1
            result_months = []
            for idx, month in enumerate(months):
                now = monthly.get(month)
                previous_label = months[idx - 1] if idx else None
                previous = monthly.get(previous_label)
                change = now.net - previous.net if now is not None and previous is not None else None
                change_percent = ratio(change, previous.net, 100) if change is not None and previous.net > 0 else None
                budget_limit, status, used = budget_measure(now, budgets.get(currency))
                result_months.append({
                    "month": month,
                    "cost": amount(now.net) if now is not None else None,
                    "positive_cost": amount(now.positive) if now is not None else None,
                    "credits": amount(now.credits) if now is not None else None,
                    "record_count": now.count if now is not None else 0,
                    "coverage": "unverified" if now is not None else "missing",
                    "previous_month": previous_label,
                    "change": amount(change) if change is not None else None,
                    "change_percent": change_percent,
                    "budget_limit": budget_limit, "budget_status": status,
                    "budget_used_percent": used,
                })
            provider_groups, provider_count = ranked_groups(by_provider, total.positive, GROUP_LIMIT)
            service_groups, service_count = ranked_groups(by_service, total.positive, GROUP_LIMIT)
            region_groups, region_count = ranked_groups(by_region, total.positive, GROUP_LIMIT)
            hotspots, hotspot_count = ranked_groups(by_hotspot, total.positive, HOTSPOT_LIMIT, True)
            counts = {"by_provider": provider_count, "by_service": service_count, "by_region": region_count,
                      "hotspots": hotspot_count, "sources": len(source_counts)}
            truncated = [name for name, size in counts.items() if size > (HOTSPOT_LIMIT if name == "hotspots" else GROUP_LIMIT)]
            currencies.append({
                "currency": currency, "total": amount(total.net) if lines else None,
                "positive_cost": amount(total.positive) if lines else None,
                "credits": amount(total.credits) if lines else None, "record_count": total.count,
                "budget": budgets[currency].model_dump() if currency in budgets else None,
                "by_provider": provider_groups, "by_service": service_groups, "by_region": region_groups,
                "hotspots": hotspots, "group_counts": counts, "truncated": truncated,
                "months": result_months, "missing_months": [month for month in months if month not in monthly],
                "sources": [{"source": key, "record_count": value}
                            for key, value in sorted(source_counts.items(), key=lambda pair: (-pair[1], pair[0]))[:GROUP_LIMIT]],
                "missing_source_rows": missing_sources,
            })
        # Exact duplicate rows may be legitimate identical line items. Never remove automatically.
        normalized_counter = Counter(tuple(row[k] for k in COLUMNS) for row in (record.model_dump() for record in data.records))
        duplicate_rows = sum(max(0, count - 1) for count in normalized_counter.values())
        return {
            "kind": "observed_billing_intelligence",
            "currencies": currencies,
            "data_quality": {
                "row_count": len(data.records), "currency_count": len(grouped),
                "duplicate_rows": duplicate_rows, "observed_start": min(row.date for row in data.records),
                "observed_end": max(row.date for row in data.records),
                "missing_months": [month for month in months if month not in observed_months],
                "expected_months": data.expected_months,
                "coverage": "not_verified",
                "missing_source_rows": sum(row.source is None for row in data.records),
            },
            "assumptions": [
                "This is observed user-supplied billing data, not an independently verified invoice.",
                "Net cost includes negative credits. Shares divide gross positive charges, not net totals.",
                "Separate currencies; no conversion or cross-currency ranking.",
                "Missing periods are unknown, not zero. Observed periods may be partial, provisional or overlapping.",
                "Trend amounts compare consecutive calendar months with rows; percentages require a positive previous net cost.",
                "Budget thresholds compare observed net spend only, not forecasts or complete invoices.",
                "Identical rows are counted and flagged; no automatic deduplication.",
                "Breakdowns show at most 100 groups and 20 positive-charge hotspots, ranked by gross charges; totals include all rows.",
            ],
        }


class FieldMap(Input):
    column: ColumnName | None = None
    constant: Text | None = None

    @model_validator(mode="after")
    def exactly_one(self):
        if (self.column is None) == (self.constant is None):
            raise ValueError("Each mapping needs exactly one column or constant.")
        return self


class MappedImport(Input):
    csv: CSVText
    mapping: dict[str, FieldMap]
    date_format: DateFormat = "YYYY-MM-DD"

    @model_validator(mode="after")
    def mapping_fields(self):
        if not REQUIRED.issubset(self.mapping) or set(self.mapping).difference(COLUMNS):
            raise ValueError("Map all required normalized fields; unknown targets are not accepted.")
        if ("usage" in self.mapping) != ("unit" in self.mapping):
            raise ValueError("Map usage and unit together or neither.")
        return self


class WideCostColumn(Input):
    column: ColumnName
    service: Text
    region: Text
    resource_id: Text


class WideImport(Input):
    csv: CSVText
    date_column: ColumnName
    provider: Text
    currency: Currency
    date_format: DateFormat = "YYYY-MM-DD"
    cost_columns: Annotated[list[WideCostColumn], Field(min_length=1, max_length=100)]
    source: Text | None = None

    @model_validator(mode="after")
    def unique_cost_fields(self):
        fields = [item.column for item in self.cost_columns]
        if len(set(fields)) != len(fields) or self.date_column in fields:
            raise ValueError("Choose distinct cost columns separate from the date column.")
        return self


def normalize_date(value: str, date_format: DateFormat) -> str:
    rules = {
        "YYYY-MM-DD": (r"[0-9]{4}-[0-9]{2}-[0-9]{2}", "%Y-%m-%d"),
        "YYYY-MM": (r"[0-9]{4}-[0-9]{2}", "%Y-%m"),
        "MM/DD/YYYY": (r"[0-9]{2}/[0-9]{2}/[0-9]{4}", "%m/%d/%Y"),
        "DD/MM/YYYY": (r"[0-9]{2}/[0-9]{2}/[0-9]{4}", "%d/%m/%Y"),
    }
    pattern, fmt = rules[date_format]
    if not re.fullmatch(pattern, value):
        raise ValueError("Invalid selected date format.")
    return datetime.strptime(value, fmt).date().isoformat()


def validated_csv(raw: str):
    if "\0" in raw:
        raise BillingError("CSV contains unsupported control characters.")
    try:
        reader = csv.reader(io.StringIO(raw.removeprefix("\ufeff"), newline=""), strict=True)
        header = next(reader, [])
        if (not header or len(header) > MAX_COLUMNS or len(set(header)) != len(header)
            or any(not cell or len(cell) > 240 or any(ord(c) < 32 or ord(c) == 127 for c in cell) for cell in header)):
            raise BillingError("CSV needs 1–256 unique, nonempty column names.")
        return reader, header
    except csv.Error:
        raise BillingError("Malformed CSV header.") from None


def checked_rows(reader, header):
    try:
        for values in reader:
            if not values:
                continue
            if len(values) != len(header):
                raise BillingError(f"CSV row ending on line {reader.line_num} has the wrong column count.")
            yield reader.line_num, dict(zip(header, values))
    except csv.Error:
        raise BillingError("Malformed CSV quoting or oversized CSV field.") from None


def mapped_report(records, date_format, provenance):
    if not records:
        raise BillingError("CSV contains no mapped billing records.")
    result = billing_report(records)
    result["kind"] = "user_mapped_billing"
    result["mapping_provenance"] = provenance | {
        "date_format": date_format,
        "date_granularity": "month_start" if date_format == "YYYY-MM" else "day",
        "mapping_is_user_supplied": True,
    }
    result["assumptions"].extend([
        "Provider, resource, region, cost and other labels follow the supplied mapping, not a verified provider schema.",
        "Excluded/unmapped columns are not included; ensure selected cost fields do not overlap subtotals or totals.",
        "A monthly date format uses the first day as a period key, not a measured usage day." if date_format == "YYYY-MM"
        else "Calendar dates interpreted only in the selected format.",
    ])
    return result


def mapped_import(data: MappedImport):
    reader, header = validated_csv(data.csv)
    if any(item.column is not None and item.column not in header for item in data.mapping.values()):
        raise BillingError("Mapped column not present in CSV header.")
    records = []
    for line_number, row in checked_rows(reader, header):
        if len(records) >= MAX_RECORDS:
            raise BillingError("CSV exceeds 10000 records.")
        record = {name: row[item.column] if item.column is not None else item.constant
                  for name, item in data.mapping.items()}
        for opt in ("usage", "unit", "source"):
            record[opt] = record.get(opt) or None
        try:
            record["date"] = normalize_date(record["date"], data.date_format)
            records.append(BillingRecord.model_validate(record))
        except (ValueError, ValidationError):
            raise BillingError(f"Mapped CSV row ending on line {line_number} has invalid fields.") from None
    return mapped_report(records, data.date_format, {"mode": "long", "mapping": {name: item.model_dump() for name, item in data.mapping.items()}})


def wide_import(data: WideImport):
    reader, header = validated_csv(data.csv)
    if data.date_column not in header or any(item.column not in header for item in data.cost_columns):
        raise BillingError("Mapped date/cost column not present in CSV header.")
    records = []
    for line_number, row in checked_rows(reader, header):
        if len(records) + len(data.cost_columns) > MAX_RECORDS:
            raise BillingError("Wide mapping exceeds 10000 normalized records.")
        try:
            when = normalize_date(row[data.date_column], data.date_format)
            for item in data.cost_columns:
                records.append(BillingRecord(
                    date=when, provider=data.provider, service=item.service, resource_id=item.resource_id,
                    region=item.region, currency=data.currency, cost=row[item.column], source=data.source))
        except (ValueError, ValidationError):
            raise BillingError(f"Mapped wide CSV row ending on line {line_number} has invalid fields.") from None
    return mapped_report(records, data.date_format, {
        "mode": "wide", "provider": data.provider, "currency": data.currency,
        "date_column": data.date_column, "cost_columns": [item.model_dump() for item in data.cost_columns],
        "source": data.source,
    })
