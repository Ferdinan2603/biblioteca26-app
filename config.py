"""Configuración de conexión (definida en código)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = Path(r"C:\Users\Public\CargasBiblioteca")

# Conexión definida en código (ajustar aquí si cambia el entorno)
DB_CONFIG: dict[str, Any] = {
    "driver": "",  # se detecta automáticamente si se deja vac?o
    "server": ".",
    "database": "Biblioteca26",
    "trusted_connection": True,
    "username": "",
    "password": "",
    "encrypt": "no",
    "trust_server_certificate": "yes",
}


def detect_driver() -> str:
    try:
        import pyodbc
        drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
    except Exception:
        drivers = []
    for name in (
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server",
        "ODBC Driver 13 for SQL Server",
        "SQL Server",
    ):
        if name in drivers:
            return name
    return drivers[0] if drivers else "ODBC Driver 18 for SQL Server"


def sql_server_drivers() -> list[str]:
    try:
        import pyodbc
        drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
        return drivers or [detect_driver()]
    except Exception:
        return [detect_driver()]


def load_config() -> dict[str, Any]:
    cfg = dict(DB_CONFIG)
    if not cfg.get("driver"):
        cfg["driver"] = detect_driver()
    return cfg


def save_config(cfg: dict[str, Any]) -> None:
    # Configuración fija en código; se mantiene por compatibilidad.
    DB_CONFIG.update(cfg)


def upload_dir() -> Path:
    try:
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        probe = UPLOAD_DIR / ".write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return UPLOAD_DIR
    except OSError:
        fallback = APP_DIR / "cargas"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback
