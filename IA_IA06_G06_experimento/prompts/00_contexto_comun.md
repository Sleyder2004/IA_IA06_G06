# Contexto común que se pega en los tres prompts

## Modelo semántico del dataset de ventas

| columna | rol semántico | agregación válida | descripción |
|---|---|---|---|
| id_venta | Identificador | Conteo (distintos) | Identificador único de cada línea de venta |
| fecha | Dimensión temporal | Agrupar por día, mes, año | Fecha de la venta (día → mes → trimestre → año) |
| provincia | Dimensión | Agrupar, filtrar | Provincia del Ecuador donde está la sucursal |
| canton | Dimensión | Agrupar, filtrar | Cantón donde está la sucursal |
| sucursal | Dimensión | Agrupar, filtrar | Local o tienda donde se vendió |
| bodega | Dimensión | Agrupar, filtrar | Bodega o almacén que despachó el producto |
| categoria | Dimensión | Agrupar, filtrar | Categoría del producto |
| producto | Dimensión | Agrupar, filtrar, ranking | Producto vendido |
| cantidad | Medida | Suma, promedio | Unidades vendidas en la línea |
| precio_unitario | Medida | Promedio, mín., máx. | Precio de venta de una unidad, sin IVA (USD) |
| costo_unitario | Medida | Promedio, mín., máx. | Costo de una unidad para el negocio (USD) |
| descuento | Medida | Suma, promedio | Descuento aplicado a la línea (USD) |
| importe | Medida | Suma, promedio | Total de la línea sin IVA (USD) |
| iva | Medida | Suma | IVA cobrado en la línea (USD) |
| forma_pago | Dimensión | Agrupar, filtrar | Medio de pago del cliente |
| tipo_cliente | Dimensión | Agrupar, filtrar | Consumidor final o empresa |
| vendedor | Dimensión | Agrupar, ranking | Persona que registró la venta |
| stock_disponible | Medida (saldo) | Último valor, mínimo | Unidades que quedan en bodega después de la venta |
| devolucion | Dimensión | Conteo, % del total | Indica si la línea fue devuelta (Sí/No) |

## Formato común (vocabulario cerrado)

- **medida**: importe, cantidad, num_ventas, ticket_promedio, precio_unitario, costo_unitario, costo_total, ganancia, margen, descuento, iva, stock_disponible, rotacion, devoluciones, fuera_del_modelo
- **agregacion**: suma, promedio, conteo, máximo, mínimo, último valor, porcentaje, ninguna
- **dimension**: ninguna, fecha, provincia, canton, sucursal, bodega, categoria, producto, forma_pago, tipo_cliente, vendedor
- **filtro**: «columna=valor» o «ninguno»
- **periodo**: día, semana, mes, trimestre, semestre, año, comparación entre periodos, rango de fechas, sin periodo

Salida: CSV con encabezado `pregunta,medida,agregacion,dimension,filtro,periodo`, una pregunta por fila, sin texto adicional.
