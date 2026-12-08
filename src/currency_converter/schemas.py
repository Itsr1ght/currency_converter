from datetime import date as Date

from pydantic import BaseModel, ConfigDict, Field


class ConvertResponse(BaseModel):
    """Result of converting an amount between two currencies."""

    model_config = ConfigDict(populate_by_name=True)

    from_currency: str = Field(alias="from", examples=["INR"], min_length=3, max_length=3)
    to_currency: str = Field(alias="to", examples=["JPY"], min_length=3, max_length=3)
    amount: float = Field(examples=[100.0], gt=0)
    rate: float = Field(examples=[0.9], gt=0)
    result: float = Field(examples=[90.0], ge=0)
    date: Date = Field(examples=["2026-12-08"])


class CurrencyInfo(BaseModel):
    """Metadata for a currency."""

    code: str = Field(min_length=3, max_length=3, examples=["INR"])
    name: str
    numeric: str = Field(pattern=r"^\d{3}$", examples=["356"])


class CurrenciesResponse(BaseModel):
    """A list of supported currencies and its size."""

    count: int = Field(ge=0, examples=[1])
    currencies: list[CurrencyInfo] = Field(default_factory=list)


class RatePoint(BaseModel):
    """A dated exchange-rate observation."""

    date: Date
    rate: float = Field(gt=0)


class HistoryResponse(BaseModel):
    """Historical rates for a currency pair."""

    model_config = ConfigDict(populate_by_name=True)

    from_currency: str = Field(alias="from", min_length=3, max_length=3)
    to_currency: str = Field(alias="to", min_length=3, max_length=3)
    days: int = Field(ge=7, le=365)
    points: list[RatePoint]
