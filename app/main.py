from fastapi import Depends, FastAPI

from app import clientes, facturas, productos, reportes
from app.db import get_conn
from app.errores import registrar_manejadores

app = FastAPI(title="Ledgerly")
registrar_manejadores(app)
app.include_router(clientes.router)
app.include_router(productos.router)
app.include_router(facturas.router)
app.include_router(reportes.router)


@app.get("/")
def root():
    return {"status": "ok"}


@app.get("/health/postgres")
def health_postgres(conn=Depends(get_conn)):
    with conn, conn.cursor() as cur:
        cur.execute("SELECT version() AS version;")
        return cur.fetchone()
