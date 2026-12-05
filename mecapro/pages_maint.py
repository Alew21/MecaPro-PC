"""Páginas de gestión: Equipos, Plan de mantenimiento y Órdenes de trabajo."""
from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QTextCharFormat
from PySide6.QtWidgets import (QAbstractItemView, QCalendarWidget, QCheckBox, QComboBox, QDateEdit, QDialog,
                               QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout, QHBoxLayout,
                               QHeaderView, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
                               QPlainTextEdit, QSpinBox, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from . import data as D
from . import pdf
from . import theme as T


def qdate(s):
    d = D.parse_date(s)
    return QDate(d.year, d.month, d.day) if d else QDate.currentDate()


def pydate(qd: QDate):
    return date(qd.year(), qd.month(), qd.day())


def make_table(headers, stretch_col=1, widths=None):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setAlternatingRowColors(True)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.verticalHeader().setVisible(False)
    t.setShowGrid(False)
    t.setSortingEnabled(True)
    hh = t.horizontalHeader()
    hh.setSectionResizeMode(QHeaderView.ResizeToContents)
    hh.setSectionResizeMode(stretch_col, QHeaderView.Stretch)
    for col, wd in (widths or {}).items():
        hh.setSectionResizeMode(col, QHeaderView.Interactive)
        t.setColumnWidth(col, wd)
    t.verticalHeader().setDefaultSectionSize(36)
    return t


def item(text, data=None, color=None, bold=False):
    it = QTableWidgetItem("" if text is None else str(text))
    if data is not None:
        it.setData(Qt.UserRole, data)
    if color:
        it.setForeground(QBrush(QColor(color)))
    if bold:
        f = it.font()
        f.setBold(True)
        it.setFont(f)
    return it


def selected_id(table):
    r = table.currentRow()
    if r < 0:
        return None
    it = table.item(r, 0)
    return it.data(Qt.UserRole) if it else None


def header(title, kicker, subtitle):
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 6)
    lay.setSpacing(2)
    lay.addWidget(T.label(kicker.upper(), "kicker"))
    lay.addWidget(T.label(title, "h1"))
    lay.addWidget(T.label(subtitle, "muted", True))
    return w


class Page(QWidget):
    def __init__(self, store, title, kicker, subtitle):
        super().__init__()
        self.setObjectName("page")
        self.store = store
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(28, 22, 28, 22)
        self.root.setSpacing(14)
        self.root.addWidget(header(title, kicker, subtitle))

    def refresh(self):
        pass


def ask_save(parent, title, default, filt):
    path, _ = QFileDialog.getSaveFileName(parent, title, default, filt)
    return path


# =============================================================================== Equipos

class EquipmentDialog(QDialog):
    def __init__(self, store, e=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Equipo")
        self.setMinimumWidth(560)
        self.store, self.e = store, dict(e or {})
        lay = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(9)
        self.f = {}
        for k, lbl in D.Store.EQ_COLS:
            if k == "tipo":
                w = QComboBox()
                w.setEditable(True)
                w.addItems(D.EQUIP_TYPES)
                w.setCurrentText(str(self.e.get(k, D.EQUIP_TYPES[0])))
            elif k == "criticidad":
                w = QComboBox()
                w.addItems(D.CRITICALITY)
                w.setCurrentText(str(self.e.get(k, D.CRITICALITY[1])))
            elif k == "notas":
                w = QPlainTextEdit(str(self.e.get(k, "")))
                w.setFixedHeight(70)
            else:
                w = QLineEdit(str(self.e.get(k, "")))
            self.f[k] = w
            form.addRow(lbl, w)
        lay.addLayout(form)
        self.template = QCheckBox("Crear plan de mantenimiento sugerido para este tipo de equipo")
        self.template.setChecked(not e)
        lay.addWidget(self.template)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Save).setText("Guardar")
        bb.button(QDialogButtonBox.Save).setObjectName("primary")
        bb.button(QDialogButtonBox.Cancel).setText("Cancelar")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def value(self):
        for k, w in self.f.items():
            if isinstance(w, QComboBox):
                self.e[k] = w.currentText()
            elif isinstance(w, QPlainTextEdit):
                self.e[k] = w.toPlainText()
            else:
                self.e[k] = w.text().strip()
        return self.e


