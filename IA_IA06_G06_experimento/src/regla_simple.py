"""Línea base 2: «regla simple sin IA».

Genera preguntas por plantilla a partir del modelo semántico, sin ningún modelo
de lenguaje. Regla: para cada rol, cruzar cada MEDIDA que tiene ese rol en
«roles_interesados» con cada DIMENSIÓN que también tiene ese rol (más «ninguna»),
usando la primera agregación válida de la medida.

Uso:
    python -m src.regla_simple
"""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]

# Traducción de columnas del modelo semántico a medidas del formato común.
MEDIDA_DE_COLUMNA = {
    "cantidad": "cantidad",
    "precio_unitario": "precio_unitario",
    "costo_unitario": "costo_unitario",
    "descuento": "descuento",
    "importe": "importe",
    "iva": "iva",
    "stock_disponible": "stock_disponible",
    "devolucion": "devoluciones",   # dimensión Sí/No que se resume con conteo
}

AGREGACION_DE_TEXTO = {
    "suma": "suma", "promedio": "promedio", "conteo": "conteo",
    "mín.": "mínimo", "mínimo": "mínimo", "máx.": "máximo", "máximo": "máximo",
    "último valor": "último valor", "% del total": "porcentaje",
}

ROL_DE_TEXTO = {"gerente": "gerente", "bodega": "bodega", "finanzas": "finanzas"}


def _roles(texto: str) -> set[str]:
    texto = str(texto).lower()
    return {rol for clave, rol in ROL_DE_TEXTO.items() if clave in texto}


def _primera_agregacion(texto: str) -> str:
    for parte in str(texto).lower().split(","):
        parte = parte.strip()
        if parte in AGREGACION_DE_TEXTO:
            return AGREGACION_DE_TEXTO[parte]
    return "suma"


def generar(modelo_semantico: pd.DataFrame) -> pd.DataFrame:
    ms = modelo_semantico.copy()
    ms["roles"] = ms["roles_interesados"].apply(_roles)

    medidas = ms[ms["columna"].isin(MEDIDA_DE_COLUMNA)]
    dimensiones = ms[
        ms["rol_semantico"].str.startswith("Dimensión") & (ms["columna"] != "devolucion")
    ]

    filas = []
    for rol in ["gerente", "bodega", "finanzas"]:
        dims_rol = ["ninguna"] + dimensiones[dimensiones["roles"].apply(lambda r: rol in r)]["columna"].tolist()
        for _, m in medidas[medidas["roles"].apply(lambda r: rol in r)].iterrows():
            medida = MEDIDA_DE_COLUMNA[m["columna"]]
            agregacion = _primera_agregacion(m["agregacion_valida"])
            for dim in dims_rol:
                texto_dim = "" if dim == "ninguna" else f" por {dim}"
                filas.append({
                    "rol_objetivo": rol,
                    "pregunta": f"¿Cuál es el/la {agregacion} de {m['columna']}{texto_dim}?",
                    "medida": medida,
                    "agregacion": agregacion,
                    "dimension": "fecha" if dim == "fecha" else dim,
                    "filtro": "ninguno",
                    "periodo": "sin periodo",
                })
    return pd.DataFrame(filas)


if __name__ == "__main__":
    ms = pd.read_csv(RAIZ / "data/raw/modelo_semantico.csv")
    df = generar(ms)
    salida = RAIZ / "data/processed/predichas_regla_simple.csv"
    df.to_csv(salida, index=False, encoding="utf-8")
    print(f"{len(df)} preguntas -> {salida}")
    print(df.groupby("rol_objetivo").size())
