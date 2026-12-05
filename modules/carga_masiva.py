"""Módulo de carga masiva de libros (script 8)."""
from __future__ import annotations

import csv, io, shutil
from datetime import datetime, date
from pathlib import Path

import flet as ft
import components as ui
import config
import db
from theme import AMBER, BLUE, BORDER, GREEN, GREEN_LIGHT, MUTED, NAVY, RED, RED_LIGHT, SLATE, TEAL, TEAL_LIGHT, TEXT, WHITE

HEADER = ["isbn","titulo","aniopublicacion","edicion","categoria","descripcion_categoria","editorial","pais","autores","nacionalidades","tipos_participacion","codigoinventario","estado","ubicacion"]
SAMPLE = ["978-0307474728","Cien años de soledad","1967","Primera edicion","Novela","Novela latinoamericana","Sudamericana","Colombia","Gabriel|Garcia Marquez","Colombia","Autor","EJ-0001","Disponible","Estante A-1"]


class CargaMasivaModule:
    def __init__(self, app):
        self.app = app
        self.page = app.page
        self.lote: int | None = None
        self.source_path = ""
        self.status = ui.txt("Seleccione un archivo CSV/Excel para comenzar.", 11, MUTED)
        self.result_box = ft.Column([], spacing=12)
        self.history_box = ft.Column([], spacing=10)
        self.path_field = ui.form_field("Archivo de origen", hint=r"Ej.: C:\Users\Public\libros.csv", expand=True)
        self.delimiter = ui.dropdown_field("Delimitador", [(",", "Coma (,)"), (";", "Punto y coma (;)"), ("|", "Barra (|)"), ("\\t", "Tabulador")], ",", width=170)
        self.first_row = ui.form_field("Primera fila", "2", width=120)
        self.codepage = ui.dropdown_field("Codificación", [("65001","UTF-8 (65001)"), ("1252","Windows-1252")], "65001", width=190)
        self.chk_crear = ft.Checkbox(label="Crear categorías/editoriales/autores faltantes", value=True)
        self.chk_actualizar = ft.Checkbox(label="Actualizar libros/ejemplares existentes", value=True)
        self.chk_detener = ft.Checkbox(label="Detener al primer error", value=False)
        self.validate_btn = ui.primary_button("Validar archivo", ft.Icons.FACT_CHECK, self._validate)

    def build(self):
        self.path_field.value = self.source_path
        header = ui.page_header("Carga masiva de libros", "Importe libros y ejemplares desde CSV o Excel con validación previa.", [
            ui.secondary_button("Actualizar historial", ft.Icons.REFRESH, self._load_history)
        ])

        file_card = ui.card(ft.Column([
            ft.Row([self.path_field,
                    ft.FilledButton(content="Seleccionar archivo", icon=ft.Icons.UPLOAD_FILE, bgcolor=TEAL, color=WHITE, height=48, on_click=self._pick_file)], spacing=10),
            ft.Row([self.delimiter, self.first_row, self.codepage], spacing=10, wrap=True, run_spacing=8),
            ft.Row([self.validate_btn, ui.secondary_button("Descargar plantilla", ft.Icons.DOWNLOAD, self._download_template), self.status], spacing=10, wrap=True, run_spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        ], spacing=12), padding=16)

        format_card = ui.card(ft.Column([
            ui.txt("Formato esperado", 13, TEXT, ft.FontWeight.BOLD),
            ui.txt("Una fila por libro/ejemplar. Primera fila = encabezado. El ISBN puede repetirse para varios ejemplares.", 12, SLATE),
            ft.Container(bgcolor="#F8FAFC", border=ft.Border.all(1,BORDER), border_radius=9, padding=10, content=ui.txt(",".join(HEADER), 10, NAVY)),
            ui.txt("Autores: Nombres|Apellidos separados por ';'. Nacionalidades/tipos en el mismo orden. Fechas: 1967, 1967-05-30 o 30/05/1967. Estados: Disponible, Prestado, Baja, Dañado.", 10, MUTED),
            ui.txt(f"Los archivos se copian a {config.upload_dir()} para que SQL Server los lea (BULK INSERT).", 10, MUTED),
        ], spacing=8), bgcolor="#F8FAFC", padding=16, shadow=False)

        options_card = ui.card(ft.Column([ui.txt("Opciones al confirmar", 13, TEXT, ft.FontWeight.BOLD), self.chk_crear, self.chk_actualizar, self.chk_detener], spacing=5), padding=16, shadow=False)

        self._load_history(update=False)
        return ft.Column([
            header, file_card,
            ft.Row([ft.Container(format_card, expand=3), ft.Container(options_card, expand=2)], spacing=14, vertical_alignment=ft.CrossAxisAlignment.START),
            self.result_box,
            ui.section_card("Historial de lotes", self.history_box, "Últimas cargas realizadas"),
        ], spacing=14)

    async def _pick_file(self, e=None):
        try:
            files = await self.app.file_picker().pick_files(dialog_title="Seleccione archivo de libros",
                file_type=ft.FilePickerFileType.CUSTOM, allowed_extensions=["csv","txt","xlsx","xls"], allow_multiple=False)
        except Exception as ex:
            ui.snack(self.page, f"No se pudo abrir el selector: {ex}", "error"); return
        if not files: return
        f = files[0]
        if f.path:
            self.source_path = f.path
        elif getattr(f, "bytes", None):
            suffix = Path(f.name).suffix or ".csv"
            target = config.upload_dir() / f"seleccion_{datetime.now():%Y%m%d_%H%M%S}{suffix}"
            target.write_bytes(f.bytes)
            self.source_path = str(target)
        else:
            ui.snack(self.page, "Archivo sin ruta accesible.", "warning"); return
        self.path_field.value = self.source_path
        self.status.value = f"Archivo listo: {Path(self.source_path).name}"; self.status.color = GREEN
        self.page.update()

    async def _download_template(self, e=None):
        buf = io.StringIO(); w = csv.writer(buf, lineterminator="\n"); w.writerow(HEADER); w.writerow(SAMPLE)
        data = buf.getvalue().encode("utf-8")
        try:
            target = await self.app.file_picker().save_file(dialog_title="Guardar plantilla", file_name="plantilla_libros.csv",
                file_type=ft.FilePickerFileType.CUSTOM, allowed_extensions=["csv"], src_bytes=data)
        except Exception as ex:
            ui.snack(self.page, f"No se pudo guardar plantilla: {ex}", "error"); return
        if target: ui.snack(self.page, f"Plantilla guardada: {target}", "success")

    def _prepare_source(self) -> Path:
        raw = (self.path_field.value or "").strip().strip('"')
        if not raw: raise ValueError("Seleccione un archivo.")
        src = Path(raw)
        if not src.exists(): raise ValueError("El archivo no existe.")
        suffix = src.suffix.lower()
        if suffix not in (".csv",".txt",".xlsx",".xls"): raise ValueError("Formato no admitido. Use CSV, TXT, XLSX o XLS.")
        out_dir = config.upload_dir(); stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if suffix in (".csv",".txt"):
            target = out_dir / f"libros_{stamp}{suffix}"; shutil.copy2(src, target); return target
        if suffix == ".xlsx":
            return self._xlsx_to_csv(src, out_dir / f"libros_{stamp}.csv")
        return self._xls_to_csv(src, out_dir / f"libros_{stamp}.csv")

    @staticmethod
    def _cell(v):
        if v is None: return ""
        if isinstance(v, datetime): return v.strftime("%Y-%m-%d")
        if isinstance(v, date): return v.strftime("%Y-%m-%d")
        if isinstance(v, float) and v.is_integer(): return str(int(v))
        return str(v).strip()

    def _xlsx_to_csv(self, src: Path, target: Path) -> Path:
        from openpyxl import load_workbook
        wb = load_workbook(src, read_only=True, data_only=True); ws = wb.active
        with target.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            for row in ws.iter_rows(values_only=True):
                vals = [self._cell(v) for v in (row or [])]
                if any(vals): w.writerow(vals)
        wb.close(); return target

    def _xls_to_csv(self, src: Path, target: Path) -> Path:
        import xlrd
        wb = xlrd.open_workbook(str(src)); sh = wb.sheet_by_index(0)
        with target.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            for i in range(sh.nrows):
                row = [self._cell(v) for v in sh.row_values(i)]
                if any(row): w.writerow(row)
        return target

    def _validate(self):
        try:
            self.status.value = "Validando archivo?"; self.status.color = BLUE
            self.validate_btn.disabled = True; self.page.update()
            prepared = self._prepare_source()
            try: first_row = int((self.first_row.value or "2").strip())
            except ValueError: raise ValueError("La primera fila debe ser un número.")
            if first_row < 1: raise ValueError("La primera fila debe ser >= 1.")
            sets = db.run_sets("""
                EXEC dbo.sp_CargaMasivaLibro_Validar @RutaArchivo=?, @Delimitador=?, @Codepage=?, @PrimeraFila=?
            """, (str(prepared), self.delimiter.value or ",", self.codepage.value or "65001", first_row), autocommit=True)
            lote_id = None; summary=[]; errors=[]
            for rs in sets:
                if not rs: continue
                keys = rs[0].keys()
                if "idlote" in keys and lote_id is None: lote_id = int(rs[0]["idlote"])
                elif "concepto" in keys: summary = rs
                elif "mensaje" in keys and "fila" in keys: errors = rs
            if lote_id is None: raise ValueError("No se obtuvo el ID del lote.")
            self.lote = lote_id
            self.status.value = f"Lote #{lote_id} validado."; self.status.color = GREEN
            self._render_result(lote_id, summary, errors, confirmed=False)
            self._load_history()
        except Exception as ex:
            self.status.value = "Error en validación."; self.status.color = RED
            self.result_box.controls = [ui.error_state(db.format_error(ex), on_retry=self._validate)]
        finally:
            self.validate_btn.disabled = False; self.page.update()

    def _confirm(self):
        if not self.lote: ui.snack(self.page, "Primero valide un archivo.", "warning"); return
        def do():
            try:
                self.status.value = f"Confirmando lote #{self.lote}?"; self.status.color = BLUE; self.page.update()
                sets = db.run_sets("""
                    EXEC dbo.sp_CargaMasivaLibro_Confirmar @IdLote=?, @CrearFaltantes=?, @ActualizarExistentes=?, @DetenerSiError=?
                """, (self.lote, bool(self.chk_crear.value), bool(self.chk_actualizar.value), bool(self.chk_detener.value)), autocommit=True)
                lote_row={}; actions=[]; errors=[]
                for rs in sets:
                    if not rs: continue
                    keys = rs[0].keys()
                    if "idlote" in keys: lote_row = rs[0]
                    elif "accion" in keys: actions = rs
                    elif "mensaje" in keys and "fila" in keys: errors = rs
                state = lote_row.get("estado","CARGADO")
                self.status.value = f"Lote #{self.lote}: {state}."; self.status.color = GREEN if not errors else AMBER
                self._render_result(self.lote, [], errors, confirmed=True, lote_row=lote_row, actions=actions)
                self._load_history(); self.page.update()
            except Exception as ex:
                self.status.value = "Error al confirmar."; self.status.color = RED
                self.result_box.controls = [ui.error_state(db.format_error(ex), on_retry=self._confirm)]; self.page.update()
        ui.confirm(self.page, "Confirmar carga masiva", f"Se aplicará el lote #{self.lote} a las tablas definitivas. Las filas válidas se cargarán y las erróneas se reportarán.", do, confirm_label="Confirmar carga")

    def _render_result(self, lote_id, summary, errors, confirmed, lote_row=None, actions=None):
        try:
            preview = db.query("""
                SELECT TOP 120 fila,isbn,titulo,categoria,editorial,codigoinventario,estado,estatus,mensaje
                FROM dbo.stg_Libro WHERE idlote=? ORDER BY fila,idstg
            """, (lote_id,))
        except Exception:
            preview = []
        controls = []
        title = f"Lote #{lote_id}"
        if lote_row:
            controls.append(ft.Row([ui.txt(title,16,TEXT,ft.FontWeight.BOLD), ui.estado_badge(lote_row.get("estado")), ft.Container(expand=True),
                                    ui.stat_chip("Total", lote_row.get("totalFilas",0)), ui.stat_chip("Ok", lote_row.get("filasOk",0), GREEN, GREEN_LIGHT),
                                    ui.stat_chip("Errores", lote_row.get("filasError",0), RED, RED_LIGHT)], spacing=8, wrap=True, run_spacing=8))
        else:
            controls.append(ui.txt(title,16,TEXT,ft.FontWeight.BOLD))
        if summary:
            chips = []
            for r in summary:
                c = str(r.get("concepto","")); v = r.get("cantidad")
                is_err = "error" in c.lower()
                chips.append(ui.stat_chip(c, v, RED if is_err else TEAL, RED_LIGHT if is_err else TEAL_LIGHT))
            controls.append(ft.Row(chips, spacing=8, wrap=True, run_spacing=8))
        if actions:
            controls.append(ft.Row([ui.txt("Acciones:",11,MUTED)] + [ui.stat_chip(str(a.get("accion","?")), a.get("cantidad"), GREEN, GREEN_LIGHT) for a in actions], spacing=8, wrap=True, run_spacing=8))
        if errors:
            controls.append(ft.Container(bgcolor=RED_LIGHT, border=ft.Border.all(1,"#FECACA"), border_radius=10, padding=12,
                content=ft.Row([ft.Icon(ft.Icons.WARNING,color=RED,size=20), ui.txt(f"{len(errors)} fila(s) con error. Corrija y vuelva a validar.",12,RED,ft.FontWeight.W_600)], spacing=8)))
            controls.append(ui.data_table([("Fila",60),("ISBN",120),("Título",240),("Mensaje",420)],
                [[r.get("fila","?"), r.get("isbn","?"), r.get("titulo","?"), r.get("mensaje","?")] for r in errors], "Sin errores."))
        controls.append(ui.txt("Vista previa", 13, TEXT, ft.FontWeight.BOLD))
        controls.append(ui.data_table([("Fila",55),("ISBN",115),("Título",240),("Categoría",110),("Editorial",110),("Código",110),("Estado",100)],
            [[r.get("fila","?"), r.get("isbn","?"), r.get("titulo","?"), r.get("categoria","?"), r.get("editorial","?"), r.get("codigoinventario","?"), ui.estado_badge(r.get("estatus"))] for r in preview], "Sin filas para mostrar."))
        btns = []
        if not confirmed:
            btns.append(ft.FilledButton(content="Confirmar carga", icon=ft.Icons.CLOUD_UPLOAD, bgcolor=GREEN, color=WHITE, height=42, on_click=lambda e: self._confirm()))
        btns.append(ft.OutlinedButton(content="Validar otro archivo", icon=ft.Icons.REFRESH, height=42, on_click=lambda e: self._reset()))
        controls.append(ft.Row(btns, spacing=9))
        self.result_box.controls = [ui.section_card("Resultado de carga masiva", ft.Column(controls, spacing=12), f"Procesado por procedimientos del script 8 ? Lote {lote_id}")]

    def _reset(self):
        self.lote = None; self.result_box.controls = []; self.status.value = "Seleccione un archivo para comenzar."; self.status.color = MUTED; self.page.update()

    def _load_history(self, update=True):
        try:
            rows = db.query("SELECT TOP 20 idlote,archivo,fechaInicio,estado,totalFilas,filasOk,filasError FROM dbo.CargaMasivaLote ORDER BY idlote DESC")
        except Exception as ex:
            self.history_box.controls = [ui.error_state(db.format_error(ex), on_retry=self._load_history)]
            if update: self.page.update()
            return
        data = [[f"#{r['idlote']}", Path(str(r.get('archivo') or '')).name, ui.format_value(r.get('fechaInicio'))[:16],
                 ui.estado_badge(r.get('estado')), r.get('totalFilas',0), r.get('filasOk',0), r.get('filasError',0),
                 ft.IconButton(icon=ft.Icons.VISIBILITY, icon_color=BLUE, tooltip="Ver", width=32, height=32, on_click=lambda e,lote=r['idlote']: self._load_lote(lote))]
                for r in rows]
        self.history_box.controls = [ui.data_table([("Lote",60),("Archivo",220),("Inicio",120),("Estado",140),("Total",60),("Ok",55),("Err",55),("Ver",55)], data, "Sin cargas realizadas.")]
        if update: self.page.update()

    def _load_lote(self, lote_id):
        try:
            lote_row = db.query_one("SELECT * FROM dbo.CargaMasivaLote WHERE idlote=?", (lote_id,))
            errors = db.query("SELECT fila,isbn,titulo,mensaje FROM dbo.stg_Libro WHERE idlote=? AND estatus='ERROR' ORDER BY fila,idstg", (lote_id,))
            self.lote = lote_id
            self._render_result(lote_id, [], errors, confirmed=True, lote_row=lote_row or {})
            self.status.value = f"Mostrando lote #{lote_id}."; self.status.color = BLUE; self.page.update()
        except Exception as ex:
            ui.snack(self.page, db.format_error(ex), "error")
