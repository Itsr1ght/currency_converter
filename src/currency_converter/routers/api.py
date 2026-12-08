import asyncio
import json
import logging
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pycountry
from fastapi import APIRouter, HTTPException, Query

from ..schemas import ConvertResponse, CurrenciesResponse, CurrencyInfo, HistoryResponse

logger = logging.getLogger("currency_converter")

router = APIRouter(prefix="/api", tags=["api"])

FRANKFURTER_RATE_URL = "https://api.frankfurter.dev/v2/rate/{base}/{quote}"
FRANKFURTER_RATES_URL = "https://api.frankfurter.dev/v2/rates"
UNSUPPORTED_CURRENCY_CODES = {
    "BOV", "CHE", "CHW", "CLF", "COU", "MXV", "USN", "UYI", "UYW",
    "VED", "XAD", "XBA", "XBB", "XBC", "XBD", "XSU", "XTS", "XUA",
    "XXX",
}


def _fetch_rate(base: str, quote: str) -> tuple[float, str]:
    """Fetch a pair rate and its observation date from Frankfurter."""
    request = Request(
        FRANKFURTER_RATE_URL.format(base=base.lower(), quote=quote.lower()),
        headers={"User-Agent": "currency-converter/0.1"},
    )
    try:
        with urlopen(request, timeout=8) as response:
            payload = json.load(response)
    except HTTPError as exc:
        if exc.code in (404, 422):
            raise HTTPException(
                status_code=422,
                detail=f"Frankfurter does not provide a rate for {base}/{quote}.",
            ) from exc
        raise HTTPException(
            status_code=502,
            detail="The exchange-rate service is temporarily unavailable. Please try again.",
        ) from exc
    except (URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=502,
            detail="The exchange-rate service is temporarily unavailable. Please try again.",
        ) from exc

    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=502,
            detail="The exchange-rate service returned an unexpected response.",
        )

    rate = payload.get("rate")
    rate_date = payload.get("date")
    if not isinstance(rate, (int, float)) or not isinstance(rate_date, str):
        raise HTTPException(
            status_code=502,
            detail="The exchange-rate service returned an unexpected response.",
        )
    return rate, rate_date


def _fetch_history(base: str, quote: str, days: int) -> list[dict]:
    """Fetch daily observations for a currency pair from Frankfurter."""
    end = date.today()
    start = end - timedelta(days=days)
    query = urlencode(
        {
            "base": base,
            "quotes": quote,
            "from": start.isoformat(),
            "to": end.isoformat(),
        }
    )
    request = Request(
        f"{FRANKFURTER_RATES_URL}?{query}",
        headers={"User-Agent": "currency-converter/0.1"},
    )
    try:
        with urlopen(request, timeout=8) as response:
            payload = json.load(response)
    except HTTPError as exc:
        if exc.code in (404, 422):
            raise HTTPException(
                status_code=422,
                detail=f"Frankfurter does not provide history for {base}/{quote}.",
            ) from exc
        raise HTTPException(
            status_code=502,
            detail="The exchange-rate service is temporarily unavailable. Please try again.",
        ) from exc
    except (URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=502,
            detail="The exchange-rate service is temporarily unavailable. Please try again.",
        ) from exc

    if not isinstance(payload, list):
        raise HTTPException(
            status_code=502,
            detail="The exchange-rate service returned an unexpected response.",
        )
    points = []
    for row in payload:
        if not isinstance(row, dict):
            continue
        observed_date = row.get("date")
        rate = row.get("rate")
        if isinstance(observed_date, str) and isinstance(rate, (int, float)):
            points.append({"date": observed_date, "rate": rate})
    return points


@router.get("/convert", response_model=ConvertResponse)
async def convert(
    from_currency: str = Query(min_length=3, max_length=3),
    to_currency: str = Query(min_length=3, max_length=3),
    amount: float = Query(gt=0, default=1.0),
) -> dict:

    base = from_currency.upper()
    target = to_currency.upper()
    if not base.isalpha() or not target.isalpha():
        raise HTTPException(
            status_code=422, detail="Currency codes must contain three letters."
        )

    rate, rate_date = await asyncio.to_thread(_fetch_rate, base, target)

    return {
        "from": base,
        "to": target,
        "amount": str(amount),
        "rate": str(rate),
        "result": str(round(amount * rate, 2)),
        "date": rate_date,
    }


@router.get("/history", response_model=HistoryResponse)
async def history(
    from_currency: str = Query(min_length=3, max_length=3),
    to_currency: str = Query(min_length=3, max_length=3),
    days: int = Query(default=30, ge=7, le=365),
) -> dict:
    base = from_currency.upper()
    target = to_currency.upper()
    if not base.isalpha() or not target.isalpha():
        raise HTTPException(
            status_code=422, detail="Currency codes must contain three letters."
        )

    points = await asyncio.to_thread(_fetch_history, base, target, days)
    return {"from": base, "to": target, "days": days, "points": points}


@router.get("/currencies", response_model=CurrenciesResponse)
async def currencies() -> CurrenciesResponse:

    currencies = [
        CurrencyInfo(code=c.alpha_3, name=c.name, numeric=c.numeric)
        for c in sorted(pycountry.currencies, key=lambda c: c.alpha_3)
        if c.alpha_3 not in UNSUPPORTED_CURRENCY_CODES
    ]
    return CurrenciesResponse(count=len(currencies), currencies=currencies)
