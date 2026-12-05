"""Acceso a datos SQL Server para Biblioteca 26."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Sequence

import pyodbc

from config import load_config


class DatabaseError(Exception):
    pass


def format_error(exc: BaseException) -> str:
    text = str(exc)
    if isinstance(exc, pyodbc.Error) and len(exc.args) > 1:
        text = str(exc.args[1])
    if "]" in text:
        text = text.rsplit("]", 1)[-1].strip()
    for prefix in ("[Microsoft]", "[ODBC Driver 18 for SQL Server]", "[ODBC Driver 17 for SQL Server]"):
        text = text.replace(prefix, "")
    text = " ".join(text.split())
    return text or "Error de base de datos."


def connection_string(cfg: dict[str, Any] | None = None) -> str:
    cfg = cfg or load_config()
    parts = [
        f"DRIVER={{{cfg['driver']}}}",
        f"SERVER={cfg['server']}",
        f"DATABASE={cfg['database']}",
        "APP=Biblioteca26App",
    ]
    if cfg.get("trusted_connection", True):
        parts.append("Trusted_Connection=yes")
    else:
        parts.append(f"UID={cfg.get('username', '')}")
        parts.append(f"PWD={cfg.get('password', '')}")
    parts.append(f"Encrypt={cfg.get('encrypt', 'no')}")
    parts.append(f"TrustServerCertificate={cfg.get('trust_server_certificate', 'yes')}")
    return ";".join(parts) + ";"


@contextmanager
def connect(autocommit: bool = False):
    try:
        conn = pyodbc.connect(connection_string(), timeout=5, autocommit=autocommit)
    except pyodbc.Error as exc:
        raise DatabaseError(format_error(exc)) from exc
    try:
        yield conn
    finally:
        try:
            conn.close()
        except Exception:
            pass


@contextmanager
def transaction():
    with connect(autocommit=False) as conn:
        try:
            yield conn
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            raise


def _rows(cursor) -> list[dict[str, Any]]:
    if cursor.description is None:
        return []
    cols = [c[0] for c in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def query(sql: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(sql, tuple(params))
        return _rows(cur)


def query_one(sql: str, params: Sequence[Any] = ()) -> dict[str, Any] | None:
    rows = query(sql, params)
    return rows[0] if rows else None


def fetch_scalar(sql: str, params: Sequence[Any] = ()) -> Any:
    row = query_one(sql, params)
    return next(iter(row.values())) if row else None


def execute(sql: str, params: Sequence[Any] = ()) -> int:
    with transaction() as conn:
        cur = conn.cursor()
        cur.execute(sql, tuple(params))
        return cur.rowcount


def execute_sets(sql: str, params: Sequence[Any] = ()) -> list[list[dict[str, Any]]]:
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(sql, tuple(params))
        sets: list[list[dict[str, Any]]] = []
        while True:
            if cur.description is not None:
                sets.append(_rows(cur))
            else:
                sets.append([])
            try:
                if not cur.nextset():
                    break
            except pyodbc.Error:
                break
        return sets


def run_sets(sql: str, params: Sequence[Any] = (), commit: bool = True, autocommit: bool = False):
    with connect(autocommit=autocommit) as conn:
        cur = conn.cursor()
        cur.execute(sql, tuple(params))
        sets: list[list[dict[str, Any]]] = []
        while True:
            if cur.description is not None:
                sets.append(_rows(cur))
            else:
                sets.append([])
            try:
                if not cur.nextset():
                    break
            except pyodbc.Error:
                break
        if commit and not autocommit:
            conn.commit()
        return sets


def call_proc(name: str, params: Sequence[Any] = ()) -> int:
    ph = ",".join("?" for _ in params)
    sql = f"EXEC dbo.{name}" + (f" {ph}" if ph else "")
    return execute(sql, params)


def call_proc_sets(name: str, params: Sequence[Any] = ()):
    ph = ",".join("?" for _ in params)
    sql = f"EXEC dbo.{name}" + (f" {ph}" if ph else "")
    return execute_sets(sql, params)


def test_connection(cfg: dict[str, Any] | None = None) -> tuple[bool, str]:
    try:
        cstr = connection_string(cfg) if cfg else connection_string()
        conn = pyodbc.connect(cstr, timeout=5)
        cur = conn.cursor()
        cur.execute("SELECT DB_NAME(), @@SERVERNAME")
        row = cur.fetchone()
        conn.close()
        if row:
            return True, f"Conectado a {row[0]} en {row[1]}"
        return True, "Conexión exitosa."
    except Exception as exc:
        return False, format_error(exc)
