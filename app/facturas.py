from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.db import get_conn

router = APIRouter(prefix="/facturas", tags=["facturas"])

ESTADO_PENDIENTE = 1
ESTADO_PAGADA = 2
ESTADO_ANULADA = 3
ESTADO_PARCIAL = 5


class ItemIn(BaseModel):
    codigo_producto: str
    cantidad: int = Field(gt=0)


class PagoIn(BaseModel):
    monto: Decimal = Field(gt=0)
    codigo_metodo: int
    referencia: Optional[str] = None


class FacturaIn(BaseModel):
    serie: str = "F001"
    numero_documento: str
    codigo_empleado: int
    codigo_sucursal: int
    observacion: Optional[str] = None
    items: List[ItemIn] = Field(min_length=1)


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


@router.post("", status_code=201)
def emitir(f: FacturaIn, conn=Depends(get_conn)):
    """Emite una factura en UNA transacción: cabecera + detalle + descuento de inventario.

    Si cualquier paso falla (stock insuficiente, cliente inexistente, CHECK...) se hace
    ROLLBACK y no queda nada a medias (atomicidad).
    """
    # Un mismo producto repetido en la lista se junta en una sola línea.
    cantidades: dict = {}
    for item in f.items:
        cantidades[item.codigo_producto] = cantidades.get(item.codigo_producto, 0) + item.cantidad

    with conn, conn.cursor() as cur:
        # Correlativo sin huecos ni duplicados aunque haya emisiones simultáneas.
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f.serie,))
        cur.execute("SELECT COALESCE(MAX(correlativo), 0) + 1 AS n FROM factura WHERE serie = %s", (f.serie,))
        correlativo = cur.fetchone()["n"]

        cur.execute(
            """INSERT INTO factura (serie, correlativo, observacion, numero_documento,
                                    codigo_empleado, codigo_sucursal, codigo_estado)
               VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id_factura""",
            (f.serie, correlativo, f.observacion, f.numero_documento,
             f.codigo_empleado, f.codigo_sucursal, ESTADO_PENDIENTE),
        )
        id_factura = cur.fetchone()["id_factura"]

        # Orden fijo por código: evita deadlocks entre dos facturas simultáneas.
        for codigo in sorted(cantidades):
            cantidad = cantidades[codigo]
            cur.execute("SELECT precio_unitario, estado FROM producto WHERE codigo = %s", (codigo,))
            producto = cur.fetchone()
            if producto is None:
                raise HTTPException(404, f"Producto {codigo} no existe")
            if producto["estado"] != "Activo":
                raise HTTPException(422, f"Producto {codigo} está inactivo")

            # El UPDATE condicionado es atómico: descuenta solo si alcanza el stock.
            cur.execute(
                """UPDATE inventario SET cantidad_disponible = cantidad_disponible - %s
                   WHERE codigo_producto = %s AND codigo_sucursal = %s AND cantidad_disponible >= %s""",
                (cantidad, codigo, f.codigo_sucursal, cantidad),
            )
            if cur.rowcount == 0:
                raise HTTPException(409, f"Stock insuficiente de {codigo} en la sucursal {f.codigo_sucursal}")

            # El precio queda congelado en la factura (precio_aplicado).
            cur.execute(
                """INSERT INTO detalle_factura (id_factura, codigo_producto, cantidad, precio_aplicado)
                   VALUES (%s, %s, %s, %s)""",
                (id_factura, codigo, cantidad, producto["precio_unitario"]),
            )
        return leer_factura(cur, id_factura)


@router.post("/{id_factura}/pagos", status_code=201)
def pagar(id_factura: int, pago: PagoIn, conn=Depends(get_conn)):
    """Registra un pago y actualiza el estado de la factura (Pagada / Parcialmente pagada).

    FOR UPDATE bloquea la factura: dos pagos simultáneos se hacen en fila y no se pasan del saldo.
    """
    with conn, conn.cursor() as cur:
        cur.execute("SELECT codigo_estado FROM factura WHERE id_factura = %s FOR UPDATE", (id_factura,))
        fila = cur.fetchone()
        if fila is None:
            raise HTTPException(404, "Factura no encontrada")
        if fila["codigo_estado"] == ESTADO_ANULADA:
            raise HTTPException(409, "No se puede pagar una factura anulada")

        actual = leer_factura(cur, id_factura)
        if pago.monto > actual["saldo"]:
            raise HTTPException(409, f"El pago excede el saldo pendiente ({actual['saldo']})")

        # numero_pago correlativo (PAG-0001, PAG-0002...) protegido con un lock.
        cur.execute("SELECT pg_advisory_xact_lock(hashtext('pago'))")
        cur.execute(
            """SELECT 'PAG-' || LPAD((COALESCE(MAX(SUBSTRING(numero_pago FROM 5)::int), 0) + 1)::text, 4, '0') AS numero
               FROM pago WHERE numero_pago ~ '^PAG-[0-9]+$'"""
        )
        numero_pago = cur.fetchone()["numero"]
        cur.execute(
            """INSERT INTO pago (numero_pago, monto, referencia, id_factura, codigo_metodo)
               VALUES (%s, %s, %s, %s, %s)""",
            (numero_pago, pago.monto, pago.referencia, id_factura, pago.codigo_metodo),
        )

        nuevo_estado = ESTADO_PAGADA if pago.monto == actual["saldo"] else ESTADO_PARCIAL
        cur.execute("UPDATE factura SET codigo_estado = %s WHERE id_factura = %s", (nuevo_estado, id_factura))
        resultado = leer_factura(cur, id_factura)
        resultado["numero_pago"] = numero_pago
        return resultado