class EquiposPage(Page):
    open_equipment = Signal(str)

    def __init__(self, store):
        super().__init__(store, "Equipos", "Activos", "Inventario de activos con historial, plan y órdenes asociadas.")
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar por TAG, nombre, tipo o ubicación…")
        self.search.textChanged.connect(self.refresh)
        bar.addWidget(self.search, 1)
        bar.addWidget(T.button("＋ Nuevo equipo", "primary", self.new))
        bar.addWidget(T.button("Editar", None, self.edit))
        bar.addWidget(T.button("Eliminar", "danger", self.remove))
        bar.addWidget(T.button("Importar Excel", None, self.import_xlsx))
        bar.addWidget(T.button("Exportar Excel", None, self.export_xlsx))
        self.root.addLayout(bar)
        split = QSplitter(Qt.Horizontal)
        self.table = make_table(["TAG", "Nombre", "Tipo", "Ubicación", "Criticidad", "Tareas", "Alertas", "OT abiertas"])
        self.table.doubleClicked.connect(self.edit)
        self.table.itemSelectionChanged.connect(self.show_detail)
        split.addWidget(self.table)
        self.detail = T.Card("Detalle")
        self.detail_info = T.label("Selecciona un equipo.", "muted", True)
        self.detail.add(self.detail_info)
        self.detail.add(T.label("Historial", "h2"))
        self.log = QListWidget()
        self.detail.add(self.log, 1)
        row = QHBoxLayout()
        row.addWidget(T.button("＋ Nota al historial", None, self.add_note))
        row.addWidget(T.button("Nueva OT correctiva", None, self.new_ot))
        row.addWidget(T.button("Ficha PDF", None, self.export_pdf))
        self.detail.add(row)
        row = QHBoxLayout()
        row.addWidget(T.button("＋ Rodamiento instalado (biblioteca)", None, self.add_bearing))
        row.addWidget(T.button("Quitar rodamiento", None, self.remove_bearing))
        self.detail.add(row)
        split.addWidget(self.detail)
        split.setSizes([760, 420])
        self.root.addWidget(split, 1)
        store.on_change(self.refresh)
        self.refresh()

    def refresh(self):
        q = self.search.text().lower().strip()
        sel = selected_id(self.table)
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        for e in self.store.equipos:
            text = " ".join(str(e.get(k, "")) for k in ("tag", "nombre", "tipo", "ubicacion")).lower()
            if q and q not in text:
                continue
            tasks = [t for t in self.store.tareas if t["equipo_id"] == e["id"]]
            al = [a for a in self.store.alerts() if a[0]["equipo_id"] == e["id"]]
            ots = [o for o in self.store.ordenes if o.get("equipo_id") == e["id"] and o["estado"] not in ("Cerrada", "Cancelada")]
            r = self.table.rowCount()
            self.table.insertRow(r)
            crit = str(e.get("criticidad", ""))
            ccol = T.RED if crit.startswith("A") else (T.AMBER if crit.startswith("B") else T.GREEN)
            venc = len([a for a in al if a[1] == "Vencida"])
            vals = [item(e.get("tag"), e["id"], T.ACCENT, True), item(e.get("nombre")), item(e.get("tipo")),
                    item(e.get("ubicacion")), item(crit, color=ccol), item(len(tasks)),
                    item(f"{venc} vencidas" if venc else (f"{len(al)} próximas" if al else "OK"),
                         color=T.RED if venc else (T.AMBER if al else T.GREEN)), item(len(ots))]
            for c, it in enumerate(vals):
                self.table.setItem(r, c, it)
            if e["id"] == sel:
                self.table.selectRow(r)
        self.table.setSortingEnabled(True)
        self.show_detail()

    def current(self):
        eid = selected_id(self.table)
        return self.store.equipo(eid) if eid else None

    def show_detail(self):
        e = self.current()
        self.log.clear()
        if not e:
            self.detail_info.setText("Selecciona un equipo para ver su ficha e historial.")
            return
        info = (f"<b style='font-size:14pt;color:{T.ACCENT}'>{pdf.esc(e.get('tag'))}</b> &nbsp; {pdf.esc(e.get('nombre'))}<br>"
                f"<span style='color:{T.MUTED}'>{pdf.esc(e.get('tipo'))} · {pdf.esc(e.get('ubicacion'))}</span><br><br>"
                f"Fabricante: {pdf.esc(e.get('fabricante'))} &nbsp; Modelo: {pdf.esc(e.get('modelo'))}<br>"
                f"Serie: {pdf.esc(e.get('serie'))} &nbsp; Potencia: {pdf.esc(e.get('potencia'))} kW &nbsp; RPM: {pdf.esc(e.get('rpm'))}<br>"
                f"Criticidad: {pdf.esc(e.get('criticidad'))}")
        rods = e.get("rodamientos", [])
        if rods:
            from . import catalog as K
            parts = []
            for code in rods:
                b = K.find_bearing(code)
                parts.append(f"<b style='color:{T.ACCENT}'>{pdf.esc(code)}</b>" + (f" ({b.d:g}×{b.D:g}×{b.B:g})" if b else ""))
            info += "<br><br>Rodamientos: " + ", ".join(parts)
        self.detail_info.setText(info)
        for lg in e.get("log", []):
            it = QListWidgetItem(f"{D.fmt_date(lg['fecha'])}  ·  {lg.get('tipo', '')}\n{lg.get('texto', '')}")
            self.log.addItem(it)
        if not e.get("log"):
            self.log.addItem("Sin registros todavía. Al cerrar una OT se registra aquí automáticamente.")

    def add_bearing(self):
        e = self.current()
        if not e:
            return
        from .pages_library import BearingPicker
        b = BearingPicker.pick(self)
        if b and b.designation not in e.setdefault("rodamientos", []):
            e["rodamientos"].append(b.designation)
            self.store.save()

    def remove_bearing(self):
        e = self.current()
        if not e or not e.get("rodamientos"):
            return
        code, ok = QInputDialog.getItem(self, "Quitar rodamiento", "Rodamiento:", e["rodamientos"], 0, False)
        if ok:
            e["rodamientos"].remove(code)
            self.store.save()

    def new(self):
        dlg = EquipmentDialog(self.store, None, self)
        if dlg.exec():
            e = self.store.upsert_equipo(dlg.value())
            if dlg.template.isChecked():
                n = self.store.apply_template(e["id"], e.get("tipo"))
                if n:
                    QMessageBox.information(self, "Plan creado", f"Se crearon {n} tareas de mantenimiento sugeridas.")

    def edit(self):
        e = self.current()
        if not e:
            return
        dlg = EquipmentDialog(self.store, e, self)
        if dlg.exec():
            v = dlg.value()
            self.store.upsert_equipo(v)
            if dlg.template.isChecked():
                self.store.apply_template(v["id"], v.get("tipo"))

    def remove(self):
        e = self.current()
        if e and QMessageBox.question(self, "Eliminar", f"¿Eliminar {e.get('tag')} y su plan de mantenimiento?") == QMessageBox.Yes:
            self.store.delete_equipo(e["id"])

    def add_note(self):
        e = self.current()
        if not e:
            return
        txt, ok = QInputDialog.getMultiLineText(self, "Historial", "Nota / evento:")
        if ok and txt.strip():
            self.store.add_log(e["id"], txt.strip())
            self.store.save()

    def new_ot(self):
        e = self.current()
        if not e:
            return
        desc, ok = QInputDialog.getText(self, "Nueva OT correctiva", "Describe la falla o el trabajo:")
        if ok and desc.strip():
            o = self.store.new_ot(equipo_id=e["id"], tipo="Correctiva", prioridad="Alta", descripcion=desc.strip())
            QMessageBox.information(self, "OT creada", f"Se creó la orden {o['numero']}.")

    def import_xlsx(self):
        path, _ = QFileDialog.getOpenFileName(self, "Importar desde Excel", "", "Excel (*.xlsx)")
        if path:
            try:
                ne, nt = self.store.import_excel(path)
                QMessageBox.information(self, "Importado", f"Equipos nuevos: {ne}\nTareas nuevas: {nt}")
            except Exception as ex:  # noqa: BLE001
                QMessageBox.warning(self, "Error", f"No se pudo importar: {ex}")

    def export_xlsx(self):
        path = ask_save(self, "Exportar a Excel", "MecaPro_mantenimiento.xlsx", "Excel (*.xlsx)")
        if path:
            self.store.export_excel(path)
            QMessageBox.information(self, "Exportado", "Archivo de Excel guardado (hojas Equipos, Plan y Órdenes).")

    def export_pdf(self):
        e = self.current()
        if not e:
            return
        path = ask_save(self, "Ficha del equipo", f"Ficha_{e.get('tag', 'equipo')}.pdf", "PDF (*.pdf)")
        if not path:
            return
        body = "<h2>Datos técnicos</h2>" + pdf.kv([(lbl, e.get(k, "")) for k, lbl in D.Store.EQ_COLS])
        tasks = [t for t in self.store.tareas if t["equipo_id"] == e["id"]]
        body += "<h2>Plan de mantenimiento</h2>" + pdf.table(
            ["Tarea", "Tipo", "Frecuencia", "Última", "Próxima", "Estado"],
            [[t["descripcion"], t.get("tipo"), f"{t['frecuencia_dias']} días", D.fmt_date(t.get("ultima")),
              D.fmt_date(self.store.next_due(t)), self.store.task_status(t)[0]] for t in tasks])
        body += "<h2>Historial</h2>" + pdf.table(["Fecha", "Tipo", "Detalle", "Horas", "Costo"],
                                                 [[D.fmt_date(l["fecha"]), l.get("tipo"), l.get("texto"), l.get("horas", 0),
                                                   l.get("costo", 0)] for l in e.get("log", [])])
        pdf.save_pdf(path, pdf.document(f"Ficha de equipo {e.get('tag', '')}", e.get("nombre", ""), body,
                                        self.store.settings.get("planta", "")))
        QMessageBox.information(self, "PDF", "Ficha guardada.")


