# IA6 · Perfiles de usuario y preguntas probables (proyecto KORI)

Universidad del Azuay · Inteligencia Artificial (ICC604) · Periodo agosto–diciembre 2026

**Pregunta de investigación:** ¿las preguntas que una IA predice a partir de perfiles de usuario (gerente, bodega, finanzas) coinciden con las que hacen personas reales en esos roles? El trabajo tiene dos partes:

1. **Cobertura:** qué porcentaje de las preguntas reales cubre cada método de generación (LLM con perfiles, LLM sin perfiles y regla simple sin IA).
2. **Machine Learning:** un clasificador de texto (TF-IDF + regresión logística / SVM) que predice el rol de quien escribió una pregunta real, comparado con dos líneas base (clase mayoritaria y regla de palabras clave).

## Estructura

```
data/raw/                 ventas.csv, modelo_semantico.csv, respuestas_formulario.csv (exportación de Google Forms)
data/processed/           perfiles.md, predichas_*.csv, preguntas_predichas.csv,
                          encuestados.csv, preguntas_reales.csv (anotadas a mano)
prompts/                  prompts exactos usados con el LLM (anexo de uso de IA)
src/vocabulario.py        vocabulario cerrado del formato común
src/regla_simple.py       línea base sin IA: preguntas por plantilla desde el modelo semántico
src/construir_predichas.py une los tres métodos en preguntas_predichas.csv
src/importar_formulario.py Google Forms → encuestados.csv + preguntas reales
src/generar_ventas.py     dataset de ventas sintético (estructura de la plantilla)
src/preanotar.py          borrador del formato común por reglas (se revisa a mano)
src/aplicar_revision.py   aplica data/processed/revision_manual.csv al borrador
src/cobertura.py          % de preguntas reales cubiertas, con IC 95 % (bootstrap por encuestado)
src/clasificador.py       TF-IDF + LogReg/SVM, partición por encuestado, matriz de confusión
app.py                    interfaz Streamlit
outputs/                  tablas y figuras del artículo (se generan)
models/                   clasificador entrenado (se genera)
tests/prueba_pipeline.py  prueba de humo (no produce resultados del artículo)
```

## Abrir la interfaz con doble clic (Windows)

1. Instalen Python 3.11 o superior desde https://www.python.org/downloads/ y marquen **«Add python.exe to PATH»**.
2. Doble clic en **`EJECUTAR_APP.bat`**. La primera vez instala las librerías (unos minutos, con internet); después abre la interfaz directamente en el navegador.

## Instalación manual

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
```

Probado con Python 3.13. Semilla aleatoria: 42 (partición principal); 0–9 (repeticiones).

## Reproducir los resultados paso a paso

```bash
# 0. Dataset de ventas SINTÉTICO (8000 filas, semilla 42) — base del modelo semántico
python -m src.generar_ventas

# 1. Preguntas predichas (ya incluidas; regenerar la regla simple y unir)
python -m src.regla_simple
python -m src.construir_predichas

# 2. Importar la encuesta (descargar respuestas de Google Forms como CSV en data/raw/)
python -m src.importar_formulario data/raw/respuestas_formulario.csv

# 3. Pre-anotar el formato común por reglas y aplicar la revisión manual
python -m src.preanotar
#    las correcciones del grupo están en data/processed/revision_manual.csv
python -m src.aplicar_revision      # → data/processed/preguntas_reales.csv

# 4. Cobertura por método
python -m src.cobertura

# 5. Clasificador: métricas, matriz de confusión y modelo
python -m src.clasificador

# 6. Interfaz (o doble clic en EJECUTAR_APP.bat)
streamlit run app.py
#    01 Datos: subir el .xlsx/.csv de Google Forms y procesarlo (pasos 2 y 3 en vivo)
#    02 Clasificador: entrenar y evaluar, proceso de ML, métricas y matriz de confusión
#    03 Probar una pregunta: rol predicho y palabras que explican la decisión
#    04 Cobertura: cobertura por método con IC 95 %
#    05 Perfiles: perfiles de usuario usados por el método «LLM con perfiles»
```

Las tablas y figuras del artículo quedan en `outputs/` (`metricas_prueba.csv`, `f1_macro_por_semilla.csv`, `cobertura_general.csv`, `cobertura_por_rol.csv`, `figuras/matriz_confusion_modelo.png`).

## Decisiones metodológicas

- **Preguntas reales:** recogidas con un formulario de Google anónimo, con consentimiento y filtro de rol. Se copian tal como las escribió cada persona; nunca se generan ni se reescriben con IA.
- **Respuestas fuera de dominio:** se conservan, pero se excluyen del análisis (columna `en_dominio = No`) las respuestas que no son preguntas sobre datos del negocio: tareas genéricas de chatbot (p. ej., «elabora un afiche»), preguntas dirigidas a una persona como en una entrevista (instrucción mal entendida) y generación de contenido de marketing. El motivo de cada caso está en `observaciones`.
- **Dataset de ventas:** sintético, generado con `src/generar_ventas.py` (semilla 42). Se declara como tal en el artículo.
- **Formato común:** medida, agregación, dimensión, filtro y periodo, con vocabulario cerrado (`src/vocabulario.py`). Dos preguntas son equivalentes si coinciden en medida y dimensión.
- **Preguntas predichas:** generadas antes de ver cualquier respuesta de la encuesta. El mismo número aproximado por método (60, 60 y 63) para que la comparación sea justa.
- **Sin fuga de datos:** toda evaluación separa por **encuestado**. Con al menos 4 encuestados por rol se usa partición 75/25 (GroupShuffleSplit) con búsqueda en malla (GroupKFold). Con menos, como en la muestra final, se usa validación cruzada **dejar un encuestado fuera** (LeaveOneGroupOut) con hiperparámetros fijados de antemano, y se reportan los dos modelos sin elegir con los datos de prueba; IC 95 % por bootstrap sobre encuestados.
- **Matriz de confusión:** sobre el conjunto de prueba; filas = rol real, columnas = rol predicho; absoluta y normalizada.

## Uso de IA generativa

Los perfiles y las preguntas de los métodos «LLM con perfiles» y «LLM sin perfiles» se generaron con Claude Opus 5.5 (claude.ai) con los prompts de `prompts/`. Ver el anexo del artículo.
