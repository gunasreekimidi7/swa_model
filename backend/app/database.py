from contextlib import contextmanager
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from .config import get_settings

_pool = None

def pool():
    global _pool
    if _pool is None:
        url = get_settings().database_url
        if not url:
            raise RuntimeError("DATABASE_URL is not configured.")
        _pool = ConnectionPool(url, min_size=1, max_size=8, open=True, kwargs={"autocommit": False, "row_factory": dict_row})
    return _pool

@contextmanager
def connection():
    with pool().connection() as conn:
        yield conn

def close_pool():
    global _pool
    if _pool:
        _pool.close()
        _pool = None
