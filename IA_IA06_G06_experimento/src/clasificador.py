"""Clasificador de texto que predice el ROL (gerente, bodega, finanzas) de una
pregunta real. Componente de Machine Learning obligatorio del tema IA6.

- Aprendizaje supervisado, clasificación multiclase.
- Características: TF-IDF de palabras (1–2 gramas) + TF-IDF de caracteres (3–5).
- Modelos: Regresión logística y SVM lineal; hiperparámetros por búsqueda en
  malla con validación cruzada agrupada (GroupKFold) por encuestado.
- Partición: prueba = 25 % de los ENCUESTADOS (todas las preguntas de una persona
  quedan del mismo lado) → sin fuga de datos.
- Líneas base: clase mayoritaria y regla de palabras clave (sin ML).
- Variabilidad: se repite la partición con 10 semillas y se reporta media ± d.e.

Uso:
    python -m src.clasificador
"""
import json
import re
import unicodedata
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, classification_report,
                             confusion_matrix, f1_score)
from sklearn.model_selection import GridSearchCV, GroupKFold, GroupShuffleSplit
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "data/processed"
OUT = RAIZ / "outputs"
FIG = OUT / "figuras"
MODELOS = RAIZ / "models"
ROLES = ["gerente", "bodega", "finanzas"]
SEMILLA = 42
MIN_PERSONAS_POR_ROL = 4   # mínimo para la partición 75/25 con búsqueda en malla
MIN_PERSONAS_LOGO = 2      # mínimo para validación «dejar un encuestado fuera»


# ---------------------------------------------------------------- preprocesamiento
def limpiar(texto: str) -> str:
    """Minúsculas, sin tildes (pero con ñ), sin signos; los números se reemplazan por <num>."""
    texto = str(texto).lower().replace("ñ", "\x00")          # se conserva la ñ («año» ≠ «ano»)
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn").replace("\x00", "ñ")
    texto = re.sub(r"\d+([.,]\d+)?", " num ", texto)
    texto = re.sub(r"[^a-zñ ]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def construir_pipeline(modelo: str = "logreg") -> Pipeline:
    caracteristicas = FeatureUnion([
        ("palabras", TfidfVectorizer(preprocessor=limpiar, analyzer="word",
                                     ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
        ("caracteres", TfidfVectorizer(preprocessor=limpiar, analyzer="char_wb",
                                       ngram_range=(3, 5), min_df=1, sublinear_tf=True)),
    ])
    if modelo == "svm":
        clf = LinearSVC(class_weight="balanced", random_state=SEMILLA)
    else:
        clf = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=SEMILLA)
    return Pipeline([("tfidf", caracteristicas), ("clf", clf)])


MALLA = {
    "logreg": {
        "tfidf__palabras__ngram_range": [(1, 1), (1, 2)],
        "tfidf__caracteres__ngram_range": [(2, 4), (3, 5)],
        "clf__C": [0.1, 1.0, 10.0],
    },
    "svm": {
        "tfidf__palabras__ngram_range": [(1, 1), (1, 2)],
        "tfidf__caracteres__ngram_range": [(2, 4), (3, 5)],
        "clf__C": [0.01, 0.1, 1.0],
    },
}


# ---------------------------------------------------------------- línea base sin ML
class ReglaPalabrasClave(BaseEstimator, ClassifierMixin):
    """Línea base sin ML: cuenta palabras clave de cada rol; empate → gerente."""
    PALABRAS = {
        "bodega": r"stock|inventario|bodega|almacen|existencia|queda|agot|acab|reponer|pedir|"
                  r"despach|unidades|devol|rotacion|mercaderia|proveedor",
        "finanzas": r"margen|ganancia|utilidad|costo|iva|impuesto|descuento|factur|cobr|pag|"
                    r"efectivo|tarjeta|transferencia|gasto|contab|cuentas|flujo|rentab",
        "gerente": r"vend|venta|sucursal|meta|crec|compar|tendencia|cliente|mejor|peor|empleado",
    }

    def fit(self, X, y=None):
        self.classes_ = np.array(ROLES)
        return self

    def predict(self, X):
        salida = []
        for texto in X:
            t = limpiar(texto)
            puntos = {rol: len(re.findall(p, t)) for rol, p in self.PALABRAS.items()}
            mejor = max(puntos.values())
            salida.append("gerente" if mejor == 0 or list(puntos.values()).count(mejor) > 1
                          else max(puntos, key=puntos.get))
        return np.array(salida)


# ---------------------------------------------------------------- evaluación
def metricas(y_true, y_pred) -> dict:
    return {
        "exactitud": accuracy_score(y_true, y_pred),
        "f1_macro": f1_score(y_true, y_pred, labels=ROLES, average="macro", zero_division=0),
        "por_clase": classification_report(y_true, y_pred, labels=ROLES, output_dict=True,
                                           zero_division=0),
    }


def particion(df: pd.DataFrame, semilla: int):
    gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=semilla)
    return next(gss.split(df["pregunta"], df["rol"], groups=df["id_encuestado"]))


def buscar_hiperparametros(X, y, grupos) -> tuple[Pipeline, dict]:
    n_grupos = len(set(grupos))
    cv = GroupKFold(n_splits=min(5, n_grupos))
    mejor, resumen = None, {}
    for nombre in ["logreg", "svm"]:
        gs = GridSearchCV(construir_pipeline(nombre), MALLA[nombre], cv=cv,
                          scoring="f1_macro", n_jobs=-1)
        gs.fit(X, y, groups=grupos)
        resumen[nombre] = {"f1_macro_cv": gs.best_score_, "parametros": gs.best_params_}
        if mejor is None or gs.best_score_ > mejor[1]:
            mejor = (nombre, gs.best_score_, gs.best_estimator_, gs.best_params_)
    resumen["elegido"] = mejor[0]
    return mejor[2], resumen


def graficar_matriz(y_true, y_pred, titulo: str, archivo: str):
    fig, ejes = plt.subplots(1, 2, figsize=(11, 4.4))
    for ax, norm, sub in [(ejes[0], None, "valores absolutos"), (ejes[1], "true", "normalizada por fila (%)")]:
        cm = confusion_matrix(y_true, y_pred, labels=ROLES, normalize=norm)
        if norm:
            cm = cm * 100
        disp = ConfusionMatrixDisplay(cm, display_labels=ROLES)
        disp.plot(ax=ax, cmap="Greens", colorbar=False, values_format=".1f" if norm else "d")
        ax.set_xlabel("Rol predicho")
        ax.set_ylabel("Rol real")
        ax.set_title(sub)
    fig.suptitle(titulo)
    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / archivo, dpi=200)
    plt.close(fig)


