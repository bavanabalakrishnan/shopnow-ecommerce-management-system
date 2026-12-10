"""
db/connection.py — MySQL connection pool (mysql.connector).
"""
from contextlib import contextmanager

import mysql.connector
from mysql.connector import pooling

import config

_pool = None


def init_db_pool():
    global _pool
    _pool = pooling.MySQLConnectionPool(
        pool_name="ecommerce_pool",
        pool_size=max(1, config.POOL_MAX),
        pool_reset_session=True,
        host=config.DB_HOST,
        port=config.DB_PORT,
        database=config.DB_NAME,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        charset="utf8mb4",
        collation="utf8mb4_unicode_ci",
    )
    print(f"[DB] MySQL pool created -> {config.DB_USER}@{config.DB_HOST}:{config.DB_PORT}/{config.DB_NAME}", flush=True)


@contextmanager
def get_connection():
    global _pool
    if _pool is None:
        init_db_pool()
    conn = _pool.get_connection()
    try:
        yield conn
    finally:
        conn.close()


def close_db_pool():
    # mysql.connector pools do not expose close-all; clear reference so next init builds fresh
    global _pool
    _pool = None
    print("[DB] Pool reference cleared (connections released on close).", flush=True)
