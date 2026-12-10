"""Prueba de humo del pipeline. NO produce resultados del artículo.

Usa las preguntas PREDICHAS «con perfiles» como si fueran datos de entrada, solo
para comprobar que el código corre de punta a punta. Escribe todo en una carpeta
temporal y no toca outputs/ ni models/.

Uso:
    python -m tests.prueba_pipeline
"""
import tempfile
from pathlib import Path

import pandas as pd

import src.clasificador as clf
import src.cobertura as cob
from src.importar_formulario import importar
from src.preanotar import preanotar

RAIZ = Path(__file__).resolve().parents[1]

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    for mod in (clf, cob):
        mod.OUT = tmp
    clf.FIG = tmp / "figuras"
    clf.MODELOS = tmp / "models"

    pred = pd.read_csv(RAIZ / "data/processed/preguntas_predichas.csv")
    base = pred[pred["metodo"] == "LLM con perfiles"].reset_index(drop=True)

    # 1) Simula una exportación de Google Forms: 4 preguntas por «persona».
    filas = []
    etiqueta = {"gerente": "Gerencia o administración", "bodega": "Bodega, inventario o compras",
                "finanzas": "Finanzas o contabilidad"}
    for rol, g in base.groupby("rol_objetivo"):
        g = g.reset_index(drop=True)
        for k in range(0, len(g), 4):
            fila = {"Marca temporal": "8/12/2026 14:00:00", "Consentimiento": "Sí, acepto",
                    "¿En cuál de estas áreas trabaja usted principalmente?": etiqueta[rol],
                    "¿Cuál es su cargo?": "prueba", "¿A qué se dedica la empresa o negocio donde trabaja?": "Otro",
                    "¿Cuántas personas trabajan en la empresa?": "1 a 9",
                    "¿Cuántos años de experiencia tiene en ese tipo de trabajo?": "3"}
            for j, q in enumerate(g["pregunta"][k:k + 4], start=1):
                fila[f"Pregunta {j}"] = q
            filas.append(fila)
    filas.append({**filas[0], "Consentimiento": "No acepto"})
    filas.append({**filas[0], "¿En cuál de estas áreas trabaja usted principalmente?": "Ninguna de las anteriores"})
    enc, reales, resumen = importar(pd.DataFrame(filas))
    print("Importación:", resumen)
    assert resumen["sin_consentimiento"] == 1 and resumen["fuera_de_rol"] == 1

    # 2) Pre-anotación y acuerdo con las anotaciones que trae el fixture.
    anot = preanotar(reales)
    ref = base.set_index("pregunta")
    acuerdo = (anot["medida"] == anot["pregunta"].map(ref["medida"])).mean()
    acuerdo_dim = (anot["dimension"] == anot["pregunta"].map(ref["dimension"])).mean()
    print(f"Pre-anotación: acuerdo medida {acuerdo:.0%}, dimensión {acuerdo_dim:.0%}")

    # 3) Cobertura (con las anotaciones de referencia del fixture).
    reales_anot = reales.merge(base[["pregunta", "medida", "agregacion", "dimension", "filtro", "periodo"]],
                               on="pregunta", how="left")
    r = cob.ejecutar(reales_anot, pred)
    print(r["general"][["metodo", "cobertura_%", "IC95_inf_%", "IC95_sup_%"]].to_string(index=False))

    # 4) Clasificador.
    rc = clf.ejecutar(reales, n_semillas=3)
    print(rc["tabla"][["metodo", "exactitud", "f1_macro"]].to_string(index=False))
    print(clf.predecir(["¿cuánto stock queda de arroz?", "¿cuál es el margen del mes?"], rc["modelo_final"]))
    assert (tmp / "figuras/matriz_confusion_modelo.png").exists()
    print("OK: el pipeline corre de punta a punta.")
