"""Biblioteca 26 - App Flet. Punto de entrada."""
from __future__ import annotations

import os
import traceback

import flet as ft

import components as ui
import config
import db
from theme import BG, BORDER, MUTED, NAVY, NAVY_SOFT, SLATE, TEAL, TEXT, WHITE, fecha_larga


class BibliotecaApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.user: dict | None = None
        self.current = "inicio"
        self.current_module = None
        self.nav_items: dict[str, tuple] = {}
        self.top_title: ft.Text | None = None
        self.top_subtitle: ft.Text | None = None
        self.body_scroll: ft.Column | None = None
        self._file_picker: ft.FilePicker | None = None
        self._configure_page()
        self.show_login()

    def _configure_page(self):
        self.page.title = "Biblioteca 26 - Sistema de gestión"
        self.page.padding = 0
        self.page.bgcolor = BG
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.theme = ft.Theme(color_scheme_seed=TEAL, use_material3=True, font_family="Segoe UI")
        self.page.window.width = 1400
        self.page.window.height = 900
        self.page.window.min_width = 1120
        self.page.window.min_height = 720
        self.page.update()

    # -- Sesión --
    def show_login(self):
        from modules.login import LoginView
        self.user = None
        self.current = "inicio"
        self.current_module = None
        self.page.controls.clear()
        self.page.add(LoginView(self).build())
        self.page.update()

    def login_success(self, user: dict):
        self.user = user
        self.current = "inicio"
        self._build_shell()
        self.navigate("inicio", force=True)

    def logout(self):
        self.user = None
        self.show_login()

    # -- Shell --
    def _build_shell(self):
        if not self.user:
            self.show_login()
            return
        self.nav_items = {}
        nav_controls = [
            self._nav_item("inicio", "Inicio", ft.Icons.DASHBOARD),
            self._nav_item("catalogo", "Catálogo", ft.Icons.MENU_BOOK),
            self._nav_item("circulacion", "Circulación", ft.Icons.SWAP_HORIZ),
        ]
        if self.user.get("rol") == "Administrador":
            nav_controls.append(self._nav_item("administracion", "Administración", ft.Icons.ADMIN_PANEL_SETTINGS))

        sidebar = ft.Container(
            width=250, bgcolor=NAVY, padding=ft.Padding.only(left=18, right=18, top=22, bottom=18),
            content=ft.Column([
                ft.Row([
                    ft.Container(width=42, height=42, border_radius=12, bgcolor=TEAL, alignment=ft.Alignment.CENTER,
                                 content=ft.Icon(ft.Icons.LIBRARY_BOOKS, color=WHITE, size=23)),
                    ft.Column([ui.txt("Biblioteca 26", 17, WHITE, ft.FontWeight.BOLD), ui.txt("Sistema de gestión", 10, "#94A3B8")], spacing=0),
                ], spacing=11),
                ft.Divider(height=18, color="#1E3A5F"),
                ui.txt("MEN? PRINCIPAL", 9, "#64748B", ft.FontWeight.BOLD),
                ft.Column(nav_controls, spacing=5),
                ft.Container(expand=True),
                self._sidebar_user(),
                ft.Container(height=8),
                ui.txt("SQL Server · Biblioteca26", 9, "#64748B"),
            ], expand=True, spacing=10),
        )

        self.top_title = ui.txt("Inicio", 19, TEXT, ft.FontWeight.BOLD)
        self.top_subtitle = ui.txt("Resumen operativo del día", 12, MUTED)
        self.body_scroll = ft.Column([], scroll=ft.ScrollMode.AUTO, expand=True, spacing=0)

        topbar = ft.Container(
            height=76, bgcolor=WHITE, padding=ft.Padding.symmetric(horizontal=28),
            border=ft.Border(bottom=ft.BorderSide(1, BORDER)),
            content=ft.Row([
                ft.Column([self.top_title, self.top_subtitle], spacing=2, expand=True),
                ft.Container(bgcolor="#F8FAFC", border=ft.Border.all(1, BORDER), border_radius=9,
                             padding=ft.Padding.symmetric(horizontal=12, vertical=7),
                             content=ft.Row([ft.Icon(ft.Icons.EVENT, size=15, color=TEAL), ui.txt(fecha_larga(), 11, SLATE)], spacing=6)),
                self._topbar_user(),
                ft.IconButton(icon=ft.Icons.LOGOUT, icon_color=SLATE, tooltip="Cerrar sesión", on_click=lambda e: self._confirm_logout()),
            ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        )

        body = ft.Container(expand=True, padding=ft.Padding.only(left=28, right=28, top=24, bottom=28), content=self.body_scroll)
        root = ft.Row([sidebar, ft.Container(expand=True, content=ft.Column([topbar, body], expand=True, spacing=0))], expand=True, spacing=0)
        self.page.controls.clear()
        self.page.add(root)
        self.page.update()

    def _nav_item(self, key: str, label: str, icon):
        ic = ft.Icon(icon, size=19, color="#94A3B8")
        tx = ui.txt(label, 12, "#CBD5E1", ft.FontWeight.W_500)
        c = ft.Container(border_radius=9, padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                         content=ft.Row([ic, tx], spacing=11), on_click=lambda e, k=key: self.navigate(k), ink=True)
        self.nav_items[key] = (c, ic, tx)
        return c

    def _sidebar_user(self):
        u = self.user or {}
        name = u.get("nombre_completo", "Usuario")
        role = u.get("rol", "")
        return ft.Container(bgcolor=NAVY_SOFT, border_radius=12, padding=11,
            content=ft.Row([
                ui.avatar(name, 36, TEAL),
                ft.Column([ui.txt(name, 11, WHITE, ft.FontWeight.W_600, max_lines=1), ui.txt(role, 9, "#94A3B8")], spacing=1, expand=True),
            ], spacing=9, vertical_alignment=ft.CrossAxisAlignment.CENTER))

    def _topbar_user(self):
        u = self.user or {}
        name = u.get("nombre_completo", "Usuario")
        role = u.get("rol", "")
        return ft.Row([
            ui.avatar(name, 34, TEAL),
            ft.Column([ui.txt(name, 11, TEXT, ft.FontWeight.W_600, max_lines=1), ui.txt(role, 9, MUTED)], spacing=1),
        ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER)

    # -- Navegación --
    def navigate(self, key: str, force: bool = False):
        if not self.user:
            self.show_login()
            return
        if key not in ("inicio", "catalogo", "circulacion", "administracion"):
            key = "inicio"
        if key == "administracion" and self.user.get("rol") != "Administrador":
            ui.snack(self.page, "Solo un administrador puede acceder a este módulo.", "warning")
            key = "inicio"
        if key == self.current and not force and self.current_module is not None:
            return

        titles = {
            "inicio": ("Inicio", "Resumen operativo del día"),
            "catalogo": ("Catálogo", "Libros, ejemplares, autores, categorías y editoriales"),
            "circulacion": ("Circulación", "Préstamos, devoluciones y multas"),
            "administracion": ("Administración", "Usuarios, bibliotecarios y carga masiva"),
        }
        self.current = key
        self.top_title.value = titles[key][0]
        self.top_subtitle.value = titles[key][1]
        self._paint_nav()

        try:
            if key == "inicio":
                from modules.dashboard import DashboardModule
                module = DashboardModule(self)
            elif key == "catalogo":
                from modules.catalogo import CatalogoModule
                module = CatalogoModule(self)
            elif key == "circulacion":
                from modules.circulacion import CirculacionModule
                module = CirculacionModule(self)
            else:
                from modules.administracion import AdministracionModule
                module = AdministracionModule(self)
            self.current_module = module
            self.body_scroll.controls = [module.build()]
        except Exception as exc:
            traceback.print_exc()
            self.current_module = None
            self.body_scroll.controls = [ui.error_state(db.format_error(exc), on_retry=lambda: self.navigate(key, force=True))]
        self.page.update()

    def refresh(self):
        self.navigate(self.current, force=True)

    def _paint_nav(self):
        for key, (container, icon, text) in self.nav_items.items():
            sel = key == self.current
            container.bgcolor = NAVY_SOFT if sel else None
            container.border = ft.Border(left=ft.BorderSide(3, TEAL if sel else "#00000000"))
            icon.color = WHITE if sel else "#94A3B8"
            text.color = WHITE if sel else "#CBD5E1"
            text.weight = ft.FontWeight.W_600 if sel else ft.FontWeight.W_500

    # -- Di?logos --
    def _confirm_logout(self):
        ui.confirm(self.page, "Cerrar sesión", "¿Desea salir de la sesión actual?", self.logout, confirm_label="Cerrar sesión")

    def file_picker(self) -> ft.FilePicker:
        if self._file_picker is None:
            self._file_picker = ft.FilePicker()
            self.page.services.append(self._file_picker)
        return self._file_picker

    def show_connection_settings(self):
        cfg = config.load_config()
        driver = ui.dropdown_field("Driver ODBC", [(d, d) for d in config.sql_server_drivers()],
                                   value=cfg.get("driver") or config.detect_driver(), expand=True)
        server = ui.form_field("Servidor", cfg.get("server", "."), hint="Ej.: . o localhost", expand=True)
        database = ui.form_field("Base de datos", cfg.get("database", "Biblioteca26"), expand=True)
        trusted = ft.Switch(label="Usar autenticación de Windows", value=bool(cfg.get("trusted_connection", True)), active_color=TEAL)
        username = ui.form_field("Usuario SQL", cfg.get("username", ""), expand=True)
        password = ui.form_field("Contraseña SQL", cfg.get("password", ""), password=True, expand=True)
        status = ui.txt("", 11, MUTED)
        progress = ft.ProgressRing(width=14, height=14, stroke_width=2, visible=False, color=TEAL)

        def toggle_auth(e=None):
            en = not bool(trusted.value)
            username.disabled = not en
            password.disabled = not en
            self.page.update()
        trusted.on_change = toggle_auth
        toggle_auth()

        def current_cfg():
            return {
                "driver": driver.value, "server": (server.value or "").strip(),
                "database": (database.value or "").strip(), "trusted_connection": bool(trusted.value),
                "username": (username.value or "").strip(), "password": password.value or "",
                "encrypt": cfg.get("encrypt", "no"), "trust_server_certificate": cfg.get("trust_server_certificate", "yes"),
            }

        def test(e=None):
            progress.visible = True; status.value = "Probando conexión"; status.color = MUTED; self.page.update()
            ok, msg = db.test_connection(current_cfg())
            progress.visible = False; status.value = msg; status.color = "#15803D" if ok else "#B91C1C"; self.page.update()

        def save(e=None):
            c = current_cfg()
            if not c["server"] or not c["database"]:
                status.value = "Servidor y base de datos son obligatorios."; status.color = "#B91C1C"; self.page.update(); return
            config.save_config(c)
            ok, msg = db.test_connection(c)
            status.value = msg; status.color = "#15803D" if ok else "#B91C1C"; self.page.update()
            if ok:
                ui.snack(self.page, "Configuración guardada.", "success")
                self.page.pop_dialog()
            else:
                ui.snack(self.page, "Se guardó, pero la conexión falló.", "warning")

        self.page.show_dialog(ui.dialog("Conexión a SQL Server", ft.Column([
            ui.field_row(driver), ui.field_row(server, database), trusted, ui.field_row(username, password),
            ft.Row([progress, status], spacing=8),
            ui.txt("Ejecute los scripts 1 a 8 en la base Biblioteca26 antes de usar la app.", 10, MUTED),
        ], spacing=12), [
            ft.TextButton(content="Probar", icon=ft.Icons.WIFI_TETHERING, on_click=test),
            ft.TextButton(content="Cancelar", on_click=lambda e: self.page.pop_dialog()),
            ui.dialog_save("Guardar", save),
        ], width=650))


def main(page: ft.Page):
    BibliotecaApp(page)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8550"))
    ft.run(main, view=ft.AppView.WEB_BROWSER, host="0.0.0.0", port=port)
