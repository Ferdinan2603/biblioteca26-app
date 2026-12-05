"""Tema y utilidades de formato."""
from __future__ import annotations

from datetime import date, datetime

NAVY = "#0B1F33"
NAVY_SOFT = "#163A5F"
TEAL = "#2563EB"
TEAL_LIGHT = "#DBEAFE"
TEAL_DARK = "#1D4ED8"
AMBER = "#D97706"
AMBER_LIGHT = "#FEF3C7"
RED = "#B91C1C"
RED_LIGHT = "#FEE2E2"
GREEN = "#15803D"
GREEN_LIGHT = "#DCFCE7"
BLUE = "#1D4ED8"
BLUE_LIGHT = "#DBEAFE"
PURPLE = "#6D28D9"
PURPLE_LIGHT = "#EDE9FE"
SLATE = "#475569"
SLATE_LIGHT = "#F1F5F9"
BORDER = "#E2E8F0"
WHITE = "#FFFFFF"
TEXT = "#0F172A"
MUTED = "#64748B"
BG = "#F1F5F9"

MESES = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio",
         "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def fecha_larga(value: date | datetime | None = None) -> str:
    value = value or date.today()
    if isinstance(value, datetime):
        value = value.date()
    return f"{DIAS[value.weekday()]} {value.day} de {MESES[value.month]} de {value.year}"


def fecha_corta(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    return str(value)


def money(value) -> str:
    try:
        return f"Bs {float(value or 0):,.2f}"
    except Exception:
        return "Bs 0.00"


def saludo() -> str:
    h = datetime.now().hour
    if h < 12:
        return "Buenos días"
    if h < 19:
        return "Buenas tardes"
    return "Buenas noches"
