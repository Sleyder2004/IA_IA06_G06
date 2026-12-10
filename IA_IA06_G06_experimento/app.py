"""Interfaz del proyecto IA6 (KORI): perfiles de usuario y preguntas probables.

Ejecutar:
    streamlit run app.py      (o doble clic en EJECUTAR_APP.bat)
"""
import json
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

import src.clasificador as clf
import src.cobertura as cob
from src.aplicar_revision import aplicar
from src.importar_formulario import importar, leer_archivo, validar_formato
from src.preanotar import preanotar
from src.vocabulario import METODOS, ROLES

RAIZ = Path(__file__).resolve().parent
PROC = RAIZ / "data/processed"
OUT = RAIZ / "outputs"
VERDE = "#1F7A5C"

st.set_page_config(page_title="IA6 · Preguntas por rol", layout="wide")

# ------------------------------------------------------------------ estilos
st.markdown(f"""
<style>
:root {{
  --verde: {VERDE}; --verde-osc: #17614A; --verde-claro: #E7F2ED;
  --borde: #DCE3E6; --texto: #1B2830; --gris: #5F6F78; --fondo: #F3F6F7; --panel: #13212B;
}}
.stApp {{ background: var(--fondo); color: var(--texto); }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"] {{ display: none; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 4rem; max-width: 1250px; }}
h1, h2, h3, h4, p, li, label, span {{ color: var(--texto); }}

/* barra lateral oscura */
section[data-testid="stSidebar"] {{ background: var(--panel); border-right: 3px solid var(--verde); }}
section[data-testid="stSidebar"] * {{ color: #C9D4D9; }}
.marca-sup {{ color: #4FBF95 !important; font-size: .78rem; letter-spacing: .08em; margin: .4rem 0 0 0; }}
.marca, section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p.marca {{
  color: #FFFFFF !important; font-size: 2.6rem !important; font-weight: 800; margin: 0 0 1.4rem 0; line-height: 1.1; }}
.pie-lateral {{ font-size: .75rem; line-height: 1.5; margin-top: 3rem; border-top: 1px solid #2A3B46; padding-top: 1rem; }}
.pie-lateral b {{ color: #FFFFFF !important; letter-spacing: .06em; font-weight: 600; }}

/* menú de navegación (radio) */
section[data-testid="stSidebar"] [role="radiogroup"] {{ gap: 4px; }}
section[data-testid="stSidebar"] [role="radiogroup"] label {{
  width: 100%; padding: .75rem 1rem; border-radius: 3px; border-left: 3px solid transparent; cursor: pointer;
}}
section[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child {{ display: none; }}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child:not([data-testid="stMarkdownContainer"]) {{ display: none !important; }}
section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] {{ background: #1E5B48; border-left: 3px solid #4FBF95; }}
section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p {{ color: #FFFFFF !important; font-weight: 600; }}
section[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background: #1C313D; }}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{
  background: #1E5B48; border-left: 3px solid #4FBF95;
}}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {{ color: #FFFFFF !important; font-weight: 600; }}

/* cabecera de cada sección */
.cabecera {{ background: #FFFFFF; border: 1px solid var(--borde); border-left: 6px solid var(--verde);
  padding: 1.1rem 1.4rem; margin-bottom: 1.2rem; }}
.cabecera .ruta {{ color: var(--verde); font-size: .75rem; letter-spacing: .08em; font-weight: 600; }}
.cabecera h1 {{ font-size: 1.9rem; margin: .2rem 0 .3rem 0; padding: 0; }}
.cabecera p {{ color: var(--gris); margin: 0; }}

/* tarjetas de indicadores */
.tarjeta {{ background: #FFFFFF; border: 1px solid var(--borde); border-top: 3px solid var(--verde);
  padding: .85rem 1.1rem; height: 100%; }}
.tarjeta.alerta {{ border-top-color: #C0533A; }}
.tarjeta .etq {{ font-size: .7rem; font-weight: 700; letter-spacing: .07em; color: var(--gris); text-transform: uppercase; }}
.tarjeta .val {{ font-size: 1.75rem; font-weight: 700; color: var(--texto); margin-top: .15rem; }}
.tarjeta .val.chica {{ font-size: 1.25rem; padding-top: .3rem; }}
.tarjeta .nota {{ font-size: .8rem; color: var(--gris); }}

/* títulos de bloque con línea verde */
.titulo-bloque {{ font-weight: 700; font-size: 1.1rem; border-bottom: 2px solid var(--verde);
  padding-bottom: .3rem; margin: 1.6rem 0 .8rem 0; }}

/* paneles con borde */
[data-testid="stVerticalBlockBorderWrapper"] {{ background: #FFFFFF; border-color: var(--borde) !important; }}
[data-testid="stExpander"] details {{ background: #FFFFFF; border: 1px solid var(--borde); }}
[data-testid="stDataFrame"] {{ border: 1px solid var(--borde); }}

/* botones */
.stButton > button {{ border-radius: 3px; border: 1px solid var(--borde); background: #FFFFFF; color: var(--texto); }}
.stButton > button[kind="primary"] {{ background: var(--verde); border-color: var(--verde); color: #FFFFFF; }}
.stButton > button[kind="primary"] p {{ color: #FFFFFF; }}
.stButton > button[kind="primary"]:hover {{ background: var(--verde-osc); }}

/* barra de estado inferior */
.barra-estado {{ position: fixed; bottom: 0; left: 0; right: 0; background: #E4EBEE; border-top: 1px solid var(--borde);
  padding: .35rem 1.5rem .35rem 22rem; font-size: .8rem; color: var(--gris); z-index: 99; }}
/* tabla con ajuste de línea */
.tabla-ajustada {{ width: 100%; border-collapse: collapse; background: #FFFFFF; border: 1px solid var(--borde);
  font-size: .9rem; margin-bottom: .6rem; }}
.tabla-ajustada th {{ text-align: left; font-weight: 600; color: var(--gris); background: #F7FAFA;
  border-bottom: 2px solid var(--verde); padding: .55rem .7rem; }}
.tabla-ajustada td {{ border-top: 1px solid var(--borde); padding: .55rem .7rem; vertical-align: top;
  white-space: normal; word-break: break-word; color: var(--texto); }}
.tabla-ajustada td.num {{ text-align: right; white-space: nowrap; }}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] h2 {{ font-size: 1.35rem !important; border-bottom: 2px solid var(--verde); padding-bottom: .3rem; }}
/* barras horizontales */
.barras {{ background: #FFFFFF; border: 1px solid var(--borde); padding: .9rem 1.1rem; }}
.barra-fila {{ display: flex; align-items: center; gap: .7rem; margin: .45rem 0; }}
.barra-etq {{ width: 34%; font-size: .88rem; color: var(--texto); }}
.barra-pista {{ flex: 1; background: #EDF2F3; height: 22px; position: relative; }}
.barra-relleno {{ background: var(--verde); height: 100%; }}
.barra-ic {{ position: absolute; top: 50%; height: 2px; background: #0E3D2E; }}
.barra-val {{ width: 70px; text-align: right; font-weight: 600; font-size: .88rem; color: var(--texto); }}
.nota-metodo {{ background: var(--verde-claro); border-left: 4px solid var(--verde); padding: .8rem 1rem; font-size: .9rem; }}
</style>
""", unsafe_allow_html=True)


