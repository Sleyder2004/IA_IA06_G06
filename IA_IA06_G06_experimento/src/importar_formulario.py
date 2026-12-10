"""Convierte la exportación de Google Forms en encuestados.csv y preguntas_reales.csv.

Google Forms → Respuestas → Ver en Hojas de cálculo → Archivo → Descargar → CSV
(o .xlsx). Guarden el archivo como data/raw/respuestas_formulario.csv.

- Descarta a quien no dio consentimiento o eligió «Ninguna de las anteriores».
- Asigna códigos anónimos E001, E002… en orden de llegada.
- Copia cada pregunta TAL COMO la escribió la persona (solo quita espacios extra).

Uso:
    python -m src.importar_formulario data/raw/respuestas_formulario.csv
    python -m src.importar_formulario archivo.csv --desde 26   # si ya hay E001–E025
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "data/processed"

ROL = {
    "gerencia": "gerente",
    "bodega": "bodega",
    "finanzas": "finanzas",
}
TAMANO = {
    "1 a 9": "Micro (1–9)",
    "10 a 49": "Pequeña (10–49)",
    "50 a 199": "Mediana (50–199)",
    "200 o más": "Grande (200 o más)",
}


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(texto).lower())
                   if unicodedata.category(c) != "Mn")


def _columna(df: pd.DataFrame, *claves: str) -> str:
    """Busca la columna cuyo título contiene todas las claves (sin tildes)."""
    for col in df.columns:
        titulo = _sin_tildes(col)
        if all(_sin_tildes(c) in titulo for c in claves):
            return col
    raise KeyError(f"No encontré la columna con {claves}. Columnas: {list(df.columns)}")


def _rol(valor: str) -> str | None:
    texto = _sin_tildes(valor)
    for clave, rol in ROL.items():
        if texto.startswith(clave):
            return rol
    return None


def _limpiar(texto) -> str:
    if pd.isna(texto):
        return ""
    return re.sub(r"\s+", " ", str(texto)).strip()


def importar(df: pd.DataFrame, desde: int = 1) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    c_fecha = _columna(df, "marca temporal") if any("marca" in _sin_tildes(c) for c in df.columns) \
        else _columna(df, "timestamp")
    c_cons = _columna(df, "consentimiento")
    c_rol = _columna(df, "areas trabaja")
    c_cargo = _columna(df, "cargo")
    c_sector = _columna(df, "a que se dedica")
    c_tam = _columna(df, "cuantas personas")
    c_exp = _columna(df, "anos de experiencia")
    c_preg = [c for c in df.columns if re.match(r"^\s*pregunta\s*\d", _sin_tildes(c))]

    resumen = {"filas_formulario": len(df), "sin_consentimiento": 0, "fuera_de_rol": 0}
    encuestados, preguntas, rechazados = [], [], []
    n = desde
    for _, fila in df.iterrows():
        fecha = pd.to_datetime(fila[c_fecha], dayfirst=True, errors="coerce")
        if not _sin_tildes(fila[c_cons]).startswith("si"):
            resumen["sin_consentimiento"] += 1
            rechazados.append({"fecha_respuesta": fecha, "motivo": "No dio consentimiento"})
            continue
        rol = _rol(fila[c_rol])
        if rol is None:
            resumen["fuera_de_rol"] += 1
            rechazados.append({"fecha_respuesta": fecha,
                               "motivo": f"Área fuera del estudio: «{_limpiar(fila[c_rol])}»"})
            continue
        id_enc = f"E{n:03d}"
        n += 1
        encuestados.append({
            "id_encuestado": id_enc,
            "rol": rol,
            "cargo_exacto": _limpiar(fila[c_cargo]),
            "sector_empresa": _limpiar(fila[c_sector]),
            "tamano_empresa": TAMANO.get(_limpiar(fila[c_tam]), _limpiar(fila[c_tam])),
            "anios_experiencia": pd.to_numeric(fila[c_exp], errors="coerce"),
            "consentimiento": "Sí",
            "fecha_respuesta": pd.to_datetime(fila[c_fecha], dayfirst=True, errors="coerce").date(),
        })
        for c in c_preg:
            texto = _limpiar(fila[c])
            if texto:
                preguntas.append({
                    "id_encuestado": id_enc,
                    "rol": rol,
                    "pregunta": texto,
                    "fuente": "Encuesta",
                })

    enc = pd.DataFrame(encuestados)
    pre = pd.DataFrame(preguntas)
    if len(pre):
        pre.insert(0, "id_pregunta", [f"P{i:04d}" for i in range(1, len(pre) + 1)])
    resumen["encuestados_validos"] = len(enc)
    resumen["preguntas"] = len(pre)
    resumen["rechazados"] = pd.DataFrame(rechazados)
    return enc, pre, resumen


def leer(ruta: Path) -> pd.DataFrame:
    if ruta.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(ruta)
    return pd.read_csv(ruta, encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("archivo", type=Path)
    ap.add_argument("--desde", type=int, default=1, help="número del primer código E###")
    args = ap.parse_args()

    enc, pre, resumen = importar(leer(args.archivo), args.desde)
    enc.to_csv(PROC / "encuestados.csv", index=False, encoding="utf-8")
    pre.to_csv(PROC / "preguntas_reales_sin_anotar.csv", index=False, encoding="utf-8")
    resumen.pop("rechazados").to_csv(PROC / "respuestas_rechazadas.csv", index=False, encoding="utf-8")
    (PROC / "resumen_importacion.json").write_text(json.dumps(resumen, indent=2), encoding="utf-8")
    print(resumen)
    if len(pre):
        print(pre.groupby("rol").agg(personas=("id_encuestado", "nunique"), preguntas=("pregunta", "size")))


# ---------------------------------------------------------------------------- validación del formato
COLUMNAS_REQUERIDAS = {
    "Marca temporal": ("marca temporal",),
    "Consentimiento": ("consentimiento",),
    "¿En cuál de estas áreas trabaja usted principalmente?": ("areas trabaja",),
    "¿Cuál es su cargo?": ("cargo",),
    "¿A qué se dedica la empresa o negocio donde trabaja?": ("a que se dedica",),
    "¿Cuántas personas trabajan en la empresa?": ("cuantas personas",),
    "¿Cuántos años de experiencia tiene en ese tipo de trabajo?": ("anos de experiencia",),
}
AREAS_VALIDAS = ["gerencia", "bodega", "finanzas", "ninguna"]


def leer_archivo(archivo, nombre: str) -> pd.DataFrame:
    """Lee .xlsx o .csv (detecta si el CSV usa coma o punto y coma)."""
    if nombre.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(archivo)
    return pd.read_csv(archivo, sep=None, engine="python", encoding="utf-8-sig")


def validar_formato(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Revisa que el archivo sea una exportación de ESTE formulario.

    Devuelve (errores, advertencias). Con errores no se debe procesar.
    """
    errores, avisos = [], []
    if df is None or df.empty or len(df.columns) == 0:
        return ["El archivo está vacío o no tiene filas de respuestas."], []

    titulos = [_sin_tildes(c) for c in df.columns]
    faltan = [nombre for nombre, claves in COLUMNAS_REQUERIDAS.items()
              if not any(all(_sin_tildes(k) in t for k in claves) for t in titulos)
              and not (nombre == "Marca temporal" and any("timestamp" in t for t in titulos))]
    if faltan:
        errores.append("Faltan columnas del formulario: " + "; ".join(f"«{f}»" for f in faltan) +
                       ". ¿Es la exportación de las respuestas de la encuesta IA6?")
    preguntas = [c for c in df.columns if re.match(r"^\s*pregunta\s*\d", _sin_tildes(c))]
    if not preguntas:
        errores.append("No hay columnas «Pregunta 1», «Pregunta 2»…: no se pueden leer las preguntas escritas.")
    if errores:
        return errores, avisos

    c_cons, c_rol = _columna(df, "consentimiento"), _columna(df, "areas trabaja")
    c_exp = _columna(df, "anos de experiencia")
    consent = df[c_cons].fillna("").map(_sin_tildes)
    raros = consent[~consent.str.startswith(("si", "no"))]
    if len(raros):
        avisos.append(f"{len(raros)} fila(s) con un consentimiento distinto de «Sí, acepto» / «No acepto»; se descartarán.")
    areas = df[c_rol].fillna("").map(_sin_tildes)
    desconocidas = areas[~areas.str.startswith(tuple(AREAS_VALIDAS)) & (areas != "")]
    if len(desconocidas):
        avisos.append(f"{len(desconocidas)} fila(s) con un área que no es gerencia, bodega, finanzas ni «Ninguna»; se descartarán.")
    validas = consent.str.startswith("si") & areas.str.startswith(("gerencia", "bodega", "finanzas"))
    if validas.sum() == 0:
        errores.append("Ninguna respuesta tiene consentimiento y un área del estudio: no hay encuestados para analizar.")
    exp = pd.to_numeric(df.loc[validas, c_exp], errors="coerce")
    if exp.isna().any():
        avisos.append(f"{int(exp.isna().sum())} encuestado(s) sin años de experiencia numéricos; quedarán vacíos.")
    if ((exp < 0) | (exp > 60)).any():
        avisos.append("Hay años de experiencia fuera del rango 0–60.")
    texto = df.loc[validas, preguntas].fillna("").astype(str).apply(lambda s: s.str.strip())
    sin_preg = int((texto == "").all(axis=1).sum())
    if validas.sum() and (texto != "").sum().sum() == 0:
        errores.append("Los encuestados válidos no escribieron ninguna pregunta.")
    elif sin_preg:
        avisos.append(f"{sin_preg} encuestado(s) válido(s) no escribieron preguntas.")
    return errores, avisos
