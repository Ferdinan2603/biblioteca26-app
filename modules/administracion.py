"""Módulo Administración: usuarios, bibliotecarios y carga masiva."""
from __future__ import annotations

import flet as ft
import components as ui
import db
from theme import AMBER, AMBER_LIGHT, GREEN, MUTED, TEAL, TEXT

TABS = [
    ("usuarios", "Usuarios", ft.Icons.PEOPLE),
    ("bibliotecarios", "Bibliotecarios", ft.Icons.BADGE),
    ("carga", "Carga masiva", ft.Icons.UPLOAD_FILE),
]


class AdministracionModule:
    def __init__(self, app):
        self.app = app
        self.page = app.page
        self.active = "usuarios"
        self.query = ""
        self.body = ft.Column([], spacing=14)
        self.nav = None
        self.action_button = ui.primary_button("Nuevo usuario", ft.Icons.ADD, self._add_current)
        self.carga_module = None
        self.carga_view = None

    def build(self):
        header = ui.page_header("Administración", "Gestione usuarios, bibliotecarios y la carga masiva de libros.", [
            ui.secondary_button("Actualizar", ft.Icons.REFRESH, lambda: self.load()),
            self.action_button,
        ])
        self._sync_action()
        self.load(update=False)
        self.nav = ui.SubNav(TABS, self.active, self._select)
        return ft.Column([header, self.nav.control, self.body], spacing=16)

    def _select(self, key):
        self.active = key
        self.query = ""
        self._sync_action()
        if self.nav:
            self.nav.refresh(key)
        self.load()

    def _sync_action(self):
        self.action_button.visible = self.active != "carga"
        self.action_button.content = "Nuevo usuario" if self.active == "usuarios" else "Nuevo bibliotecario"

    def _add_current(self):
        if self.active == "usuarios": self._usuario_dialog()
        elif self.active == "bibliotecarios": self._bibliotecario_dialog()

    def load(self, update=True):
        try:
            if self.active == "usuarios": self._load_usuarios()
            elif self.active == "bibliotecarios": self._load_bibliotecarios()
            else: self._load_carga()
        except Exception as exc:
            self.body.controls = [ui.error_state(db.format_error(exc), on_retry=self.load)]
        if update: self.page.update()

    def _toolbar(self, hint, count):
        search = ui.search_field(hint, self.query)
        def submit(): self.query = search.value or ""; self.load()
        search.on_submit = lambda e: submit()
        return ft.Row([search, ui.search_button(submit), ui.secondary_button("Limpiar", ft.Icons.CLOSE, lambda: (setattr(self,'query',''), self.load())),
                       ui.stat_chip("Registros", count)],
                      spacing=9, vertical_alignment=ft.CrossAxisAlignment.CENTER, wrap=True, run_spacing=8)

    # ---- Usuarios ----
    def _load_usuarios(self):
        p = f"%{self.query.strip()}%"
        rows = db.query("""
            SELECT u.idusuario,u.ci,u.nombres,u.apellidos,u.correo,u.telefono,u.direccion,
                   (SELECT COUNT(*) FROM dbo.Prestamo pr WHERE pr.idusuario=u.idusuario) AS prestamos,
                   (SELECT COUNT(*) FROM dbo.Prestamo pr WHERE pr.idusuario=u.idusuario AND pr.estado IN ('Activo','Retrasado')) AS activos
            FROM dbo.Usuario u
            WHERE u.ci LIKE ? OR u.nombres LIKE ? OR u.apellidos LIKE ? OR u.correo LIKE ? OR u.telefono LIKE ?
            ORDER BY u.apellidos,u.nombres
        """, (p,p,p,p,p))
        data = []
        for r in rows:
            activos = int(r.get("activos") or 0)
            data.append([f"#{r['idusuario']}", r.get("ci"), f"{r.get('apellidos')}, {r.get('nombres')}", r.get("correo") or "—", r.get("telefono") or "—",
                         r.get("direccion") or "Sin direcci?n", r.get("prestamos",0),
                         ui.badge(f"{activos} activo(s)", AMBER if activos else GREEN, AMBER_LIGHT if activos else "#DCFCE7"),
                         ft.IconButton(icon=ft.Icons.EDIT, icon_color=TEAL, tooltip="Editar", width=32, height=32, on_click=lambda e,row=r: self._usuario_dialog(row))])
        self.body.controls = [self._toolbar("Buscar por CI, nombre, correo o teléfono…", len(rows)),
            ui.data_table([("ID",45),("CI",80),("Usuario",190),("Correo",180),("Teléfono",100),("Direcci?n",150),("Pr?st.",65),("Activos",85),("Acciones",65)], data, "No se encontraron usuarios.")]

    def _usuario_dialog(self, row=None):
        ci = ui.form_field("CI *", row.get("ci") if row else "", max_length=10, expand=True)
        nombres = ui.form_field("Nombres *", row.get("nombres") if row else "", max_length=50, expand=True)
        apellidos = ui.form_field("Apellidos *", row.get("apellidos") if row else "", max_length=50, expand=True)
        correo = ui.form_field("Correo", row.get("correo") if row else "", max_length=50, expand=True)
        telefono = ui.form_field("Teléfono *", row.get("telefono") if row else "", max_length=20, expand=True)
        direccion = ui.form_field("Direcci?n", row.get("direccion") if row else "", max_length=30, expand=True)
        def save(e=None):
            try:
                vals = (ui.required(ci.value,"CI"), ui.required(nombres.value,"Nombres"), ui.required(apellidos.value,"Apellidos"),
                        (correo.value or "").strip() or None, ui.required(telefono.value,"Teléfono"), (direccion.value or "").strip() or None)
                if row: db.call_proc("sp_ActualizarUsuario", vals + (row["idusuario"],)); msg="Usuario actualizado."
                else: db.call_proc("sp_InsertarUsuario", vals); msg="Usuario registrado."
                self.page.pop_dialog(); ui.snack(self.page,msg,"success"); self.load()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        self.page.show_dialog(ui.dialog("Editar usuario" if row else "Nuevo usuario",
            ft.Column([ui.field_row(ci, telefono), ui.field_row(nombres), ui.field_row(apellidos), ui.field_row(correo), ui.field_row(direccion)], spacing=12),
            [ui.dialog_cancel(lambda: self.page.pop_dialog()), ui.dialog_save("Guardar", save)], width=640))

    # ---- Bibliotecarios ----
    def _load_bibliotecarios(self):
        p = f"%{self.query.strip()}%"
        rows = db.query("""
            SELECT b.idbibliotecario,b.nombres,b.apellidos,b.correo,b.nombreusuario,b.rol,
                   (SELECT COUNT(*) FROM dbo.Prestamo pr WHERE pr.idbibliotecario=b.idbibliotecario) AS prestamos
            FROM dbo.Bibliotecario b
            WHERE b.nombres LIKE ? OR b.apellidos LIKE ? OR b.correo LIKE ? OR b.nombreusuario LIKE ? OR b.rol LIKE ?
            ORDER BY b.apellidos,b.nombres
        """, (p,p,p,p,p))
        data = [[f"#{r['idbibliotecario']}", f"{r.get('apellidos')}, {r.get('nombres')}", r.get("correo") or "—", r.get("nombreusuario"),
                 ui.estado_badge(r.get("rol")), r.get("prestamos",0),
                 ft.IconButton(icon=ft.Icons.EDIT, icon_color=TEAL, tooltip="Editar", width=32, height=32, on_click=lambda e,row=r: self._bibliotecario_dialog(row))]
                for r in rows]
        self.body.controls = [self._toolbar("Buscar por nombre, usuario, correo o rol…", len(rows)),
            ui.data_table([("ID",45),("Nombre",210),("Correo",210),("Usuario",120),("Rol",120),("Pr?st.",70),("Acciones",65)], data, "No se encontraron bibliotecarios.")]

    def _bibliotecario_dialog(self, row=None):
        nombres = ui.form_field("Nombres *", row.get("nombres") if row else "", max_length=80, expand=True)
        apellidos = ui.form_field("Apellidos *", row.get("apellidos") if row else "", max_length=80, expand=True)
        correo = ui.form_field("Correo *", row.get("correo") if row else "", max_length=100, expand=True)
        usuario = ui.form_field("Usuario *", row.get("nombreusuario") if row else "", max_length=30, expand=True)
        contrasenia = ui.form_field("Contraseña *", row.get("contrasenia") if row else "", password=True, max_length=50, expand=True)
        rol = ui.dropdown_field("Rol *", [(r,r) for r in ["Administrador","Bibliotecario"]], row.get("rol") if row else "Bibliotecario", width=180)
        def save(e=None):
            try:
                pwd = ui.required(contrasenia.value,"Contraseña")
                if len(pwd) < 6: raise ValueError("La contraseña debe tener al menos 6 caracteres.")
                vals = (ui.required(nombres.value,"Nombres"), ui.required(apellidos.value,"Apellidos"), ui.required(correo.value,"Correo"),
                        ui.required(usuario.value,"Usuario"), pwd, rol.value or "Bibliotecario")
                if row: db.call_proc("sp_ActualizarBibliotecario", vals + (row["idbibliotecario"],)); msg="Bibliotecario actualizado."
                else: db.call_proc("sp_InsertarBibliotecario", vals); msg="Bibliotecario registrado."
                self.page.pop_dialog(); ui.snack(self.page,msg,"success"); self.load()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        self.page.show_dialog(ui.dialog("Editar bibliotecario" if row else "Nuevo bibliotecario",
            ft.Column([ui.field_row(nombres), ui.field_row(apellidos), ui.field_row(correo), ui.field_row(usuario, rol), ui.field_row(contrasenia),
                       ui.txt("Usuario y correo deben ser únicos. Contraseña mínima: 6 caracteres.", 10, MUTED)], spacing=12),
            [ui.dialog_cancel(lambda: self.page.pop_dialog()), ui.dialog_save("Guardar", save)], width=680))

    # ---- Carga masiva ----
    def _load_carga(self):
        if self.carga_module is None:
            from modules.carga_masiva import CargaMasivaModule
            self.carga_module = CargaMasivaModule(self.app)
            self.carga_view = self.carga_module.build()
        self.body.controls = [self.carga_view]