def terminos_importantes(modelo: Pipeline, n: int = 10) -> pd.DataFrame:
    nombres = modelo.named_steps["tfidf"].get_feature_names_out()
    coef = modelo.named_steps["clf"].coef_
    clases = modelo.named_steps["clf"].classes_
    filas = []
    for i, clase in enumerate(clases):
        for j in np.argsort(coef[i])[::-1][:n]:
            filas.append({"rol": clase, "termino": nombres[j].split("__", 1)[-1], "peso": coef[i][j]})
    return pd.DataFrame(filas)


def ejecutar(df: pd.DataFrame, n_semillas: int = 10) -> dict:
    if "en_dominio" in df.columns:              # se excluyen respuestas que no son preguntas sobre datos
        df = df[df["en_dominio"] != "No"]
    df = df.dropna(subset=["pregunta", "rol", "id_encuestado"]).reset_index(drop=True)
    df = df[df["rol"].isin(ROLES)]
    personas = df.groupby("rol")["id_encuestado"].nunique().reindex(ROLES, fill_value=0)
    if (personas < MIN_PERSONAS_POR_ROL).any():
        if (personas < MIN_PERSONAS_LOGO).any():
            raise ValueError(
                "Datos insuficientes: se necesitan al menos "
                f"{MIN_PERSONAS_LOGO} encuestados por rol y hay {personas.to_dict()}.")
        return ejecutar_logo(df)
    OUT.mkdir(exist_ok=True)
    MODELOS.mkdir(exist_ok=True)

    # 1) Partición principal (semilla 42): búsqueda en malla solo con entrenamiento.
    i_tr, i_te = particion(df, SEMILLA)
    tr, te = df.iloc[i_tr], df.iloc[i_te]
    modelo, busqueda = buscar_hiperparametros(tr["pregunta"], tr["rol"], tr["id_encuestado"])
    pred = modelo.predict(te["pregunta"])

    bases = {"Clase mayoritaria": DummyClassifier(strategy="most_frequent"),
             "Regla de palabras clave": ReglaPalabrasClave()}
    res = {"Modelo ML (" + busqueda["elegido"] + ")": metricas(te["rol"], pred)}
    for nombre, b in bases.items():
        b.fit(tr["pregunta"], tr["rol"])
        res[nombre] = metricas(te["rol"], b.predict(te["pregunta"]))

    graficar_matriz(te["rol"], pred, "Matriz de confusión — modelo ML (conjunto de prueba)",
                    "matriz_confusion_modelo.png")
    graficar_matriz(te["rol"], bases["Regla de palabras clave"].predict(te["pregunta"]),
                    "Matriz de confusión — regla de palabras clave (prueba)",
                    "matriz_confusion_regla.png")
    pd.DataFrame(confusion_matrix(te["rol"], pred, labels=ROLES),
                 index=[f"real_{r}" for r in ROLES], columns=[f"pred_{r}" for r in ROLES]
                 ).to_csv(OUT / "matriz_confusion_modelo.csv")

    # 2) Variabilidad: repetir la partición con otras semillas, mismos hiperparámetros.
    params = busqueda[busqueda["elegido"]]["parametros"]
    repeticiones = []
    for s in range(n_semillas):
        a, b = particion(df, s)
        m = construir_pipeline(busqueda["elegido"]).set_params(**params).fit(df.iloc[a]["pregunta"], df.iloc[a]["rol"])
        yt = df.iloc[b]["rol"]
        fila = {"semilla": s,
                "modelo_ml": f1_score(yt, m.predict(df.iloc[b]["pregunta"]), labels=ROLES, average="macro", zero_division=0)}
        for nombre, base in bases.items():
            base.fit(df.iloc[a]["pregunta"], df.iloc[a]["rol"])
            fila[nombre] = f1_score(yt, base.predict(df.iloc[b]["pregunta"]), labels=ROLES, average="macro", zero_division=0)
        repeticiones.append(fila)
    rep = pd.DataFrame(repeticiones)
    rep.to_csv(OUT / "f1_macro_por_semilla.csv", index=False)

    # 3) Modelo final con TODOS los datos (para la interfaz) + términos importantes.
    final = construir_pipeline(busqueda["elegido"]).set_params(**params).fit(df["pregunta"], df["rol"])
    joblib.dump(final, MODELOS / "clasificador_rol.joblib")
    terminos_importantes(final).to_csv(OUT / "terminos_importantes.csv", index=False)

    # Tablas de resultados
    filas = []
    for nombre, m in res.items():
        fila = {"metodo": nombre, "exactitud": m["exactitud"], "f1_macro": m["f1_macro"]}
        for rol in ROLES:
            for k in ["precision", "recall", "f1-score"]:
                fila[f"{rol}_{k}"] = m["por_clase"][rol][k]
        filas.append(fila)
    tabla = pd.DataFrame(filas).round(3)
    tabla.to_csv(OUT / "metricas_prueba.csv", index=False)

    datos = {
        "n_preguntas": len(df), "n_encuestados": int(df["id_encuestado"].nunique()),
        "balance": df["rol"].value_counts().to_dict(),
        "n_entrenamiento": len(tr), "n_prueba": len(te),
        "encuestados_prueba": sorted(te["id_encuestado"].unique().tolist()),
        "busqueda": {k: v for k, v in busqueda.items()},
        "f1_macro_media_de": {c: [rep[c].mean(), rep[c].std()] for c in rep.columns if c != "semilla"},
    }
    (OUT / "resumen_clasificador.json").write_text(json.dumps(datos, indent=2, ensure_ascii=False, default=str),
                                                   encoding="utf-8")
    return {"tabla": tabla, "repeticiones": rep, "datos": datos, "y_test": te["rol"], "pred": pred,
            "prueba": te.assign(rol_predicho=pred), "modelo_final": final}


