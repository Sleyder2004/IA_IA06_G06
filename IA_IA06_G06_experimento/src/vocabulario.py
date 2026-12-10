"""Vocabulario controlado del «formato común» del proyecto IA6.

Cada pregunta (real o predicha) se describe con cinco campos:
    medida      -> qué se mide (una medida del modelo semántico o una derivada)
    agregacion  -> cómo se resume (suma, promedio, conteo, ...)
    dimension   -> por qué se agrupa o se rankea (o «ninguna»)
    filtro      -> condición sobre una dimensión, texto libre «columna=valor» o «ninguno»
    periodo     -> ventana temporal

Dos preguntas se consideran EQUIVALENTES (para la cobertura) cuando tienen
la misma medida y la misma dimensión.
"""

# Medidas: columnas «Medida» del modelo semántico + medidas derivadas que se
# pueden calcular con esas columnas. «fuera_del_modelo» marca preguntas que el
# dataset no puede responder (p. ej., nómina, cuentas por pagar).
MEDIDAS = {
    "importe": "Ventas en dólares (sin IVA)",
    "cantidad": "Unidades vendidas",
    "num_ventas": "Número de ventas o transacciones (conteo de id_venta)",
    "ticket_promedio": "Importe promedio por venta",
    "precio_unitario": "Precio de venta por unidad",
    "costo_unitario": "Costo por unidad",
    "costo_total": "Costo total (cantidad × costo_unitario)",
    "ganancia": "Ganancia en dólares (importe − costo_total)",
    "margen": "Margen de ganancia en % (ganancia ÷ importe)",
    "descuento": "Descuentos en dólares",
    "iva": "IVA cobrado",
    "stock_disponible": "Unidades en stock",
    "rotacion": "Rotación de inventario (unidades vendidas respecto al stock)",
    "devoluciones": "Devoluciones (conteo o % de líneas devueltas)",
    "fuera_del_modelo": "La pregunta pide algo que el dataset no tiene",
}

AGREGACIONES = [
    "suma", "promedio", "conteo", "máximo", "mínimo",
    "último valor", "porcentaje", "ninguna",
]

DIMENSIONES = [
    "ninguna", "fecha", "provincia", "canton", "sucursal", "bodega",
    "categoria", "producto", "forma_pago", "tipo_cliente", "vendedor",
]

PERIODOS = [
    "día", "semana", "mes", "trimestre", "semestre", "año",
    "comparación entre periodos", "rango de fechas", "sin periodo",
]

ROLES = ["gerente", "bodega", "finanzas"]

METODOS = ["LLM con perfiles", "LLM sin perfiles", "Regla simple"]


def normalizar(valor: str) -> str:
    """Minúsculas y sin espacios extra, para comparar etiquetas."""
    if valor is None:
        return ""
    return " ".join(str(valor).strip().lower().split())


def validar_fila(fila: dict) -> list[str]:
    """Devuelve la lista de problemas de una fila anotada (vacía si está bien)."""
    problemas = []
    if normalizar(fila.get("medida")) not in MEDIDAS:
        problemas.append(f"medida desconocida: {fila.get('medida')!r}")
    if normalizar(fila.get("agregacion")) not in AGREGACIONES:
        problemas.append(f"agregación desconocida: {fila.get('agregacion')!r}")
    if normalizar(fila.get("dimension")) not in DIMENSIONES:
        problemas.append(f"dimensión desconocida: {fila.get('dimension')!r}")
    if normalizar(fila.get("periodo")) not in PERIODOS:
        problemas.append(f"periodo desconocido: {fila.get('periodo')!r}")
    return problemas


def clave_equivalencia(fila: dict) -> tuple[str, str]:
    """Clave con la que se decide si dos preguntas son equivalentes."""
    return normalizar(fila.get("medida")), normalizar(fila.get("dimension"))
