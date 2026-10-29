import json
from collections.abc import Awaitable, Callable

import websockets

from app.config import settings

MessageSender = Callable[[dict], Awaitable[None]]


async def stream_market_data(
    symbol: str, asset_type: str, send: MessageSender, *, include_bars: bool = True
):
    """Authenticate to Alpaca's free IEX stream and relay market events."""
    if asset_type == "crypto":
        endpoint = "wss://stream.data.alpaca.markets/v1beta3/crypto/us"
    else:
        # Keep the free Basic subscription's feed explicit; SIP requires a paid plan.
        endpoint = "wss://stream.data.alpaca.markets/v2/iex"

    headers = {
        "APCA-API-KEY-ID": settings.apca_api_key_id,
        "APCA-API-SECRET-KEY": settings.apca_api_secret_key,
    }
    async with websockets.connect(
        endpoint,
        additional_headers=headers,
        open_timeout=10,
        ping_interval=20,
        ping_timeout=20,
        close_timeout=3,
    ) as provider:
        await send({"type": "status", "status": "authenticating"})
        authenticated = False
        async for raw in provider:
            messages = json.loads(raw)
            if not isinstance(messages, list):
                messages = [messages]
            for message in messages:
                event_type = message.get("T")
                if event_type == "success" and message.get("msg") == "connected":
                    continue
                elif event_type == "success" and message.get("msg") == "authenticated":
                    authenticated = True
                    subscription = {"action": "subscribe", "trades": [symbol]}
                    if include_bars:
                        subscription["bars"] = [symbol]
                    await provider.send(json.dumps(subscription))
                    await send({"type": "status", "status": "subscribing"})
                elif event_type == "subscription" and authenticated:
                    await send(
                        {
                            "type": "status",
                            "status": "connected",
                            "feed": "IEX" if asset_type == "stock" else "Alpaca Crypto",
                        }
                    )
                elif event_type == "error":
                    await send(
                        {
                            "type": "status",
                            "status": "error",
                            "message": "Alpaca rechazó la conexión. Revisa las credenciales y el acceso al feed IEX.",
                        }
                    )
                    return
                elif event_type in {"t", "b", "q"} and authenticated:
                    # Pass only market events to the browser; credentials stay in this process.
                    await send({"type": "market", "asset_type": asset_type, "event": message})