# =============================================================================== Plan

class TaskDialog(QDialog):
    def __init__(self, store, t=None, parent=None, equipo_id=None):
        super().__init__(parent)
        self.setWindowTitle("Tarea de mantenimiento")
        self.setMinimumWidth(580)
        self.store, self.t = store, dict(t or {"equipo_id": equipo_id})
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.eq = QComboBox()
        for e in store.equipos:
            self.eq.addItem(store.equipo_label(e["id"]), e["id"])
        if self.t.get("equipo_id"):
            self.eq.setCurrentIndex(max(self.eq.findData(self.t["equipo_id"]), 0))
        self.desc = QLineEdit(self.t.get("descripcion", ""))
        self.tipo = QComboBox()
        self.tipo.addItems(D.TASK_TYPES)
        self.tipo.setCurrentText(self.t.get("tipo", "Preventivo"))
        freq_row = QHBoxLayout()
        self.freq = QSpinBox()
        self.freq.setRange(1, 3650)
        self.freq.setValue(int(self.t.get("frecuencia_dias", 30)))
        self.freq.setSuffix(" días")
        self.preset = QComboBox()
        self.preset.addItem("Elegir…")
        self.preset.addItems(D.FREQ_PRESETS)
        self.preset.currentTextChanged.connect(lambda s: s in D.FREQ_PRESETS and self.freq.setValue(D.FREQ_PRESETS[s]))
        freq_row.addWidget(self.freq, 1)
        freq_row.addWidget(self.preset)
        self.has_last = QCheckBox("Ya se ha ejecutado")
        self.last = QDateEdit(qdate(self.t.get("ultima") or self.t.get("inicio")))
        self.last.setCalendarPopup(True)
        self.last.setDisplayFormat("dd/MM/yyyy")
        self.has_last.setChecked(bool(self.t.get("ultima")))
        self.resp = QLineEdit(self.t.get("responsable", ""))
        self.dur = QDoubleSpinBox()
        self.dur.setRange(0, 1000)
        self.dur.setValue(float(self.t.get("duracion_h") or 1))
        self.dur.setSuffix(" h")
        self.rep = QLineEdit(self.t.get("repuestos", ""))
        self.steps = QPlainTextEdit("\n".join(self.t.get("pasos", [])))
        self.steps.setPlaceholderText("Un paso por línea (se convierte en la lista de verificación de la OT)")
        self.steps.setFixedHeight(90)
        self.active = QCheckBox("Activa")
        self.active.setChecked(self.t.get("activa", True))
        form.addRow("Equipo", self.eq)
        form.addRow("Tarea", self.desc)
        form.addRow("Tipo", self.tipo)
        form.addRow("Frecuencia", freq_row)
        form.addRow(self.has_last, self.last)
        form.addRow("Responsable", self.resp)
        form.addRow("Duración estimada", self.dur)
        form.addRow("Repuestos / insumos", self.rep)
        form.addRow("Pasos", self.steps)
        form.addRow("", self.active)
        lay.addLayout(form)
        lay.addWidget(T.label("Si no se ha ejecutado, la fecha indica cuándo debe hacerse por primera vez.", "muted", True))
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Save).setText("Guardar")
        bb.button(QDialogButtonBox.Cancel).setText("Cancelar")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def accept(self):
        if self.eq.count() == 0:
            QMessageBox.warning(self, "Sin equipos", "Primero registra un equipo.")
            return
        if not self.desc.text().strip():
            QMessageBox.warning(self, "Falta la tarea", "Escribe la descripción de la tarea.")
            return
        super().accept()

    def value(self):
        d = pydate(self.last.date()).isoformat()
        self.t.update(equipo_id=self.eq.currentData(), descripcion=self.desc.text().strip(), tipo=self.tipo.currentText(),
                      frecuencia_dias=self.freq.value(), ultima=d if self.has_last.isChecked() else None,
                      inicio=None if self.has_last.isChecked() else d, responsable=self.resp.text().strip(),
                      duracion_h=self.dur.value(), repuestos=self.rep.text().strip(),
                      pasos=[s for s in self.steps.toPlainText().splitlines() if s.strip()], activa=self.active.isChecked())
        return self.t


