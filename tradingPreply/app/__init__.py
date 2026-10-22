import requests
import os
from dotenv import load_dotenv
import pandas as pd
from datetime import datetime, timedelta


# ==========================================
# 1. CARGAR VARIABLES DEL .env
# ==========================================

load_dotenv()

API_KEY = os.getenv("APCA_API_KEY_ID")
API_SECRET = os.getenv("APCA_API_SECRET_KEY")


# ==========================================
# 2. CONFIGURACIÓN
# ==========================================

# Acciones
stock_symbols = "AAPL,MSFT,AMZN,NVDA,TSLA"

# Criptomonedas
crypto_symbols = "BTC/USD,ETH/USD"

# Moneda
currency = "USD"

# Timeframe
timeframe = "1Day"

# Feed de acciones
stock_feed = "iex"


# ==========================================
# 3. HEADERS
# ==========================================

headers = {
    "APCA-API-KEY-ID": API_KEY,
    "APCA-API-SECRET-KEY": API_SECRET
}


# ==========================================
# 4. FECHAS
# ==========================================

hoy = datetime.now()

ayer = hoy - timedelta(days=1)

hace_un_mes = hoy - timedelta(days=30)

start_date = hace_un_mes.strftime("%Y-%m-%d")

end_date = ayer.strftime("%Y-%m-%d")


# ==========================================
# 5. DATAFRAMES
# ==========================================

dataframes = []


# ==========================================
# 6. CONSULTAR ACCIONES
# ==========================================

stock_url = "https://data.alpaca.markets/v2/stocks/bars"

stock_params = {

    "symbols": stock_symbols,

    "timeframe": timeframe,

    "start": start_date,

    "end": end_date,

    "limit": 10000,

    "feed": stock_feed,

    "currency": currency
}


stock_response = requests.get(

    stock_url,

    headers=headers,

    params=stock_params
)


print(
    "Status Stocks:",
    stock_response.status_code
)


if stock_response.status_code != 200:

    print(
        "Error en Stocks:"
    )

    print(
        stock_response.json()
    )

else:

    stock_data = stock_response.json()


    # ==========================================
    # PROCESAR ACCIONES
    # ==========================================

    for symbol, bars in stock_data["bars"].items():

        temp = pd.DataFrame(bars)

        temp["asset_type"] = "stock"

        temp["symbol"] = symbol

        temp["currency"] = currency

        dataframes.append(temp)


# ==========================================
# 7. CONSULTAR CRYPTO
# ==========================================

crypto_url = (
    "https://data.alpaca.markets/"
    "v1beta3/crypto/us/bars"
)


crypto_params = {

    "symbols": crypto_symbols,

    "timeframe": timeframe,

    "start": start_date,

    "end": end_date,

    "limit": 10000
}


crypto_response = requests.get(

    crypto_url,

    headers=headers,

    params=crypto_params
)


print(
    "Status Crypto:",
    crypto_response.status_code
)


if crypto_response.status_code != 200:

    print(
        "Error en Crypto:"
    )

    print(
        crypto_response.json()
    )

else:

    crypto_data = crypto_response.json()


    # ==========================================
    # PROCESAR CRYPTO
    # ==========================================

    for symbol, bars in crypto_data["bars"].items():

        temp = pd.DataFrame(bars)

        temp["asset_type"] = "crypto"

        temp["symbol"] = symbol

        temp["currency"] = currency

        dataframes.append(temp)


# ==========================================
# 8. VALIDAR SI TENEMOS DATOS
# ==========================================

if not dataframes:

    print(
        "No se obtuvieron datos."
    )

    exit()


# ==========================================
# 9. UNIR TODO
# ==========================================

df = pd.concat(

    dataframes,

    ignore_index=True

)


# ==========================================
# 10. RENOMBRAR COLUMNAS
# ==========================================

df = df.rename(columns={

    "t": "fecha",

    "o": "apertura",

    "h": "maximo",

    "l": "minimo",

    "c": "cierre",

    "v": "volumen",

    "vw": "vwap",

    "n": "trades"

})


# ==========================================
# 11. FORMATEAR FECHA
# ==========================================

df["fecha"] = pd.to_datetime(

    df["fecha"]
)


df["fecha"] = df["fecha"].dt.strftime(

    "%Y-%m-%d"
)


# ==========================================
# 12. ORDENAR ANTES DE CALCULAR
# ==========================================

df = df.sort_values(

    [
        "symbol",
        "fecha"
    ]

).reset_index(drop=True)


# ==========================================
# 13. VARIACIÓN DIARIA
# ==========================================

df["variacion_%"] = (

    df
    .groupby("symbol")["cierre"]
    .pct_change()
    * 100

)


# ==========================================
# 14. REDONDEAR
# ==========================================

df["apertura"] = (
    df["apertura"].round(2)
)

df["maximo"] = (
    df["maximo"].round(2)
)

df["minimo"] = (
    df["minimo"].round(2)
)

df["cierre"] = (
    df["cierre"].round(2)
)

df["vwap"] = (
    df["vwap"].round(2)
)

df["variacion_%"] = (
    df["variacion_%"].round(2)
)


# ==========================================
# 15. ORDENAR COLUMNAS
# ==========================================

df = df[

    [

        "asset_type",

        "symbol",

        "currency",

        "fecha",

        "apertura",

        "maximo",

        "minimo",

        "cierre",

        "variacion_%",

        "volumen",

        "vwap",

        "trades"

    ]

]


# ==========================================
# 16. MOSTRAR INFORMACIÓN
# ==========================================

print()

print(
    f"Periodo: {start_date} → {end_date}"
)

print(
    f"Moneda: {currency}"
)

print()

print(
    df.to_string(index=False)
)


import plotly.graph_objects as go
import pandas as pd


# ==========================================
# 1. FILTRAR BITCOIN
# ==========================================

btc = df[
    df["symbol"] == "BTC/USD"
].copy()


# ==========================================
# 2. PREPARAR FECHA
# ==========================================

btc["fecha"] = pd.to_datetime(
    btc["fecha"]
)

btc = btc.sort_values(
    "fecha"
)


# ==========================================
# 3. CREAR GRÁFICO
# ==========================================

fig = go.Figure()


# ==========================================
# 4. VELAS JAPONESAS
# ==========================================

fig.add_trace(

    go.Candlestick(

        x=btc["fecha"],

        open=btc["apertura"],

        high=btc["maximo"],

        low=btc["minimo"],

        close=btc["cierre"],

        name="BTC/USD"

    )

)


# ==========================================
# 5. TÍTULO Y CONFIGURACIÓN
# ==========================================

fig.update_layout(

    title={
        "text": "Bitcoin (BTC/USD)",
        "x": 0.5
    },

    yaxis_title="Precio (USD)",

    xaxis_title="Fecha",

    template="plotly_dark",

    height=700,

    xaxis_rangeslider_visible=True

)


# ==========================================
# 6. MOSTRAR
# ==========================================

fig.show()