# Ledgerly — Sistema de Gestión y Emisión de Facturas

Proyecto final de Bases de Datos (UCSP, 2026-II). API en **FastAPI** sobre **PostgreSQL 16**, con **SQL puro** (`psycopg2`, sin ORM) y un módulo híbrido relacional + NoSQL con **JSONB**.

## Estudiantes
1. Rodrigo Farid Diaz Cucalon
2. Alejandro Alfredo Salazar Guillén
3. Rony Oscar Choquecondo Luque

## Cómo ejecutarlo
Requisitos: Docker y Docker Compose.

```bash
docker compose up --build
```

- API y documentación interactiva: http://localhost:8000/docs
- PostgreSQL: `localhost:5432`, usuario `postgres`, contraseña `postgres`, base `appdb`.
- Al crear el volumen por primera vez, Postgres ejecuta `db/01_ddl.sql` (esquema) y `db/02_dml.sql` (datos) en ese orden.
- Para **reiniciar la base desde cero** (los scripts solo corren con el volumen vacío):

```bash
docker compose down -v && docker compose up --build
```

## Estructura
```
db/01_ddl.sql        Esquema: 15 tablas, PK, FK, UNIQUE, CHECK, índice GIN
db/02_dml.sql        Datos de ejemplo (INSERT) y ejemplos de UPDATE
app/main.py          Aplicación FastAPI y registro de rutas
app/db.py            Conexión a PostgreSQL (una por petición)
app/errores.py       Traduce errores de PostgreSQL (UNIQUE/CHECK/FK/NOT NULL) a HTTP
app/clientes.py      CRUD de clientes
app/productos.py     CRUD de productos y búsqueda por especificaciones (JSONB)
app/facturas.py      Emisión de facturas (transacción) y pagos
app/reportes.py      Reporte de ventas (GROUP BY / HAVING) y exportación CSV
docs/indices.md      Índices y comparación con EXPLAIN ANALYZE
docs/explain_indices.sql  Script que reproduce la comparación (no modifica la base)
```

## Tablas (15)
Catálogos: `tipo_documento`, `rol`, `sucursal`, `categoria`, `proveedor`, `estado_factura`, `metodo_pago`.
Entidades: `cliente`, `empleado`, `producto`.
Movimiento: `inventario` (PK compuesta producto + sucursal), `factura`, `detalle_factura` (PK compuesta factura + producto), `pago`, `nota_credito`.

## Endpoints principales
| Método y ruta | Qué hace |
|---|---|
| `GET/POST /clientes`, `GET/PUT/DELETE /clientes/{documento}` | CRUD de clientes (JOIN con `tipo_documento`) |
| `GET/POST /productos`, `GET/PUT/DELETE /productos/{codigo}` | CRUD de productos (JOIN con categoría, proveedor e inventario) |
| `GET /productos/buscar?filtro={"organico": true}` | Búsqueda JSONB por contención (`@>`) |
| `GET /productos/buscar?clave=ram_gb` | Búsqueda JSONB por existencia de clave (`?`) |
| `POST /facturas`, `GET /facturas`, `GET /facturas/{id}` | Emisión (transacción) y consulta |
| `POST /facturas/{id}/pagos` | Registra un pago y actualiza el estado de la factura |
| `GET /reportes/ventas?monto_minimo=1000&formato=csv` | Reporte con `GROUP BY` / `HAVING`, en JSON o CSV |

Las reglas de datos (`CHECK`, `UNIQUE`, `FOREIGN KEY`, `NOT NULL`) las aplica la base de datos. La API responde **409** (UNIQUE / FK) o **422** (CHECK / NOT NULL) indicando el nombre de la restricción.

## Transacción de emisión de factura (ACID)
`POST /facturas` ejecuta en una sola transacción: calcula el correlativo (con `pg_advisory_xact_lock` para que no se repita), inserta la cabecera, y por cada producto descuenta el inventario con un `UPDATE ... WHERE cantidad_disponible >= cantidad` y guarda el detalle con el precio vigente (`precio_aplicado`). Si algo falla (stock insuficiente, cliente inexistente, producto inactivo), se hace `ROLLBACK` y no queda nada a medias.

## Módulo híbrido (relacional + JSONB)
- **Tabla afectada:** `producto`, con la columna `especificaciones JSONB` y el índice `idx_producto_especificaciones` (GIN).
- **Por qué:** cada categoría de producto tiene atributos distintos (laptop: RAM y procesador; quinua: peso y origen). Con columnas fijas habría muchas en NULL, y un modelo EAV exigiría varios JOIN por consulta. JSONB guarda esos atributos en la misma fila y se consulta con `@>`, `?` y `->>`.
- **Qué se queda relacional:** cliente, factura, detalle, pago e inventario. Son datos de estructura fija que necesitan claves foráneas, `CHECK` y consistencia transaccional.

## Reporte de ventas
Ventas por producto y categoría: une `detalle_factura`, `factura`, `producto` y `categoria`, agrupa con `GROUP BY` y filtra grupos con `HAVING SUM(cantidad * precio_aplicado) >= monto_minimo`. Excluye facturas anuladas. Con `formato=csv` descarga `reporte_ventas.csv` (UTF-8 con BOM, abre bien en Excel).

## Índices y EXPLAIN
Ver [docs/indices.md](docs/indices.md): índices B-tree en `factura` (cliente y fecha) y GIN en `producto.especificaciones`, con la comparación `EXPLAIN ANALYZE` antes y después.
