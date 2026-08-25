from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)
import uuid
from sqlalchemy import create_engine, text
import pandas as pd
import plotly.express as px

app = Flask(__name__)
app.secret_key = "preply_olist_project_2026"
# -----------------------------
# Conexión PostgreSQL
# -----------------------------
engine = create_engine(
    "postgresql://postgres:test@localhost:5432/olist"
)

@app.route("/")
def dashboard():

    # =============================
    # Cards
    # =============================

    query_cards = text("""
        SELECT

        COUNT(DISTINCT customer_unique_id) clientes,

        COUNT(DISTINCT customer_city) ciudades,

        COUNT(DISTINCT customer_state) estados,

        ROUND(
            COUNT(DISTINCT customer_unique_id)::numeric /
            COUNT(DISTINCT customer_city),
            2
        ) promedio

        FROM olist_customers;
    """)

    cards = pd.read_sql(query_cards, engine)

    total_clientes = int(cards.loc[0, "clientes"])
    total_ciudades = int(cards.loc[0, "ciudades"])
    total_estados = int(cards.loc[0, "estados"])
    promedio = float(cards.loc[0, "promedio"])

    # =============================
    # MAPA
    # =============================

    query_mapa = text("""

    SELECT

        c.customer_city,

        c.customer_state,

        AVG(g.geolocation_lat) lat,

        AVG(g.geolocation_lng) lng,

        COUNT(*) clientes

    FROM olist_customers c

    JOIN olist_geolocation g

    ON c.customer_zip_code_prefix = g.geolocation_zip_code_prefix

    GROUP BY

        c.customer_city,

        c.customer_state;

    """)

    mapa = pd.read_sql(query_mapa, engine)

    fig = px.scatter_map(
        mapa,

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

    mapa_html = fig.to_html(
        full_html=False,
        include_plotlyjs="cdn"
    )

    # =============================
    # Top ciudades
    # =============================

    query_top = text("""

    SELECT

    customer_city,

    COUNT(*) clientes

    FROM olist_customers

    GROUP BY customer_city

    ORDER BY clientes DESC

    LIMIT 10;

    """)

    top = pd.read_sql(query_top, engine)

    fig2 = px.bar(
        top,
        x="clientes",
        y="customer_city",
        orientation="h",
        color="clientes",
        title="Top 10 ciudades"
    )

    fig2.update_layout(
        yaxis_title="",
        xaxis_title="Clientes"
    )

    top_html = fig2.to_html(
        full_html=False,
        include_plotlyjs=False
    )

    # =============================
    # Top Estados
    # =============================

    query_estado = text("""

    SELECT

    customer_state,

    COUNT(*) clientes

    FROM olist_customers

    GROUP BY customer_state

    ORDER BY clientes DESC;

    """)

    estados = pd.read_sql(query_estado, engine)

    fig3 = px.bar(

        estados,

        x="customer_state",

        y="clientes",

        color="clientes",

        title="Clientes por Estado"

    )

    estado_html = fig3.to_html(
        full_html=False,
        include_plotlyjs=False
    )

    return render_template(

        "dashboard.html",

        clientes=total_clientes,

        ciudades=total_ciudades,

        estados=total_estados,

        promedio=promedio,

        mapa=mapa_html,

        top=top_html,

        graf_estado=estado_html

    )

@app.route("/customers")
def customers():

    ciudad = request.args.get("city", "")
    estado = request.args.get("state", "")

    query = text("""
        SELECT
            customer_id,
            customer_unique_id,
            customer_zip_code_prefix,
            customer_city,
            customer_state
        FROM olist_customers
        WHERE customer_city ILIKE :city
        AND customer_state ILIKE :state
        ORDER BY customer_city
        LIMIT 100;
    """)

    df = pd.read_sql(
        query,
        engine,
        params={
            "city": f"%{ciudad}%",
            "state": f"%{estado}%"
        }
    )

    clientes = df.to_dict(orient="records")

    return render_template(
        "customers.html",
        clientes=clientes,
        ciudad=ciudad,
        estado=estado
    )

@app.route("/customers/add", methods=["POST"])
def add_customer():

    customer_id = str(uuid.uuid4())
    customer_unique_id = str(uuid.uuid4())

    zip_code = request.form["zip"]
    city = request.form["city"]
    state = request.form["state"]

    query = text("""
        INSERT INTO olist_customers
        (
            customer_id,
            customer_unique_id,
            customer_zip_code_prefix,
            customer_city,
            customer_state
        )
        VALUES
        (
            :customer_id,
            :customer_unique_id,
            :zip,
            :city,
            :state
        )
    """)

    with engine.begin() as conn:

        conn.execute(
            query,
            {
                "customer_id": customer_id,
                "customer_unique_id": customer_unique_id,
                "zip": zip_code,
                "city": city,
                "state": state
            }
        )

    flash(
        f"Cliente con ID {customer_id} fue creado exitosamente.",
        "success"
    )
    return redirect(url_for("customers"))

@app.route("/customers/delete/<customer_id>")
def delete_customer(customer_id):

    query = text("""

        DELETE
        FROM olist_customers
        WHERE customer_id=:id

    """)

    with engine.begin() as conn:

        conn.execute(query, {"id": customer_id})

    flash(
        f"Cliente con ID {customer_id} fue eliminado satisfactoriamente.",
        "danger"
    )
    return redirect(url_for("customers"))

if __name__ == "__main__":
    app.run(debug=True)