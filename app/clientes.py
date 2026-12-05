from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from app.db import get_conn

router = APIRouter(prefix="/clientes", tags=["clientes"])


# Sin validaciones de valores aquí: los CHECK/UNIQUE/FK los aplica la base de datos.
class ClienteIn(BaseModel):
    numero_documento: str
    codigo_tipo_documento: str
    nombre_razon_social: str
    direccion: str
    correo: str
    telefono: Optional[str] = None
    estado: str = "Activo"


class ClienteUpdate(BaseModel):
    nombre_razon_social: str
    direccion: str
    correo: str
    telefono: Optional[str] = None
    estado: str


SELECT_CLIENTE = """
    SELECT c.numero_documento, c.codigo_tipo_documento, t.descripcion AS tipo_documento,
           c.nombre_razon_social, c.direccion, c.correo, c.telefono, c.estado
    FROM cliente c
    JOIN tipo_documento t ON t.codigo = c.codigo_tipo_documento
"""


@router.get("")
def listar(estado: Optional[str] = None, conn=Depends(get_conn)):
    with conn, conn.cursor() as cur:
        cur.execute(
            SELECT_CLIENTE + " WHERE (%s::text IS NULL OR c.estado = %s) ORDER BY c.nombre_razon_social",
            (estado, estado),
        )
        return cur.fetchall()


@router.get("/{numero_documento}")
def obtener(numero_documento: str, conn=Depends(get_conn)):
    with conn, conn.cursor() as cur:
        cur.execute(SELECT_CLIENTE + " WHERE c.numero_documento = %s", (numero_documento,))
        fila = cur.fetchone()
    if fila is None:
        raise HTTPException(404, "Cliente no encontrado")
    return fila
