import logging
import os

from psycopg_pool import ConnectionPool

logger = logging.getLogger(__name__)

def get_db_creds():
    return {
        'dbname': os.getenv('DB_NAME'),
        'host': os.getenv('DB_HOST'),
        'port': os.getenv('DB_PORT'),
        'user': os.getenv('DB_USER'),
        'password': os.getenv('DB_PASSWORD'),
    }

pool: ConnectionPool | None = None

def open_pool():
    global pool
    pool = ConnectionPool(
        kwargs=get_db_creds(), min_size=1, max_size=4, open=True
    )

def get_connection():
    global pool
    if pool is None:
        open_pool()
    assert pool is not None
    with pool.connection() as conn:
        yield conn
