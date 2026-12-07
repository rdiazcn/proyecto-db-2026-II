from fastapi import APIRouter, Depends, HTTPException

from app.db import get_conn

router = APIRouter(prefix="/facturas", tags=["facturas"])


def leer_factura(cur, id_factura: int):
    """factura + cliente + estado + empleado + sucursal, con detalle y totales."""
    cur.execute(
        """
        SELECT f.id_factura, f.serie, f.correlativo, f.fecha_emision, f.observacion,
               c.numero_documento, c.nombre_razon_social AS cliente,
               e.nombre AS estado, em.nombre AS empleado, s.nombre AS sucursal,
               COALESCE((SELECT SUM(d.cantidad * d.precio_aplicado)
                         FROM detalle_factura d WHERE d.id_factura = f.id_factura), 0) AS total,
               COALESCE((SELECT SUM(p.monto) FROM pago p WHERE p.id_factura = f.id_factura), 0) AS pagado
        FROM factura f
        JOIN cliente c         ON c.numero_documento = f.numero_documento
        JOIN estado_factura e  ON e.codigo_estado = f.codigo_estado
        JOIN empleado em       ON em.codigo_empleado = f.codigo_empleado
        JOIN sucursal s        ON s.codigo_sucursal = f.codigo_sucursal
        WHERE f.id_factura = %s
        """,
        (id_factura,),
    )
    factura = cur.fetchone()
    if factura is None:
        raise HTTPException(404, "Factura no encontrada")
    factura["saldo"] = factura["total"] - factura["pagado"]
    cur.execute(
        """SELECT d.codigo_producto, p.descripcion, d.cantidad, d.precio_aplicado,
                  d.cantidad * d.precio_aplicado AS subtotal
           FROM detalle_factura d JOIN producto p ON p.codigo = d.codigo_producto
           WHERE d.id_factura = %s ORDER BY d.codigo_producto""",
        (id_factura,),
    )
    factura["items"] = cur.fetchall()
    return factura


@router.get("")
def listar(conn=Depends(get_conn)):
    with conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT f.id_factura, f.serie || '-' || LPAD(f.correlativo::text, 6, '0') AS numero,
                   f.fecha_emision, c.nombre_razon_social AS cliente, e.nombre AS estado,
                   COALESCE(SUM(d.cantidad * d.precio_aplicado), 0) AS total
            FROM factura f
            JOIN cliente c        ON c.numero_documento = f.numero_documento
            JOIN estado_factura e ON e.codigo_estado = f.codigo_estado
            LEFT JOIN detalle_factura d ON d.id_factura = f.id_factura
            GROUP BY f.id_factura, c.nombre_razon_social, e.nombre
            ORDER BY f.id_factura
            """
        )
        return cur.fetchall()


@router.get("/{id_factura}")
def obtener(id_factura: int, conn=Depends(get_conn)):
    with conn, conn.cursor() as cur:
        return leer_factura(cur, id_factura)
