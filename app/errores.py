"""Traduce los errores de PostgreSQL a respuestas HTTP claras.

Las reglas (CHECK, UNIQUE, FK, NOT NULL) las hace cumplir la base de datos;
la API solo informa cuál restricción falló.
"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from psycopg2 import errors


def _respuesta(status: int, tipo: str, exc) -> JSONResponse:
    diag = exc.diag
    return JSONResponse(
        status_code=status,
        content={
            "error": tipo,
            "restriccion": diag.constraint_name,
            "tabla": diag.table_name,
            "detalle": diag.message_detail or diag.message_primary,
        },
    )


def registrar_manejadores(app: FastAPI) -> None:
    @app.exception_handler(errors.UniqueViolation)
    async def _unique(_: Request, exc):
        return _respuesta(409, "UNIQUE: el registro ya existe", exc)

    @app.exception_handler(errors.ForeignKeyViolation)
    async def _fk(_: Request, exc):
        return _respuesta(409, "FOREIGN KEY: referencia inexistente o en uso", exc)

    @app.exception_handler(errors.CheckViolation)
    async def _check(_: Request, exc):
        return _respuesta(422, "CHECK: valor no permitido", exc)

    @app.exception_handler(errors.NotNullViolation)
    async def _notnull(_: Request, exc):
        return _respuesta(422, "NOT NULL: falta un dato obligatorio", exc)
