"""
Centralized Raw SQL Database Access Layer
BBF 302E Database Systems - Strictly No ORM Allowed

Every database interaction executes a raw, parameterized SQL statement
against MySQL 8.0 through a mysql.connector connection pool.
There is no fallback database: if MySQL is unreachable the request fails
with a ConnectionError and the app shows the "database required" page.
"""

from mysql.connector import Error, pooling
from flask import g
from config import Config

_pool = None


def _get_pool():
    """Creates the MySQL connection pool on first use and verifies it can connect."""
    global _pool
    if _pool is None:
        try:
            pool = pooling.MySQLConnectionPool(
                pool_name=Config.DB_POOL_NAME,
                pool_size=Config.DB_POOL_SIZE,
                pool_reset_session=True,
                host=Config.DB_HOST,
                port=Config.DB_PORT,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD,
                database=Config.DB_NAME,
                charset='utf8mb4',
                collation='utf8mb4_unicode_ci'
            )
            pool.get_connection().close()
        except Error as err:
            # The pool is not cached, so the next request retries once MySQL is up.
            raise ConnectionError(
                f"Can't connect to MySQL at {Config.DB_HOST}:{Config.DB_PORT} "
                f"(database '{Config.DB_NAME}'): {err}"
            ) from err
        _pool = pool
        print(f"[DATABASE] Connected to MySQL at {Config.DB_HOST}:{Config.DB_PORT} ({Config.DB_NAME})")
    return _pool


def get_db():
    """Returns the pooled MySQL connection bound to the current Flask app context."""
    if 'db' not in g:
        g.db = _get_pool().get_connection()
        # Kept for routes that still branch on the old demo mode; always MySQL now.
        g.db_mode = 'MYSQL'
    return g.db


def close_db(e=None):
    """Returns the request's connection to the pool."""
    db = g.pop('db', None)
    if db is not None and db.is_connected():
        db.close()


def execute_query(sql, params=None, commit=True):
    """Executes a raw SQL statement (INSERT, UPDATE, DELETE).

    Returns (lastrowid, rowcount). Pass commit=False to keep the statement
    inside a larger transaction that the caller commits or rolls back.
    """
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, params or ())
        if commit:
            conn.commit()
        return cursor.lastrowid, cursor.rowcount
    except Error:
        conn.rollback()
        raise
    finally:
        cursor.close()


def fetch_one(sql, params=None):
    """Executes a raw SQL SELECT query and returns a single row dictionary (or None)."""
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(sql, params or ())
        return cursor.fetchone()
    finally:
        cursor.close()


def fetch_all(sql, params=None):
    """Executes a raw SQL SELECT query and returns all matching rows as dictionaries."""
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(sql, params or ())
        return cursor.fetchall()
    finally:
        cursor.close()


def init_app(app):
    """Registers the teardown handler with the Flask app."""
    app.teardown_appcontext(close_db)
