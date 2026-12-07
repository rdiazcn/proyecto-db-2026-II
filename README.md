# Ledgerly — Sistema de Gestión y Emisión de Facturas

Proyecto final de Bases de Datos (UCSP, 2026-II). API en **FastAPI** sobre **PostgreSQL 16**, con **SQL puro** (`psycopg2`, sin ORM) y un módulo híbrido relacional + NoSQL con **JSONB**.

## Estudiantes
1. Rodrigo Farid Diaz Cucalon
2. Alejandro Alfredo Salazar Guillén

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
```

## Tablas (15)
Catálogos: `tipo_documento`, `rol`, `sucursal`, `categoria`, `proveedor`, `estado_factura`, `metodo_pago`.
Entidades: `cliente`, `empleado`, `producto`.
Movimiento: `inventario` (PK compuesta producto + sucursal), `factura`, `detalle_factura` (PK compuesta factura + producto), `pago`, `nota_credito`.