def _bootstrap_f1(grupos, y, pred, ids, rng, n_boot):
    """F1 macro remuestreando encuestados, vectorizado: se suma la matriz de confusión de cada encuestado."""
    k = len(ROLES)
    pos = {r: i for i, r in enumerate(ROLES)}
    cm = np.zeros((len(ids), k, k))
    for g, e in enumerate(ids):
        m = grupos == e
        for t, q in zip(y[m], pred[m]):
            if t in pos and q in pos:
                cm[g, pos[t], pos[q]] += 1
    idx = rng.integers(0, len(ids), size=(n_boot, len(ids)))
    total = cm[idx].sum(axis=1)                       # (n_boot, k, k)
    tp = np.diagonal(total, axis1=1, axis2=2)
    prec = np.divide(tp, total.sum(axis=1), out=np.zeros_like(tp), where=total.sum(axis=1) > 0)
    rec = np.divide(tp, total.sum(axis=2), out=np.zeros_like(tp), where=total.sum(axis=2) > 0)
    f1 = np.divide(2 * prec * rec, prec + rec, out=np.zeros_like(tp), where=(prec + rec) > 0)
    return f1.mean(axis=1)


def ejecutar_logo(df: pd.DataFrame, n_boot: int = 2000) -> dict:
    """Evaluación para muestras pequeñas: validación cruzada «dejar un encuestado fuera».

    Cada encuestado se predice con un modelo entrenado con TODOS los demás, así que
    ninguna pregunta de una persona se usa para entrenar y probar a la vez. Con tan
    pocos encuestados no se puede hacer búsqueda en malla anidada sin dejar roles
    vacíos, por eso los hiperparámetros se fijan de antemano (los valores por defecto
    de construir_pipeline) y se reportan los dos modelos, sin elegir con la prueba.
    """
    OUT.mkdir(exist_ok=True)
    MODELOS.mkdir(exist_ok=True)
    df = df.reset_index(drop=True)
    candidatos = {"Regresión logística (TF-IDF)": lambda: construir_pipeline("logreg"),
                  "SVM lineal (TF-IDF)": lambda: construir_pipeline("svm"),
                  "Clase mayoritaria": lambda: DummyClassifier(strategy="most_frequent"),
                  "Regla de palabras clave": lambda: ReglaPalabrasClave()}
    pred = {k: np.empty(len(df), dtype=object) for k in candidatos}
    for enc in df["id_encuestado"].unique():
        prueba = df["id_encuestado"] == enc
        tr = df[~prueba]
        for nombre, fabrica in candidatos.items():
            m = fabrica().fit(tr["pregunta"], tr["rol"])
            pred[nombre][prueba.to_numpy()] = m.predict(df.loc[prueba, "pregunta"])

    rng = np.random.default_rng(SEMILLA)
    ids = df["id_encuestado"].unique()
    filas, intervalos = [], {}
    for nombre, p in pred.items():
        m = metricas(df["rol"], p)
        fila = {"metodo": nombre, "exactitud": m["exactitud"], "f1_macro": m["f1_macro"]}
        for rol in ROLES:
            for k in ["precision", "recall", "f1-score"]:
                fila[f"{rol}_{k}"] = m["por_clase"][rol][k]
        filas.append(fila)
        boot = _bootstrap_f1(df["id_encuestado"].to_numpy(), df["rol"].to_numpy(), p, ids, rng, n_boot)
        intervalos[nombre] = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
    tabla = pd.DataFrame(filas).round(3)
    tabla["f1_macro_IC95"] = tabla["metodo"].map(lambda k: f"[{intervalos[k][0]:.2f}, {intervalos[k][1]:.2f}]")
    tabla.to_csv(OUT / "metricas_prueba.csv", index=False)

    principal = "Regresión logística (TF-IDF)"
    graficar_matriz(df["rol"], pred[principal],
                    "Matriz de confusión — regresión logística (dejar un encuestado fuera)",
                    "matriz_confusion_modelo.png")
    graficar_matriz(df["rol"], pred["Regla de palabras clave"],
                    "Matriz de confusión — regla de palabras clave (dejar un encuestado fuera)",
                    "matriz_confusion_regla.png")
    pd.DataFrame(confusion_matrix(df["rol"], pred[principal], labels=ROLES),
                 index=[f"real_{r}" for r in ROLES], columns=[f"pred_{r}" for r in ROLES]
                 ).to_csv(OUT / "matriz_confusion_modelo.csv")

    final = construir_pipeline("logreg").fit(df["pregunta"], df["rol"])
    joblib.dump(final, MODELOS / "clasificador_rol.joblib")
    terminos_importantes(final).to_csv(OUT / "terminos_importantes.csv", index=False)
    prueba = df.assign(rol_predicho=pred[principal])
    prueba.to_csv(OUT / "predicciones_logo.csv", index=False)

    datos = {
        "evaluacion": "dejar un encuestado fuera (LOGO)",
        "n_preguntas": len(df), "n_encuestados": int(df["id_encuestado"].nunique()),
        "balance": df["rol"].value_counts().to_dict(),
        "encuestados_por_rol": df.groupby("rol")["id_encuestado"].nunique().to_dict(),
        "n_entrenamiento": len(df) - int(df.groupby("id_encuestado").size().mean()),
        "n_prueba": len(df), "encuestados_prueba": sorted(ids.tolist()),
        "busqueda": {"elegido": "logreg", "logreg": {"parametros": "fijos: C=1, palabras 1-2, caracteres 3-5"}},
        "f1_macro_media_de": {k: [float(tabla.loc[tabla.metodo == k, "f1_macro"].iloc[0]), np.nan] for k in pred},
        "f1_macro_IC95": intervalos,
    }
    (OUT / "resumen_clasificador.json").write_text(json.dumps(datos, indent=2, ensure_ascii=False, default=str),
                                                   encoding="utf-8")
    return {"tabla": tabla, "repeticiones": None, "datos": datos, "y_test": df["rol"],
            "pred": pred[principal], "prueba": prueba, "modelo_final": final}


