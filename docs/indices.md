# Índices y EXPLAIN ANALYZE

## Índices del proyecto
| Índice | Tabla / columna | Tipo | Para qué sirve |
|---|---|---|---|
| `idx_factura_cliente` | `factura (numero_documento)` | B-tree | Buscar las facturas de un cliente. PostgreSQL no crea índice automático en las claves foráneas, solo en las PK y UNIQUE. |
| `idx_factura_fecha` | `factura (fecha_emision)` | B-tree | Reportes por rango de fechas (`desde` / `hasta` en `/reportes/ventas`). |
| `idx_producto_especificaciones` | `producto (especificaciones)` | GIN | Búsquedas JSONB con `@>` y `?` (`/productos/buscar`). |

Las claves primarias y los `UNIQUE` ya crean su propio índice (por ejemplo `pk_cliente`, `uk_factura_numero`).

## Cómo reproducir la comparación
```bash
docker compose exec -T postgres psql -U postgres -d appdb < docs/explain_indices.sql
```
El script carga datos de volumen (60 000 facturas, 120 000 detalles, 30 000 productos) dentro de una transacción, mide cada consulta sin índice y con índice, y termina con `ROLLBACK`, así que **no modifica la base**.

## Resultado de ejemplo
Medido en PostgreSQL 16 con los datos de volumen del script. Los tiempos cambian según la máquina; lo importante es el plan.

| Consulta | Sin índice | Con índice |
|---|---|---|
| A) Facturas de un cliente (30 filas) | `Seq Scan`, lee 60 000 filas — ~5.4 ms | `Bitmap Index Scan` en `idx_factura_cliente` — ~0.08 ms |
| B) Facturas de una semana (574 filas) | `Seq Scan` — ~4.1 ms | `Bitmap Index Scan` en `idx_factura_fecha` — ~0.19 ms |
| C) Productos con `{"edicion_limitada": true}` (30 filas) | `Seq Scan`, descarta 29 975 filas — ~5.8 ms | `Bitmap Index Scan` en el índice GIN — ~0.07 ms |

## Cómo leer el EXPLAIN
- **Seq Scan:** recorre toda la tabla y descarta lo que no cumple (`Rows Removed by Filter`).
- **Bitmap Index Scan + Bitmap Heap Scan:** usa el índice para saber qué bloques leer y luego lee solo esos. PostgreSQL elige esta variante cuando la consulta devuelve unas decenas o cientos de filas; con una sola fila elegiría `Index Scan`.
- Con las 4 facturas de la base original PostgreSQL seguiría usando `Seq Scan` aunque exista el índice, porque leer una tabla tan pequeña cuesta menos que consultar el índice. Por eso la demostración usa datos de volumen.
