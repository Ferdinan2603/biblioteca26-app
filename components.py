"""Componentes UI reutilizables para Flet."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any, Callable, Sequence

import flet as ft
from theme import (
    AMBER, AMBER_LIGHT, BLUE, BLUE_LIGHT, BORDER, GREEN, GREEN_LIGHT, MUTED,
    NAVY, PURPLE, PURPLE_LIGHT, RED, RED_LIGHT, SLATE, SLATE_LIGHT, TEAL,
    TEAL_DARK, TEAL_LIGHT, TEXT, WHITE,
)


def txt(value: Any, size: int = 14, color: str = TEXT, weight=None, max_lines=None, width=None, text_align=None):
    return ft.Text(
        "" if value is None else str(value),
        size=size, color=color, weight=weight, max_lines=max_lines,
        overflow=ft.TextOverflow.ELLIPSIS if max_lines else ft.TextOverflow.VISIBLE,
        width=width, text_align=text_align,
    )


def card(content, padding=18, bgcolor=WHITE, border_color=BORDER, radius=14, width=None, expand=None, shadow=True):
    return ft.Container(
        content=content, padding=padding, bgcolor=bgcolor,
        border=ft.Border.all(1, border_color), border_radius=radius,
        width=width, expand=expand,
        shadow=ft.BoxShadow(blur_radius=14, color="#100F172A", offset=ft.Offset(0, 3)) if shadow else None,
    )


def section_card(title: str, content: ft.Control, subtitle: str | None = None, action: ft.Control | None = None):
    header = ft.Row([
        ft.Column([
            txt(title, 16, TEXT, ft.FontWeight.BOLD),
            *([txt(subtitle, 12, MUTED)] if subtitle else []),
        ], spacing=2, expand=True),
        *([action] if action else []),
    ], vertical_alignment=ft.CrossAxisAlignment.CENTER)
    return card(ft.Column([header, ft.Divider(height=1, color=BORDER), content], spacing=14))


def page_header(title: str, subtitle: str, actions: Sequence[ft.Control] | None = None):
    return ft.Row([
        ft.Column([txt(title, 24, TEXT, ft.FontWeight.BOLD), txt(subtitle, 13, MUTED)], spacing=3, expand=True),
        *list(actions or []),
    ], vertical_alignment=ft.CrossAxisAlignment.CENTER)


def avatar(name: str, size: int = 40, bgcolor: str = TEAL, color: str = WHITE):
    ini = "".join(p[0] for p in (name or "—").split()[:2]).upper() or "—"
    return ft.Container(
        width=size, height=size, border_radius=size // 2, bgcolor=bgcolor,
        alignment=ft.Alignment.CENTER,
        content=txt(ini, max(11, size // 3), color, ft.FontWeight.BOLD),
    )


def metric_card(title: str, value: Any, icon, accent: str, hint: str | None = None, on_click=None, width: int = 210):
    body = ft.Column([
        ft.Row([
            ft.Container(width=42, height=42, border_radius=12, bgcolor=f"{accent}18",
                         alignment=ft.Alignment.CENTER, content=ft.Icon(icon, size=22, color=accent)),
            ft.Column([txt(title, 12, MUTED, ft.FontWeight.W_500), txt(value, 24, TEXT, ft.FontWeight.BOLD)], spacing=0, expand=True),
        ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        *([txt(hint, 11, MUTED, max_lines=2)] if hint else []),
    ], spacing=9)
    c = card(body, padding=15, width=width)
    if on_click:
        c.on_click = lambda e: on_click()
        c.ink = True
    return c


def stat_chip(label: str, value: Any, color: str = TEAL, bgcolor: str = TEAL_LIGHT):
    return ft.Container(
        bgcolor=bgcolor, border_radius=10, padding=ft.Padding.symmetric(horizontal=12, vertical=8),
        content=ft.Row([txt(label, 12, MUTED), txt(value, 13, color, ft.FontWeight.BOLD)], spacing=7,
                       vertical_alignment=ft.CrossAxisAlignment.CENTER),
    )


def badge(text: str, color: str, bgcolor: str):
    return ft.Container(
        bgcolor=bgcolor, border_radius=20, padding=ft.Padding.symmetric(horizontal=9, vertical=3),
        content=txt(text, 11, color, ft.FontWeight.W_600),
    )


def estado_badge(estado: Any):
    key = str(estado or "").strip().lower()
    palette = {
        "disponible": (GREEN, GREEN_LIGHT), "prestado": (AMBER, AMBER_LIGHT),
        "baja": (SLATE, SLATE_LIGHT), "dañado": (RED, RED_LIGHT), "danado": (RED, RED_LIGHT),
        "activo": (BLUE, BLUE_LIGHT), "devuelto": (GREEN, GREEN_LIGHT), "retrasado": (RED, RED_LIGHT),
        "pendiente": (AMBER, AMBER_LIGHT), "pagado": (GREEN, GREEN_LIGHT),
        "administrador": (PURPLE, PURPLE_LIGHT), "bibliotecario": (TEAL, TEAL_LIGHT),
        "ok": (GREEN, GREEN_LIGHT), "validado": (GREEN, GREEN_LIGHT), "validando": (BLUE, BLUE_LIGHT),
        "validado_con_errores": (AMBER, AMBER_LIGHT), "cargado": (GREEN, GREEN_LIGHT),
        "cargando": (BLUE, BLUE_LIGHT), "cargado_con_errores": (AMBER, AMBER_LIGHT), "error": (RED, RED_LIGHT),
    }
    color, bg = palette.get(key, (SLATE, SLATE_LIGHT))
    return badge(str(estado or "—"), color, bg)


def _cell(value: Any, width):
    if isinstance(value, ft.Control):
        content = value
    else:
        content = txt(value if value not in (None, "") else "—", 12, TEXT, max_lines=1)
    return ft.Container(content=content, width=width, alignment=ft.Alignment.CENTER_LEFT)


def data_table(columns: Sequence[tuple[str, int]], rows: Sequence[Sequence[Any]], empty_text: str = "Sin resultados."):
    if not rows:
        return empty_state(empty_text)
    table = ft.DataTable(
        columns=[ft.DataColumn(ft.Container(width=w, content=txt(label, 11, MUTED, ft.FontWeight.BOLD, max_lines=2))) for label, w in columns],
        rows=[ft.DataRow(cells=[ft.DataCell(_cell(v, w)) for v, (_, w) in zip(row, columns)]) for row in rows],
        heading_row_color="#F8FAFC", data_row_color={ft.ControlState.HOVERED: "#F8FAFC"},
        data_row_min_height=46, data_row_max_height=58, column_spacing=16, divider_thickness=1,
        horizontal_lines=ft.BorderSide(1, "#F1F5F9"), border=ft.Border.all(1, BORDER), border_radius=12, show_bottom_border=True,
    )
    return ft.Container(
        bgcolor=WHITE, border_radius=12,
        content=ft.Row([table], scroll=ft.ScrollMode.ALWAYS),
    )

def empty_state(message: str, icon=ft.Icons.SEARCH):
    return ft.Container(
        padding=28, alignment=ft.Alignment.CENTER, bgcolor=WHITE,
        border=ft.Border.all(1, BORDER), border_radius=12,
        content=ft.Column([ft.Icon(icon, size=34, color="#94A3B8"), txt(message, 13, MUTED, text_align=ft.TextAlign.CENTER)],
                          spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
    )


def error_state(message: str, on_retry: Callable[[], None] | None = None):
    return ft.Container(padding=20, bgcolor=RED_LIGHT, border=ft.Border.all(1, "#FECACA"), border_radius=12,
        content=ft.Row([
            ft.Icon(ft.Icons.WARNING, color=RED, size=22),
            ft.Column([txt("No se pudo completar la operación", 13, RED, ft.FontWeight.BOLD), txt(message, 12, "#7F1D1D", max_lines=4)], spacing=2, expand=True),
            *([ft.TextButton(content="Reintentar", icon=ft.Icons.REFRESH, on_click=lambda e: on_retry())] if on_retry else []),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER))


def form_field(label: str, value: str = "", hint: str | None = None, password: bool = False, multiline: bool = False,
               keyboard_type=ft.KeyboardType.TEXT, expand=None, width=None, prefix_icon=None, max_length=None,
               on_submit: Callable[[], None] | None = None, on_change: Callable[[], None] | None = None):
    return ft.TextField(
        label=label, value=value or "", hint_text=hint, password=password, can_reveal_password=password,
        multiline=multiline, max_lines=4 if multiline else 1, keyboard_type=keyboard_type, text_size=13,
        filled=True, bgcolor="#F8FAFC", border_radius=9, border_color=BORDER, focused_border_color=TEAL,
        content_padding=ft.Padding.symmetric(horizontal=12, vertical=12), expand=expand, width=width,
        prefix_icon=prefix_icon, max_length=max_length,
        on_submit=(lambda e: on_submit()) if on_submit else None,
        on_change=(lambda e: on_change()) if on_change else None,
    )


def dropdown_field(label: str, options: Sequence[tuple[str, str]], value: str | None = None, expand=None, width=None,
                   hint: str | None = None, enable_filter: bool = True, on_change: Callable[[], None] | None = None):
    return ft.Dropdown(
        label=label, hint_text=hint, value=value,
        options=[ft.DropdownOption(key=str(k), text=t) for k, t in options],
        text_size=13, filled=True, bgcolor="#F8FAFC", border_radius=9, border_color=BORDER, focused_border_color=TEAL,
        content_padding=ft.Padding.symmetric(horizontal=12, vertical=8), menu_height=300,
        enable_filter=enable_filter, enable_search=enable_filter, expand=expand, width=width,
        on_select=(lambda e: on_change()) if on_change else None,
    )


def field_row(*controls, spacing=12):
    return ft.Row(list(controls), spacing=spacing, vertical_alignment=ft.CrossAxisAlignment.START)


def search_field(hint: str, value: str = "", on_submit: Callable[[], None] | None = None, width: int = 380):
    return ft.TextField(hint_text=hint, value=value, prefix_icon=ft.Icons.SEARCH, text_size=13, filled=True,
                        bgcolor=WHITE, border_radius=9, border_color=BORDER, focused_border_color=TEAL,
                        content_padding=ft.Padding.symmetric(horizontal=12, vertical=10), width=width,
                        on_submit=(lambda e: on_submit()) if on_submit else None)


def search_button(on_click: Callable[[], None], label: str = "Buscar"):
    return ft.FilledButton(content=label, icon=ft.Icons.SEARCH, bgcolor=TEAL, color=WHITE, height=42, on_click=lambda e: on_click())


def primary_button(label: str, icon, on_click: Callable[[], None], bgcolor: str = TEAL):
    return ft.FilledButton(content=label, icon=icon, bgcolor=bgcolor, color=WHITE, height=42, on_click=lambda e: on_click())


def secondary_button(label: str, icon, on_click: Callable[[], None]):
    return ft.OutlinedButton(content=label, icon=icon, height=42, on_click=lambda e: on_click())


def _nav_icon(key: str):
    icons = {
        "libros": ft.Icons.MENU_BOOK,
        "ejemplares": ft.Icons.INVENTORY_2,
        "autores": ft.Icons.PERSON,
        "categorias": ft.Icons.CATEGORY,
        "editoriales": ft.Icons.BUSINESS,
        "prestamos": ft.Icons.SWAP_HORIZ,
        "devoluciones": ft.Icons.ASSIGNMENT_RETURN,
        "multas": ft.Icons.RECEIPT_LONG,
        "lectores": ft.Icons.PEOPLE,
        "usuarios": ft.Icons.PEOPLE,
        "bibliotecarios": ft.Icons.BADGE,
        "carga": ft.Icons.UPLOAD_FILE,
    }
    return icons.get(key, ft.Icons.CIRCLE)


def tab_button(label: str, icon, selected: bool, on_click: Callable[[], None], key: str | None = None):
    accent = TEAL if selected else SLATE
    icon_bg = "#DBEAFE" if selected else "#F1F5F9"
    icon_data = _nav_icon(key) if key else icon
    return ft.Container(
        width=210,
        bgcolor="#EFF6FF" if selected else WHITE,
        border=ft.Border.all(2 if selected else 1, TEAL if selected else BORDER),
        border_radius=14,
        padding=14,
        ink=True,
        on_click=lambda e: on_click(),
        shadow=ft.BoxShadow(blur_radius=10, color="#2563EB1A", offset=ft.Offset(0, 2)) if selected else None,
        content=ft.Row([
            ft.Container(
                width=42, height=42, border_radius=12, bgcolor=icon_bg,
                alignment=ft.Alignment.CENTER,
                content=ft.Icon(icon_data, size=22, color=accent),
            ),
            ft.Column([
                txt(label, 13, TEAL_DARK if selected else SLATE, ft.FontWeight.BOLD if selected else ft.FontWeight.W_600),
                txt("Seleccionado" if selected else "Ver sección", 10, TEAL if selected else MUTED, ft.FontWeight.W_600 if selected else None),
            ], spacing=2, expand=True),
        ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
    )


class SubNav:
    def __init__(self, items: Sequence[tuple[str, str, Any]], active: str, on_select: Callable[[str], None]):
        self.items = list(items)
        self.active = active
        self.on_select = on_select
        self.cards: dict[str, ft.Container] = {}
        self._icon_boxes: dict[str, ft.Container] = {}
        self._icon_controls: dict[str, ft.Icon] = {}
        self._title_controls: dict[str, ft.Text] = {}
        self._sub_controls: dict[str, ft.Text] = {}
        self.control = ft.Row([], spacing=12, wrap=True, run_spacing=12)
        self._build()

    def _build(self):
        self.control.controls.clear()
        self.cards.clear()
        for key, label, icon in self.items:
            card = self._make_card(key, label, icon)
            self.cards[key] = card
            self.control.controls.append(card)
        self.refresh(self.active)

    def _make_card(self, key: str, label: str, icon) -> ft.Container:
        icon_data = _nav_icon(key)
        icon_ctl = ft.Icon(icon_data, size=22, color=SLATE)
        icon_box = ft.Container(width=42, height=42, border_radius=12, bgcolor="#F1F5F9", alignment=ft.Alignment.CENTER, content=icon_ctl)
        title = txt(label, 13, SLATE, ft.FontWeight.W_600)
        sub = txt("Ver sección", 10, MUTED)
        self._icon_boxes[key] = icon_box
        self._icon_controls[key] = icon_ctl
        self._title_controls[key] = title
        self._sub_controls[key] = sub
        return ft.Container(
            width=210,
            bgcolor=WHITE,
            border=ft.Border.all(1, BORDER),
            border_radius=14,
            padding=14,
            ink=True,
            on_click=lambda e, k=key: self.on_select(k),
            content=ft.Row([icon_box, ft.Column([title, sub], spacing=2, expand=True)], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        )

    def refresh(self, active: str):
        self.active = active
        for key, card in self.cards.items():
            selected = key == active
            card.bgcolor = "#E6F4F1" if selected else WHITE
            card.border = ft.Border.all(2 if selected else 1, TEAL if selected else BORDER)
            card.shadow = ft.BoxShadow(blur_radius=10, color="#2563EB1A", offset=ft.Offset(0, 2)) if selected else None
            self._icon_boxes[key].bgcolor = "#E6F4F1" if selected else "#F1F5F9"
            self._icon_controls[key].color = TEAL if selected else SLATE
            self._title_controls[key].color = TEAL_DARK if selected else SLATE
            self._title_controls[key].weight = ft.FontWeight.BOLD if selected else ft.FontWeight.W_600
            self._sub_controls[key].value = "Seleccionado" if selected else "Ver sección"
            self._sub_controls[key].color = TEAL if selected else MUTED
            self._sub_controls[key].weight = ft.FontWeight.W_600 if selected else None

    def update(self):
        self.refresh(self.active)
        if getattr(self.control, "page", None):
            self.control.update()


def sub_nav(items: Sequence[tuple[str, str, Any]], active: str, on_select: Callable[[str], None]):
    nav = SubNav(items, active, on_select)
    return nav.control


def dialog(title: str, content: ft.Control, actions: Sequence[ft.Control], width: int = 720):
    return ft.AlertDialog(modal=True, title=txt(title, 18, TEXT, ft.FontWeight.BOLD),
                          content=ft.Container(width=width, content=content), actions=list(actions),
                          actions_alignment=ft.MainAxisAlignment.END, scrollable=True)


def dialog_cancel(on_click: Callable[[], None] | None = None):
    return ft.TextButton(content="Cancelar", on_click=lambda e: (on_click() if on_click else None))


def dialog_save(label: str = "Guardar", on_click: Callable[[], None] | None = None):
    return ft.FilledButton(content=label, icon=ft.Icons.SAVE, bgcolor=TEAL, color=WHITE, on_click=lambda e: (on_click() if on_click else None))


def snack(page: ft.Page, message: str, kind: str = "info"):
    palettes = {"info": (NAVY, WHITE), "success": (GREEN, WHITE), "error": (RED, WHITE), "warning": (AMBER, WHITE)}
    bg, fg = palettes.get(kind, palettes["info"])
    page.show_dialog(ft.SnackBar(content=txt(message, 13, fg), bgcolor=bg, show_close_icon=True, close_icon_color=fg, duration=ft.Duration(seconds=4)))


def confirm(page: ft.Page, title: str, message: str, on_confirm: Callable[[], None], confirm_label: str = "Confirmar", danger: bool = False):
    def do_confirm(e):
        page.pop_dialog()
        on_confirm()
    page.show_dialog(ft.AlertDialog(
        modal=True, title=txt(title, 17, TEXT, ft.FontWeight.BOLD),
        content=ft.Container(width=440, content=txt(message, 13, SLATE)),
        actions=[
            ft.TextButton(content="Cancelar", on_click=lambda e: page.pop_dialog()),
            ft.FilledButton(content=confirm_label, bgcolor=RED if danger else TEAL, color=WHITE, on_click=do_confirm),
        ],
    ))


DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%Y%m%d", "%d-%m-%Y")


def parse_date(value: Any):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Fecha inválida: {text}. Use AAAA-MM-DD o DD/MM/AAAA.")


def parse_publication_date(value: Any):
    text = str(value or "").strip()
    if not text:
        return None
    if len(text) == 4 and text.isdigit():
        year = int(text)
        if year < 1 or year > date.today().year:
            raise ValueError("Año de publicación inválido.")
        return date(year, 1, 1)
    parsed = parse_date(text)
    if parsed and parsed > date.today():
        raise ValueError("La fecha de publicación no puede ser futura.")
    return parsed


def date_text(value=None) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        value = value.date()
    return value.strftime("%Y-%m-%d")


def today_text() -> str:
    return date.today().strftime("%Y-%m-%d")


def add_days_text(days: int, base: date | None = None) -> str:
    return ((base or date.today()) + timedelta(days=days)).strftime("%Y-%m-%d")


def parse_money(value: Any) -> Decimal:
    text = str(value or "").strip().replace("Bs", "").replace(" ", "").replace(",", ".")
    if not text:
        raise ValueError("El monto es obligatorio.")
    amount = Decimal(text)
    if amount < 0:
        raise ValueError("El monto no puede ser negativo.")
    return amount


def required(value: str | None, label: str) -> str:
    text = (value or "").strip()
    if not text:
        raise ValueError(f"El campo ?{label}? es obligatorio.")
    return text


def format_value(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, Decimal):
        return f"{value:,.2f}"
    return str(value)