def predecir(textos: list[str], modelo: Pipeline | None = None) -> pd.DataFrame:
    modelo = modelo or joblib.load(MODELOS / "clasificador_rol.joblib")
    salida = pd.DataFrame({"pregunta": textos, "rol_predicho": modelo.predict(textos)})
    clf = modelo.named_steps["clf"]
    if hasattr(clf, "predict_proba"):
        prob = modelo.predict_proba(textos)
        for i, c in enumerate(clf.classes_):
            salida[f"prob_{c}"] = prob[:, i].round(3)
    return salida


if __name__ == "__main__":
    df = pd.read_csv(PROC / "preguntas_reales.csv")
    r = ejecutar(df)
    print(r["tabla"][["metodo", "exactitud", "f1_macro"]].to_string(index=False))
    print("\nEvaluación:", r["datos"].get("evaluacion", "partición 75/25 por encuestado"))
    if "f1_macro_IC95" in r["datos"]:
        for k, (lo, hi) in r["datos"]["f1_macro_IC95"].items():
            print(f"  {k}: F1 macro IC95 [{lo:.2f}, {hi:.2f}]")
    print("\nBúsqueda en malla:", json.dumps(r["datos"]["busqueda"], indent=1, default=str))


# Palabras vacías que no se muestran en la explicación (el modelo sí las usa).
VACIAS = {"que", "se", "en", "el", "la", "los", "las", "de", "del", "y", "un", "una", "me", "mi", "es",
          "lo", "al", "por", "para", "con", "num", "cual", "cuales", "cuanto", "cuantos", "cuanta", "cuantas",
          "mas", "esta", "este", "estan", "hay", "como", "donde", "su", "sus", "nos", "le", "o"}


