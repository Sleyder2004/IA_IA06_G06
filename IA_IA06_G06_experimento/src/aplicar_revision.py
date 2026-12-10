"""Aplica la revisión manual a la pre-anotación por reglas.

data/processed/preguntas_reales_preanotadas.csv  (salida de src.preanotar)
+ data/processed/revision_manual.csv               (correcciones del grupo; celda vacía = no cambia)
= data/processed/preguntas_reales.csv              (archivo final que usan cobertura y clasificador)

Columna en_dominio: «No» = la respuesta no es una pregunta sobre datos del negocio
(tarea genérica de chatbot, pregunta de entrevista, contenido de marketing). Esas
filas se conservan, pero se excluyen del análisis principal.
Columna revisado: «Sí» si la fila está en revision_manual.csv o fue revisada sin cambios
(todas las de la encuesta original); «No» si solo tiene la anotación automática.

Uso:
    python -m src.aplicar_revision
"""
from pathlib import Path

import pandas as pd

PROC = Path(__file__).resolve().parents[1] / "data/processed"
CAMPOS = ["en_dominio", "medida", "agregacion", "dimension", "filtro", "periodo", "observaciones"]
ULTIMA_REVISADA = "P0086"   # el grupo revisó a mano todas las preguntas hasta esta


def aplicar(pre: pd.DataFrame, rev: pd.DataFrame) -> pd.DataFrame:
    pre = pre.set_index("id_pregunta").copy()
    rev = rev.set_index("id_pregunta")
    pre["en_dominio"] = "Sí"
    pre["observaciones"] = ""
    pre["cambiado_en_revision"] = ""
    pre["revisado"] = ["Sí" if i <= ULTIMA_REVISADA else "No" for i in pre.index]
    for idp, fila in rev.iterrows():
        if idp not in pre.index:
            continue
        cambios = []
        for c in CAMPOS:
            v = fila.get(c)
            if isinstance(v, str) and v.strip():
                if c != "observaciones" and str(pre.at[idp, c]) != v.strip():
                    cambios.append(c)
                pre.at[idp, c] = v.strip()
        pre.at[idp, "cambiado_en_revision"] = ",".join(cambios)
    return pre.drop(columns=["revisar"], errors="ignore").reset_index()


if __name__ == "__main__":
    pre = pd.read_csv(PROC / "preguntas_reales_preanotadas.csv")
    rev = pd.read_csv(PROC / "revision_manual.csv", dtype=str)
    out = aplicar(pre, rev)
    out.to_csv(PROC / "preguntas_reales.csv", index=False, encoding="utf-8")
    dentro = out[out["en_dominio"] == "Sí"]
    print(f"{len(out)} preguntas; en dominio: {len(dentro)}; fuera del modelo semántico (en dominio): "
          f"{(dentro['medida'] == 'fuera_del_modelo').sum()}")
    print("Filas en dominio cuya medida/agregación/dimensión cambió en la revisión:",
          int(dentro["cambiado_en_revision"].str.contains("medida|agregacion|dimension").sum()))
    print(dentro.groupby("rol").agg(personas=("id_encuestado", "nunique"), preguntas=("pregunta", "size")))
