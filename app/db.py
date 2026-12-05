"""SQLite 访问层：连接管理 + 显式事务。

所有写业务都必须通过 tx() 进入显式事务（BEGIN IMMEDIATE），
保证“库存扣减 + 借阅流水 + 审计日志”这类多步操作要么全成、要么全回滚。
"""
import sqlite3
from contextlib import contextmanager

from flask import current_app, g


def get_db():
    if "db" not in g:
        path = current_app.config["DB_PATH"]
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path), isolation_level=None, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        g.db = conn
    return g.db


def close_db(exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@contextmanager
def tx():
    """显式事务。BEGIN IMMEDIATE 先取写锁，避免并发下超借。"""
    conn = get_db()
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except Exception:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def query_all(sql, params=()):
    return get_db().execute(sql, params).fetchall()


def query_one(sql, params=()):
    return get_db().execute(sql, params).fetchone()


def execute(sql, params=()):
    return get_db().execute(sql, params)


def init_app(app):
    app.teardown_appcontext(close_db)
