import logging
import os

from psycopg2 import connect

logger = logging.getLogger(__name__)

def get_db_creds():
    return {
        'database': os.getenv('DB_NAME'),
        'host': os.getenv('DB_HOST'),
        'port': os.getenv('DB_PORT'),
        'user': os.getenv('DB_USER'),
        'password': os.getenv('DB_PASSWORD'),
    }

def get_connection():
    return connect(**get_db_creds())

def db_func(func):
    def wrapper(*args, **kwargs):
        logger.debug(f"Executing DB function: {func.__qualname__}")
        conn = get_connection()
        cursor = conn.cursor()
        try:
            result = func(*args, **kwargs, cursor=cursor)
            conn.commit()
            return result
        except Exception as e:
            conn.rollback()
            logger.error("Error in DB function:", exc_info=True)
            raise e
        finally:
            cursor.close()
            conn.close()
    return wrapper