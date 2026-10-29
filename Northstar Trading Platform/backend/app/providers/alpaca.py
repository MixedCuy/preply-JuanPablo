import asyncio
from datetime import datetime, timedelta, timezone
import httpx
from app.config import settings

BASE = "https://data.alpaca.markets"


class ProviderError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message


def normalize_bars(bars: list[dict]):
    normalized = [
        {
            "timestamp": bar.get("t"),
            "open": bar.get("o"),
            "high": bar.get("h"),
            "low": bar.get("l"),
            "close": bar.get("c"),
            "volume": bar.get("v"),
            "vwap": bar.get("vw"),
        }
        for bar in bars
    ]
    return sorted(normalized, key=lambda bar: bar["timestamp"] or "")


async def fetch_bars(symbol: str, asset_type: str, timeframe: str = "1Day", days: int = 180):
    if not settings.alpaca_active:
        raise ProviderError(503, "Alpaca is not active; demo data is active.")
    crypto = asset_type == "crypto"
    path = "/v1beta3/crypto/us/bars" if crypto else "/v2/stocks/bars"
    end = datetime.now(timezone.utc)
    start = (
        end.replace(hour=0, minute=0, second=0, microsecond=0)
        if days == 1
        else end - timedelta(days=days)
    )
    params = {
        "symbols": symbol,
        "timeframe": timeframe,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "limit": 1000,
    }
    if not crypto:
        params["feed"] = settings.apca_data_feed
    headers = {
        "APCA-API-KEY-ID": settings.apca_api_key_id,
        "APCA-API-SECRET-KEY": settings.apca_api_secret_key,
    }
    output = []
    page_token = None
    async with httpx.AsyncClient(base_url=BASE, timeout=15) as client:
        for page in range(10):
            if page_token:
                params["page_token"] = page_token
            for attempt in range(3):
                try:
                    response = await client.get(path, params=params, headers=headers)
                    if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                        await asyncio.sleep(0.4 * (2**attempt))
                        continue
                    if response.status_code >= 400:
                        raise ProviderError(
                            response.status_code, "Alpaca rejected the market data request."
                        )
                    payload = response.json()
                    output.extend(payload.get("bars", {}).get(symbol, []))
                    page_token = payload.get("next_page_token")
                    break
                except httpx.TimeoutException as exc:
                    if attempt == 2:
                        raise ProviderError(504, "Alpaca market data request timed out.") from exc
                    await asyncio.sleep(0.4 * (2**attempt))
                except httpx.HTTPError as exc:
                    if attempt == 2:
                        raise ProviderError(
                            502, "Could not reach the market data provider."
                        ) from exc
                    await asyncio.sleep(0.4 * (2**attempt))
            else:
                raise ProviderError(502, "Alpaca returned an incomplete market data response.")
            if not page_token:
                break
    normalized = normalize_bars(output)
    return normalized, bool(page_token)
