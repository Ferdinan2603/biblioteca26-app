"""Módulo Catálogo: libros, ejemplares, autores, categorías y editoriales."""
from __future__ import annotations

import flet as ft
import components as ui
import db
from theme import BLUE, BORDER, GREEN, MUTED, RED, SLATE, TEAL, TEXT

TABS = [
    ("libros", "Libros", ft.Icons.MENU_BOOK),
    ("ejemplares", "Ejemplares", ft.Icons.INVENTORY_2),
    ("autores", "Autores", ft.Icons.PERSON),
    ("categorias", "Categorías", ft.Icons.CATEGORY),
    ("editoriales", "Editoriales", ft.Icons.BUSINESS),
]


class CatalogoModule:
    def __init__(self, app):
        self.app = app
        self.page = app.page
        self.active = "libros"
        self.query = ""
        self.body = ft.Column([], spacing=14)
        self.nav = None

    def build(self):
        header = ui.page_header("Catálogo", "Consulte, registre y actualice el material bibliogr?fico.", [
            ui.secondary_button("Actualizar", ft.Icons.REFRESH, lambda: self.load()),
            ui.primary_button("Nuevo registro", ft.Icons.ADD, self._add_current),
        ])
        self.load(update=False)
        self.nav = ui.SubNav(TABS, self.active, self._select)
        return ft.Column([header, self.nav.control, self.body], spacing=16)

    def _select(self, key):
        self.active = key
        self.query = ""
        if self.nav:
            self.nav.refresh(key)
        self.load()

    def _add_current(self):
        {"libros": self._book_dialog, "ejemplares": self._ejemplar_dialog, "autores": self._autor_dialog,
         "categorias": self._categoria_dialog, "editoriales": self._editorial_dialog}[self.active]()

    def load(self, update=True):
        try:
            {"libros": self._load_libros, "ejemplares": self._load_ejemplares, "autores": self._load_autores,
             "categorias": self._load_categorias, "editoriales": self._load_editoriales}[self.active]()
        except Exception as exc:
            self.body.controls = [ui.error_state(db.format_error(exc), on_retry=self.load)]
        if update:
            self.page.update()

    def _toolbar(self, hint, count):
        search = ui.search_field(hint, self.query)
        def submit():
            self.query = search.value or ""
            self.load()
        search.on_submit = lambda e: submit()
        return ft.Row([search, ui.search_button(submit), ui.secondary_button("Limpiar", ft.Icons.CLOSE, self._clear), ui.stat_chip("Registros", count)],
                      spacing=9, vertical_alignment=ft.CrossAxisAlignment.CENTER, wrap=True, run_spacing=8)

    def _clear(self):
        self.query = ""
        self.load()

    # ---- Libros ----
    def _load_libros(self):
        p = f"%{self.query.strip()}%"
        rows = db.query("""
            SELECT l.idlibro,l.isbn,l.titulo,l.aniopublicacion,l.edicion,l.idcategoria,l.ideditorial,
                   c.nombre AS categoria, e.nombre AS editorial,
                   (SELECT COUNT(*) FROM dbo.Ejemplar ej WHERE ej.idlibro=l.idlibro) AS ejemplares,
                   (SELECT COUNT(*) FROM dbo.Ejemplar ej WHERE ej.idlibro=l.idlibro AND ej.estado='Disponible') AS disponibles,
                   (SELECT STRING_AGG(CONCAT(a.nombres,' ',a.apellidos,' (',la.tipoparticipacion,')'), ', ')
                      FROM dbo.LibroAutor la INNER JOIN dbo.Autor a ON a.idautor=la.idautor WHERE la.idlibro=l.idlibro) AS autores
            FROM dbo.Libro l
            INNER JOIN dbo.Categoria c ON c.idcategoria=l.idcategoria
            INNER JOIN dbo.Editorial e ON e.ideditorial=l.ideditorial
            WHERE l.titulo LIKE ? OR l.isbn LIKE ? OR c.nombre LIKE ? OR e.nombre LIKE ?
               OR EXISTS(SELECT 1 FROM dbo.LibroAutor la INNER JOIN dbo.Autor a ON a.idautor=la.idautor
                         WHERE la.idlibro=l.idlibro AND (a.nombres LIKE ? OR a.apellidos LIKE ?))
            ORDER BY l.titulo
        """, (p, p, p, p, p, p))
        data = []
        for r in rows:
            anio = r.get("aniopublicacion")
            data.append([
                f"#{r['idlibro']}", r.get("isbn"), r.get("titulo"), r.get("categoria"), r.get("editorial"),
                anio.year if hasattr(anio, "year") else (anio or "—"),
                f"{r.get('disponibles',0)}/{r.get('ejemplares',0)}", r.get("autores") or "Sin autores",
                ft.Row([
                    ft.IconButton(icon=ft.Icons.EDIT, icon_color=TEAL, tooltip="Editar", width=32, height=32, on_click=lambda e, row=r: self._book_dialog(row)),
                    ft.IconButton(icon=ft.Icons.PEOPLE, icon_color=BLUE, tooltip="Autores", width=32, height=32, on_click=lambda e, row=r: self._book_authors_dialog(row)),
                ], spacing=0),
            ])
        self.body.controls = [self._toolbar("Buscar por título, ISBN, autor, categoría o editorial?", len(rows)),
            ui.data_table([("ID",45),("ISBN",110),("Título",210),("Categoría",110),("Editorial",115),("Año",55),("Disp.",60),("Autores",210),("Acciones",78)], data, "No se encontraron libros.")]

    def _book_dialog(self, row=None):
        cats = db.query("SELECT idcategoria,nombre FROM dbo.Categoria ORDER BY nombre")
        eds = db.query("SELECT ideditorial,nombre FROM dbo.Editorial ORDER BY nombre")
        if not cats or not eds:
            ui.snack(self.page, "Primero registre una categoría y una editorial.", "warning"); return
        isbn = ui.form_field("ISBN *", row.get("isbn") if row else "", max_length=20, expand=True)
        titulo = ui.form_field("Título *", row.get("titulo") if row else "", max_length=100, expand=True)
        anio_val = ""
        if row and row.get("aniopublicacion"):
            d = row["aniopublicacion"]
            anio_val = str(d.year) if hasattr(d, "year") else str(d)
        anio = ui.form_field("Año/publicación", anio_val, hint="1967 o 1967-05-30", expand=True)
        edicion = ui.form_field("Edición", row.get("edicion") if row else "Primera edicion", max_length=30, expand=True)
        categoria = ui.dropdown_field("Categoría *", [(str(c["idcategoria"]), c["nombre"]) for c in cats], str(row["idcategoria"]) if row else None, expand=True)
        editorial = ui.dropdown_field("Editorial *", [(str(e["ideditorial"]), e["nombre"]) for e in eds], str(row["ideditorial"]) if row else None, expand=True)

        def save(e=None):
            try:
                vals = (ui.required(isbn.value,"ISBN"), ui.required(titulo.value,"Título"), ui.parse_publication_date(anio.value),
                        (edicion.value or "").strip() or None, int(categoria.value or 0), int(editorial.value or 0))
                if not vals[4] or not vals[5]: raise ValueError("Seleccione categoría y editorial.")
                if row:
                    db.call_proc("sp_ActualizarLibro", vals + (row["idlibro"],)); msg="Libro actualizado."
                else:
                    db.call_proc("sp_InsertarLibro", vals); msg="Libro registrado."
                self.page.pop_dialog(); ui.snack(self.page, msg, "success"); self.load()
            except Exception as exc:
                ui.snack(self.page, db.format_error(exc), "error")

        self.page.show_dialog(ui.dialog("Editar libro" if row else "Nuevo libro", ft.Column([
            ui.field_row(isbn), ui.field_row(titulo), ui.field_row(anio, edicion), ui.field_row(categoria, editorial)
        ], spacing=12), [ui.dialog_cancel(lambda: self.page.pop_dialog()), ui.dialog_save("Guardar", save)], width=660))

    def _book_authors_dialog(self, row):
        links_box = ft.Column([], spacing=8)
        authors = db.query("SELECT idautor,nombres,apellidos FROM dbo.Autor ORDER BY apellidos,nombres")

        def refresh():
            links = db.query("""
                SELECT a.idautor,a.nombres,a.apellidos,la.tipoparticipacion
                FROM dbo.LibroAutor la INNER JOIN dbo.Autor a ON a.idautor=la.idautor
                WHERE la.idlibro=? ORDER BY a.apellidos,a.nombres
            """, (row["idlibro"],))
            if not links:
                links_box.controls = [ui.txt("Este libro no tiene autores asociados.", 12, MUTED)]
            else:
                ctrls = []
                for lk in links:
                    role = ui.dropdown_field("Rol", [(r,r) for r in ["Autor","Coautor","Editor","Traductor","Ilustrador"]], lk.get("tipoparticipacion") or "Autor", width=150)
                    def change_role(ev, aid=lk["idautor"], dd=role):
                        try:
                            db.call_proc("sp_ActualizarLibroAutor", (row["idlibro"], aid, dd.value or "Autor"))
                            ui.snack(self.page, "Participaci?n actualizada.", "success")
                        except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
                    role.on_select = change_role
                    ctrls.append(ft.Container(bgcolor="#F8FAFC", border=ft.Border.all(1,BORDER), border_radius=9, padding=8,
                        content=ft.Row([ft.Icon(ft.Icons.PERSON, size=17, color=TEAL),
                            ui.txt(f"{lk['nombres']} {lk['apellidos']}", 12, TEXT, ft.FontWeight.W_600, max_lines=1),
                            ft.Container(expand=True), role,
                            ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color=RED, tooltip="Quitar", width=32, height=32,
                                          on_click=lambda e, aid=lk["idautor"]: self._remove_author(row["idlibro"], aid, refresh)),
                        ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER)))
                links_box.controls = ctrls

        author_dd = ui.dropdown_field("Autor", [(str(a["idautor"]), f"{a['apellidos']}, {a['nombres']}") for a in authors], hint="Seleccione autor", expand=True) if authors else None
        role_dd = ui.dropdown_field("Participaci?n", [(r,r) for r in ["Autor","Coautor","Editor","Traductor","Ilustrador"]], "Autor", width=150)

        def add(e=None):
            if not author_dd or not author_dd.value: ui.snack(self.page, "Seleccione un autor.", "warning"); return
            try:
                db.call_proc("sp_InsertarLibroAutor", (row["idlibro"], int(author_dd.value), role_dd.value or "Autor"))
                author_dd.value = None; refresh(); self.page.update(); ui.snack(self.page, "Autor agregado.", "success")
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")

        refresh()
        add_row = ft.Row([ft.Container(author_dd, expand=True), role_dd, ui.primary_button("Agregar", ft.Icons.ADD, add)], spacing=9) if author_dd else ui.txt("No hay autores registrados.", 12, MUTED)
        self.page.show_dialog(ui.dialog(f"Autores de ?{row.get('titulo','Libro')}?",
            ft.Column([links_box, ft.Divider(height=1, color=BORDER), add_row], spacing=12),
            [ft.TextButton(content="Cerrar", on_click=lambda e: self.page.pop_dialog())], width=680))

    def _remove_author(self, idlibro, idautor, refresh):
        def do():
            try:
                db.execute("DELETE FROM dbo.LibroAutor WHERE idlibro=? AND idautor=?", (idlibro, idautor))
                refresh(); self.page.update(); ui.snack(self.page, "Autor quitado.", "success")
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        ui.confirm(self.page, "Quitar autor", "¿Quitar este autor del libro?", do, confirm_label="Quitar", danger=True)

    # ---- Ejemplares ----
    def _load_ejemplares(self):
        p = f"%{self.query.strip()}%"
        rows = db.query("""
            SELECT e.idejemplar,e.codigoinventario,e.estado,e.ubicacion,e.idlibro,l.titulo,l.isbn
            FROM dbo.Ejemplar e INNER JOIN dbo.Libro l ON l.idlibro=e.idlibro
            WHERE e.codigoinventario LIKE ? OR l.titulo LIKE ? OR l.isbn LIKE ? OR e.ubicacion LIKE ?
            ORDER BY l.titulo, e.codigoinventario
        """, (p,p,p,p))
        data = [[f"#{r['idejemplar']}", r.get("codigoinventario"), r.get("titulo"), r.get("isbn"), ui.estado_badge(r.get("estado")), r.get("ubicacion") or "Sin asignar",
                 ft.IconButton(icon=ft.Icons.EDIT, icon_color=TEAL, tooltip="Editar", width=32, height=32, on_click=lambda e,row=r: self._ejemplar_dialog(row))]
                for r in rows]
        self.body.controls = [self._toolbar("Buscar por código, título, ISBN o ubicación?", len(rows)),
            ui.data_table([("ID",50),("Código",120),("Libro",260),("ISBN",115),("Estado",100),("Ubicación",140),("Acciones",70)], data, "No se encontraron ejemplares.")]

    def _ejemplar_dialog(self, row=None):
        books = db.query("SELECT idlibro,titulo,isbn FROM dbo.Libro ORDER BY titulo")
        if not books: ui.snack(self.page, "Primero registre un libro.", "warning"); return
        codigo = ui.form_field("Código inventario *", row.get("codigoinventario") if row else "", max_length=20, expand=True)
        estado = ui.dropdown_field("Estado *", [(s,s) for s in ["Disponible","Prestado","Baja","Dañado"]], row.get("estado") if row else "Disponible", width=180)
        ubicacion = ui.form_field("Ubicación", row.get("ubicacion") if row else "", max_length=50, expand=True)
        libro = ui.dropdown_field("Libro *", [(str(b["idlibro"]), f"{b['titulo']} ? {b['isbn']}") for b in books], str(row["idlibro"]) if row else None, expand=True)

        def save(e=None):
            try:
                vals = (ui.required(codigo.value,"Código inventario"), estado.value or "Disponible", (ubicacion.value or "").strip() or None, int(libro.value or 0))
                if not vals[3]: raise ValueError("Seleccione un libro.")
                if row: db.call_proc("sp_ActualizarEjemplar", vals + (row["idejemplar"],)); msg="Ejemplar actualizado."
                else: db.call_proc("sp_InsertarEjemplar", vals); msg="Ejemplar registrado."
                self.page.pop_dialog(); ui.snack(self.page, msg, "success"); self.load()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        self.page.show_dialog(ui.dialog("Editar ejemplar" if row else "Nuevo ejemplar",
            ft.Column([ui.field_row(codigo), ui.field_row(libro), ui.field_row(estado, ubicacion)], spacing=12),
            [ui.dialog_cancel(lambda: self.page.pop_dialog()), ui.dialog_save("Guardar", save)], width=660))

    # ---- Autores ----
    def _load_autores(self):
        p = f"%{self.query.strip()}%"
        rows = db.query("""
            SELECT a.idautor,a.nombres,a.apellidos,a.nacionalidad,
                   (SELECT COUNT(*) FROM dbo.LibroAutor la WHERE la.idautor=a.idautor) AS obras
            FROM dbo.Autor a WHERE a.nombres LIKE ? OR a.apellidos LIKE ? OR a.nacionalidad LIKE ?
            ORDER BY a.apellidos,a.nombres
        """, (p,p,p))
        data = [[f"#{r['idautor']}", r.get("nombres"), r.get("apellidos"), r.get("nacionalidad") or "Desconocida", r.get("obras",0),
                 ft.IconButton(icon=ft.Icons.EDIT, icon_color=TEAL, tooltip="Editar", width=32, height=32, on_click=lambda e,row=r: self._autor_dialog(row))] for r in rows]
        self.body.controls = [self._toolbar("Buscar por nombre o nacionalidad?", len(rows)),
            ui.data_table([("ID",50),("Nombres",220),("Apellidos",220),("Nacionalidad",160),("Obras",70),("Acciones",70)], data, "No se encontraron autores.")]

    def _autor_dialog(self, row=None):
        nombres = ui.form_field("Nombres *", row.get("nombres") if row else "", max_length=80, expand=True)
        apellidos = ui.form_field("Apellidos *", row.get("apellidos") if row else "", max_length=80, expand=True)
        nac = ui.form_field("Nacionalidad", row.get("nacionalidad") if row else "", max_length=50, expand=True)
        def save(e=None):
            try:
                vals = (ui.required(nombres.value,"Nombres"), ui.required(apellidos.value,"Apellidos"), (nac.value or "").strip() or None)
                if row: db.call_proc("sp_ActualizarAutor", vals + (row["idautor"],)); msg="Autor actualizado."
                else: db.call_proc("sp_InsertarAutor", vals); msg="Autor registrado."
                self.page.pop_dialog(); ui.snack(self.page,msg,"success"); self.load()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        self.page.show_dialog(ui.dialog("Editar autor" if row else "Nuevo autor",
            ft.Column([ui.field_row(nombres), ui.field_row(apellidos), ui.field_row(nac)], spacing=12),
            [ui.dialog_cancel(lambda: self.page.pop_dialog()), ui.dialog_save("Guardar", save)], width=560))

    # ---- Categorías ----
    def _load_categorias(self):
        p = f"%{self.query.strip()}%"
        rows = db.query("""
            SELECT c.idcategoria,c.nombre,c.descripcion,(SELECT COUNT(*) FROM dbo.Libro l WHERE l.idcategoria=c.idcategoria) AS libros
            FROM dbo.Categoria c WHERE c.nombre LIKE ? OR c.descripcion LIKE ? ORDER BY c.nombre
        """, (p,p))
        data = [[f"#{r['idcategoria']}", r.get("nombre"), r.get("descripcion") or "Sin descripción", r.get("libros",0),
                 ft.IconButton(icon=ft.Icons.EDIT, icon_color=TEAL, tooltip="Editar", width=32, height=32, on_click=lambda e,row=r: self._categoria_dialog(row))] for r in rows]
        self.body.controls = [self._toolbar("Buscar categorías?", len(rows)),
            ui.data_table([("ID",55),("Nombre",230),("Descripción",430),("Libros",70),("Acciones",70)], data, "No se encontraron categorías.")]

    def _categoria_dialog(self, row=None):
        nombre = ui.form_field("Nombre *", row.get("nombre") if row else "", max_length=50, expand=True)
        desc = ui.form_field("Descripción", row.get("descripcion") if row else "", max_length=100, expand=True)
        def save(e=None):
            try:
                vals = (ui.required(nombre.value,"Nombre"), (desc.value or "").strip() or None)
                if row: db.call_proc("sp_ActualizarCategoria", vals + (row["idcategoria"],)); msg="Categoría actualizada."
                else: db.call_proc("sp_InsertarCategoria", vals); msg="Categoría registrada."
                self.page.pop_dialog(); ui.snack(self.page,msg,"success"); self.load()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        self.page.show_dialog(ui.dialog("Editar categoría" if row else "Nueva categoría",
            ft.Column([ui.field_row(nombre), ui.field_row(desc)], spacing=12),
            [ui.dialog_cancel(lambda: self.page.pop_dialog()), ui.dialog_save("Guardar", save)], width=560))

    # ---- Editoriales ----
    def _load_editoriales(self):
        p = f"%{self.query.strip()}%"
        rows = db.query("""
            SELECT e.ideditorial,e.nombre,e.pais,(SELECT COUNT(*) FROM dbo.Libro l WHERE l.ideditorial=e.ideditorial) AS libros
            FROM dbo.Editorial e WHERE e.nombre LIKE ? OR e.pais LIKE ? ORDER BY e.nombre
        """, (p,p))
        data = [[f"#{r['ideditorial']}", r.get("nombre"), r.get("pais") or "Desconocido", r.get("libros",0),
                 ft.IconButton(icon=ft.Icons.EDIT, icon_color=TEAL, tooltip="Editar", width=32, height=32, on_click=lambda e,row=r: self._editorial_dialog(row))] for r in rows]
        self.body.controls = [self._toolbar("Buscar editoriales?", len(rows)),
            ui.data_table([("ID",55),("Nombre",330),("País",190),("Libros",70),("Acciones",70)], data, "No se encontraron editoriales.")]

    def _editorial_dialog(self, row=None):
        nombre = ui.form_field("Nombre *", row.get("nombre") if row else "", max_length=50, expand=True)
        pais = ui.form_field("País", row.get("pais") if row else "", max_length=20, expand=True)
        def save(e=None):
            try:
                vals = (ui.required(nombre.value,"Nombre"), (pais.value or "").strip() or None)
                if row: db.call_proc("sp_ActualizarEditorial", vals + (row["ideditorial"],)); msg="Editorial actualizada."
                else: db.call_proc("sp_InsertarEditorial", vals); msg="Editorial registrada."
                self.page.pop_dialog(); ui.snack(self.page,msg,"success"); self.load()
            except Exception as ex: ui.snack(self.page, db.format_error(ex), "error")
        self.page.show_dialog(ui.dialog("Editar editorial" if row else "Nueva editorial",
            ft.Column([ui.field_row(nombre), ui.field_row(pais)], spacing=12),
            [ui.dialog_cancel(lambda: self.page.pop_dialog()), ui.dialog_save("Guardar", save)], width=560))
