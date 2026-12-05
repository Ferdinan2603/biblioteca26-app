"""Módulo de inicio de sesión."""
from __future__ import annotations

import flet as ft
import auth
import components as ui
import db
from theme import MUTED, TEXT, WHITE


class LoginView:
    def __init__(self, app):
        self.app = app
        self.page = app.page
        self.error = ui.txt("", 11, "#B91C1C", max_lines=3)
        self.error.visible = False
        self.login_button = None
        self.progress = None

    def build(self):
        username = ui.form_field("Usuario", hint="Ej.: admin", prefix_icon=ft.Icons.PERSON)
        username.autofocus = True
        password = ui.form_field("Contraseña", hint="Ingrese su contraseña", password=True, prefix_icon=ft.Icons.LOCK)
        password.on_submit = lambda e: self._login(username.value, password.value)

        self.login_button = ui.primary_button("Iniciar sesión", ft.Icons.LOGIN, lambda: self._login(username.value, password.value))
        self.login_button.height = 48
        self.login_button.expand = True
        self.progress = ft.ProgressRing(width=18, height=18, stroke_width=2, color=WHITE, visible=False)

        card = ft.Container(
            width=430,
            bgcolor=WHITE,
            border_radius=16,
            padding=ft.Padding.only(left=30, right=30, top=28, bottom=26),
            shadow=ft.BoxShadow(blur_radius=24, color="#00000022", offset=ft.Offset(0, 8)),
            content=ft.Column([
                ui.txt("Bienvenido", 24, TEXT, ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                ui.txt("Ingrese sus credenciales para acceder al sistema.", 12, MUTED, text_align=ft.TextAlign.CENTER),
                ft.Container(height=6),
                self.error,
                username,
                password,
                ft.Container(height=4),
                ft.Row([self.login_button, self.progress], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
        )

        header = ft.Column([
            ft.Container(
                width=76,
                height=76,
                border_radius=22,
                bgcolor="#FFFFFF1A",
                border=ft.Border.all(1, "#FFFFFF33"),
                alignment=ft.Alignment.CENTER,
                content=ft.Icon(ft.Icons.LIBRARY_BOOKS, size=40, color=WHITE),
            ),
            ft.Container(height=4),
            ui.txt("Biblioteca 26", 40, WHITE, ft.FontWeight.W_700, text_align=ft.TextAlign.CENTER),
            ft.Container(width=60, height=3, border_radius=2, bgcolor="#93C5FD"),
            ui.txt("Sistema de gestión bibliotecaria", 14, "#000000", text_align=ft.TextAlign.CENTER),
        ], spacing=6, horizontal_alignment=ft.CrossAxisAlignment.CENTER)

        return ft.Container(
            expand=True,
            bgcolor="#2563EB",
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#2563EB", "#1D4ED8", "#1E40AF"],
            ),
            alignment=ft.Alignment.CENTER,
            content=ft.Column([
                header,
                ft.Container(height=22),
                card,
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER, tight=True),
        )

    def _login(self, username, password):
        if not self.login_button:
            return
        self.error.visible = False
        self.login_button.disabled = True
        self.progress.visible = True
        self.page.update()
        try:
            user = auth.authenticate(username, password)
            if not user:
                self.error.value = "Usuario o contraseña incorrectos."
                self.error.visible = True
                ui.snack(self.page, "Credenciales inválidas.", "error")
                return
            ui.snack(self.page, f"Bienvenido, {user['nombres']}.", "success")
            self.app.login_success(user)
        except Exception as exc:
            self.error.value = db.format_error(exc)
            self.error.visible = True
            ui.snack(self.page, "No se pudo conectar con la base de datos.", "error")
        finally:
            if self.app.user is None:
                self.login_button.disabled = False
                self.progress.visible = False
                self.page.update()

    def _public_stats(self):
        try:
            return db.query_one("""
                SELECT (SELECT COUNT(*) FROM dbo.Libro) AS libros,
                       (SELECT COUNT(*) FROM dbo.Ejemplar WHERE estado='Disponible') AS disponibles,
                       (SELECT COUNT(*) FROM dbo.Prestamo WHERE estado IN ('Activo','Retrasado')) AS activos
            """)
        except Exception:
            return None
