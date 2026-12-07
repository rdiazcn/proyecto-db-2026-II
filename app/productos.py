import json
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from psycopg2.extras import Json
from pydantic import BaseModel

from app.db import get_conn

router = APIRouter(prefix="/productos", tags=["productos"])


# Sin validaciones de valores aquí: los CHECK/UNIQUE/FK los aplica la base de datos.
class ProductoIn(BaseModel):
    codigo: str
    codigo_categoria: int
    ruc_proveedor: Optional[str] = None
    descripcion: str
    tipo: str
    precio_unitario: Decimal
    estado: str = "Activo"
    especificaciones: dict = {}


class ProductoUpdate(BaseModel):
    codigo_categoria: int
    ruc_proveedor: Optional[str] = None
    descripcion: str
    tipo: str
    precio_unitario: Decimal
    estado: str
    especificaciones: dict = {}


# producto + categoria + proveedor + inventario (stock sumado de todas las sucursales)
SELECT_PRODUCTO = """
    SELECT p.codigo, p.descripcion, p.tipo, p.precio_unitario, p.estado, p.especificaciones,
           p.codigo_categoria, c.nombre AS categoria,
           p.ruc_proveedor, pr.razon_social AS proveedor,
           COALESCE(SUM(i.cantidad_disponible), 0) AS stock_total
    FROM producto p
    JOIN categoria c        ON c.codigo_categoria = p.codigo_categoria
    LEFT JOIN proveedor pr  ON pr.ruc = p.ruc_proveedor
    LEFT JOIN inventario i  ON i.codigo_producto = p.codigo
"""
GROUP_PRODUCTO = " GROUP BY p.codigo, c.nombre, pr.razon_social "


@router.get("")
def listar(categoria: Optional[int] = None, conn=Depends(get_conn)):
    with conn, conn.cursor() as cur:
        cur.execute(
            SELECT_PRODUCTO + " WHERE (%s::int IS NULL OR p.codigo_categoria = %s)"
            + GROUP_PRODUCTO + " ORDER BY p.codigo",
            (categoria, categoria),
        )
        return cur.fetchall()


@router.get("/buscar")
def buscar(filtro: Optional[str] = None, clave: Optional[str] = None, conn=Depends(get_conn)):
    """Búsqueda en el módulo híbrido.

    filtro: JSON de contención, ej. {"organico": true}  ->  especificaciones @> filtro (usa el índice GIN)
    clave:  existencia de una clave, ej. ram_gb        ->  especificaciones ? clave
    """
    try:
        filtro_json = json.loads(filtro) if filtro else None
    except json.JSONDecodeError:
        raise HTTPException(422, "filtro debe ser JSON válido, ej. {\"ram_gb\": 8}")
    with conn, conn.cursor() as cur:
        cur.execute(
            SELECT_PRODUCTO
            + " WHERE (%s::jsonb IS NULL OR p.especificaciones @> %s::jsonb)"
            + "   AND (%s::text IS NULL OR p.especificaciones ? %s)"
            + GROUP_PRODUCTO + " ORDER BY p.codigo",
            (json.dumps(filtro_json) if filtro_json is not None else None,
             json.dumps(filtro_json) if filtro_json is not None else None,
             clave, clave),
        )
        return cur.fetchall()


@router.get("/{codigo}")
def obtener(codigo: str, conn=Depends(get_conn)):
    with conn, conn.cursor() as cur:
        cur.execute(SELECT_PRODUCTO + " WHERE p.codigo = %s" + GROUP_PRODUCTO, (codigo,))
        fila = cur.fetchone()
    if fila is None:
        raise HTTPException(404, "Producto no encontrado")
    return fila


@router.post("", status_code=201)
def crear(p: ProductoIn, conn=Depends(get_conn)):
    with conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO producto (codigo, codigo_categoria, ruc_proveedor, descripcion, tipo,
                                     precio_unitario, estado, especificaciones)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
            (p.codigo, p.codigo_categoria, p.ruc_proveedor, p.descripcion, p.tipo,
             p.precio_unitario, p.estado, Json(p.especificaciones)),
        )
    return obtener(p.codigo, conn)


@router.put("/{codigo}")
def actualizar(codigo: str, p: ProductoUpdate, conn=Depends(get_conn)):
    with conn, conn.cursor() as cur:
        cur.execute(
            """UPDATE producto
               SET codigo_categoria = %s, ruc_proveedor = %s, descripcion = %s, tipo = %s,
                   precio_unitario = %s, estado = %s, especificaciones = %s
               WHERE codigo = %s""",
            (p.codigo_categoria, p.ruc_proveedor, p.descripcion, p.tipo,
             p.precio_unitario, p.estado, Json(p.especificaciones), codigo),
        )
        if cur.rowcount == 0:
            raise HTTPException(404, "Producto no encontrado")
    return obtener(codigo, conn)


@router.delete("/{codigo}", status_code=204)
def eliminar(codigo: str, conn=Depends(get_conn)):
    with conn, conn.cursor() as cur:
        cur.execute("DELETE FROM producto WHERE codigo = %s", (codigo,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Producto no encontrado")
    return Response(status_code=204)
