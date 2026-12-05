import os

import psycopg2
from psycopg2.extras import RealDictCursor

POSTGRES_URL = os.environ["POSTGRES_URL"]


def get_conn():
    """Dependencia de FastAPI: una conexión por petición, siempre cerrada al terminar.

    Los endpoints usan `with conn:` para delimitar la transacción
    (COMMIT si todo sale bien, ROLLBACK si se lanza una excepción).
    """
    conn = psycopg2.connect(POSTGRES_URL, cursor_factory=RealDictCursor)
    try:
        yield conn
    finally:
        conn.close()
