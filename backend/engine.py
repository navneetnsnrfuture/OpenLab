"""Pure cost analysis functions; no web, provider or mutation side effects."""
import csv
import io
from decimal import Decimal, localcontext, ROUND_HALF_EVEN
from pydantic import ValidationError

from .model import Calculation, BillingRecord, Scenario, Usage, Architecture

COLUMNS = ("date", "provider", "service", "resource_id", "region", "currency", "cost", "usage", "unit", "source")
REQUIRED = set(COLUMNS[:7])
MAX_RECORDS = 10_000
D = Decimal


def amount(value: Decimal) -> str:
    if not value:
        return "0"
    result = format(value, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result


def ratio(numerator: Decimal, denominator: Decimal, factor: int = 1) -> str | None:
    if not denominator:
        return None
    with localcontext() as ctx:
        ctx.prec = 60
        return amount((numerator / denominator * factor).quantize(D("0.000001"), rounding=ROUND_HALF_EVEN))


def calculate(data: Calculation) -> dict:
    with localcontext() as ctx:
        ctx.prec = 60
        values = [D(row.quantity) * D(row.unit_price) for row in data.lines]
        total = sum(values, D(0))
        revenue = D(data.revenue) if data.revenue is not None else None
        profit = revenue - total if revenue is not None else None
        return {
            "kind": "estimate_manual_rates",
            "currency": data.currency,
            "total": amount(total),
            "lines": [line.model_dump() | {"cost": amount(cost)} for line, cost in zip(data.lines, values)],
            "users": data.users,
            "revenue": amount(revenue) if revenue is not None else None,
            "cost_per_user": ratio(total, D(data.users)) if data.users else None,
            "profit": amount(profit) if profit is not None else None,
            "margin_percent": ratio(profit, revenue, 100) if profit is not None else None,
            "assumptions": ["Rates supplied by the user; not verified against a provider API.",
                            "Only listed charges included; not a tax-inclusive provider invoice.",
                            "All lines must use the selected currency; no currency conversion."],
        }


class BillingError(ValueError):
    pass


def parse_billing(raw: str) -> list[BillingRecord]:
    if "\0" in raw:
        raise BillingError("CSV contains unsupported control characters.")
    try:
        reader = csv.reader(io.StringIO(raw.removeprefix("\ufeff"), newline=""), strict=True)
        header = next(reader, [])
        if len(header) != len(set(header)) or not REQUIRED.issubset(header) or set(header).difference(COLUMNS):
            raise BillingError("CSV must contain unique normalized columns: " + ",".join(COLUMNS[:7])
                               + "; optional: usage,unit,source.")
        records = []
        for values in reader:
            if not values:
                continue
            if len(records) >= MAX_RECORDS:
                raise BillingError("CSV exceeds 10000 records.")
            if len(values) != len(header):
                raise BillingError(f"CSV row ending on line {reader.line_num} has the wrong column count.")
            row = dict(zip(header, values))
            for key in ("usage", "unit", "source"):
                row[key] = row.get(key) or None
            try:
                records.append(BillingRecord.model_validate(row))
            except ValidationError:
                raise BillingError(f"CSV row ending on line {reader.line_num} has invalid fields.") from None
    except csv.Error:
        raise BillingError("Malformed CSV quoting or oversized CSV field.") from None
    if not records:
        raise BillingError("CSV contains no billing records.")
    return records


def billing_report(records: list[BillingRecord]) -> dict:
    with localcontext() as ctx:
        ctx.prec = 60
        totals: dict[str, Decimal] = {}
        for row in records:
            totals[row.currency] = totals.get(row.currency, D(0)) + D(row.cost)
    return {"kind": "user_imported_billing", "row_count": len(records),
            "records": [r.model_dump() for r in records],
            "totals": {k: amount(v) for k, v in sorted(totals.items())},
            "assumptions": ["User-provided records, not verified against the provider.",
                            "Credits are included; currencies remain separate.",
                            "Rows are not deduplicated. Verify the imported period and overlapping exports."]}


def safe_cell(value: str | None) -> str:
    if value is None:
        return ""
    # CSV quoting alone does not prevent spreadsheet formula execution.
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def billing_csv(records: list[BillingRecord]) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS, lineterminator="\r\n", quoting=csv.QUOTE_ALL)
    writer.writeheader()
    for row in records:
        safe = {key: (value if key in ("cost", "usage") else safe_cell(value))
                for key, value in row.model_dump().items()}
        writer.writerow(safe)
    return buffer.getvalue()


def scenario(data: Scenario) -> dict:
    with localcontext() as ctx:
        ctx.prec = 60
        fixed, variable = D(data.fixed_monthly_cost), D(data.variable_monthly_cost)
        current, proposed = D(data.current_hours), D(data.proposed_hours)
        old = fixed + variable
        # Time-based proportional estimate, never scales fixed storage/commitments/license costs.
        new_variable = (variable * proposed / current).quantize(D("0.00000001"), rounding=ROUND_HALF_EVEN)
        new = fixed + new_variable
        savings = old - new
        return {
            "kind": "estimate_linear_hours",
            "currency": data.currency,
            "current_total": amount(old),
            "proposed_total": amount(new),
            "fixed_monthly_cost": amount(fixed),
            "proposed_variable_cost": amount(new_variable),
            "savings": amount(savings),
            "savings_percent": ratio(savings, old, 100),
            "assumptions": ["Only variable compute time scales linearly.",
                            "Fixed charges remain unchanged, including persistent storage, commitments and fixed licenses.",
                            "No scheduling action is performed. Validate minimum billing periods and startup overhead."],
        }


def recommend(data: Usage) -> dict:
    recs = []

    def add(title, reason, action):
        recs.append({"title": title, "reason": reason, "action": action, "estimated_savings": None})

    measurements = [data.cpu_avg_percent, data.cpu_peak_percent, data.ram_avg_percent, data.ram_peak_percent]
    if any(v is None for v in measurements):
        add("Collect representative utilization", "At least one CPU/RAM average or peak is unknown.",
            "Collect 7–30 representative days, including peak traffic, before rightsizing.")
    elif all(D(v) == 0 for v in measurements):
        add("Investigate zero utilization", "All reported CPU and RAM measurements are zero; measurement quality is unverified.",
            "Confirm telemetry, ownership, dependencies and intended use. Do not infer an idle or disposable resource.")
    elif D(data.cpu_avg_percent) <= 25 and D(data.cpu_peak_percent) <= 50 and D(data.ram_avg_percent) <= 35 and D(data.ram_peak_percent) <= 60:
        add("Evaluate a smaller capacity tier",
            "Supplied CPU and RAM averages and peaks are below conservative screening thresholds.",
            "Benchmark a smaller tier in staging; confirm headroom, disk I/O, network, SLOs and actual provider rate before calculating savings.")
    elif D(data.cpu_peak_percent) >= 80 or D(data.ram_peak_percent) >= 80:
        add("Check peak capacity first", "At least one measured peak is at or above 80%.",
            "Review burst duration, saturation, queueing and performance before reducing capacity.")
    else:
        add("Review resource-specific efficiency", "Reported utilization does not meet the conservative downsizing screen.",
            "Investigate slow queries, caching, batching and demand variability; benchmark changes first.")
    if data.monthly_hours is None:
        add("Measure active runtime", "Monthly runtime was not supplied.", "Separate active-hour compute from always-billed storage and commitments.")
    elif D(data.monthly_hours) == 0:
        add("Validate runtime data", "Zero runtime was supplied; fixed or delayed charges may remain.",
            "Reconcile the invoice and measurement period before interpreting zero runtime.")
    elif D(data.monthly_hours) < 744:
        add("Assess scheduling only where safe", "Reported runtime is below a 31-day month.",
            "Use scenario calculator with actual variable and fixed charges. Do not stop resources serving active workloads.")
    if D(data.monthly_cost) == 0:
        add("No measured spending to reduce", "Reported monthly cost is zero.",
            "Check whether credits or free tier hide list-price costs; estimate separately.")
    return {"kind": "heuristic_review", "currency": data.currency, "monthly_cost": data.monthly_cost,
            "resource_type": data.resource_type, "recommendations": recs,
            "assumptions": ["Human review only; no changes to infrastructure.",
                            "Screening rules are not measured goal-specific performance or a promise of savings.",
                            "Savings remain unknown without candidate pricing and workload tests."]}


