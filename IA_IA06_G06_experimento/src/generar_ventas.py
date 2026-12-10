"""Genera un dataset SINTÉTICO de ventas con la estructura de la plantilla IA6.

Es sintético: se declara así en el artículo y en el anexo de uso de IA.
Simula una cadena comercial ecuatoriana (supermercados) con 8 sucursales en 5
provincias, 3 bodegas, 8 categorías y 41 productos, del 1-ene-2025 al 30-nov-2026.
Reglas de negocio:
  - IVA 15 % (Ecuador desde abril de 2024); 0 % en alimentos de la canasta básica.
  - importe = cantidad × precio_unitario − descuento (sin IVA).
  - stock_disponible: saldo por producto y bodega; se repone cuando baja del mínimo.
  - Estacionalidad: más ventas en diciembre, fines de semana y quincenas.
  - ~2 % de líneas devueltas.

Uso:
    python -m src.generar_ventas            # 8000 filas, semilla 42
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SEMILLA = 42

SUCURSALES = [  # (sucursal, cantón, provincia, bodega que la abastece, peso de ventas)
    ("Sucursal Centro", "Cuenca", "Azuay", "Bodega Sierra", 1.4),
    ("Sucursal El Vergel", "Cuenca", "Azuay", "Bodega Sierra", 1.0),
    ("Sucursal Gualaceo", "Gualaceo", "Azuay", "Bodega Sierra", 0.5),
    ("Sucursal Norte Quito", "Quito", "Pichincha", "Bodega Sierra", 1.3),
    ("Sucursal Urdesa", "Guayaquil", "Guayas", "Bodega Costa", 1.5),
    ("Sucursal Machala", "Machala", "El Oro", "Bodega Costa", 0.9),
    ("Sucursal Piñas", "Piñas", "El Oro", "Bodega Sur", 0.5),
    ("Sucursal Loja", "Loja", "Loja", "Bodega Sur", 0.8),
]

# categoría -> lista de (producto, precio, costo, iva)
CATALOGO = {
    "Lácteos": [("Leche entera 1 L", 0.95, 0.72, 0), ("Yogur natural 1 L", 2.10, 1.45, 0.15),
                ("Queso fresco 500 g", 3.20, 2.30, 0), ("Mantequilla 250 g", 2.40, 1.70, 0.15),
                ("Leche deslactosada 1 L", 1.15, 0.86, 0)],
    "Abarrotes": [("Arroz 2 kg", 2.30, 1.80, 0), ("Azúcar 2 kg", 2.05, 1.62, 0),
                  ("Aceite 1 L", 2.85, 2.15, 0), ("Fideo 400 g", 0.85, 0.58, 0),
                  ("Atún en lata 180 g", 1.65, 1.15, 0.15), ("Café soluble 200 g", 5.90, 4.20, 0.15)],
    "Bebidas": [("Agua 1,5 L", 0.75, 0.40, 0.15), ("Gaseosa 3 L", 2.50, 1.75, 0.15),
                ("Jugo de naranja 1 L", 1.80, 1.20, 0.15), ("Cerveza 6 pack", 6.50, 4.90, 0.15),
                ("Bebida energizante", 1.25, 0.80, 0.15)],
    "Limpieza": [("Detergente 1 kg", 3.40, 2.40, 0.15), ("Cloro 1 L", 1.10, 0.70, 0.15),
                 ("Lavavajillas 500 g", 1.60, 1.05, 0.15), ("Desinfectante 1 L", 2.20, 1.45, 0.15),
                 ("Papel higiénico 12 u", 5.50, 4.10, 0.15)],
    "Cuidado personal": [("Shampoo 400 ml", 4.30, 2.90, 0.15), ("Jabón 3 u", 2.10, 1.40, 0.15),
                         ("Pasta dental 100 ml", 2.40, 1.55, 0.15), ("Desodorante", 3.60, 2.40, 0.15),
                         ("Pañales 30 u", 11.90, 9.10, 0.15)],
    "Carnes": [("Pollo entero kg", 3.10, 2.45, 0), ("Carne de res kg", 6.80, 5.30, 0),
               ("Chuleta de cerdo kg", 5.60, 4.30, 0), ("Salchicha 500 g", 2.90, 2.00, 0.15)],
    "Frutas y verduras": [("Banano kg", 0.60, 0.35, 0), ("Papa kg", 0.80, 0.50, 0),
                          ("Tomate kg", 1.10, 0.70, 0), ("Cebolla kg", 1.00, 0.62, 0),
                          ("Manzana kg", 2.40, 1.65, 0)],
    "Panadería": [("Pan de agua 10 u", 1.20, 0.70, 0), ("Pan integral 500 g", 2.30, 1.50, 0.15),
                  ("Galletas surtidas", 1.90, 1.20, 0.15), ("Torta de chocolate", 12.50, 8.20, 0.15),
                  ("Empanadas 6 u", 3.00, 1.80, 0.15), ("Pan de yuca 6 u", 2.40, 1.40, 0.15)],
}
NOMBRES = ["Andrea", "Carlos", "Diana", "Esteban", "Fernanda", "Gabriel", "Isabel", "Jorge",
           "Karina", "Luis", "María", "Nelson", "Paola", "Ricardo", "Sofía", "Tomás"]
FORMAS_PAGO = ["Efectivo", "Tarjeta de débito", "Tarjeta de crédito", "Transferencia", "Crédito directo"]


def generar(n: int = 8000, semilla: int = SEMILLA) -> pd.DataFrame:
    rng = np.random.default_rng(semilla)
    productos = [(cat, *p) for cat, lista in CATALOGO.items() for p in lista]
    vendedores = {s[0]: [f"{NOMBRES[(i * 2 + j) % len(NOMBRES)]} {chr(65 + i)}." for j in range(2)]
                  for i, s in enumerate(SUCURSALES)}

    # fechas con estacionalidad
    dias = pd.date_range("2025-01-01", "2026-11-30", freq="D")
    peso = np.ones(len(dias))
    peso[dias.month == 12] *= 1.8
    peso[dias.dayofweek >= 5] *= 1.4
    peso[(dias.day == 15) | (dias.day >= 28) | (dias.day <= 2)] *= 1.3
    peso *= 1 + 0.10 * (dias.year == 2026)  # crecimiento interanual
    fechas = np.sort(rng.choice(dias, size=n, p=peso / peso.sum()))

    p_suc = np.array([s[4] for s in SUCURSALES]); p_suc /= p_suc.sum()
    popularidad = rng.gamma(2.0, 1.0, len(productos)); popularidad /= popularidad.sum()
    stock = {}  # (producto, bodega) -> saldo
    filas = []
    for i, fecha in enumerate(pd.to_datetime(fechas)):
        suc, canton, prov, bodega, _ = SUCURSALES[rng.choice(len(SUCURSALES), p=p_suc)]
        cat, prod, precio, costo, iva = productos[rng.choice(len(productos), p=popularidad)]
        tipo = "Empresa" if rng.random() < 0.15 else "Consumidor final"
        cantidad = int(rng.integers(5, 40) if tipo == "Empresa" else rng.choice([1, 1, 1, 2, 2, 3, 4, 6]))
        precio_v = round(precio * rng.uniform(0.97, 1.05) * (1.04 if fecha.year == 2026 else 1), 2)
        costo_v = round(costo * (1.04 if fecha.year == 2026 else 1), 2)
        bruto = cantidad * precio_v
        tiene_desc = rng.random() < (0.35 if tipo == "Empresa" else 0.12)
        descuento = round(bruto * rng.choice([0.05, 0.10, 0.15]), 2) if tiene_desc else 0.0
        importe = round(bruto - descuento, 2)

        clave = (prod, bodega)
        saldo = stock.get(clave, int(rng.integers(150, 400)))
        if saldo < 40:  # reposición
            saldo += int(rng.integers(200, 500))
        saldo = max(saldo - cantidad, 0)
        stock[clave] = saldo

        pago = rng.choice(FORMAS_PAGO, p=[0.08, 0.12, 0.15, 0.25, 0.40] if tipo == "Empresa"
                          else [0.45, 0.22, 0.18, 0.13, 0.02])
        filas.append({
            "id_venta": f"V{i + 1:06d}", "fecha": pd.Timestamp(fecha).date(), "provincia": prov,
            "canton": canton, "sucursal": suc, "bodega": bodega, "categoria": cat, "producto": prod,
            "cantidad": cantidad, "precio_unitario": precio_v, "costo_unitario": costo_v,
            "descuento": descuento, "importe": importe, "iva": round(importe * iva, 2),
            "forma_pago": pago, "tipo_cliente": tipo, "vendedor": rng.choice(vendedores[suc]),
            "stock_disponible": saldo, "devolucion": "Sí" if rng.random() < 0.02 else "No",
        })
    return pd.DataFrame(filas)


if __name__ == "__main__":
    df = generar()
    salida = RAIZ / "data/raw/ventas.csv"
    df.to_csv(salida, index=False, encoding="utf-8")
    print(f"{len(df)} filas -> {salida}")
    print(df.describe(include="all").T[["count", "unique", "top", "mean", "min", "max"]].to_string())
