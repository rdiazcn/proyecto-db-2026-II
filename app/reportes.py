from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends

from app.db import get_conn

router = APIRouter(prefix="/reportes", tags=["reportes"])

ESTADO_ANULADA = 3

# 4 tablas (detalle_factura, factura, producto, categoria) + GROUP BY
SQL_VENTAS = """
    SELECT c.nombre                                  AS categoria,
           p.codigo                                  AS codigo_producto,
           p.descripcion                             AS producto,
           COUNT(DISTINCT f.id_factura)              AS facturas,
           SUM(d.cantidad)                           AS unidades,
           SUM(d.cantidad * d.precio_aplicado)       AS monto_total
    FROM detalle_factura d
    JOIN factura   f ON f.id_factura       = d.id_factura
    JOIN producto  p ON p.codigo           = d.codigo_producto
    JOIN categoria c ON c.codigo_categoria = p.codigo_categoria
    WHERE f.codigo_estado <> %(anulada)s
      AND (%(desde)s::date IS NULL OR f.fecha_emision >= %(desde)s)
      AND (%(hasta)s::date IS NULL OR f.fecha_emision <= %(hasta)s)
    GROUP BY c.nombre, p.codigo, p.descripcion
    ORDER BY monto_total DESC, p.codigo
"""


def consultar_ventas(conn, desde, hasta):
    with conn, conn.cursor() as cur:
        cur.execute(SQL_VENTAS, {"anulada": ESTADO_ANULADA, "desde": desde, "hasta": hasta})
        return cur.fetchall()


@router.get("/ventas")
def ventas(desde: Optional[date] = None, hasta: Optional[date] = None, conn=Depends(get_conn)):
    """Ventas por producto y categoría, opcionalmente entre dos fechas de emisión."""
    return consultar_ventas(conn, desde, hasta)