class PlanPage(Page):
    def __init__(self, store):
        super().__init__(store, "Plan de mantenimiento", "Programación",
                         "Tareas por frecuencia con alertas automáticas y generación de órdenes de trabajo.")
        bar = QHBoxLayout()
        self.filter = QComboBox()
        self.filter.addItems(["Todas", "Vencidas", "Próximas", "Al día", "Inactivas"])
        self.filter.currentIndexChanged.connect(self.refresh)
        self.eq_filter = QComboBox()
        self.eq_filter.currentIndexChanged.connect(self.refresh)
        bar.addWidget(T.label("Mostrar", "muted"))
        bar.addWidget(self.filter)
        bar.addWidget(self.eq_filter, 1)
        bar.addWidget(T.button("＋ Nueva tarea", "primary", self.new))
        bar.addWidget(T.button("Editar", None, self.edit))
        bar.addWidget(T.button("Eliminar", "danger", self.remove))
        bar.addWidget(T.button("Generar OT", None, self.gen_ot, "Crea la orden de trabajo de la tarea seleccionada"))
        bar.addWidget(T.button("OT de todo lo pendiente", None, self.gen_all))
        bar.addWidget(T.button("PDF", None, self.export_pdf))
        self.root.addLayout(bar)
        split = QSplitter(Qt.Horizontal)
        self.table = make_table(["Estado", "Tarea", "Equipo", "Tipo", "Frecuencia", "Última", "Próxima", "Días", "OT"],
                                stretch_col=8, widths={1: 330, 2: 190, 3: 105})
        self.table.doubleClicked.connect(self.edit)
        split.addWidget(self.table)
        cal_card = T.Card("Calendario", "Los días con tareas programadas aparecen resaltados. Haz clic en un día para verlas.")
        self.cal = QCalendarWidget()
        self.cal.setGridVisible(False)
        self.cal.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        self.cal.currentPageChanged.connect(lambda *_: self.paint_calendar())
        self.cal.clicked.connect(self.day_clicked)
        cal_card.add(self.cal)
        self.day_list = QListWidget()
        cal_card.add(self.day_list, 1)
        split.addWidget(cal_card)
        self.cal.setMinimumHeight(270)
        split.setSizes([880, 320])
        self.root.addWidget(split, 1)
        store.on_change(self.refresh)
        self.refresh()

    def refresh(self):
        cur = self.eq_filter.currentData()
        self.eq_filter.blockSignals(True)
        self.eq_filter.clear()
        self.eq_filter.addItem("Todos los equipos", None)
        for e in self.store.equipos:
            self.eq_filter.addItem(self.store.equipo_label(e["id"]), e["id"])
        self.eq_filter.setCurrentIndex(max(self.eq_filter.findData(cur), 0))
        self.eq_filter.blockSignals(False)
        mode = self.filter.currentText()
        eqf = self.eq_filter.currentData()
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        for t in sorted(self.store.tareas, key=lambda x: self.store.next_due(x)):
            st, days = self.store.task_status(t)
            if not t.get("activa", True):
                st = "Inactiva"
            want = {"Vencidas": "Vencida", "Próximas": "Próxima", "Al día": "Al día", "Inactivas": "Inactiva"}.get(mode)
            if want and st != want:
                continue
            if eqf and t["equipo_id"] != eqf:
                continue
            col = {"Vencida": T.RED, "Próxima": T.AMBER, "Al día": T.GREEN}.get(st, T.MUTED)
            ot = self.store.open_ot_for_task(t["id"])
            r = self.table.rowCount()
            self.table.insertRow(r)
            vals = [item(("● " + st), t["id"], col, True), item(t["descripcion"]), item(self.store.equipo_label(t["equipo_id"])),
                    item(t.get("tipo")), item(f"{t['frecuencia_dias']} d"), item(D.fmt_date(t.get("ultima"))),
                    item(D.fmt_date(self.store.next_due(t))), item(days, color=col), item(ot["numero"] if ot else "—", color=T.ACCENT)]
            vals[7].setData(Qt.DisplayRole, days)
            for c, it in enumerate(vals):
                self.table.setItem(r, c, it)
        self.table.setSortingEnabled(True)
        self.paint_calendar()

    def paint_calendar(self):
        y, m = self.cal.yearShown(), self.cal.monthShown()
        start = date(y, m, 1) - timedelta(days=7)
        end = date(y, m, 28) + timedelta(days=14)
        self.cal.setDateTextFormat(QDate(), QTextCharFormat())
        self.occ = self.store.occurrences(start, end)
        for d, tasks in self.occ.items():
            fmt = QTextCharFormat()
            late = any(self.store.task_status(t)[0] == "Vencida" and d == self.store.next_due(t) for t in tasks)
            fmt.setBackground(QBrush(QColor(T.RED if late else T.ACCENT2).darker(180)))
            fmt.setForeground(QBrush(QColor("#FFFFFF")))
            fmt.setFontWeight(700)
            self.cal.setDateTextFormat(QDate(d.year, d.month, d.day), fmt)

    def day_clicked(self, qd):
        d = pydate(qd)
        self.day_list.clear()
        tasks = getattr(self, "occ", {}).get(d, [])
        if not tasks:
            self.day_list.addItem(f"{D.fmt_date(d)}: sin tareas programadas")
        for t in tasks:
            self.day_list.addItem(f"{self.store.equipo_label(t['equipo_id'])}\n   {t['descripcion']}")

    def current(self):
        tid = selected_id(self.table)
        return self.store.tarea(tid) if tid else None

    def new(self):
        if not self.store.equipos:
            QMessageBox.information(self, "Sin equipos", "Registra primero un equipo en la sección Equipos.")
            return
        dlg = TaskDialog(self.store, None, self, self.eq_filter.currentData())
        if dlg.exec():
            self.store.upsert_tarea(dlg.value())

    def edit(self):
        t = self.current()
        if t:
            dlg = TaskDialog(self.store, t, self)
            if dlg.exec():
                self.store.upsert_tarea(dlg.value())

    def remove(self):
        t = self.current()
        if t and QMessageBox.question(self, "Eliminar", f"¿Eliminar la tarea «{t['descripcion']}»?") == QMessageBox.Yes:
            self.store.delete_tarea(t["id"])

    def gen_ot(self):
        t = self.current()
        if not t:
            return
        o, new = self.store.ot_from_task(t)
        QMessageBox.information(self, "Orden de trabajo", f"{'Se creó' if new else 'Ya existe'} la orden {o['numero']}.")

    def gen_all(self):
        created = self.store.auto_generate_ots()
        QMessageBox.information(self, "Órdenes de trabajo", f"Se crearon {len(created)} órdenes para tareas vencidas o próximas.")

    def export_pdf(self):
        path = ask_save(self, "Plan de mantenimiento", "Plan_de_mantenimiento.pdf", "PDF (*.pdf)")
        if not path:
            return
        rows = []
        for t in sorted(self.store.tareas, key=lambda x: self.store.next_due(x)):
            st, days = self.store.task_status(t)
            rows.append([self.store.equipo_label(t["equipo_id"]), t["descripcion"], t.get("tipo"), f"{t['frecuencia_dias']} d",
                         D.fmt_date(t.get("ultima")), D.fmt_date(self.store.next_due(t)), st, t.get("responsable", "")])
        body = "<h2>Programa</h2>" + pdf.table(["Equipo", "Tarea", "Tipo", "Frec.", "Última", "Próxima", "Estado", "Responsable"], rows)
        pdf.save_pdf(path, pdf.document("Plan de mantenimiento", f"{len(rows)} tareas", body, self.store.settings.get("planta", "")), True)
        QMessageBox.information(self, "PDF", "Plan guardado.")


