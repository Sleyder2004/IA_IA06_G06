"""Pre-anotación por reglas (sin IA) del formato común para las preguntas reales.

Propone medida, agregación, dimensión, filtro y periodo con palabras clave.
Es solo un BORRADOR: el grupo revisa cada fila a mano y corrige lo necesario.
La columna «revisar» marca las filas donde la regla no encontró una medida.

Uso:
    python -m src.preanotar
    → data/processed/preguntas_reales_preanotadas.csv  (revisar y guardar como
      data/processed/preguntas_reales.csv)
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "data/processed"


def base(texto: str) -> str:
    texto = unicodedata.normalize("NFD", str(texto).lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


# Orden importa: la primera regla que coincide gana.
REGLAS_MEDIDA = [
    (r"\bmargen", "margen"),
    (r"ganancia|utilidad|rentab|cuanto gane|cuanto ganamos", "ganancia"),
    (r"\biva\b|impuesto", "iva"),
    (r"descuento|rebaja|promocion", "descuento"),
    (r"devol|devuel|regres", "devoluciones"),
    (r"rota|no se mueve|sin movimiento|se mueve|salen mas rapido", "rotacion"),
    (r"pendientes? de pago|por pagar|por cobrar|vencid|obligacion|gast|egreso|compr(a|as|o|ado)\b|inversion|invert", "fuera_del_modelo"),
    (r"stock|inventario|existencia|queda|agot|acab|falta|reponer|abastec|pedir|disponible", "stock_disponible"),
    (r"costo de (lo )?vend|costo de ventas|costo total", "costo_total"),
    (r"costo|cuesta|compr(e|amos) a", "costo_unitario"),
    (r"precio", "precio_unitario"),
    (r"ticket|promedio por (venta|cliente|compra)", "ticket_promedio"),
    (r"unidades|cantidad|cuant[oa]s? (productos|articulos|piezas)", "cantidad"),
    (r"cuantas ventas|numero de ventas|transacciones|cuantas facturas|cuantos clientes", "num_ventas"),
    (r"nomina|sueldo|salario|cuentas por (cobrar|pagar)|deuda|proveedor|gasto|arriendo|flujo de caja|prestamo|banco",
     "fuera_del_modelo"),
    (r"vend|venta|factur|ingres", "importe"),
]

REGLAS_DIMENSION = [
    (r"vendedor|empleado|cajer", "vendedor"),
    (r"sucursal|local|tienda|punto de venta|agencia", "sucursal"),
    (r"bodega|almacen", "bodega"),
    (r"provincia", "provincia"),
    (r"canton|ciudad", "canton"),
    (r"forma de pago|efectivo|tarjeta|transferencia|credito|metodo de pago", "forma_pago"),
    (r"tipo de cliente|empresas|consumidor|clientes? (mayorista|minorista)", "tipo_cliente"),
    (r"categoria|linea de producto|seccion", "categoria"),
    (r"producto|articulo|item|referencia", "producto"),
    (r"por (dia|mes|semana|ano)|cada (dia|mes|semana)|mensual|diari|tendencia|mes a mes|evolucion", "fecha"),
]

REGLAS_AGREGACION = [
    (r"porcentaje|%|proporcion|participacion|que parte", "porcentaje"),
    (r"promedio|media\b|en promedio", "promedio"),
    (r"(mas|mayor|mejor|top|principales)\b", "máximo"),
    (r"(menos|menor|peor|bajo)\b", "mínimo"),
    (r"cuant[oa]s (ventas|veces|clientes|facturas|devoluciones|productos distintos)|numero de", "conteo"),
    (r"queda|stock actual|existencia", "último valor"),
]

REGLAS_PERIODO = [
    (r"compar|frente a|respecto|versus|\bvs\b|anterior|pasado.*(este|actual)|crec", "comparación entre periodos"),
    (r"entre el .* y el|desde .* hasta|del \d+ al \d+", "rango de fechas"),
    (r"\bhoy\b|\bayer\b|del dia|diari", "día"),
    (r"semana", "semana"),
    (r"trimestre", "trimestre"),
    (r"semestre|6 meses|seis meses", "semestre"),
    (r"\bmes\b|mensual|meses", "mes"),
    (r"\bano\b|anual|anos", "año"),
]


def _primera(reglas, texto, defecto):
    for patron, valor in reglas:
        if re.search(patron, texto):
            return valor
    return defecto


def preanotar_texto(pregunta: str) -> dict:
    t = base(pregunta)
    medida = _primera(REGLAS_MEDIDA, t, "")
    dimension = _primera(REGLAS_DIMENSION, t, "ninguna")
    agregacion = _primera(REGLAS_AGREGACION, t, "suma")
    if medida == "stock_disponible" and re.search(r"agot|acab|falta|urgen|reponer|pedir", base(pregunta)):
        agregacion = "mínimo"
    elif medida == "stock_disponible" and agregacion == "suma":
        agregacion = "último valor"
    if medida == "margen" and agregacion == "suma":
        agregacion = "promedio"
    if medida in {"num_ventas", "devoluciones"} and agregacion == "suma":
        agregacion = "conteo"
    if medida == "fuera_del_modelo":
        agregacion = "ninguna"
    return {
        "medida": medida or "fuera_del_modelo",
        "agregacion": agregacion,
        "dimension": dimension,
        "filtro": "ninguno",
        "periodo": _primera(REGLAS_PERIODO, t, "sin periodo"),
        "revisar": "Sí" if not medida else "",
    }


def preanotar(df: pd.DataFrame) -> pd.DataFrame:
    anot = df["pregunta"].apply(preanotar_texto).apply(pd.Series)
    salida = df.drop(columns=[c for c in anot.columns if c in df.columns]).join(anot)
    return salida


if __name__ == "__main__":
    df = pd.read_csv(PROC / "preguntas_reales_sin_anotar.csv")
    out = preanotar(df)
    out.to_csv(PROC / "preguntas_reales_preanotadas.csv", index=False, encoding="utf-8")
    print(f"{len(out)} preguntas pre-anotadas; {int((out['revisar'] == 'Sí').sum())} marcadas para revisar.")
