"""Autenticación contra dbo.Bibliotecario."""
from __future__ import annotations

from typing import Any
import db


def authenticate(username: str, password: str) -> dict[str, Any] | None:
    username = (username or "").strip()
    password = password or ""
    if not username or not password:
        return None
    rows = db.query(
        """
        SELECT idbibliotecario, nombres, apellidos, correo, nombreusuario, rol
        FROM dbo.Bibliotecario
        WHERE nombreusuario = ? AND contrasenia = ?
        """,
        (username, password),
    )
    if not rows:
        return None
    user = dict(rows[0])
    user["nombre_completo"] = f"{user['nombres']} {user['apellidos']}".strip()
    user["iniciales"] = ((user.get("nombres") or "—")[:1] + (user.get("apellidos") or "")[:1]).upper()
    return user