def architecture(data: Architecture) -> dict:
    recs = []

    def add(technology, reason, tradeoffs):
        recs.append({"technology": technology, "reason": reason, "tradeoffs": tradeoffs})

    if data.offline:
        add("SQLite + local service", "Offline requirement can be satisfied by an embedded relational datastore.",
            "Simple backup and local operation; concurrent writes, remote access and sync require additional design.")
    else:
        add("PostgreSQL", "General-purpose relational workloads benefit from strong transactions and SQL.",
            "Self-hosting requires backups, patching, failover and monitoring; verify managed versus self-host costs.")
    if data.realtime:
        add("WebSocket + durable database", "Realtime requirements need push delivery and authoritative persisted state.",
            "Authenticate subscriptions, rate limit, reconnect, handle backpressure and size fan-out. Measure connection costs.")
    else:
        add("HTTP + background jobs", "Non-realtime workload can often use simpler request/response and scheduled processing.",
            "Queue reliability and idempotency are needed for long jobs.")
    workload = data.workload.lower()
    if any(word in workload for word in ("analytic", "warehouse", "reporting", "olap")):
        add("DuckDB / ClickHouse", "Analytical queries often benefit from columnar storage and vectorized processing.",
            "DuckDB fits local analytical work; distributed analytics needs measured concurrency, ingestion and storage design.")
    if any(word in workload for word in ("search", "catalog", "full-text")):
        add("PostgreSQL full-text search", "Search workloads may start with SQL full-text indexing before adding a dedicated search cluster.",
            "Complex ranking, high query volume and language requirements may justify a search engine; measure indexing and operational cost.")
    if any(word in workload for word in ("cache", "session", "queue", "rate limit")):
        add("Redis-compatible key/value store", "Short-lived state, queues and caching can benefit from in-memory access.",
            "Configure memory ceilings, eviction and durability according to the actual need; authoritative data belongs in durable storage.")
    if any(word in workload for word in ("media", "video", "image", "file upload", "object storage")):
        add("Object storage + metadata database", "Large binary objects can be separated from relational metadata.",
            "Account for request, egress, retrieval and backup costs; use access controls and signed short-lived downloads.")
    if any(word in workload for word in ("time series", "telemetry", "metric", "iot")):
        add("Time-partitioned PostgreSQL or time-series database", "Timestamped events benefit from time-based indexing, retention and aggregation.",
            "Measure ingest volume and query patterns, configure retention and verify backup/restore.")
    if any(word in workload for word in ("static", "portfolio", "marketing", "documentation")):
        add("Static generation + HTTP hosting", "Read-mostly pages can often be served without continuously running application compute.",
            "Dynamic authentication, private content and forms need separately secured services.")
    if any(word in workload for word in ("mobile", "sync")):
        add("Local database + authenticated sync API", "Mobile clients can cache essential data and queue changes.",
            "Design conflict resolution, encrypted transport, offline authorization and synchronization retries.")
    if any(word in workload for word in ("machine learning", "ml", "ai training", "batch")):
        add("On-demand job workers + artifact storage", "Intermittent compute can execute as queued jobs instead of permanent capacity.",
            "Profile CPU/GPU needs, checkpoint jobs, budget retry overhead and keep model/data security explicit.")
    pref = (data.database_preference or "").lower()
    preference_options = {
        "relational": ("PostgreSQL / MySQL", "Relational transactions and joins; benchmark query/index patterns and backup recovery."),
        "document": ("MongoDB", "Document-focused schemas may suit hierarchical access; check transaction, indexing and consistency requirements."),
        "key-value": ("Redis-compatible key/value store", "Assess memory, expiration, persistence and source-of-truth strategy."),
        "embedded": ("SQLite", "Local embedded durability; test concurrent write constraints and backups."),
        "analytics": ("DuckDB / ClickHouse", "Column-oriented analytics; validate volume, retention and concurrency."),
        "vector": ("pgvector / Qdrant", "Validate retrieval accuracy, vector index memory, ingestion and access control."),
        "graph": ("Neo4j", "Graph traversal may suit relationships; validate graph queries, license and capacity."),
        "time-series": ("Time-partitioned PostgreSQL / InfluxDB", "Assess ingest rate, retention, downsampling and recovery."),
    }
    if pref in preference_options:
        name, note = preference_options[pref]
        add(name, "Fits the user-selected database category; validate the choice against workload.", note)
    elif pref and pref not in {"none", "any", "auto", "no preference", "sqlite", "postgresql", "postgres"}:
        add(data.database_preference, "User-selected database should be evaluated against workload and access patterns.",
            "Review official documentation for licensing, backups, query support, data durability, security and cost; not automatically endorsed.")
    if data.budget_monthly is not None:
        if D(data.budget_monthly) == 0:
            add("Local or existing capacity", "A zero provider budget rules out assuming billable hosted services.",
                "Check electricity, hardware, maintenance, connectivity and provider free-tier limits separately.")
        else:
            add("Cost envelope", f"User-entered budget: {data.budget_monthly} {data.currency}/month.",
                "Enter measured demand, current official rates, network, storage, backups, execution time, taxes and reserve before choosing capacity.")
    else:
        add("Establish budget", "No monthly budget was supplied.",
            "Compare official current rates and actual usage before committing.")
    return {"kind": "architecture_guidance", "workload": data.workload,
            "recommendations": recs,
            "assumptions": ["Rule-based general guidance; not a benchmark or automated procurement.",
                            "Validate workload scale, data residency, RPO/RTO, latency and actual rates before adoption."]}
