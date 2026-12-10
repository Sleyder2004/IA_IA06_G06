"""Une las preguntas de los tres métodos en preguntas_predichas.csv
(mismas columnas que la hoja «preguntas_predichas» de la plantilla).

Uso:
    python -m src.construir_predichas
"""
from pathlib import Path

import pandas as pd

from src.vocabulario import validar_fila

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "data/processed"

FUENTES = [
    ("LLM con perfiles", "predichas_llm_con_perfiles.csv", "Claude Opus 5.5 (claude.ai)"),
    ("LLM sin perfiles", "predichas_llm_sin_perfiles.csv", "Claude Opus 5.5 (claude.ai)"),
    ("Regla simple", "predichas_regla_simple.csv", "ninguno (plantilla sin IA)"),
]
FECHA = "2026-12-08"


def construir() -> pd.DataFrame:
    partes = []
    for metodo, archivo, modelo in FUENTES:
        df = pd.read_csv(PROC / archivo)
        if "rol_objetivo" not in df.columns:
            df["rol_objetivo"] = "sin rol"
        df["metodo"] = metodo
        df["modelo_llm"] = modelo
        df["fecha_generacion"] = FECHA
        partes.append(df)
    todo = pd.concat(partes, ignore_index=True)
    todo.insert(0, "id_predicha", [f"Q{i:04d}" for i in range(1, len(todo) + 1)])
    columnas = ["id_predicha", "metodo", "rol_objetivo", "pregunta", "medida", "agregacion",
                "dimension", "filtro", "periodo", "modelo_llm", "fecha_generacion"]
    todo = todo[columnas]

    errores = [(r.id_predicha, p) for r in todo.itertuples()
               for p in validar_fila(r._asdict())]
    if errores:
        raise ValueError(f"Valores fuera del vocabulario: {errores[:10]}")
    return todo


if __name__ == "__main__":
    df = construir()
    df.to_csv(PROC / "preguntas_predichas.csv", index=False, encoding="utf-8")
    print(df.groupby(["metodo", "rol_objetivo"]).size())