def cabecera(numero: str, titulo: str, descripcion: str):
    st.markdown(f'<div class="cabecera"><div class="ruta">IA6 / {numero}</div><h1>{titulo}</h1>'
                f'<p>{descripcion}</p></div>', unsafe_allow_html=True)


def tarjetas(items):
    """items: lista de (etiqueta, valor, nota, alerta)."""
    for col, (etq, val, nota, alerta) in zip(st.columns(len(items)), items):
        col.markdown(f'<div class="tarjeta{" alerta" if alerta else ""}"><div class="etq">{etq}</div>'
                     f'<div class="val{" chica" if len(str(val)) > 10 else ""}">{val}</div><div class="nota">{nota}</div></div>', unsafe_allow_html=True)


def titulo(texto: str):
    st.markdown(f'<div class="titulo-bloque">{texto}</div>', unsafe_allow_html=True)


def tabla_ajustada(df: pd.DataFrame, anchos: dict | None = None):
    """Tabla HTML donde el texto largo pasa a la siguiente línea (st.dataframe lo corta)."""
    from html import escape
    anchos = anchos or {}
    cab = "".join(f'<th style="width:{anchos.get(c, "auto")}">{escape(str(c))}</th>' for c in df.columns)
    filas = ""
    for _, fila in df.iterrows():
        celdas = ""
        for c in df.columns:
            v = fila[c]
            es_num = isinstance(v, (int, float)) or (isinstance(v, str) and v.endswith(" %"))
            celdas += f'<td class="{"num" if es_num else ""}">{escape(str(v))}</td>'
        filas += f"<tr>{celdas}</tr>"
    st.markdown(f'<table class="tabla-ajustada"><thead><tr>{cab}</tr></thead><tbody>{filas}</tbody></table>',
                unsafe_allow_html=True)


