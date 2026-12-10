"""Paso 5 del tema: % de preguntas reales cubiertas por cada método.

Una pregunta real queda CUBIERTA por un método si ese método generó al menos
una pregunta con la misma medida y la misma dimensión (formato común).

Se reportan dos variantes:
  - general: compara contra TODAS las preguntas del método.
  - por rol: compara solo contra las preguntas que el método generó para el rol
    de quien escribió la pregunta (el método sin perfiles no tiene rol, así que
    usa todas sus preguntas).
Intervalo de confianza del 95 % por bootstrap sobre encuestados.

Uso:
    python -m src.cobertura
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.vocabulario import METODOS, clave_equivalencia

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "data/processed"
OUT = RAIZ / "outputs"

COLUMNA_PLANTILLA = {
    "LLM con perfiles": "cubierta_con_perfiles",
    "LLM sin perfiles": "cubierta_sin_perfiles",
    "Regla simple": "cubierta_regla",
}


def marcar(reales: pd.DataFrame, predichas: pd.DataFrame, por_rol: bool = False) -> pd.DataFrame:
    """Agrega una columna booleana por método: ¿la pregunta real está cubierta?"""
    res = reales.copy()
    claves_reales = res.apply(lambda f: clave_equivalencia(f), axis=1)
    for metodo in METODOS:
        p = predichas[predichas["metodo"] == metodo]
        if por_rol and (p["rol_objetivo"] != "sin rol").any():
            claves = {rol: set(g.apply(clave_equivalencia, axis=1)) for rol, g in p.groupby("rol_objetivo")}
            res[metodo] = [k in claves.get(r, set()) for k, r in zip(claves_reales, res["rol"])]
        else:
            claves = set(p.apply(clave_equivalencia, axis=1))
            res[metodo] = [k in claves for k in claves_reales]
    return res


def bootstrap(marcadas: pd.DataFrame, metodo: str, n: int = 2000, semilla: int = 42) -> tuple[float, float]:
    """IC 95 % remuestreando encuestados (no preguntas), para respetar la dependencia.

    Vectorizado: se sortean de una vez n muestras de encuestados con reemplazo.
    """
    rng = np.random.default_rng(semilla)
    grupos = marcadas.groupby("id_encuestado")[metodo].agg(["sum", "size"])
    sumas, tamanos = grupos["sum"].to_numpy(float), grupos["size"].to_numpy(float)
    idx = rng.integers(0, len(grupos), size=(n, len(grupos)))
    valores = sumas[idx].sum(axis=1) / tamanos[idx].sum(axis=1)
    return float(np.percentile(valores, 2.5)), float(np.percentile(valores, 97.5))


def tabla(marcadas: pd.DataFrame, predichas: pd.DataFrame) -> pd.DataFrame:
    filas = []
    dentro = marcadas["medida"].str.lower() != "fuera_del_modelo"
    for metodo in METODOS:
        lo, hi = bootstrap(marcadas, metodo)
        fila = {
            "metodo": metodo,
            "preguntas_generadas": int((predichas["metodo"] == metodo).sum()),
            "cobertura_%": 100 * marcadas[metodo].mean(),
            "IC95_inf_%": 100 * lo,
            "IC95_sup_%": 100 * hi,
            "cobertura_dentro_del_modelo_%": 100 * marcadas.loc[dentro, metodo].mean() if dentro.any() else np.nan,
        }
        for rol in ["gerente", "bodega", "finanzas"]:
            m = marcadas["rol"] == rol
            fila[f"cobertura_{rol}_%"] = 100 * marcadas.loc[m, metodo].mean() if m.any() else np.nan
        filas.append(fila)
    return pd.DataFrame(filas).round(1)


def ejecutar(reales: pd.DataFrame, predichas: pd.DataFrame) -> dict:
    OUT.mkdir(exist_ok=True)
    if "en_dominio" in reales.columns:          # se excluyen respuestas que no son preguntas sobre datos
        reales = reales[reales["en_dominio"] != "No"]
    general = marcar(reales, predichas)
    por_rol = marcar(reales, predichas, por_rol=True)
    t_general = tabla(general, predichas)
    t_rol = tabla(por_rol, predichas)
    t_general.to_csv(OUT / "cobertura_general.csv", index=False)
    t_rol.to_csv(OUT / "cobertura_por_rol.csv", index=False)

    # Columnas cubierta_* para pegar en la plantilla (variante general).
    plantilla = general.copy()
    for metodo, col in COLUMNA_PLANTILLA.items():
        plantilla[col] = plantilla[metodo].map({True: "Sí", False: "No"})
    plantilla.drop(columns=METODOS).to_csv(OUT / "preguntas_reales_con_cobertura.csv", index=False)

    # Preguntas que ningún método cubre: material para la discusión.
    nadie = general[~general[METODOS].any(axis=1)]
    nadie[["id_pregunta", "rol", "pregunta", "medida", "dimension"]].to_csv(
        OUT / "preguntas_no_cubiertas.csv", index=False)
    return {"general": t_general, "por_rol": t_rol, "no_cubiertas": nadie}


if __name__ == "__main__":
    reales = pd.read_csv(PROC / "preguntas_reales.csv")
    predichas = pd.read_csv(PROC / "preguntas_predichas.csv")
    r = ejecutar(reales, predichas)
    print("Cobertura general:\n", r["general"].to_string(index=False))
    print("\nCobertura por rol:\n", r["por_rol"].to_string(index=False))
    print(f"\nPreguntas sin cubrir por ningún método: {len(r['no_cubiertas'])}")
