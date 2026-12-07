import csv
import io
from datetime import date
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from app.db import get_conn

router = APIRouter(prefix="/reportes", tags=["reportes"])

ESTADO_ANULADA = 3

# 4 tablas (detalle_factura, factura, producto, categoria) + GROUP BY + HAVING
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
    HAVING SUM(d.cantidad * d.precio_aplicado) >= %(monto_minimo)s
    ORDER BY monto_total DESC, p.codigo
"""


def consultar_ventas(conn, desde, hasta, monto_minimo):
    with conn, conn.cursor() as cur:
        cur.execute(
            SQL_VENTAS,
            {"anulada": ESTADO_ANULADA, "desde": desde, "hasta": hasta, "monto_minimo": monto_minimo},
        )
        return cur.fetchall()


@router.get("/ventas")
def ventas(
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    monto_minimo: Decimal = Decimal("0"),
    formato: str = Query("json", pattern="^(json|csv)$"),
    conn=Depends(get_conn),
):
    """Ventas por producto y categoría. HAVING deja solo los que suman al menos monto_minimo.

    formato=csv descarga el reporte como archivo (UTF-8 con BOM para que Excel respete las tildes).
    """
    filas = consultar_ventas(conn, desde, hasta, monto_minimo)
    if formato == "json":
        return filas

    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(["categoria", "codigo_producto", "producto", "facturas", "unidades", "monto_total"])
    for f in filas:
        escritor.writerow([f["categoria"], f["codigo_producto"], f["producto"],
                           f["facturas"], f["unidades"], f["monto_total"]])
    return Response(
        content="\ufeff" + salida.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="reporte_ventas.csv"'},
    )