def barras(valores: dict, sufijo: str = "", maximo: float | None = None, intervalos: dict | None = None,
           titulo_eje: str = ""):
    """Gráfico de barras horizontales en HTML (opcionalmente con intervalo de confianza)."""
    from html import escape
    maximo = maximo or max(list(valores.values()) + [1])
    filas = ""
    for etq, v in valores.items():
        ic = ""
        if intervalos and etq in intervalos:
            lo, hi = intervalos[etq]
            ic = f'<div class="barra-ic" style="left:{100 * lo / maximo:.1f}%;width:{100 * (hi - lo) / maximo:.1f}%"></div>'
        filas += (f'<div class="barra-fila"><div class="barra-etq">{escape(str(etq))}</div>'
                  f'<div class="barra-pista"><div class="barra-relleno" style="width:{100 * v / maximo:.1f}%"></div>{ic}</div>'
                  f'<div class="barra-val">{v:g}{sufijo}</div></div>')
    pie = f'<div style="font-size:.78rem;color:#5F6F78;margin-top:.4rem">{escape(titulo_eje)}</div>' if titulo_eje else ""
    st.markdown(f'<div class="barras">{filas}{pie}</div>', unsafe_allow_html=True)


def nota(texto: str):
    st.markdown(f'<div class="nota-metodo">{texto}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ datos
@st.cache_data
def leer_csv(ruta_o_archivo) -> pd.DataFrame:
    return pd.read_csv(ruta_o_archivo, encoding="utf-8")


@st.cache_resource
def modelo_entrenado(preguntas: tuple, roles: tuple):
    """Regresión logística con TF-IDF entrenada con todas las preguntas válidas (para predecir casos nuevos)."""
    return clf.construir_pipeline("logreg").fit(list(preguntas), list(roles))


def modelo_actual():
    if "res" in st.session_state:
        return st.session_state["res"]["modelo_final"]
    return modelo_entrenado(tuple(validas["pregunta"]), tuple(validas["rol"]))


def procesar_formulario(archivo) -> dict:
    """Respuestas de Google Forms -> depuración -> anotación automática -> revisión manual -> archivos."""
    df = leer_archivo(archivo, archivo.name)
    errores, avisos = validar_formato(df)
    if errores:
        raise ValueError(" ".join(errores))
    (RAIZ / "data/raw").mkdir(parents=True, exist_ok=True)
    df.to_excel(RAIZ / "data/raw/respuestas_formulario.xlsx", index=False)
    enc, pre, resumen = importar(df)
    resumen.pop("rechazados").to_csv(PROC / "respuestas_rechazadas.csv", index=False, encoding="utf-8")
    (PROC / "resumen_importacion.json").write_text(json.dumps(resumen, indent=2), encoding="utf-8")
    enc.to_csv(PROC / "encuestados.csv", index=False, encoding="utf-8")
    pre.to_csv(PROC / "preguntas_reales_sin_anotar.csv", index=False, encoding="utf-8")
    anot = preanotar(pre)
    anot.to_csv(PROC / "preguntas_reales_preanotadas.csv", index=False, encoding="utf-8")
    final = aplicar(anot, pd.read_csv(PROC / "revision_manual.csv", dtype=str))
    final.to_csv(PROC / "preguntas_reales.csv", index=False, encoding="utf-8")
    resumen["sin_revisar"] = int((final["revisado"] == "No").sum())
    resumen["avisos"] = avisos
    return resumen


try:
    reales = leer_csv(PROC / "preguntas_reales.csv")
except FileNotFoundError:
    st.error("No se encontró data/processed/preguntas_reales.csv. Cargue las respuestas del formulario.")
    reales = pd.DataFrame(columns=["id_pregunta", "id_encuestado", "rol", "pregunta", "en_dominio",
                                   "medida", "agregacion", "dimension", "filtro", "periodo"])
predichas = leer_csv(PROC / "preguntas_predichas.csv")
validas = reales[reales["en_dominio"] != "No"] if "en_dominio" in reales.columns else reales
ruta_resumen = PROC / "resumen_importacion.json"
importacion = json.loads(ruta_resumen.read_text(encoding="utf-8")) if ruta_resumen.exists() else None

# ------------------------------------------------------------------ barra lateral
SECCIONES = ["01   Datos", "02   Clasificador", "03   Probar una pregunta", "04   Cobertura", "05   Perfiles"]
with st.sidebar:
    st.markdown('<p class="marca-sup">PROYECTO KORI / IA6</p><p class="marca">roles.</p>', unsafe_allow_html=True)
    seccion = st.radio("Navegación", SECCIONES, label_visibility="collapsed")
    st.markdown('<div class="pie-lateral"><b>PROYECTO ACADÉMICO</b><br>Inteligencia Artificial<br>'
                'Universidad del Azuay<br><br>Sleyder Espinoza<br>Jordan Quizhpi</div>', unsafe_allow_html=True)

st.markdown(f'<div class="barra-estado">{len(validas)} preguntas válidas de '
            f'{validas["id_encuestado"].nunique()} encuestados · {len(predichas)} preguntas predichas · '
            f'evaluación sin mezcla de encuestados entre entrenamiento y prueba</div>', unsafe_allow_html=True)

# ------------------------------------------------------------------ 01 Datos
if seccion == SECCIONES[0]:
    cabecera("01 DATOS", "Preguntas reales de la encuesta",
             "Preguntas escritas por personas que trabajan en gerencia, bodega o finanzas, "
             "recogidas con un formulario anónimo de Google.")
    with st.container(border=True):
        st.markdown("**Cargar respuestas del formulario**")
        st.caption("Suba el archivo descargado de Google Forms (Respuestas → Ver en Hojas de cálculo → "
                   "Archivo → Descargar → .xlsx o .csv). Antes de procesarlo se comprueba que tenga las "
                   "columnas del formulario, al menos un encuestado válido y preguntas escritas; si no "
                   "cumple, no se modifica ningún dato. Luego se depura, se anota en el formato común y "
                   "se aplica la revisión manual del grupo.")
        archivo = st.file_uploader("Archivo de respuestas", type=["xlsx", "csv"], label_visibility="collapsed")
        if st.button("Procesar respuestas", type="primary", disabled=archivo is None):
            with st.spinner("Procesando respuestas…"):
                try:
                    r = procesar_formulario(archivo)
                    st.cache_data.clear()
                    st.cache_resource.clear()
                    st.session_state.pop("cob", None)
                    st.session_state.pop("res", None)
                    st.session_state["msg_datos"] = (
                        f'Procesado a las {datetime.now():%H:%M:%S}: {r["filas_formulario"]} respuestas, '
                        f'{r["encuestados_validos"]} encuestados aceptados y {r["preguntas"]} preguntas.'
                        + (f' {r["sin_revisar"]} preguntas nuevas solo tienen anotación automática: '
                           f'revísenlas en data/processed/revision_manual.csv.' if r["sin_revisar"] else "")
                        + ("".join(f" Aviso: {a}" for a in r["avisos"])))
                    st.rerun()
                except ValueError as e:  # el archivo no cumple el formato del formulario
                    st.error(f"El archivo no cumple el formato de la encuesta. {e} No se modificó ningún dato.")
                except Exception as e:  # archivo dañado o ilegible
                    st.error(f"No se pudo leer el archivo ({type(e).__name__}). Descárguelo de nuevo desde "
                             f"Google Forms como .xlsx o .csv. No se modificó ningún dato.")
        if "msg_datos" in st.session_state:
            st.success(st.session_state["msg_datos"])
    if importacion:
        tarjetas([
            ("Respuestas recibidas", importacion["filas_formulario"], "total del formulario", False),
            ("Rechazadas", importacion["fuera_de_rol"] + importacion["sin_consentimiento"],
             f'{importacion["fuera_de_rol"]} fuera de los roles · {importacion["sin_consentimiento"]} sin consentimiento', True),
            ("Encuestados aceptados", importacion["encuestados_validos"], "gerencia, bodega o finanzas", False),
            ("Preguntas recogidas", importacion["preguntas"], "escritas por los aceptados", False),
            ("Preguntas válidas", len(validas), f'{validas["id_encuestado"].nunique()} encuestados · se analizan', False),
        ])

    titulo("Depuración de los datos")
    nota("El tema IA6 estudia tres roles: <b>gerente, bodega y finanzas</b>. Por eso el formulario pregunta "
         "primero el área de trabajo: quien marca <i>«Ninguna de las anteriores»</i> termina la encuesta ahí, "
         "sin escribir preguntas, y queda fuera del estudio. Después, de las preguntas recogidas se excluyen "
         "las que no tratan de datos del negocio (tareas genéricas de chatbot, preguntas tipo entrevista o "
         "pedidos de contenido); se conservan en los archivos con su motivo, pero no se analizan.")
    if importacion:
        excluidas = reales[reales.get("en_dominio", pd.Series(dtype=str)) == "No"]
        enc_completos = sorted(set(excluidas["id_encuestado"]) - set(validas["id_encuestado"]))
        pasos = pd.DataFrame([
            ["1. Respuestas del formulario", importacion["filas_formulario"], "Todas las respuestas enviadas."],
            ["2. Sin consentimiento", -importacion["sin_consentimiento"], "Marcaron «No acepto»."],
            ["3. Fuera de los roles del estudio", -importacion["fuera_de_rol"],
             "Marcaron «Ninguna de las anteriores» en el área de trabajo; no escribieron preguntas."],
            ["4. Encuestados aceptados", importacion["encuestados_validos"],
             f'Escribieron {importacion["preguntas"]} preguntas en total.'],
            ["5. Preguntas fuera de dominio", -len(excluidas),
             f'No son preguntas sobre datos del negocio. Incluye todas las de {", ".join(enc_completos) or "—"}.'],
            ["6. Preguntas válidas analizadas", len(validas),
             f'{validas["id_encuestado"].nunique()} encuestados con al menos una pregunta válida.'],
        ], columns=["Paso", "Cantidad", "Criterio"])
        st.dataframe(pasos, use_container_width=True, hide_index=True)
        ruta_rech = PROC / "respuestas_rechazadas.csv"
        if ruta_rech.exists():
            with st.expander(f"Ver las {importacion['fuera_de_rol'] + importacion['sin_consentimiento']} respuestas rechazadas"):
                st.dataframe(leer_csv(ruta_rech), use_container_width=True, hide_index=True)

    titulo("Balance de clases (preguntas válidas)")
    balance = validas.groupby("rol").agg(encuestados=("id_encuestado", "nunique"),
                                         preguntas=("pregunta", "size")).reindex(ROLES).fillna(0).astype(int)
    c1, c2 = st.columns([1, 1.3])
    c1.dataframe(balance, use_container_width=True)
    with c2:
        barras(balance["preguntas"].to_dict(), titulo_eje="Número de preguntas válidas por rol")

    titulo("Preguntas reales")
    solo = st.toggle("Mostrar solo las preguntas válidas", value=False)
    vista = validas if solo else reales
    orden = [c for c in ["id_pregunta", "id_encuestado", "rol", "pregunta", "en_dominio", "observaciones",
                         "medida", "agregacion", "dimension", "filtro", "periodo", "revisado"] if c in vista.columns]
    st.caption(f"Mostrando {len(vista)} de {len(reales)} preguntas"
               + (" (solo válidas)." if solo else ". Las filas con en_dominio = No no se analizan."))
    st.dataframe(vista[orden].fillna(""), use_container_width=True, hide_index=True)

# ------------------------------------------------------------------ 02 Clasificador
elif seccion == SECCIONES[1]:
    cabecera("02 CLASIFICADOR", "¿Se puede predecir el rol a partir de la pregunta?",
             "Clasificación supervisada de texto en tres clases: gerente, bodega y finanzas.")
    nota("<b>Características:</b> TF-IDF de palabras (1–2 gramas) y de caracteres (3–5).<br>"
         "<b>Modelos:</b> regresión logística y SVM lineal.<br>"
         "<b>Evaluación:</b> cada encuestado se predice con un modelo entrenado con los demás "
         "(«dejar un encuestado fuera»), así ninguna persona está a la vez en entrenamiento y en prueba. "
         "Con 4 o más encuestados por rol se usa partición 75/25 con búsqueda en malla.<br>"
         "<b>Líneas base:</b> clase mayoritaria y regla de palabras clave (sin aprendizaje automático).")
    st.write("")
    if st.button("Volver a entrenar y evaluar", type="primary"):
        with st.spinner("Entrenando y evaluando…"):
            inicio = time.time()
            try:
                st.session_state["res"] = clf.ejecutar(reales)
                st.session_state["msg_clf"] = (f"Modelo entrenado y evaluado a las {datetime.now():%H:%M:%S} "
                                               f"en {time.time() - inicio:.1f} s. Los resultados de abajo son los nuevos.")
            except ValueError as e:
                st.error(str(e))
    if "msg_clf" in st.session_state:
        st.success(st.session_state["msg_clf"])
    else:
        st.caption("Se muestran los últimos resultados guardados. Presione el botón para recalcularlos ahora.")

    ruta_metricas = OUT / "metricas_prueba.csv"
    if ruta_metricas.exists():
        tabla = pd.read_csv(ruta_metricas)
        resumen = json.loads((OUT / "resumen_clasificador.json").read_text(encoding="utf-8"))
        principal = tabla.iloc[0]
        tarjetas([
            ("Evaluación", "Dejar uno fuera" if "LOGO" in resumen.get("evaluacion", "") else "Partición 75/25",
             f'{resumen["n_encuestados"]} encuestados · {resumen["n_preguntas"]} preguntas', False),
            ("F1 macro del modelo", f'{principal["f1_macro"]:.2f}', principal["metodo"], False),
            ("Exactitud del modelo", f'{principal["exactitud"]:.0%}', "preguntas bien clasificadas", False),
            ("Referencia: azar", "0.33", "tres clases equilibradas", True),
        ])
        titulo("Proceso de Machine Learning")
        desc = clf.describir_modelo(modelo_actual())
        tarjetas([
            ("Características", f'{desc["caracteristicas_palabras"] + desc["caracteristicas_caracteres"]:,}'.replace(",", "."),
             f'{desc["caracteristicas_palabras"]} de palabras · {desc["caracteristicas_caracteres"]} de caracteres', False),
            ("Modelo", "Regresión logística", f'C = {desc["C"]} · clases balanceadas', False),
            ("Partición", f'{validas["id_encuestado"].nunique()} vueltas', "una por encuestado", False),
        ])
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Hiperparámetros finales**")
            st.dataframe(pd.DataFrame([
                ["N-gramas de palabras", str(desc["ngram_palabras"])],
                ["N-gramas de caracteres", str(desc["ngram_caracteres"])],
                ["Ponderación", "TF-IDF sublineal"],
                ["Regularización C", desc["C"]],
                ["Peso de clases", desc["class_weight"]],
                ["Iteraciones máximas", desc["max_iter"]],
            ], columns=["Hiperparámetro", "Valor"]).astype(str), use_container_width=True, hide_index=True)
            st.caption("Valores fijados antes de evaluar: con 2 o 3 encuestados por rol no se puede hacer "
                       "una búsqueda en malla anidada sin dejar roles vacíos.")
        with c2:
            st.markdown("**Partición: dejar un encuestado fuera**")
            por_enc = validas.groupby(["id_encuestado", "rol"]).size().reset_index(name="preguntas_prueba")
            por_enc["preguntas_entrenamiento"] = len(validas) - por_enc["preguntas_prueba"]
            st.dataframe(por_enc, use_container_width=True, hide_index=True, height=250)
        titulo("Métricas por método")
        st.dataframe(tabla, use_container_width=True, hide_index=True)
        titulo("Matriz de confusión")
        st.image(str(OUT / "figuras/matriz_confusion_modelo.png"))
        titulo("Matriz de confusión de la línea base (regla de palabras clave)")
        st.image(str(OUT / "figuras/matriz_confusion_regla.png"))
        ruta_pred = OUT / "predicciones_logo.csv"
        if ruta_pred.exists():
            titulo("Errores del modelo")
            p = pd.read_csv(ruta_pred)
            st.dataframe(p[p["rol"] != p["rol_predicho"]][["id_encuestado", "pregunta", "rol", "rol_predicho"]],
                         use_container_width=True, hide_index=True)
        titulo("Términos con más peso por rol")
        st.dataframe(pd.read_csv(OUT / "terminos_importantes.csv"), use_container_width=True, hide_index=True)
    else:
        st.info("Todavía no hay resultados. Presione «Volver a entrenar y evaluar».")

# ------------------------------------------------------------------ 03 Probar
elif seccion == SECCIONES[2]:
    cabecera("03 PROBAR UNA PREGUNTA", "Clasificar preguntas nuevas",
             "Escriba preguntas que nunca vio el modelo y compruebe a qué rol las asigna.")
    nota("<b>Qué hace:</b> el modelo de regresión logística, entrenado con las preguntas válidas de la "
         "encuesta, estima si una pregunta nueva la haría alguien de <b>gerencia</b>, <b>bodega</b> o "
         "<b>finanzas</b>.<br>"
         "<b>Cómo usarlo:</b> escriba una pregunta por línea, como la haría una persona a un asistente que "
         "conoce los datos del negocio (ventas, inventario o dinero), y presione «Predecir rol». "
         f"Máximo {clf.MAX_PREGUNTAS} preguntas por vez.<br>"
         "<b>Cómo leer el resultado:</b> «rol predicho» es el rol más probable; las columnas de probabilidad "
         "suman 100 %. Si la probabilidad más alta es baja o la pregunta no trata del negocio, aparece una "
         "advertencia. Las entradas vacías, sin letras, demasiado cortas, demasiado largas o repetidas no se "
         "clasifican y se indica el motivo.")
    st.write("")
    with st.container(border=True):
        texto = st.text_area("Preguntas (una por línea)", height=160,
                             placeholder="Escriba aquí sus preguntas, una por línea")
        if st.button("Predecir rol", type="primary"):
            validas_txt, rechazadas = clf.revisar_entrada(texto)
            if not validas_txt and not rechazadas:
                st.session_state.pop("prediccion", None)
                st.warning("Escriba al menos una pregunta.")
            else:
                modelo = modelo_actual()
                tabla_pred = clf.predecir(validas_txt, modelo) if validas_txt else pd.DataFrame()
                avisos, explicaciones = [], []
                palabras = dict(modelo.named_steps["tfidf"].transformer_list)["palabras"]
                for i, q in enumerate(validas_txt):
                    probs = [c for c in tabla_pred.columns if c.startswith("prob_")]
                    pmax = float(tabla_pred.loc[i, probs].max()) if probs else None
                    if palabras.transform([q]).nnz == 0:  # nada conocido: no se asigna rol
                        tabla_pred.loc[i, "rol_predicho"] = "sin clasificar"
                    elif not clf._NEGOCIO.search(clf.limpiar(q)):  # fuera de tema: no se asigna rol
                        tabla_pred.loc[i, "rol_predicho"] = "sin rol (fuera de tema)"
                    avisos.append(clf.advertencias(q, modelo, pmax))
                    explicaciones.append(clf.explicar(q, modelo))
                if validas_txt:
                    tabla_pred["advertencia"] = avisos
                st.session_state["prediccion"] = (validas_txt, tabla_pred, explicaciones, rechazadas)
    if "prediccion" in st.session_state:
        lineas, tabla_pred, explicaciones, rechazadas = st.session_state["prediccion"]
        if rechazadas:
            titulo(f"Entradas no clasificadas ({len(rechazadas)})")
            tabla_ajustada(pd.DataFrame(rechazadas, columns=["Entrada", "Motivo"]),
                           {"Entrada": "40%", "Motivo": "60%"})
        if lineas:
            titulo("Rol predicho")
            vista = tabla_pred.copy()
            for c in [c for c in vista.columns if c.startswith("prob_")]:
                vista[c] = (vista[c] * 100).round(1).astype(str) + " %"
            vista = vista.rename(columns={"pregunta": "Pregunta", "rol_predicho": "Rol predicho",
                                          "prob_bodega": "Prob. bodega", "prob_finanzas": "Prob. finanzas",
                                          "prob_gerente": "Prob. gerente", "advertencia": "Advertencia"})
            tabla_ajustada(vista, {"Pregunta": "28%", "Rol predicho": "11%", "Prob. bodega": "8%",
                                   "Prob. finanzas": "8%", "Prob. gerente": "8%", "Advertencia": "37%"})
            titulo("¿Por qué el modelo decidió eso?")
            st.caption("Para cada rol: suma de los aportes de los términos de la pregunta (valor TF-IDF × peso "
                       "aprendido) y las palabras que más empujan la decisión hacia ese rol. El rol con mayor "
                       "aporte total es el predicho.")
            for linea, exp in zip(lineas, explicaciones):
                with st.expander(linea, expanded=len(lineas) == 1):
                    tabla_ajustada(exp.round(3).rename(columns={
                        "rol": "Rol", "aporte_total": "Aporte total",
                        "palabras_que_empujan_a_este_rol": "Palabras que empujan hacia este rol"}),
                        {"Rol": "15%", "Aporte total": "15%", "Palabras que empujan hacia este rol": "70%"})

# ------------------------------------------------------------------ 04 Cobertura
elif seccion == SECCIONES[3]:
    cabecera("04 COBERTURA", "¿Cuántas preguntas reales predice cada método?",
             "Una pregunta real queda cubierta si el método generó una pregunta con la misma medida "
             "y la misma dimensión (formato común).")
    nota("<b>Métodos comparados:</b> LLM con perfiles de usuario (método propuesto), LLM sin perfiles "
         "y regla simple sin IA (plantillas a partir del modelo semántico). "
         "Intervalos de confianza del 95 % por bootstrap sobre encuestados.")
    st.write("")
    if st.button("Calcular cobertura", type="primary") or "cob" not in st.session_state:
        inicio = time.time()
        with st.spinner("Calculando cobertura e intervalos de confianza…"):
            st.session_state["cob"] = cob.ejecutar(reales.fillna({"medida": "", "dimension": ""}), predichas)
        st.session_state["msg_cob"] = (f"Cobertura calculada a las {datetime.now():%H:%M:%S} en "
                                       f"{time.time() - inicio:.1f} s con {len(validas)} preguntas válidas.")
    st.success(st.session_state["msg_cob"])
    rc = st.session_state["cob"]
    g = rc["general"].set_index("metodo")
    tarjetas([(m, f'{g.loc[m, "cobertura_%"]:.0f} %',
               f'IC95 {g.loc[m, "IC95_inf_%"]:.0f}–{g.loc[m, "IC95_sup_%"]:.0f} % · '
               f'{g.loc[m, "cobertura_dentro_del_modelo_%"]:.0f} % de lo que el dataset responde', False)
              for m in METODOS])
    variante = st.radio("Variante", ["General", "Por rol del encuestado"], horizontal=True)
    t = rc["general"] if variante == "General" else rc["por_rol"]
    titulo("Cobertura por método")
    c1, c2 = st.columns([1.6, 1])
    c1.dataframe(t, use_container_width=True, hide_index=True)
    with c2:
        barras({r.metodo: round(r["cobertura_%"], 1) for _, r in t.iterrows()}, sufijo=" %", maximo=100,
               intervalos={r.metodo: (r["IC95_inf_%"], r["IC95_sup_%"]) for _, r in t.iterrows()},
               titulo_eje="Cobertura (%). La línea oscura es el intervalo de confianza del 95 %.")
    titulo(f"Preguntas que ningún método cubre ({len(rc['no_cubiertas'])})")
    st.dataframe(rc["no_cubiertas"], use_container_width=True, hide_index=True)
    titulo("Preguntas predichas por método")
    metodo = st.selectbox("Método", METODOS)
    st.dataframe(predichas[predichas["metodo"] == metodo], use_container_width=True, hide_index=True)

# ------------------------------------------------------------------ 05 Perfiles
else:
    cabecera("05 PERFILES", "Perfiles de usuario",
             "Perfiles de gerente, bodega y finanzas usados por el método «LLM con perfiles».")
    texto_perfiles = (PROC / "perfiles.md").read_text(encoding="utf-8")
    texto_perfiles = texto_perfiles[texto_perfiles.index("## "):]  # sin el encabezado del archivo
    st.caption("Generados con un modelo de lenguaje a partir del modelo semántico. El prompt está en "
               "prompts/02_perfiles.md y el modelo usado se declara en el anexo del artículo.")
    with st.container(border=True):
        st.markdown(texto_perfiles)
