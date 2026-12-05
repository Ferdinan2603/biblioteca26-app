"""Panel diario - datos más importantes del día."""
from __future__ import annotations

import flet as ft
import components as ui
import db
from theme import AMBER, AMBER_LIGHT, BLUE, GREEN, GREEN_LIGHT, MUTED, NAVY, PURPLE, RED, RED_LIGHT, SLATE, TEAL, TEXT, WHITE, fecha_corta, fecha_larga, money, saludo


class DashboardModule:
    def __init__(self, app):
        self.app = app
        self.page = app.page

    def build(self):
        user = self.app.user or {}
        name = user.get("nombres") or "usuario"
        header = ft.Row([
            ft.Column([
                ui.txt(f"{saludo()}, {name}", 24, TEXT, ft.FontWeight.BOLD),
                ui.txt(f"Hoy es {fecha_larga()} ? Resumen operativo de la biblioteca.", 12, MUTED),
            ], spacing=3, expand=True),
            ui.secondary_button("Actualizar", ft.Icons.REFRESH, self.app.refresh),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=10)

        try:
            m = db.query_one("""
                SELECT
                    (SELECT COUNT(*) FROM dbo.Libro) AS libros,
                    (SELECT COUNT(*) FROM dbo.Ejemplar) AS ejemplares,
                    (SELECT COUNT(*) FROM dbo.Ejemplar WHERE estado='Disponible') AS disponibles,
                    (SELECT COUNT(*) FROM dbo.Prestamo WHERE estado IN ('Activo','Retrasado')) AS prestamos_activos,
                    (SELECT COUNT(*) FROM dbo.Prestamo WHERE estado IN ('Activo','Retrasado') AND fechadevolucion < GETDATE()) AS vencidos,
                    (SELECT COUNT(*) FROM dbo.DetallePrestamo WHERE CAST(fechadevolucionreal AS date)=CAST(GETDATE() AS date)) AS dev_hoy,
                    (SELECT COUNT(*) FROM dbo.Multa WHERE estadopago='Pendiente') AS multas_pendientes,
                    (SELECT ISNULL(SUM(monto),0) FROM dbo.Multa WHERE estadopago='Pendiente') AS monto_pendiente,
                    (SELECT COUNT(*) FROM dbo.Usuario) AS usuarios
            """) or {}
            overdue = db.query("""
                SELECT TOP 6 p.idprestamo, CONCAT(u.nombres,' ',u.apellidos) AS usuario, p.fechadevolucion,
                       DATEDIFF(day,p.fechadevolucion,GETDATE()) AS dias,
                       (SELECT TOP 1 l.titulo FROM dbo.DetallePrestamo d
                        INNER JOIN dbo.Ejemplar e ON e.idejemplar=d.idejemplar
                        INNER JOIN dbo.Libro l ON l.idlibro=e.idlibro WHERE d.idprestamo=p.idprestamo) AS titulo
                FROM dbo.Prestamo p INNER JOIN dbo.Usuario u ON u.idusuario=p.idusuario
                WHERE p.estado IN ('Activo','Retrasado') AND p.fechadevolucion < GETDATE()
                ORDER BY p.fechadevolucion ASC
            """)
            recent = db.query("""
                SELECT TOP 6 p.idprestamo, CONCAT(u.nombres,' ',u.apellidos) AS usuario,
                       p.fechaprestamo, p.fechadevolucion, p.estado,
                       (SELECT COUNT(*) FROM dbo.DetallePrestamo d WHERE d.idprestamo=p.idprestamo) AS items
                FROM dbo.Prestamo p INNER JOIN dbo.Usuario u ON u.idusuario=p.idusuario
                ORDER BY p.fechaprestamo DESC, p.idprestamo DESC
            """)
        except Exception as exc:
            return ft.Column([header, ui.error_state(db.format_error(exc), on_retry=self.app.refresh)], spacing=16)

        ejemplares = int(m.get("ejemplares") or 0)
        disponibles = int(m.get("disponibles") or 0)
        pct = round(disponibles * 100 / ejemplares) if ejemplares else 0

        cards = ft.Row([
            ui.metric_card("Libros registrados", m.get("libros", 0), ft.Icons.MENU_BOOK, TEAL, f"{ejemplares} ejemplares", lambda: self.app.navigate("catalogo")),
            ui.metric_card("Ejemplares disponibles", disponibles, ft.Icons.CHECK_CIRCLE, GREEN, f"{pct}% del inventario", lambda: self.app.navigate("catalogo")),
            ui.metric_card("Préstamos activos", m.get("prestamos_activos", 0), ft.Icons.SWAP_HORIZ, BLUE, f"{m.get('vencidos',0)} vencido(s)", lambda: self.app.navigate("circulacion")),
            ui.metric_card("Devoluciones hoy", m.get("dev_hoy", 0), ft.Icons.ASSIGNMENT_RETURN, PURPLE, "Registradas hoy", lambda: self.app.navigate("circulacion")),
            ui.metric_card("Multas pendientes", m.get("multas_pendientes", 0), ft.Icons.PAYMENTS, AMBER, money(m.get("monto_pendiente")), lambda: self.app.navigate("circulacion")),
            ui.metric_card("Usuarios", m.get("usuarios", 0), ft.Icons.PEOPLE, NAVY, "Lectores registrados", lambda: self.app.navigate("administracion") if self.app.user.get("rol")=="Administrador" else None),
        ], wrap=True, spacing=14, run_spacing=14)

        overdue_card = ui.section_card("Alertas de vencimiento", self._overdue(overdue), "Préstamos que requieren seguimiento")
        recent_card = ui.section_card("?ltimos préstamos", self._recent(recent), "Movimientos recientes")

        return ft.Column([header, cards, ft.Row([ft.Container(overdue_card, expand=5), ft.Container(recent_card, expand=6)], spacing=14, vertical_alignment=ft.CrossAxisAlignment.START)], spacing=16)

    def _overdue(self, rows):
        if not rows:
            return ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, color=GREEN, size=22), ui.txt("No hay préstamos vencidos. Todo al día.", 12, GREEN)], spacing=8)
        items = []
        for r in rows:
            dias = int(r.get("dias") or 0)
            items.append(ft.Container(bgcolor=RED_LIGHT if dias > 3 else AMBER_LIGHT, border_radius=10, padding=10,
                content=ft.Row([
                    ft.Icon(ft.Icons.WARNING, size=18, color=RED if dias > 3 else AMBER),
                    ft.Column([ui.txt(r.get("usuario"), 12, TEXT, ft.FontWeight.W_600, max_lines=1),
                               ui.txt(r.get("titulo") or "—", 10, MUTED, max_lines=1)], spacing=1, expand=True),
                    ft.Column([ui.badge(f"{dias} día(s)", RED if dias>3 else AMBER, WHITE),
                               ui.txt(f"Venci? {fecha_corta(r.get('fechadevolucion'))}", 9, MUTED)], spacing=2, horizontal_alignment=ft.CrossAxisAlignment.END),
                ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER)))
        return ft.Column(items, spacing=8)

    def _recent(self, rows):
        data = [[f"#{r['idprestamo']}", r.get("usuario","?"), fecha_corta(r.get("fechaprestamo")), fecha_corta(r.get("fechadevolucion")), ui.estado_badge(r.get("estado")), r.get("items",0)] for r in rows]
        return ui.data_table([("ID",55),("Usuario",200),("Prestado",95),("Vence",95),("Estado",100),("?tems",55)], data, "Sin préstamos registrados.")
