"""Strict input contracts. Monetary and quantity inputs are decimal strings."""
from datetime import date
from typing import Annotated
from urllib.parse import urlsplit
import re

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
DecimalText = Annotated[str, StringConstraints(pattern=r"^(0|[1-9][0-9]{0,13})(\.[0-9]{1,12})?$", max_length=27)]
SignedDecimalText = Annotated[str, StringConstraints(pattern=r"^-?(0|[1-9][0-9]{0,13})(\.[0-9]{1,12})?$", max_length=28)]
Currency = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]
DateText = Annotated[str, StringConstraints(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")]
URL = Annotated[str, StringConstraints(min_length=8, max_length=2048)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


def valid_date(value: str) -> str:
    date.fromisoformat(value)
    return value


def valid_source(value: str) -> str:
    try:
        parts = urlsplit(value)
        # Provenance only, never fetch user-supplied URLs.
        if (parts.scheme != "https" or not parts.hostname or parts.username
            or parts.password or parts.port not in (None, 443)
            or not re.fullmatch(r"[a-zA-Z0-9.-]+\.[a-zA-Z]{2,63}", parts.hostname)
            or any(ord(c) < 33 or ord(c) == 127 for c in value)):
            raise ValueError
    except ValueError:
        raise ValueError("source_url must be an HTTPS documentation/pricing link") from None
    return value


class RateLine(Input):
    name: Text
    quantity: DecimalText
    unit_price: DecimalText
    source_url: URL
    region: Text
    as_of: DateText
    unit: Text

    @field_validator("as_of")
    @classmethod
    def check_date(cls, value):
        return valid_date(value)

    @field_validator("source_url")
    @classmethod
    def check_source(cls, value):
        return valid_source(value)


class Calculation(Input):
    currency: Currency
    lines: Annotated[list[RateLine], Field(min_length=1, max_length=100)]
    users: Annotated[int, Field(ge=0, le=1_000_000_000)] | None = None
    revenue: DecimalText | None = None


class BillingRecord(Input):
    date: DateText
    provider: Text
    service: Text
    resource_id: Text
    region: Text
    currency: Currency
    cost: SignedDecimalText
    usage: DecimalText | None = None
    unit: Text | None = None
    source: Text | None = None

    @field_validator("date")
    @classmethod
    def check_date(cls, value):
        return valid_date(value)

    @field_validator("provider", "service", "resource_id", "region", "unit", "source")
    @classmethod
    def no_controls(cls, value):
        if value is not None and any(ord(c) < 32 or ord(c) == 127 for c in value):
            raise ValueError("control characters not allowed")
        return value

    @model_validator(mode="after")
    def paired_usage(self):
        if (self.usage is None) != (self.unit is None):
            raise ValueError("usage and unit must both be provided or both absent")
        return self


class BillingImport(Input):
    csv: Annotated[str, Field(min_length=1, max_length=1_500_000)]


class BillingExport(Input):
    records: Annotated[list[BillingRecord], Field(min_length=1, max_length=10_000)]


class Scenario(Input):
    currency: Currency
    fixed_monthly_cost: DecimalText
    variable_monthly_cost: DecimalText
    current_hours: DecimalText
    proposed_hours: DecimalText

    @model_validator(mode="after")
    def hours(self):
        from decimal import Decimal
        current, proposed = map(Decimal, (self.current_hours, self.proposed_hours))
        if not (0 < current <= 744 and 0 <= proposed <= 744):
            raise ValueError("current_hours must be > 0 and both hour values <= 744")
        return self


class Usage(Input):
    currency: Currency
    monthly_cost: DecimalText
    resource_type: Text
    cpu_avg_percent: DecimalText | None = None
    cpu_peak_percent: DecimalText | None = None
    ram_avg_percent: DecimalText | None = None
    ram_peak_percent: DecimalText | None = None
    monthly_hours: DecimalText | None = None

    @model_validator(mode="after")
    def ranges(self):
        from decimal import Decimal
        for avg, peak in ((self.cpu_avg_percent, self.cpu_peak_percent), (self.ram_avg_percent, self.ram_peak_percent)):
            if any(v is not None and Decimal(v) > 100 for v in (avg, peak)):
                raise ValueError("usage percentages must be 0–100")
            if avg is not None and peak is not None and Decimal(avg) > Decimal(peak):
                raise ValueError("average usage cannot exceed peak")
        if self.monthly_hours is not None and Decimal(self.monthly_hours) > 744:
            raise ValueError("monthly_hours must be 0–744")
        return self


class Architecture(Input):
    workload: Text
    budget_monthly: DecimalText | None = None
    currency: Currency
    realtime: bool = False
    offline: bool = False
    database_preference: Text | None = None
