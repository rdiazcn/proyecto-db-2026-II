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