# =============================================================================== Órdenes

class OTDialog(QDialog):
    def __init__(self, store, o, parent=None):
        super().__init__(parent)
        self.store, self.o = store, dict(o)
        self.setWindowTitle(f"Orden de trabajo {o['numero']}")
        self.setMinimumWidth(680)
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(T.label(o["numero"], "h1"))
        top.addStretch(1)
        top.addWidget(T.Badge(o["estado"]))
        lay.addLayout(top)
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(8)
        self.eq = QComboBox()
        self.eq.addItem("— Sin equipo —", None)
        for e in store.equipos:
            self.eq.addItem(store.equipo_label(e["id"]), e["id"])
        self.eq.setCurrentIndex(max(self.eq.findData(o.get("equipo_id")), 0))
        self.tipo = QComboBox()
        self.tipo.addItems(D.OT_TYPES)
        self.tipo.setCurrentText(o.get("tipo", "Correctiva"))
        self.prio = QComboBox()
        self.prio.addItems(D.PRIORITIES)
        self.prio.setCurrentText(o.get("prioridad", "Media"))
        self.estado = QComboBox()
        self.estado.addItems([s for s in D.OT_STATES if s != "Cerrada"] + (["Cerrada"] if o["estado"] == "Cerrada" else []))
        self.estado.setCurrentText(o["estado"])
        self.prog = QDateEdit(qdate(o.get("programada")))
        self.prog.setCalendarPopup(True)
        self.prog.setDisplayFormat("dd/MM/yyyy")
        self.tec = QLineEdit(o.get("tecnico", ""))
        self.horas = QDoubleSpinBox()
        self.horas.setRange(0, 10000)
        self.horas.setValue(float(o.get("horas") or 0))
        self.horas.setSuffix(" h")
        self.costo = QDoubleSpinBox()
        self.costo.setRange(0, 1e10)
        self.costo.setDecimals(0)
        self.costo.setValue(float(o.get("costo") or 0))
        self.costo.setPrefix("$ ")
        for i, (lbl, w) in enumerate([("Equipo", self.eq), ("Tipo", self.tipo), ("Prioridad", self.prio), ("Estado", self.estado),
                                      ("Programada", self.prog), ("Técnico", self.tec), ("Horas hombre", self.horas),
                                      ("Costo", self.costo)]):
            grid.addWidget(T.label(lbl, "muted"), i // 2 * 2, i % 2)
            grid.addWidget(w, i // 2 * 2 + 1, i % 2)
        lay.addLayout(grid)
        self.desc = QPlainTextEdit(o.get("descripcion", ""))
        self.desc.setFixedHeight(64)
        self.rep = QLineEdit(o.get("repuestos", ""))
        self.trab = QPlainTextEdit(o.get("trabajo", ""))
        self.trab.setPlaceholderText("Trabajo realizado, hallazgos, mediciones…")
        self.trab.setFixedHeight(80)
        lay.addWidget(T.label("Descripción", "muted"))
        lay.addWidget(self.desc)
        lay.addWidget(T.label("Repuestos / materiales", "muted"))
        lay.addWidget(self.rep)
        self.checks = []
        if o.get("checklist"):
            lay.addWidget(T.label("Lista de verificación", "muted"))
            for c in o["checklist"]:
                cb = QCheckBox(c["texto"])
                cb.setChecked(c.get("hecho", False))
                self.checks.append(cb)
                lay.addWidget(cb)
        lay.addWidget(T.label("Trabajo realizado", "muted"))
        lay.addWidget(self.trab)
        row = QHBoxLayout()
        row.addWidget(T.button("Imprimir / PDF", None, self.to_pdf))
        row.addStretch(1)
        self.close_btn = T.button("✔ Cerrar OT", "primary", self.close_ot)
        self.close_btn.setEnabled(o["estado"] != "Cerrada")
        row.addWidget(self.close_btn)
        row.addWidget(T.button("Guardar", None, self.save))
        row.addWidget(T.button("Cancelar", None, self.reject))
        lay.addLayout(row)

    def collect(self):
        self.o.update(equipo_id=self.eq.currentData(), tipo=self.tipo.currentText(), prioridad=self.prio.currentText(),
                      estado=self.estado.currentText(), programada=pydate(self.prog.date()).isoformat(), tecnico=self.tec.text(),
                      horas=self.horas.value(), costo=self.costo.value(), descripcion=self.desc.toPlainText(),
                      repuestos=self.rep.text(), trabajo=self.trab.toPlainText())
        if self.checks:
            self.o["checklist"] = [{"texto": cb.text(), "hecho": cb.isChecked()} for cb in self.checks]
        return self.o

    def save(self):
        self.store.update_ot(self.collect())
        self.accept()

    def close_ot(self):
        self.collect()
        if self.checks and not all(cb.isChecked() for cb in self.checks):
            if QMessageBox.question(self, "Lista incompleta", "Hay pasos sin marcar. ¿Cerrar de todas formas?") != QMessageBox.Yes:
                return
        if not self.o.get("trabajo", "").strip():
            txt, ok = QInputDialog.getMultiLineText(self, "Cerrar OT", "Describe brevemente el trabajo realizado:")
            if not ok:
                return
            self.o["trabajo"] = txt
        self.store.close_ot(self.o)
        msg = "Orden cerrada y registrada en el historial del equipo."
        if self.o.get("tarea_id"):
            t = self.store.tarea(self.o["tarea_id"])
            if t:
                msg += f"\nPróxima ejecución de la tarea: {D.fmt_date(self.store.next_due(t))}"
        QMessageBox.information(self, "OT cerrada", msg)
        self.accept()

    def to_pdf(self):
        self.collect()
        path = ask_save(self, "Orden de trabajo", f"{self.o['numero']}.pdf", "PDF (*.pdf)")
        if path:
            pdf.save_pdf(path, pdf.ot_html(self.store, self.o))
            QMessageBox.information(self, "PDF", "Orden guardada en PDF lista para imprimir.")


class OrdenesPage(Page):
    def __init__(self, store):
        super().__init__(store, "Órdenes de trabajo", "Ejecución",
                         "Crea, asigna, ejecuta y cierra OT. Al cerrar una preventiva se reprograma su tarea.")
        bar = QHBoxLayout()
        self.filter = QComboBox()
        self.filter.addItems(["Pendientes", "Todas"] + D.OT_STATES)
        self.filter.currentIndexChanged.connect(self.refresh)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar…")
        self.search.textChanged.connect(self.refresh)
        bar.addWidget(self.filter)
        bar.addWidget(self.search, 1)
        bar.addWidget(T.button("＋ Nueva OT", "primary", self.new))
        bar.addWidget(T.button("Abrir", None, self.open))
        bar.addWidget(T.button("Eliminar", "danger", self.remove))
        bar.addWidget(T.button("Exportar Excel", None, self.export))
        self.root.addLayout(bar)
        self.table = make_table(["N.º", "Descripción", "Equipo", "Tipo", "Prioridad", "Estado", "Programada", "Técnico", "Cerrada"],
                                widths={2: 230})
        self.table.doubleClicked.connect(self.open)
        self.root.addWidget(self.table, 1)
        store.on_change(self.refresh)
        self.refresh()

    def refresh(self):
        mode = self.filter.currentText()
        q = self.search.text().lower()
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        for o in self.store.ordenes:
            if mode == "Pendientes" and o["estado"] in ("Cerrada", "Cancelada"):
                continue
            if mode not in ("Pendientes", "Todas") and o["estado"] != mode:
                continue
            if q and q not in (o["numero"] + o.get("descripcion", "") + self.store.equipo_label(o.get("equipo_id"))).lower():
                continue
            late = o["estado"] not in ("Cerrada", "Cancelada") and (D.parse_date(o.get("programada")) or D.today()) < D.today()
            r = self.table.rowCount()
            self.table.insertRow(r)
            vals = [item(o["numero"], o["id"], T.ACCENT, True), item(o.get("descripcion")), item(self.store.equipo_label(o.get("equipo_id"))),
                    item(o.get("tipo")), item(o.get("prioridad"), color=T.Badge.COLORS.get(o.get("prioridad"))),
                    item(o["estado"], color=T.Badge.COLORS.get(o["estado"]), bold=True),
                    item(D.fmt_date(o.get("programada")) + ("  ⚠" if late else ""), color=T.RED if late else None),
                    item(o.get("tecnico")), item(D.fmt_date(o.get("cerrada")))]
            for c, it in enumerate(vals):
                self.table.setItem(r, c, it)
        self.table.setSortingEnabled(True)

    def new(self):
        o = self.store.new_ot()
        OTDialog(self.store, o, self).exec()

    def open(self):
        oid = selected_id(self.table)
        o = self.store.orden(oid) if oid else None
        if o:
            OTDialog(self.store, o, self).exec()

    def remove(self):
        oid = selected_id(self.table)
        if oid and QMessageBox.question(self, "Eliminar", "¿Eliminar esta orden de trabajo?") == QMessageBox.Yes:
            self.store.delete_ot(oid)

    def export(self):
        path = ask_save(self, "Exportar a Excel", "MecaPro_mantenimiento.xlsx", "Excel (*.xlsx)")
        if path:
            self.store.export_excel(path)
            QMessageBox.information(self, "Exportado", "Archivo de Excel guardado.")
