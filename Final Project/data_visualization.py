import pandas as pd
from sqlalchemy import create_engine,text

engine = create_engine("postgresql://postgres:test@localhost:5432/olist")

query = text("""
SELECT
    c.customer_city,
    c.customer_state,
    AVG(g.geolocation_lat) AS lat,
    AVG(g.geolocation_lng) AS lng,
    COUNT(*) AS clientes
FROM olist_customers c
JOIN olist_geolocation g
ON c.customer_zip_code_prefix = g.geolocation_zip_code_prefix
GROUP BY
    c.customer_city,
    c.customer_state;
""")

df = pd.read_sql(query, engine)

#print(df.head())

import plotly.express as px

fig = px.scatter_map(
    df,
    lat="lat",
    lon="lng",
    size="clientes",
    color="clientes",
    hover_name="customer_city",
    hover_data={
        "customer_state": True,
        "clientes": True,
        "lat": False,
        "lng": False
    },
    zoom=3.5,
    center={"lat": -15.8, "lon": -47.9},
    size_max=40,
    color_continuous_scale="Viridis"
)

fig.update_layout(
    map_style="open-street-map",
    margin=dict(l=0, r=0, t=40, b=0),
    title="Clientes por ciudad"
)

fig.show()