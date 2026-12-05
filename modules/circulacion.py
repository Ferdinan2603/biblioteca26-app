"""Módulo Circulación: préstamos, devoluciones y multas."""
from __future__ import annotations

from datetime import date
import flet as ft
import components as ui
import db
from theme import AMBER, AMBER_LIGHT, BLUE, BORDER, GREEN, GREEN_LIGHT, MUTED, RED, RED_LIGHT, TEAL, TEXT, money

TABS = [
    ("prestamos", "Préstamos", ft.Icons.SWAP_HORIZ),
    ("devoluciones", "Devoluciones", ft.Icons.ASSIGNMENT_RETURN),
    ("multas", "Multas", ft.Icons.RECEIPT_LONG),
    ("lectores", "Lectores", ft.Icons.PEOPLE),
]


class CirculacionModule:
    def __init__(self, app):
        self.app = app
        self.page = app.page
        self.active = "prestamos"
        self.query = ""
        self.body = ft.Column([], spacing=14)
        self.nav = None

    def build(self):
        header = ui.page_header("Circulación", "Registre préstamos, devoluciones, multas y lectores.", [
            ui.secondary_button("Actualizar", ft.Icons.REFRESH, lambda: self.load()),
            ui.primary_button("Nuevo préstamo", ft.Icons.ADD, self._new_loan_dialog),
        ])
        self._mark_overdue()
        self.load(update=False)
        self.nav = ui.SubNav(TABS, self.active, self._select)
        return ft.Column([header, self.nav.control, self.body], spacing=16)

    def _select(self, key):
        self.active = key
        self.query = ""
        if self.nav:
            self.nav.refresh(key)
        self.load()

    def _mark_overdue(self):
        try:
            db.execute("UPDATE dbo.Prestamo SET estado='Retrasado' WHERE estado='Activo' AND fechadevolucion < GETDATE()")
        except Exception:
            pass

    def load(self, update=True):
        try:
            {"prestamos": self._load_prestamos, "devoluciones": self._load_devoluciones, "multas": self._load_multas, "lectores": self._load_lectores}[self.active]()
        except Exception as exc:
            self.body.controls = [ui.error_state(db.format_error(exc), on_retry=self.load)]
        if update: self.page.update()

    def _toolbar(self, hint, count, extra=None):
        search = ui.search_field(hint, self.query)
        def submit():
            self.query = search.value or ""; self.load()
        search.on_submit = lambda e: submit()
        ctrls = [search, ui.search_button(submit), ui.secondary_button("Limpiar", ft.Icons.CLOSE, lambda: (setattr(self,'query',''), self.load())),
                 ui.stat_chip("Registros", count)]
        if extra: ctrls.insert(-2, extra)
        return ft.Row(ctrls, spacing=9, vertical_alignment=ft.CrossAxisAlignment.CENTER, wrap=True, run_spacing=8)

    # ---- Préstamos ----
    def _load_prestamos(self):
        p = f"%{self.query.strip()}%"
        rows = db.query("""
            SELECT p.idprestamo,p.fechaprestamo,p.fechadevolucion,p.estado,p.idusuario,p.idbibliotecario,
                   u.ci, CONCAT(u.nombres,' ',u.apellidos) AS usuario, CONCAT(b.nombres,' ',b.apellidos) AS bibliotecario,
                   (SELECT COUNT(*) FROM dbo.DetallePrestamo d WHERE d.idprestamo=p.idprestamo) AS items,
                   (SELECT COUNT(*) FROM dbo.DetallePrestamo d WHERE d.idprestamo=p.idprestamo AND d.fechadevolucionreal IS NULL) AS abiertos,
                   (SELECT STRING_AGG(l.titulo,' ? ') FROM dbo.DetallePrestamo d
                    INNER JOIN dbo.Ejemplar e ON e.idejemplar=d.idejemplar INNER JOIN dbo.Libro l ON l.idlibro=e.idlibro
                    WHERE d.idprestamo=p.idprestamo) AS titulos
            FROM dbo.Prestamo p
            INNER JOIN dbo.Usuario u ON u.idusuario=p.idusuario
            INNER JOIN dbo.Bibliotecario b ON b.idbibliotecario=p.idbibliotecario
            WHERE CONCAT(u.nombres,' ',u.apellidos) LIKE ? OR u.ci LIKE ?
               OR EXISTS(SELECT 1 FROM dbo.DetallePrestamo d INNER JOIN dbo.Ejemplar e ON e.idejemplar=d.idejemplar
                         INNER JOIN dbo.Libro l ON l.idlibro=e.idlibro WHERE d.idprestamo=p.idprestamo AND (l.titulo LIKE ? OR l.isbn LIKE ?))
            ORDER BY CASE WHEN p.estado IN ('Activo','Retrasado') THEN 0 ELSE 1 END, p.fechaprestamo DESC
        """, (p,p,p,p))
        data = []
        for r in rows:
            abiertos = int(r.get("abiertos") or 0)
            actions = ft.Row([
                ft.IconButton(icon=ft.Icons.VISIBILITY, icon_color=BLUE, tooltip="Ver detalle", width=32, height=32, on_click=lambda e,row=r: self._loan_detail(row)),
                ft.IconButton(icon=ft.Icons.ASSIGNMENT_RETURN, icon_color=GREEN, tooltip="Devolver todo", width=32, height=32, disabled=abiertos==0, on_click=lambda e,row=r: self._return_all(row["idprestamo"])),
                ft.IconButton(icon=ft.Icons.EDIT, icon_color=TEAL, tooltip="Editar", width=32, height=32, on_click=lambda e,row=r: self._edit_loan(row)),
            ], spacing=0)
            data.append([f"#{r['idprestamo']}", r.get("usuario"), r.get("ci"), r.get("titulos") or "—",
                         ui.format_value(r.get("fechaprestamo"))[:10], ui.format_value(r.get("fechadevolucion"))[:10],
                         ui.estado_badge(r.get("estado")), f"{abiertos}/{r.get('items',0)}", actions])
        self.body.controls = [self._toolbar("Buscar por usuario, CI, título o ISBN?", len(rows)),
            ui.data_table([("ID",45),("Usuario",170),("CI",75),("Obras",230),("Prestado",90),("Vence",90),("Estado",95),("Abiertos",65),("Acciones",100)], data, "No se encontraron préstamos.")]

    def _new_loan_dialog(self):
        users = db.query("SELECT idusuario,ci,nombres,apellidos FROM dbo.Usuario ORDER BY apellidos,nombres")
        ejemplares = db.query("""
            SELECT e.idejemplar,e.codigoinventario,l.titulo FROM dbo.Ejemplar e
            INNER JOIN dbo.Libro l ON l.idlibro=e.idlibro WHERE e.estado='Disponible' ORDER BY l.titulo,e.codigoinventario
        """)
        if not users: ui.snack(self.page, "No hay usuarios registrados.", "warning"); return
        if not ejemplares: ui.snack(self.page, "No hay ejemplares disponibles.", "warning"); return

        usuario = ui.dropdown_field("Usuario *", [(str(u["idusuario"]), f"{u['apellidos']}, {u['nombres']} ? CI {u['ci']}") for u in users], expand=True)
        ejemplar = ui.dropdown_field("Ejemplar *", [(str(e["idejemplar"]), f"{e['titulo']} ? {e['codigoinventario']}") for e in ejemplares], expand=True)
        inicio = ui.form_field("Fecha préstamo", ui.today_text(), expand=True)
        vence = ui.form_field("Fecha devolución", ui.add_days_text(7), expand=True)
        obs = ui.form_field("Observaciones", "Sin observaciones", max_length=50, expand=True)

        def save(e=None):
            try:
                if not usuario.value or not ejemplar.value: raise ValueError("Seleccione usuario y ejemplar.")
                fp = ui.parse_date(inicio.value) or date.today()
                fv = ui.parse_date(vence.value)
                if not fv or fv < fp: raise ValueError("Fecha de devolución inválida.")
                idu = int(usuario.value); ide = int(ejemplar.value)
                db.query("EXEC dbo.sp_ValidarPrestamo ?", (idu,))
                db.run_sets("""
                    DECLARE @id int;
                    EXEC dbo.sp_InsertarPrestamo ?,?,'Activo',?,?;
                    SET @id = CAST(IDENT_CURRENT('dbo.Prestamo') AS int);
                    EXEC dbo.sp_InsertarDetallePrestamo ?,@id,NULL,?;
                    SELECT @id AS idprestamo;
                """, (fp, fv, int(self.app.user["idbibliotecario"]), idu, ide, (obs.value or "").strip() or "Sin observaciones"))
                self.page.pop_dialog(); ui.snack(self.page, "Préstamo registrado.", "success"); self.load()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")

        self.page.show_dialog(ui.dialog("Registrar préstamo", ft.Column([
            ui.field_row(usuario), ui.field_row(ejemplar), ui.field_row(inicio, vence), ui.field_row(obs),
            ui.txt("Se validan: máximo de préstamos activos, multas pendientes y estado del ejemplar.", 10, MUTED)
        ], spacing=12), [ui.dialog_cancel(lambda: self.page.pop_dialog()), ui.dialog_save("Registrar", save)], width=680))

    def _edit_loan(self, row):
        inicio = ui.form_field("Fecha préstamo", ui.format_value(row.get("fechaprestamo"))[:10], expand=True)
        vence = ui.form_field("Fecha devolución", ui.format_value(row.get("fechadevolucion"))[:10], expand=True)
        estado = ui.dropdown_field("Estado", [(s,s) for s in ["Activo","Devuelto","Retrasado"]], row.get("estado") or "Activo", width=180)
        def save(e=None):
            try:
                fp = ui.parse_date(inicio.value); fv = ui.parse_date(vence.value)
                if not fp or not fv or fv < fp: raise ValueError("Fechas inválidas.")
                db.call_proc("sp_ActualizarPrestamo", (fp, fv, estado.value or "Activo", row["idbibliotecario"], row["idusuario"], row["idprestamo"]))
                self.page.pop_dialog(); ui.snack(self.page, "Préstamo actualizado.", "success"); self.load()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        self.page.show_dialog(ui.dialog(f"Editar préstamo #{row['idprestamo']}", ft.Column([
            ui.field_row(inicio, vence), ui.field_row(estado),
            ui.txt("Si marca 'Devuelto', se registran devoluciones pendientes y se generan multas por retraso.", 10, MUTED)
        ], spacing=12), [ui.dialog_cancel(lambda: self.page.pop_dialog()), ui.dialog_save("Guardar", save)], width=620))

    def _loan_detail(self, row):
        box = ft.Column([], spacing=8)
        def refresh():
            details = db.query("""
                SELECT d.idejemplar,d.fechadevolucionreal,d.observaciones,e.codigoinventario,l.titulo,l.isbn
                FROM dbo.DetallePrestamo d INNER JOIN dbo.Ejemplar e ON e.idejemplar=d.idejemplar
                INNER JOIN dbo.Libro l ON l.idlibro=e.idlibro WHERE d.idprestamo=? ORDER BY d.fechadevolucionreal, l.titulo
            """, (row["idprestamo"],))
            ctrls = []
            for it in details:
                returned = it.get("fechadevolucionreal") is not None
                ctrls.append(ft.Container(bgcolor=GREEN_LIGHT if returned else "#F8FAFC", border=ft.Border.all(1,BORDER), border_radius=9, padding=9,
                    content=ft.Row([
                        ft.Icon(ft.Icons.CHECK_CIRCLE if returned else ft.Icons.BOOK, size=18, color=GREEN if returned else TEAL),
                        ft.Column([ui.txt(it.get("titulo"),12,TEXT,ft.FontWeight.W_600,max_lines=1), ui.txt(f"{it.get('codigoinventario')} ? {it.get('isbn')}",10,MUTED)], spacing=1, expand=True),
                        ui.txt(f"Devuelto {ui.format_value(it.get('fechadevolucionreal'))[:10]}" if returned else "Pendiente", 10, GREEN if returned else AMBER, ft.FontWeight.W_600),
                        *([] if returned else [ft.IconButton(icon=ft.Icons.ASSIGNMENT_RETURN, icon_color=GREEN, tooltip="Devolver", width=32, height=32, on_click=lambda e,item=it: self._return_item(row["idprestamo"], item["idejemplar"], refresh))])
                    ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER)))
            box.controls = ctrls or [ui.txt("Sin ejemplares.", 12, MUTED)]
        refresh()
        self.page.show_dialog(ui.dialog(f"Detalle préstamo #{row['idprestamo']}", ft.Column([
            ft.Row([ui.stat_chip("Usuario", row.get("usuario")), ui.stat_chip("CI", row.get("ci")), ui.stat_chip("Vence", ui.format_value(row.get("fechadevolucion"))[:10]), ui.estado_badge(row.get("estado"))], spacing=8, wrap=True, run_spacing=8),
            box
        ], spacing=12), [
            ft.TextButton(content="Devolver todo", icon=ft.Icons.ASSIGNMENT_RETURN, on_click=lambda e: self._return_all(row["idprestamo"], after=refresh)),
            ft.TextButton(content="Cerrar", on_click=lambda e: self.page.pop_dialog())
        ], width=760))

    def _return_item(self, idprestamo, idejemplar, refresh=None):
        def do():
            try:
                db.call_proc("sp_RegistrarDevolucion", (idejemplar, idprestamo))
                ui.snack(self.page, "Devolución registrada.", "success"); self.load()
                if refresh: refresh(); self.page.update()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        ui.confirm(self.page, "Registrar devolución", "¿Confirmar devolución del ejemplar? Si hay retraso se generar? multa.", do, confirm_label="Devolver")

    def _return_all(self, idprestamo, after=None):
        def do():
            try:
                details = db.query("SELECT idejemplar FROM dbo.DetallePrestamo WHERE idprestamo=? AND fechadevolucionreal IS NULL", (idprestamo,))
                if not details: ui.snack(self.page, "No hay devoluciones pendientes.", "info"); return
                with db.transaction() as conn:
                    cur = conn.cursor()
                    for d in details:
                        cur.execute("EXEC dbo.sp_RegistrarDevolucion ?, ?", (d["idejemplar"], idprestamo))
                ui.snack(self.page, "Devoluciones registradas.", "success"); self.load()
                if after: after(); self.page.update()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        ui.confirm(self.page, "Devolver todo", "Se devolver?n todos los ejemplares pendientes del préstamo.", do, confirm_label="Devolver todo")

    # ---- Devoluciones ----
    def _load_devoluciones(self):
        p = f"%{self.query.strip()}%"
        rows = db.query("""
            SELECT p.idprestamo,p.fechadevolucion,p.estado,u.ci,CONCAT(u.nombres,' ',u.apellidos) AS usuario,
                   DATEDIFF(day,p.fechadevolucion,GETDATE()) AS dias,
                   (SELECT COUNT(*) FROM dbo.DetallePrestamo d WHERE d.idprestamo=p.idprestamo AND d.fechadevolucionreal IS NULL) AS abiertos,
                   (SELECT STRING_AGG(l.titulo,' ? ') FROM dbo.DetallePrestamo d
                    INNER JOIN dbo.Ejemplar e ON e.idejemplar=d.idejemplar INNER JOIN dbo.Libro l ON l.idlibro=e.idlibro
                    WHERE d.idprestamo=p.idprestamo AND d.fechadevolucionreal IS NULL) AS titulos
            FROM dbo.Prestamo p INNER JOIN dbo.Usuario u ON u.idusuario=p.idusuario
            WHERE p.estado IN ('Activo','Retrasado')
              AND EXISTS (SELECT 1 FROM dbo.DetallePrestamo d WHERE d.idprestamo=p.idprestamo AND d.fechadevolucionreal IS NULL
                          AND (CONCAT(u.nombres,' ',u.apellidos) LIKE ? OR u.ci LIKE ?
                               OR EXISTS(SELECT 1 FROM dbo.Ejemplar e INNER JOIN dbo.Libro l ON l.idlibro=e.idlibro
                                         WHERE e.idejemplar=d.idejemplar AND (l.titulo LIKE ? OR l.isbn LIKE ?))))
            ORDER BY p.fechadevolucion ASC
        """, (p,p,p,p))
        data = []
        for r in rows:
            dias = int(r.get("dias") or 0)
            data.append([f"#{r['idprestamo']}", r.get("usuario"), r.get("ci"), r.get("titulos") or "—",
                         ui.format_value(r.get("fechadevolucion"))[:10],
                         ui.badge(f"{dias} día(s)" if dias>0 else "En plazo", RED if dias>0 else GREEN, RED_LIGHT if dias>0 else GREEN_LIGHT),
                         r.get("abiertos",0),
                         ft.IconButton(icon=ft.Icons.ASSIGNMENT_RETURN, icon_color=GREEN, tooltip="Devolver todo", width=32, height=32, on_click=lambda e,row=r: self._return_all(row["idprestamo"]))])
        self.body.controls = [self._toolbar("Buscar devoluciones pendientes?", len(rows)),
            ui.data_table([("Préstamo",80),("Usuario",190),("CI",80),("Obras",270),("Vence",100),("Retraso",100),("Pend.",60),("Acciones",70)], data, "No hay devoluciones pendientes.")]

    # ---- Multas ----
    def _load_multas(self):
        p = f"%{self.query.strip()}%"
        rows = db.query("""
            SELECT m.idmulta,m.monto,m.motivo,m.fechamulta,m.estadopago,m.idprestamo,u.ci,
                   CONCAT(u.nombres,' ',u.apellidos) AS usuario
            FROM dbo.Multa m INNER JOIN dbo.Prestamo pr ON pr.idprestamo=m.idprestamo
            INNER JOIN dbo.Usuario u ON u.idusuario=pr.idusuario
            WHERE m.motivo LIKE ? OR u.ci LIKE ? OR CONCAT(u.nombres,' ',u.apellidos) LIKE ? OR CONVERT(varchar(20),m.idprestamo) LIKE ?
            ORDER BY CASE WHEN m.estadopago='Pendiente' THEN 0 ELSE 1 END, m.fechamulta DESC
        """, (p,p,p,p))
        data = []
        for r in rows:
            actions = ft.Row([
                ft.IconButton(icon=ft.Icons.EDIT, icon_color=TEAL, tooltip="Editar", width=32, height=32, on_click=lambda e,row=r: self._multa_dialog(row)),
                ft.IconButton(icon=ft.Icons.CHECK_CIRCLE, icon_color=GREEN, tooltip="Pagar", width=32, height=32, disabled=(r.get("estadopago")=="Pagado"), on_click=lambda e,row=r: self._pay_multa(row)),
            ], spacing=0)
            data.append([f"#{r['idmulta']}", r.get("usuario"), r.get("ci"), ui.format_value(r.get("fechamulta"))[:10], r.get("motivo") or "—", money(r.get("monto")), ui.estado_badge(r.get("estadopago")), f"#{r['idprestamo']}", actions])
        total_pending = sum(float(r.get("monto") or 0) for r in rows if r.get("estadopago")=="Pendiente")
        self.body.controls = [
            self._toolbar("Buscar por usuario, CI, motivo o préstamo?", len(rows), extra=ui.primary_button("Nueva multa", ft.Icons.ADD, lambda: self._multa_dialog())),
            ft.Row([ui.stat_chip("Pendiente en vista", money(total_pending), AMBER, AMBER_LIGHT)], spacing=8),
            ui.data_table([("ID",50),("Usuario",170),("CI",75),("Fecha",90),("Motivo",210),("Monto",90),("Estado",95),("Pr?st.",65),("Acciones",80)], data, "No se encontraron multas.")
        ]

    def _pay_multa(self, row):
        def do():
            try:
                db.call_proc("sp_PagarMulta", (row["idmulta"],))
                ui.snack(self.page, "Multa pagada.", "success"); self.load()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        ui.confirm(self.page, "Registrar pago", f"¿Marcar como pagada la multa #{row['idmulta']} por {money(row.get('monto'))}?", do, confirm_label="Pagar")

    def _multa_dialog(self, row=None):
        loans = db.query("SELECT p.idprestamo,p.fechaprestamo,CONCAT(u.nombres,' ',u.apellidos) AS usuario FROM dbo.Prestamo p INNER JOIN dbo.Usuario u ON u.idusuario=p.idusuario ORDER BY p.fechaprestamo DESC")
        if not loans: ui.snack(self.page, "No hay préstamos registrados.", "warning"); return
        prestamo = ui.dropdown_field("Préstamo *", [(str(p["idprestamo"]), f"#{p['idprestamo']} ? {p['usuario']} ? {ui.format_value(p.get('fechaprestamo'))[:10]}") for p in loans], str(row["idprestamo"]) if row else None, expand=True)
        monto = ui.form_field("Monto (Bs) *", f"{float(row.get('monto')):.2f}" if row and row.get('monto') is not None else "", keyboard_type=ft.KeyboardType.NUMBER, expand=True)
        motivo = ui.form_field("Motivo", row.get("motivo") if row else "Retraso en la devolucion", max_length=50, expand=True)
        fecha = ui.form_field("Fecha multa", ui.format_value(row.get("fechamulta"))[:10] if row else ui.today_text(), expand=True)
        estado = ui.dropdown_field("Estado pago", [(s,s) for s in ["Pendiente","Pagado"]], row.get("estadopago") if row else "Pendiente", width=180)
        def save(e=None):
            try:
                if not prestamo.value: raise ValueError("Seleccione el préstamo.")
                vals = (ui.parse_money(monto.value), (motivo.value or "").strip() or None, ui.parse_date(fecha.value) or date.today(), estado.value or "Pendiente", int(prestamo.value))
                if row: db.call_proc("sp_ActualizarMulta", vals + (row["idmulta"],)); msg="Multa actualizada."
                else: db.call_proc("sp_InsertarMulta", vals); msg="Multa registrada."
                self.page.pop_dialog(); ui.snack(self.page,msg,"success"); self.load()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        self.page.show_dialog(ui.dialog("Editar multa" if row else "Nueva multa",
            ft.Column([ui.field_row(prestamo), ui.field_row(monto, fecha), ui.field_row(motivo), ui.field_row(estado)], spacing=12),
            [ui.dialog_cancel(lambda: self.page.pop_dialog()), ui.dialog_save("Guardar", save)], width=660))


    # ---- Lectores (Usuarios) ----
    def _load_lectores(self):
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
                         ft.IconButton(icon=ft.Icons.EDIT, icon_color=TEAL, tooltip="Editar", width=32, height=32, on_click=lambda e,row=r: self._lector_dialog(row))])
        self.body.controls = [
            self._toolbar("Buscar lector por CI, nombre, correo o teléfono?", len(rows), extra=ui.primary_button("Nuevo lector", ft.Icons.PERSON_ADD, lambda: self._lector_dialog())),
            ui.data_table([("ID",45),("CI",80),("Lector",190),("Correo",180),("Teléfono",100),("Direcci?n",150),("Pr?st.",65),("Activos",85),("Acciones",65)], data, "No se encontraron lectores.")
        ]

    def _lector_dialog(self, row=None):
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
                if row:
                    db.call_proc("sp_ActualizarUsuario", vals + (row["idusuario"],)); msg="Lector actualizado."
                else:
                    db.call_proc("sp_InsertarUsuario", vals); msg="Lector registrado."
                self.page.pop_dialog(); ui.snack(self.page,msg,"success"); self.load()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        self.page.show_dialog(ui.dialog("Editar lector" if row else "Nuevo lector",
            ft.Column([ui.field_row(ci, telefono), ui.field_row(nombres), ui.field_row(apellidos), ui.field_row(correo), ui.field_row(direccion)], spacing=12),
            [ui.dialog_cancel(lambda: self.page.pop_dialog()), ui.dialog_save("Guardar", save)], width=640))