def explicar(texto: str, modelo: Pipeline, n: int = 5) -> pd.DataFrame:
    """Términos de la pregunta que más empujan la decisión hacia cada rol.

    Para un modelo lineal, el aporte de cada término es su valor TF-IDF en la
    pregunta multiplicado por el peso que el modelo le asignó para ese rol.
    """
    tfidf = modelo.named_steps["tfidf"]
    clf_ = modelo.named_steps["clf"]
    x = tfidf.transform([texto]).tocsr()
    nombres = tfidf.get_feature_names_out()
    filas = []
    for i, rol in enumerate(clf_.classes_):
        aportes = [(nombres[j], x.data[k] * clf_.coef_[i][j]) for k, j in enumerate(x.indices)]
        palabras = [(t.split("__", 1)[1], a) for t, a in aportes
                    if t.startswith("palabras__") and a > 0
                    and not all(w in VACIAS for w in t.split("__", 1)[1].split())]
        palabras.sort(key=lambda p: -p[1])
        filas.append({"rol": rol,
                      "aporte_total": float(sum(a for _, a in aportes)),
                      "palabras_que_empujan_a_este_rol": ", ".join(t for t, _ in palabras[:n]) or "—"})
    return pd.DataFrame(filas).sort_values("aporte_total", ascending=False)


