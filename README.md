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

