import os
import pandas as pd
from sqlalchemy import create_engine

# ============================
# Ruta donde están los CSV
# ============================
ruta = r"D:\Preply\PythonSQL Básico - Juan Pablo\Final Project\datasets"

# ============================
# Conexión a PostgreSQL
# ============================
engine = create_engine(
    "postgresql://postgres:test@localhost:5432/olist"
)

# ============================
# Leer todos los archivos CSV
# ============================
for archivo in os.listdir(ruta):

    # Solo procesa archivos CSV
    if archivo.endswith(".csv"):

        # Ruta completa del archivo
        ruta_archivo = os.path.join(ruta, archivo)

        # Leer CSV
        df = pd.read_csv(ruta_archivo)

        # Nombre de la tabla
        # Ejemplo:
        # olist_customers_dataset.csv
        # -> olist_customers
        nombre_tabla = archivo.replace(".csv", "").replace("_dataset", "")

        print(f"Subiendo tabla: {nombre_tabla}")

        # Guardar en PostgreSQL
        df.to_sql(
            name=nombre_tabla,
            con=engine,
            if_exists="replace",
            index=False
        )

print("Todas las tablas fueron cargadas correctamente.")

# Cerrar conexión
engine.dispose()