def describir_modelo(modelo: Pipeline) -> dict:
    """Número de características y hiperparámetros del pipeline, para mostrarlos en la interfaz."""
    tfidf = modelo.named_steps["tfidf"]
    partes = dict(tfidf.transformer_list)
    p_clf = modelo.named_steps["clf"].get_params()
    return {
        "caracteristicas_palabras": len(partes["palabras"].vocabulary_),
        "caracteristicas_caracteres": len(partes["caracteres"].vocabulary_),
        "ngram_palabras": partes["palabras"].ngram_range,
        "ngram_caracteres": partes["caracteres"].ngram_range,
        "modelo": type(modelo.named_steps["clf"]).__name__,
        "C": p_clf.get("C"), "class_weight": p_clf.get("class_weight"),
        "max_iter": p_clf.get("max_iter"),
    }


# ---------------------------------------------------------------- validación de preguntas nuevas
MAX_CARACTERES = 300
MAX_PREGUNTAS = 20
UMBRAL_CONFIANZA = 0.45
_NEGOCIO = re.compile(r"negocio|empresa|client|proveedor|caja|dinero|cuenta|pedido|mercader|tienda|local|"
                      r"sucursal|bodega|almacen|product|venta|vend|compr|stock|inventari|precio|costo|"
                      r"ganan|margen|iva|factur|pag|cobr|descuent|gast|ingres|utilidad|rentab|devol")


def revisar_entrada(texto: str) -> tuple[list[str], list[tuple[str, str]]]:
    """Separa el texto en preguntas y descarta las que no se pueden clasificar.

    Devuelve (preguntas_validas, rechazadas) donde rechazadas = [(texto, motivo)].
    """
    validas, rechazadas, vistas = [], [], set()
    for linea in str(texto).splitlines():
        p = linea.strip()
        if not p:
            continue
        if len(validas) >= MAX_PREGUNTAS:
            rechazadas.append((p, f"Se aceptan como máximo {MAX_PREGUNTAS} preguntas por vez."))
            continue
        letras = re.findall(r"[a-záéíóúüñ]", p.lower())
        palabras = re.findall(r"[a-záéíóúüñ]{2,}", p.lower())
        if not letras:
            rechazadas.append((p, "No contiene letras (solo números o símbolos)."))
        elif len(palabras) < 2:
            rechazadas.append((p, "Es demasiado corta: escriba una pregunta completa (al menos 2 palabras)."))
        elif len(p) > MAX_CARACTERES:
            rechazadas.append((p[:60] + "…", f"Es demasiado larga (más de {MAX_CARACTERES} caracteres); divídala."))
        elif limpiar(p) in vistas:
            rechazadas.append((p, "Está repetida."))
        else:
            vistas.add(limpiar(p))
            validas.append(p)
    return validas, rechazadas


def advertencias(texto: str, modelo: Pipeline, prob_max: float | None) -> str:
    """Advertencias sobre una pregunta que sí se clasificó."""
    avisos = []
    palabras = dict(modelo.named_steps["tfidf"].transformer_list)["palabras"]
    if palabras.transform([texto]).nnz == 0:
        avisos.append("Ninguna de sus palabras aparece en las preguntas de entrenamiento: la predicción no es confiable")
    if not _NEGOCIO.search(limpiar(texto)):
        avisos.append("No parece una pregunta sobre datos del negocio (ventas, inventario o dinero)")
    if prob_max is not None and prob_max < UMBRAL_CONFIANZA:
        avisos.append(f"Confianza baja ({prob_max:.0%}): el modelo duda entre roles")
    return " · ".join(avisos) or "—"
