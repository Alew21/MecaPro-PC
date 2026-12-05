"""Calculadoras, RCA, AMEF, biblioteca, materiales, asistente IA y ajustes."""
from __future__ import annotations

import html
import math
import threading

import matplotlib

matplotlib.use("QtAgg")
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from PySide6.QtCore import QObject, Qt, QTimer, Signal  # noqa: E402
from PySide6.QtGui import QColor, QPainter, QPen  # noqa: E402
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout,  # noqa: E402
                               QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QMessageBox, QPlainTextEdit, QScrollArea, QSpinBox, QSplitter, QStackedWidget,
                               QTableWidget, QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget)

from . import ai  # noqa: E402
from . import calculators as CALC  # noqa: E402
from . import data as D  # noqa: E402
from . import engine as E  # noqa: E402
from . import pdf  # noqa: E402
from . import theme as T  # noqa: E402
from .pages_maint import Page, ask_save, item, make_table, selected_id  # noqa: E402

matplotlib.rcParams.update({
    "figure.facecolor": T.CARD, "axes.facecolor": "#0A1124", "axes.edgecolor": T.LINE, "axes.labelcolor": T.MUTED,
    "xtick.color": T.MUTED, "ytick.color": T.MUTED, "text.color": T.TEXT, "axes.grid": True, "grid.color": "#18244A",
    "grid.linewidth": 0.8, "axes.titleweight": "bold", "axes.titlesize": 11, "font.size": 9,
    "axes.spines.top": False, "axes.spines.right": False})

COLORS = {"green": T.GREEN, "amber": T.AMBER, "red": T.RED}


def scroll(widget):
    sa = QScrollArea()
    sa.setWidgetResizable(True)
    sa.setWidget(widget)
    return sa


# =============================================================================== Calculadoras

class NumBox(QDoubleSpinBox):
    """Campo numérico que no muestra ceros sobrantes (690 en vez de 690.000)."""

    def textFromValue(self, v):
        txt = f"{v:.{self.decimals()}f}".rstrip("0").rstrip(".")
        return txt if txt not in ("-0", "") else "0"

    def valueFromText(self, text):
        t = text.replace(self.suffix(), "").replace(",", ".").strip()
        try:
            return float(t)
        except ValueError:
            return self.value()

    def validate(self, text, pos):
        from PySide6.QtGui import QValidator
        t = text.replace(self.suffix(), "").replace(",", ".").strip()
        if t in ("", "-", ".", "-."):
            return QValidator.Intermediate, text, pos
        try:
            float(t)
            return QValidator.Acceptable, text, pos
        except ValueError:
            return QValidator.Invalid, text, pos


class CalculatorView(QWidget):
    back = Signal()

    def __init__(self, spec, materials, store):
        super().__init__()
        self.spec, self.materials, self.store = spec, materials, store
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        top.addWidget(T.button("‹ Calculadoras", None, self.back.emit))
        t = QVBoxLayout()
        t.addWidget(T.label(spec["cat"].upper(), "kicker"))
        t.addWidget(T.label(f'{spec["icon"]}  {spec["title"]}', "h1"))
        t.addWidget(T.label(spec["desc"], "muted", True))
        top.addLayout(t, 1)
        if spec["id"] in ("rodamientos", "frecuencias", "lubricacion"):
            top.addWidget(T.button("📚 Elegir de la biblioteca", "primary", self.pick_bearing))
        top.addWidget(T.button("Exportar PDF", None, self.export_pdf))
        lay.addLayout(top)
        split = QSplitter(Qt.Horizontal)
        left = T.Card("Datos de entrada")
        self.picked = T.label("", "muted", True)
        self.picked.setStyleSheet(f"color: {T.AMBER};")
        self.picked.hide()
        left.add(self.picked)
        form = QFormLayout()
        form.setSpacing(8)
        self.w = {}
        if spec.get("material"):
            self.mat = QComboBox()
            self.mat.addItem("Material: escribir valores a mano", None)
            for m in materials:
                self.mat.addItem(f'{m["name"]} ({m["condition"]})', m)
            self.mat.currentIndexChanged.connect(self.apply_material)
            form.addRow(self.mat)
        for inp in spec["inputs"]:
            kind = inp[0]
            if kind == CALC.NUM:
                _, key, lbl, default, unit, _ = inp
                w = NumBox()
                w.setRange(-1e9, 1e9)
                w.setDecimals(5)
                w.setValue(default)
                w.setSuffix(f"  {unit}" if unit else "")
                w.setKeyboardTracking(False)
                w.valueChanged.connect(self.compute)
            elif kind == CALC.CHOICE:
                _, key, lbl, opts, default = inp
                w = QComboBox()
                w.addItems([str(o) for o in opts])
                w.setCurrentText(str(default))
                w.currentTextChanged.connect(self.compute)
            else:
                _, key, lbl, default = inp
                w = QCheckBox()
                w.setChecked(default)
                w.toggled.connect(self.compute)
            self.w[key] = w
            form.addRow(lbl, w)
        if spec.get("dynamic_units"):
            self.w["cat"].currentTextChanged.connect(self.reload_units)
        left.add(form)
        left.add(T.label("Los resultados se actualizan al cambiar cualquier dato.", "muted", True))
        split.addWidget(scroll(left))
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        from .drawings import BearingFront
        self.bearing_draw = BearingFront()
        self.bearing_draw.setMinimumHeight(220)
        self.bearing_draw.hide()
        rl.addWidget(self.bearing_draw)
        self.res_card = T.Card("Resultados")
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(10)
        self.grid.setVerticalSpacing(8)
        self.res_card.add(self.grid)
        rl.addWidget(self.res_card)
        self.fig = Figure(figsize=(6, 4), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setMinimumHeight(330)
        self.plot_card = T.Card()
        self.plot_card.add(self.canvas)
        rl.addWidget(self.plot_card, 1)
        split.addWidget(scroll(right))
        split.setSizes([480, 720])
        lay.addWidget(split, 1)
        self.last = []
        self.compute()

    def pick_bearing(self):
        from .pages_library import BearingPicker
        b = BearingPicker.pick(self)
        if b:
            self.apply_bearing(b)

    def apply_bearing(self, b):
        """Llena los campos de la calculadora con un rodamiento de la biblioteca."""
        w = self.w
        sid = self.spec["id"]
        if sid == "rodamientos":
            w["type"].setCurrentText("Bolas" if b.f["ball"] else "Rodillos")
            w["C"].setValue(round(b.C, 1))
            w["C0"].setValue(round(b.C0, 1))
        elif sid == "frecuencias":
            w["n"].setValue(b.z)
            w["bd"].setValue(round(b.dw, 2))
            w["pd"].setValue(b.dm)
            w["ang"].setValue(0 if b.f["angle"] == 90 else b.f["angle"])
        elif sid == "lubricacion":
            fam = "Bolas (radial)" if b.f["ball"] else ("Rodillos cilíndricos" if b.family in ("cylindrical", "needle") else "Rodillos a rótula o cónicos")
            w["fam"].setCurrentText(fam)
            w["d"].setValue(b.d)
            w["D"].setValue(b.D)
            w["B"].setValue(b.B)
        self.picked.setText(f"Rodamiento de la biblioteca: <b>{b.designation}</b> ({b.f['title']}) · valores estimados ±15 %")
        self.picked.show()
        self.bearing_draw.set_bearing(b)
        self.bearing_draw.show()
        self.compute()

    def reload_units(self, cat):
        cb = self.w["src"]
        cb.blockSignals(True)
        cb.clear()
        cb.addItems([u[0] for u in E.UNITS[cat]])
        cb.blockSignals(False)
        self.compute()

    def apply_material(self):
        m = self.mat.currentData()
        if not m:
            return
        for key, val in (("sut", m["sut"]), ("sy", m["sy"]), ("sy_mat", m["sy"])):
            if key in self.w:
                self.w[key].setValue(val)

    def values(self):
        v = {}
        for k, w in self.w.items():
            v[k] = w.value() if isinstance(w, QDoubleSpinBox) else (w.isChecked() if isinstance(w, QCheckBox) else w.currentText())
        return v

    def compute(self, *_):
        while self.grid.count():
            it = self.grid.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        try:
            res, plot = self.spec["fn"](self.values())
        except (ValueError, ZeroDivisionError, OverflowError, KeyError) as ex:
            res, plot = [("Error", f"Datos fuera de rango ({ex})")], None
        self.last = []
        for i, r in enumerate(res):
            name = r[0]
            val = r[1]
            color = r[2] if len(r) > 2 else None
            if isinstance(val, tuple):
                val, color = val
            self.last.append((name, val))
            tile = QWidget()
            tile.setStyleSheet(f"background: #0A1124; border: 1px solid {T.LINE}; border-radius: 10px;")
            tl = QVBoxLayout(tile)
            tl.setContentsMargins(12, 8, 12, 8)
            tl.setSpacing(2)
            a = QLabel(name)
            a.setStyleSheet(f"color: {T.MUTED}; border: none; font-size: 9pt;")
            b = QLabel(str(val))
            b.setWordWrap(True)
            b.setTextInteractionFlags(Qt.TextSelectableByMouse)
            b.setStyleSheet(f"color: {COLORS.get(color, T.TEXT)}; border: none; font-size: 13pt; font-weight: 700;")
            tl.addWidget(a)
            tl.addWidget(b)
            self.grid.addWidget(tile, i // 2, i % 2)
            T.fade_in(tile, 260, i * 18)
        self.fig.clear()
        if plot:
            if isinstance(plot, tuple) and plot[0] == "multi3":
                axes = self.fig.subplots(3, 1, sharex=True)
                plot[1](axes)
            else:
                plot(self.fig.add_subplot(111))
            self.fig.tight_layout()
            self.plot_card.show()
        else:
            self.plot_card.hide()
        self.canvas.draw_idle()

    def export_pdf(self):
        path = ask_save(self, "Informe de cálculo", f'{self.spec["id"]}.pdf', "PDF (*.pdf)")
        if not path:
            return
        inputs = []
        for inp in self.spec["inputs"]:
            w = self.w[inp[1]]
            val = w.text() if isinstance(w, QDoubleSpinBox) else (("Sí" if w.isChecked() else "No") if isinstance(w, QCheckBox) else w.currentText())
            inputs.append((inp[2], val))
        body = "<h2>Datos de entrada</h2>" + pdf.kv(inputs) + "<h2>Resultados</h2>" + pdf.kv(self.last)
        if self.plot_card.isVisible():
            import base64
            import io
            buf = io.BytesIO()
            self.fig.savefig(buf, format="png", dpi=110, facecolor="white")
            body += f'<h2>Gráfica</h2><img width="620" src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}">'
        pdf.save_pdf(path, pdf.document(self.spec["title"], self.spec["desc"], body, self.store.settings.get("planta", "")))
        QMessageBox.information(self, "PDF", "Informe guardado.")


class CalculatorsPage(Page):
    def __init__(self, store, materials):
        super().__init__(store, "Calculadoras de ingeniería", "Diseño mecánico",
                         f"{len(CALC.SPECS)} calculadoras con las mismas fórmulas de la app del iPhone, gráficas e informes PDF.")
        self.materials = materials
        self.stack = QStackedWidget()
        self.root.addWidget(self.stack, 1)
        home = QWidget()
        hl = QVBoxLayout(home)
        hl.setContentsMargins(0, 0, 0, 0)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar calculadora…")
        self.search.textChanged.connect(self.filter)
        hl.addWidget(self.search)
        inner = QWidget()
        self.inner = QVBoxLayout(inner)
        self.inner.setContentsMargins(0, 6, 0, 0)
        self.cards = []
        cats = []
        for s in CALC.SPECS:
            if s["cat"] not in cats:
                cats.append(s["cat"])
        for ci, cat in enumerate(cats):
            lbl = T.label(cat.upper(), "kicker")
            self.inner.addWidget(lbl)
            g = QGridLayout()
            g.setSpacing(12)
            specs = [s for s in CALC.SPECS if s["cat"] == cat]
            for i, s in enumerate(specs):
                c = T.ClickableCard()
                cl = QVBoxLayout(c)
                cl.setContentsMargins(16, 14, 16, 14)
                ic = QLabel(s["icon"])
                ic.setStyleSheet(f"font-size: 20pt; color: {T.PALETTE[ci % len(T.PALETTE)]}; border: none; background: transparent;")
                cl.addWidget(ic)
                cl.addWidget(T.label(s["title"], "h2", True))
                cl.addWidget(T.label(s["desc"], "muted", True))
                c.setMinimumHeight(140)
                c.clicked.connect(lambda s=s: self.open(s))
                g.addWidget(c, i // 3, i % 3)
                self.cards.append((c, s, lbl))
            self.inner.addLayout(g)
        self.inner.addStretch(1)
        hl.addWidget(scroll(inner), 1)
        self.stack.addWidget(home)

    def filter(self, q):
        q = q.lower()
        for c, s, _ in self.cards:
            c.setVisible(not q or q in (s["title"] + s["desc"] + s["cat"]).lower())

    def open(self, spec):
        v = CalculatorView(spec, self.materials, self.store)
        v.back.connect(self.close_view)
        self.stack.addWidget(v)
        self.stack.setCurrentWidget(v)
        T.fade_in(v, 300)

    def open_by_id(self, cid, bearing=None):
        s = next((x for x in CALC.SPECS if x["id"] == cid), None)
        if s:
            self.close_view()
            self.open(s)
            if bearing is not None:
                self.stack.currentWidget().apply_bearing(bearing)

    def close_view(self):
        while self.stack.count() > 1:
            w = self.stack.widget(1)
            self.stack.removeWidget(w)
            w.deleteLater()
        self.stack.setCurrentIndex(0)


# =============================================================================== RCA

class Ishikawa(QWidget):
    def __init__(self):
        super().__init__()
        self.case = None
        self.setMinimumHeight(300)

    def set_case(self, c):
        self.case = c
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        if not self.case:
            p.setPen(QColor(T.MUTED))
            p.drawText(self.rect(), Qt.AlignCenter, "Crea un caso con «＋ Nuevo» para empezar el análisis.")
            return
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        head_w = min(190, w * 0.22)
        spine_y = h / 2
        x0, x1 = 20, w - head_w - 10
        p.setPen(QPen(QColor(T.ACCENT), 3))
        p.drawLine(int(x0), int(spine_y), int(x1), int(spine_y))
        p.setBrush(QColor(T.CARD2))
        p.setPen(QPen(QColor(T.ACCENT), 2))
        p.drawRoundedRect(int(x1), int(spine_y - 40), int(head_w), 80, 12, 12)
        p.setPen(QColor(T.TEXT))
        p.drawText(int(x1 + 8), int(spine_y - 36), int(head_w - 16), 72, Qt.AlignCenter | Qt.TextWordWrap,
                   self.case.get("problema") or self.case.get("titulo", "Problema"))
        cats = D.ISHIKAWA_M
        n = 3
        span = (x1 - x0) / n
        f = p.font()
        for i, cat in enumerate(cats):
            col = i % n
            top = i < n
            bx = x0 + span * (col + 0.75)
            by = 28 if top else h - 28
            p.setPen(QPen(QColor(T.PALETTE[i]), 2))
            p.drawLine(int(bx), int(by), int(bx + span * 0.25), int(spine_y))
            f.setBold(True)
            p.setFont(f)
            p.setPen(QColor(T.PALETTE[i]))
            p.drawText(int(bx - 70), int(by - 22 if top else by + 4), 140, 20, Qt.AlignCenter, cat)
            f.setBold(False)
            f.setPointSizeF(8.5)
            p.setFont(f)
            p.setPen(QColor(T.TEXT))
            causes = self.case.get("ishikawa", {}).get(cat, [])[:5]
            for j, cause in enumerate(causes):
                t = (j + 1) / (len(causes) + 1)
                cx = bx + span * 0.25 * t
                cy = by + (spine_y - by) * t
                p.setPen(QPen(QColor(T.LINE), 1))
                p.drawLine(int(cx - 70), int(cy), int(cx), int(cy))
                p.setPen(QColor(T.TEXT))
                p.drawText(int(cx - 175), int(cy - 9), 102, 18, Qt.AlignRight | Qt.AlignVCenter,
                           p.fontMetrics().elidedText(cause, Qt.ElideRight, 102))
            f.setPointSizeF(10.5)
            p.setFont(f)


class RCAPage(Page):
    def __init__(self, store):
        super().__init__(store, "Análisis de causa raíz (RCA)", "Confiabilidad",
                         "Ishikawa 6M, 5 porqués, causa raíz y plan de acción con seguimiento. Exportable a PDF.")
        split = QSplitter(Qt.Horizontal)
        left = T.Card("Casos")
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self.load)
        left.add(self.list, 1)
        left.add(T.hrow(T.button("＋ Nuevo", "primary", self.new), T.button("Eliminar", "danger", self.remove)))
        split.addWidget(left)
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        c1 = T.Card("Definición del problema")
        form = QFormLayout()
        self.titulo = QLineEdit()
        self.eq = QComboBox()
        self.problema = QPlainTextEdit()
        self.problema.setFixedHeight(60)
        self.impacto = QLineEdit()
        self.estado = QComboBox()
        self.estado.addItems(["Abierto", "En análisis", "Acciones en curso", "Cerrado"])
        form.addRow("Título", self.titulo)
        form.addRow("Equipo", self.eq)
        form.addRow("Problema (qué, dónde, cuándo)", self.problema)
        form.addRow("Impacto", self.impacto)
        form.addRow("Estado", self.estado)
        c1.add(form)
        rl.addWidget(c1)
        c2 = T.Card("Diagrama de Ishikawa (6M)", "Escribe una causa por línea en cada categoría.")
        self.fish = Ishikawa()
        c2.add(self.fish)
        g = QGridLayout()
        self.ish = {}
        for i, m in enumerate(D.ISHIKAWA_M):
            ed = QPlainTextEdit()
            ed.setFixedHeight(70)
            ed.setPlaceholderText(m)
            ed.textChanged.connect(self.live)
            self.ish[m] = ed
            g.addWidget(T.label(m, "muted"), (i // 3) * 2, i % 3)
            g.addWidget(ed, (i // 3) * 2 + 1, i % 3)
        c2.add(g)
        rl.addWidget(c2)
        c3 = T.Card("5 porqués")
        self.whys = []
        for i in range(5):
            ed = QLineEdit()
            ed.setPlaceholderText(f"¿Por qué? {i + 1}")
            self.whys.append(ed)
            c3.add(ed)
        self.causa = QLineEdit()
        self.causa.setPlaceholderText("Causa raíz identificada")
        self.causa.setStyleSheet(f"border-color: {T.AMBER};")
        c3.add(T.label("Causa raíz", "h2"))
        c3.add(self.causa)
        rl.addWidget(c3)
        c4 = T.Card("Plan de acción")
        self.acts = QTableWidget(0, 4)
        self.acts.setHorizontalHeaderLabels(["Acción", "Responsable", "Fecha", "Estado"])
        self.acts.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.acts.verticalHeader().setVisible(False)
        self.acts.setMinimumHeight(150)
        c4.add(self.acts)
        c4.add(T.hrow(T.button("＋ Acción", None, self.add_action), T.button("Quitar acción", None, self.del_action),
                      T.button("Crear OT de la acción", None, self.action_ot), None))
        rl.addWidget(c4)
        rl.addLayout(T.hrow(None, T.button("Exportar PDF", None, self.export_pdf), T.button("Guardar", "primary", self.save)))
        split.addWidget(scroll(right))
        split.setSizes([300, 900])
        self.root.addWidget(split, 1)
        self.right = right
        self.cur = None
        self.refresh()

    def refresh(self):
        self.list.blockSignals(True)
        self.list.clear()
        for c in self.store.rca:
            self.list.addItem(f"{c['titulo']}\n{D.fmt_date(c.get('fecha'))} · {c.get('estado', '')}")
        self.list.blockSignals(False)
        self.eq.clear()
        self.eq.addItem("—", None)
        for e in self.store.equipos:
            self.eq.addItem(self.store.equipo_label(e["id"]), e["id"])
        self.right.setEnabled(bool(self.store.rca))
        if not self.store.rca:
            self.cur = None
            self.fish.set_case(None)
        if self.store.rca:
            idx = next((i for i, c in enumerate(self.store.rca) if self.cur and c["id"] == self.cur["id"]), 0)
            self.list.setCurrentRow(idx)
            self.load(idx)

    def load(self, row):
        if row < 0 or row >= len(self.store.rca):
            return
        c = self.cur = dict(self.store.rca[row])
        self.titulo.setText(c["titulo"])
        self.eq.setCurrentIndex(max(self.eq.findData(c.get("equipo_id")), 0))
        self.problema.setPlainText(c.get("problema", ""))
        self.impacto.setText(c.get("impacto", ""))
        self.estado.setCurrentText(c.get("estado", "Abierto"))
        for m, ed in self.ish.items():
            ed.blockSignals(True)
            ed.setPlainText("\n".join(c.get("ishikawa", {}).get(m, [])))
            ed.blockSignals(False)
        for i, ed in enumerate(self.whys):
            ed.setText((c.get("whys") or [""] * 5)[i] if i < len(c.get("whys") or []) else "")
        self.causa.setText(c.get("causa_raiz", ""))
        self.acts.setRowCount(0)
        for a in c.get("acciones", []):
            self.add_action(a)
        self.fish.set_case(c)

    def collect(self):
        if not self.cur:
            return None
        c = self.cur
        c.update(titulo=self.titulo.text() or "Sin título", equipo_id=self.eq.currentData(), problema=self.problema.toPlainText(),
                 impacto=self.impacto.text(), estado=self.estado.currentText(),
                 ishikawa={m: [x.strip() for x in ed.toPlainText().splitlines() if x.strip()] for m, ed in self.ish.items()},
                 whys=[w.text() for w in self.whys], causa_raiz=self.causa.text())
        acts = []
        for r in range(self.acts.rowCount()):
            vals = [(self.acts.item(r, k).text() if self.acts.item(r, k) else "") for k in range(4)]
            if any(vals):
                acts.append(dict(zip(["accion", "responsable", "fecha", "estado"], vals)))
        c["acciones"] = acts
        return c

    def live(self):
        if self.cur:
            self.fish.set_case(self.collect())

    def new(self):
        c = self.store.new_rca()
        self.store.rca.insert(0, c)
        self.store.save()
        self.cur = c
        self.refresh()

    def save(self):
        c = self.collect()
        if c:
            self.store.upsert("rca", c)
            self.refresh()

    def remove(self):
        if self.cur and QMessageBox.question(self, "Eliminar", "¿Eliminar este análisis?") == QMessageBox.Yes:
            self.store.delete("rca", self.cur["id"])
            self.cur = None
            self.refresh()

    def add_action(self, a=None):
        a = a if isinstance(a, dict) else {"accion": "", "responsable": "", "fecha": D.today().isoformat(), "estado": "Pendiente"}
        r = self.acts.rowCount()
        self.acts.insertRow(r)
        for k, key in enumerate(["accion", "responsable", "fecha", "estado"]):
            self.acts.setItem(r, k, QTableWidgetItem(a.get(key, "")))

    def del_action(self):
        if self.acts.currentRow() >= 0:
            self.acts.removeRow(self.acts.currentRow())

    def action_ot(self):
        r = self.acts.currentRow()
        if r < 0 or not self.cur:
            return
        txt = self.acts.item(r, 0).text() if self.acts.item(r, 0) else ""
        o = self.store.new_ot(equipo_id=self.eq.currentData(), tipo="Mejora", prioridad="Alta",
                              descripcion=f"Acción RCA «{self.titulo.text()}»: {txt}",
                              tecnico=self.acts.item(r, 1).text() if self.acts.item(r, 1) else "")
        QMessageBox.information(self, "OT creada", f"Se creó la orden {o['numero']}.")

    def export_pdf(self):
        c = self.collect()
        if not c:
            return
        path = ask_save(self, "Informe RCA", f"RCA_{c['titulo']}.pdf", "PDF (*.pdf)")
        if not path:
            return
        body = "<h2>Problema</h2>" + pdf.kv([("Equipo", self.store.equipo_label(c.get("equipo_id"))), ("Descripción", c["problema"]),
                                             ("Impacto", c["impacto"]), ("Estado", c["estado"])])
        body += "<h2>Ishikawa (6M)</h2>" + pdf.table(["Categoría", "Causas"], [[m, "; ".join(v)] for m, v in c["ishikawa"].items()])
        body += "<h2>5 porqués</h2>" + pdf.table(["#", "¿Por qué?"], [[i + 1, w] for i, w in enumerate(c["whys"]) if w])
        body += f'<h2>Causa raíz</h2><div class="box"><b>{pdf.esc(c["causa_raiz"])}</b></div>'
        body += "<h2>Plan de acción</h2>" + pdf.table(["Acción", "Responsable", "Fecha", "Estado"],
                                                      [[a["accion"], a["responsable"], a["fecha"], a["estado"]] for a in c["acciones"]])
        pdf.save_pdf(path, pdf.document(f"Análisis de causa raíz: {c['titulo']}", D.fmt_date(c.get("fecha")), body,
                                        self.store.settings.get("planta", "")))
        QMessageBox.information(self, "PDF", "Informe RCA guardado.")


# =============================================================================== AMEF

class AMEFPage(Page):
    COLS = ["Equipo / componente", "Función", "Modo de falla", "Efecto", "Causa", "Controles actuales", "S", "O", "D", "RPN",
            "Acción recomendada", "Responsable"]

    def __init__(self, store):
        super().__init__(store, "AMEF / FMEA", "Confiabilidad",
                         "Severidad, ocurrencia y detección (1–10). El RPN se calcula solo y se colorea por riesgo.")
        self.root.addLayout(T.hrow(T.button("＋ Fila", "primary", self.add), T.button("Quitar fila", "danger", self.remove),
                                   T.button("Ordenar por RPN", None, self.sort), T.button("Exportar PDF", None, self.export_pdf), None,
                                   T.label("RPN ≥ 200 alto · 100–199 medio · < 100 bajo", "muted")))
        self.table = QTableWidget(0, len(self.COLS))
        self.table.setHorizontalHeaderLabels(self.COLS)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.Interactive)
        for i, wdt in enumerate([150, 120, 150, 150, 150, 130, 40, 40, 40, 60, 180, 110]):
            self.table.setColumnWidth(i, wdt)
        self.table.itemChanged.connect(self.changed)
        self.root.addWidget(self.table, 1)
        self.load()

    def load(self):
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for a in self.store.amef:
            self._row(a)
        self.table.blockSignals(False)
        self.recalc()

    def _row(self, a):
        r = self.table.rowCount()
        self.table.insertRow(r)
        keys = ["componente", "funcion", "modo", "efecto", "causa", "controles", "S", "O", "D", None, "accion", "responsable"]
        for c, k in enumerate(keys):
            it = QTableWidgetItem(str(a.get(k, "")) if k else "")
            if k is None:
                it.setFlags(it.flags() & ~Qt.ItemIsEditable)
            if k in ("S", "O", "D", None):
                it.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r, c, it)
        self.table.item(r, 0).setData(Qt.UserRole, a.get("id") or D.new_id())

    def recalc(self):
        self.table.blockSignals(True)
        for r in range(self.table.rowCount()):
            try:
                s, o, d = (max(1, min(10, int(float(self.table.item(r, c).text() or 1)))) for c in (6, 7, 8))
            except ValueError:
                s = o = d = 1
            rpn = s * o * d
            it = self.table.item(r, 9)
            it.setText(str(rpn))
            col = T.RED if rpn >= 200 or s >= 9 else (T.AMBER if rpn >= 100 else T.GREEN)
            it.setForeground(QColor(col))
            f = it.font()
            f.setBold(True)
            it.setFont(f)
        self.table.blockSignals(False)

    def collect(self):
        keys = ["componente", "funcion", "modo", "efecto", "causa", "controles", "S", "O", "D", None, "accion", "responsable"]
        out = []
        for r in range(self.table.rowCount()):
            a = {"id": self.table.item(r, 0).data(Qt.UserRole)}
            for c, k in enumerate(keys):
                if k:
                    a[k] = self.table.item(r, c).text() if self.table.item(r, c) else ""
            out.append(a)
        return out

    def changed(self, *_):
        self.recalc()
        self.store.d["amef"] = self.collect()
        self.store.save()

    def add(self):
        self.table.blockSignals(True)
        self._row({"S": 5, "O": 5, "D": 5})
        self.table.blockSignals(False)
        self.changed()

    def remove(self):
        if self.table.currentRow() >= 0:
            self.table.removeRow(self.table.currentRow())
            self.changed()

    def sort(self):
        rows = self.collect()

        def rpn(a):
            try:
                return int(a["S"]) * int(a["O"]) * int(a["D"])
            except ValueError:
                return 0
        self.store.d["amef"] = sorted(rows, key=rpn, reverse=True)
        self.store.save()
        self.load()

    def export_pdf(self):
        path = ask_save(self, "AMEF", "AMEF.pdf", "PDF (*.pdf)")
        if not path:
            return
        rows = [[self.table.item(r, c).text() if self.table.item(r, c) else "" for c in range(len(self.COLS))]
                for r in range(self.table.rowCount())]
        pdf.save_pdf(path, pdf.document("AMEF / FMEA", f"{len(rows)} modos de falla",
                                        pdf.table(self.COLS, rows), self.store.settings.get("planta", "")), True)
        QMessageBox.information(self, "PDF", "AMEF guardado.")


# =============================================================================== Biblioteca y materiales

class LibraryPage(Page):
    def __init__(self, store, articles):
        super().__init__(store, "Biblioteca de mantenimiento", "Conocimiento",
                         f"{len(articles)} guías: RCM, lubricación, vibraciones, alineación, hidráulica, seguridad y más.")
        self.articles = articles
        split = QSplitter(Qt.Horizontal)
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar en la biblioteca…")
        self.search.textChanged.connect(self.fill)
        ll.addWidget(self.search)
        self.list = QListWidget()
        self.list.currentItemChanged.connect(self.show)
        ll.addWidget(self.list, 1)
        split.addWidget(left)
        self.view = QTextBrowser()
        self.view.setOpenExternalLinks(True)
        self.view.setStyleSheet("QTextBrowser { padding: 18px; font-size: 11pt; }")
        split.addWidget(self.view)
        split.setSizes([340, 860])
        self.root.addWidget(split, 1)
        self.fill()

    def fill(self, *_):
        q = self.search.text().lower()
        self.list.clear()
        for a in self.articles:
            blob = (a["title"] + a["summary"] + " ".join(s["title"] + s["body"] for s in a["sections"])).lower()
            if q and q not in blob:
                continue
            it = QListWidgetItem(f"{a['title']}\n{a['category']}")
            it.setData(Qt.UserRole, a)
            self.list.addItem(it)
        if self.list.count():
            self.list.setCurrentRow(0)

    def show(self, it, *_):
        if not it:
            return
        a = it.data(Qt.UserRole)
        out = [f"<p style='color:{T.ACCENT};font-weight:700;letter-spacing:2px'>{html.escape(a['category'].upper())}</p>",
               f"<h1>{html.escape(a['title'])}</h1><p style='color:{T.MUTED}'>{html.escape(a['summary'])}</p>"]
        for s in a["sections"]:
            body = html.escape(s["body"]).replace("\n", "<br>")
            out.append(f"<h3 style='color:{T.ACCENT}'>{html.escape(s['title'])}</h3><p style='line-height:150%'>{body}</p>")
        self.view.setHtml("".join(out))


class MaterialsPage(Page):
    def __init__(self, store, materials):
        super().__init__(store, "Materiales", "Propiedades",
                         f"{len(materials)} materiales: aceros, inoxidables, fundiciones, aluminio, cobre, titanio y polímeros.")
        self.materials = materials
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar material…")
        self.search.textChanged.connect(self.fill)
        self.cat = QComboBox()
        self.cat.addItem("Todas las categorías")
        self.cat.addItems(sorted({m["category"] for m in materials}))
        self.cat.currentIndexChanged.connect(self.fill)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.cat)
        self.root.addLayout(bar)
        split = QSplitter(Qt.Vertical)
        self.table = make_table(["Material", "Condición", "Categoría", "Sut (MPa)", "Sy (MPa)", "E (GPa)", "ρ (kg/m³)", "Sy/ρ"], 0)
        split.addWidget(self.table)
        self.fig = Figure(figsize=(6, 3), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.fig)
        card = T.Card()
        card.add(self.canvas)
        split.addWidget(card)
        split.setSizes([420, 330])
        self.root.addWidget(split, 1)
        self.fill()

    def fill(self, *_):
        q = self.search.text().lower()
        cat = self.cat.currentText()
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        shown = []
        for m in self.materials:
            if q and q not in (m["name"] + m["condition"]).lower():
                continue
            if self.cat.currentIndex() > 0 and m["category"] != cat:
                continue
            shown.append(m)
            r = self.table.rowCount()
            self.table.insertRow(r)
            vals = [m["name"], m["condition"], m["category"], m["sut"], m["sy"], m["e"], m["density"],
                    round(m["sy"] / m["density"] * 1000, 1)]
            for c, v in enumerate(vals):
                it = item(v, color=T.ACCENT if c == 0 else None, bold=c == 0)
                if isinstance(v, (int, float)):
                    it.setData(Qt.DisplayRole, v)
                self.table.setItem(r, c, it)
        self.table.setSortingEnabled(True)
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        cats = sorted({m["category"] for m in shown})
        for i, c in enumerate(cats):
            ms = [m for m in shown if m["category"] == c]
            ax.scatter([m["density"] for m in ms], [m["sy"] for m in ms], s=48, color=T.PALETTE[i % len(T.PALETTE)],
                       label=c, alpha=0.85, edgecolors="none")
        ax.set_xscale("log")
        ax.set_xlabel("Densidad (kg/m³)")
        ax.set_ylabel("Sy (MPa)")
        ax.set_title("Mapa resistencia vs densidad (tipo Ashby)")
        if cats:
            ax.legend(fontsize=7, facecolor=T.CARD, edgecolor=T.LINE, labelcolor=T.TEXT, ncol=2)
        self.fig.tight_layout()
        self.canvas.draw_idle()


# =============================================================================== Asistente IA

class _Bridge(QObject):
    done = Signal(str, bool)


class AssistantPage(Page):
    QUICK = ["Mi bomba centrífuga vibra a 2× la velocidad de giro, ¿qué puede ser?",
             "Arma un plan de mantenimiento preventivo para un compresor de tornillo de 37 kW",
             "¿Cómo selecciono la grasa para un rodamiento a 3000 rpm y 80 °C?",
             "Explícame el criterio de Goodman con un ejemplo numérico",
             "Haz un RCA de una falla repetida de sello mecánico"]

    def __init__(self, store):
        super().__init__(store, "Asistente IA", "Inteligencia artificial",
                         "Gemini (gratis) o Claude. Pregunta sobre fallas, diseño, mantenimiento o adjunta una foto de una placa o pieza.")
        self.history = []
        self.image = None
        self.bridge = _Bridge()
        self.bridge.done.connect(self.on_done)
        self.view = QTextBrowser()
        self.view.setOpenExternalLinks(True)
        self.root.addWidget(self.view, 1)
        chips = QHBoxLayout()
        for q in self.QUICK[:4]:
            b = T.button(q[:38] + "…", None, lambda _=False, q=q: self.send(q))
            b.setToolTip(q)
            chips.addWidget(b)
        self.root.addLayout(chips)
        row = QHBoxLayout()
        self.input = QPlainTextEdit()
        self.input.setPlaceholderText("Escribe tu pregunta… (Ctrl+Enter para enviar)")
        self.input.setFixedHeight(80)
        row.addWidget(self.input, 1)
        col = QVBoxLayout()
        self.img_btn = T.button("📷 Foto", None, self.pick_image, "Adjuntar imagen (placa de datos, pieza dañada…)")
        self.send_btn = T.button("Enviar", "primary", lambda: self.send(None))
        col.addWidget(self.img_btn)
        col.addWidget(self.send_btn)
        col.addWidget(T.button("Limpiar", None, self.clear))
        row.addLayout(col)
        self.root.addLayout(row)
        self.status = T.label("", "muted")
        self.root.addWidget(self.status)
        self.dots = QTimer(self)
        self.dots.timeout.connect(self._dots)
        self.render()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter) and e.modifiers() & Qt.ControlModifier:
            self.send(None)
        else:
            super().keyPressEvent(e)

    def provider_name(self):
        return "Claude" if self.store.settings.get("proveedor") == "claude" else "Gemini"

    def render(self):
        out = []
        if not self.history:
            out.append(f"<div style='color:{T.MUTED};padding:30px'><h2 style='color:{T.TEXT}'>¿En qué te ayudo hoy?</h2>"
                       f"Proveedor actual: <b style='color:{T.ACCENT}'>{self.provider_name()}</b>. "
                       "Configura la clave en <b>Ajustes</b>. Gemini tiene nivel gratuito "
                       "(<a style='color:#33D6F5' href='https://aistudio.google.com/apikey'>aistudio.google.com</a>).</div>")
        for h in self.history:
            txt = html.escape(h["text"]).replace("\n", "<br>")
            if h["role"] == "user":
                out.append(f"<table width='100%'><tr><td width='25%'></td><td style='background:#173A63;padding:10px;"
                           f"border-radius:10px'>{txt}</td></tr></table>")
            else:
                out.append(f"<table width='100%'><tr><td style='background:{T.CARD2};padding:10px'>"
                           f"<b style='color:{T.ACCENT}'>MecaPro IA</b><br>{txt}</td><td width='12%'></td></tr></table>")
        self.view.setHtml("".join(out))
        self.view.verticalScrollBar().setValue(self.view.verticalScrollBar().maximum())

    def pick_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Imagen", "", "Imágenes (*.jpg *.jpeg *.png *.webp)")
        if path:
            with open(path, "rb") as f:
                self.image = f.read()
            self.mime = "image/png" if path.lower().endswith(".png") else ("image/webp" if path.lower().endswith(".webp") else "image/jpeg")
            self.img_btn.setText("📷 1 imagen ✓")

    def send(self, text):
        text = (text or self.input.toPlainText()).strip()
        if not text:
            return
        self.input.clear()
        self.history.append({"role": "user", "text": text + ("\n[imagen adjunta]" if self.image else "")})
        self.render()
        self.send_btn.setEnabled(False)
        self.n = 0
        self.dots.start(350)
        img, mime = self.image, getattr(self, "mime", "image/jpeg")
        self.image = None
        self.img_btn.setText("📷 Foto")
        hist = [dict(h) for h in self.history]
        settings = dict(self.store.settings)

        def work():
            try:
                self.bridge.done.emit(ai.ask(settings, hist, img, mime), True)
            except ai.AIError as ex:
                self.bridge.done.emit(str(ex), False)
            except Exception as ex:  # noqa: BLE001
                self.bridge.done.emit(f"Error inesperado: {ex}", False)
        threading.Thread(target=work, daemon=True).start()

    def _dots(self):
        self.n = (self.n + 1) % 4
        self.status.setText(f"{self.provider_name()} está pensando" + "." * self.n)

    def on_done(self, text, ok):
        self.dots.stop()
        self.send_btn.setEnabled(True)
        self.status.setText("" if ok else "⚠ " + text)
        if ok:
            self.history.append({"role": "assistant", "text": text})
        else:
            self.history.pop()
        self.render()

    def clear(self):
        self.history = []
        self.render()


# =============================================================================== Ajustes

class SettingsPage(Page):
    changed = Signal()

    def __init__(self, store):
        super().__init__(store, "Ajustes", "Configuración", "Planta, alertas, inteligencia artificial, seguridad y datos.")
        s = store.settings
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)
        c1 = T.Card("General")
        f1 = QFormLayout()
        self.planta = QLineEdit(s.get("planta", ""))
        self.resp = QLineEdit(s.get("responsable", ""))
        f1.addRow("Nombre de la planta / empresa", self.planta)
        f1.addRow("Responsable de mantenimiento", self.resp)
        c1.add(f1)
        lay.addWidget(c1)
        c2 = T.Card("Alertas del plan de mantenimiento")
        f2 = QFormLayout()
        self.aviso = QSpinBox()
        self.aviso.setRange(0, 90)
        self.aviso.setValue(int(s.get("aviso_dias", 7)))
        self.aviso.setSuffix(" días antes")
        self.notif = QCheckBox("Mostrar notificaciones de Windows")
        self.notif.setChecked(s.get("notificar", True))
        self.auto = QCheckBox("Crear automáticamente las OT de tareas vencidas o próximas")
        self.auto.setChecked(s.get("auto_ot", True))
        self.start = QCheckBox("Iniciar MecaPro con Windows (minimizado en la bandeja)")
        self.start.setChecked(s.get("inicio_windows", False))
        f2.addRow("Avisar con", self.aviso)
        f2.addRow("", self.notif)
        f2.addRow("", self.auto)
        f2.addRow("", self.start)
        c2.add(f2)
        lay.addWidget(c2)
        c3 = T.Card("Inteligencia artificial",
                    "Gemini: clave gratuita en aistudio.google.com (los datos del nivel gratuito pueden usarse para mejorar los "
                    "productos de Google). Claude: clave en platform.claude.com (de pago por uso).")
        f3 = QFormLayout()
        self.prov = QComboBox()
        self.prov.addItem("Google Gemini (gratis)", "gemini")
        self.prov.addItem("Claude (Anthropic)", "claude")
        self.prov.setCurrentIndex(max(self.prov.findData(s.get("proveedor", "gemini")), 0))
        self.gkey = QLineEdit(s.get("gemini_key", ""))
        self.gkey.setEchoMode(QLineEdit.Password)
        self.gmodel = QComboBox()
        self.gmodel.setEditable(True)
        self.gmodel.addItems(["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"])
        self.gmodel.setCurrentText(s.get("modelo_gemini", "gemini-3.8-flash"))
        self.ckey = QLineEdit(s.get("claude_key", ""))
        self.ckey.setEchoMode(QLineEdit.Password)
        self.cmodel = QLineEdit(s.get("modelo_claude", "claude-sonnet-5-5"))
        f3.addRow("Proveedor", self.prov)
        f3.addRow("Clave Gemini", self.gkey)
        f3.addRow("Modelo Gemini", self.gmodel)
        f3.addRow("Clave Claude", self.ckey)
        f3.addRow("Modelo Claude", self.cmodel)
        c3.add(f3)
        lay.addWidget(c3)
        c4 = T.Card("Seguridad", "La aplicación pide la clave maestra al abrir. Clave inicial: MecaPro2026")
        c4.add(T.hrow(T.button("Cambiar clave maestra", None, self.change_pw), None))
        lay.addWidget(c4)
        c5 = T.Card("Datos", f"Tus datos se guardan en: {store.path}")
        c5.add(T.hrow(T.button("Copia de seguridad…", None, self.backup), T.button("Restaurar copia…", None, self.restore),
                      T.button("Cargar datos de ejemplo", None, self.demo), None))
        lay.addWidget(c5)
        lay.addLayout(T.hrow(None, T.button("Guardar ajustes", "primary", self.save)))
        lay.addStretch(1)
        self.root.addWidget(scroll(inner), 1)

    def save(self):
        s = self.store.settings
        s.update(planta=self.planta.text(), responsable=self.resp.text(), aviso_dias=self.aviso.value(),
                 notificar=self.notif.isChecked(), auto_ot=self.auto.isChecked(), inicio_windows=self.start.isChecked(),
                 proveedor=self.prov.currentData(), gemini_key=self.gkey.text().strip(), modelo_gemini=self.gmodel.currentText().strip(),
                 claude_key=self.ckey.text().strip(), modelo_claude=self.cmodel.text().strip())
        set_autostart(s["inicio_windows"])
        self.store.save()
        self.changed.emit()
        QMessageBox.information(self, "Ajustes", "Ajustes guardados.")

    def change_pw(self):
        from .security import set_password, check_password
        old, ok = QInputDialog.getText(self, "Clave actual", "Clave actual:", QLineEdit.Password)
        if not ok:
            return
        if not check_password(self.store, old):
            QMessageBox.warning(self, "Clave", "La clave actual no es correcta.")
            return
        new, ok = QInputDialog.getText(self, "Nueva clave", "Nueva clave (mínimo 4 caracteres):", QLineEdit.Password)
        if ok and len(new) >= 4:
            set_password(self.store, new)
            QMessageBox.information(self, "Clave", "Clave maestra actualizada.")

    def backup(self):
        import shutil
        path = ask_save(self, "Copia de seguridad", f"MecaPro_respaldo_{D.today().isoformat()}.json", "JSON (*.json)")
        if path:
            self.store.save()
            shutil.copy(self.store.path, path)
            QMessageBox.information(self, "Respaldo", "Copia de seguridad guardada.")

    def restore(self):
        import json
        path, _ = QFileDialog.getOpenFileName(self, "Restaurar copia", "", "JSON (*.json)")
        if not path:
            return
        if QMessageBox.question(self, "Restaurar", "Se reemplazarán los datos actuales. ¿Continuar?") != QMessageBox.Yes:
            return
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        for k in ("equipos", "tareas", "ordenes", "rca", "amef", "ot_counter"):
            if k in d:
                self.store.d[k] = d[k]
        self.store.save()
        QMessageBox.information(self, "Restaurar", "Datos restaurados.")

    def demo(self):
        if QMessageBox.question(self, "Datos de ejemplo", "Se agregarán 5 equipos con su plan de mantenimiento. ¿Continuar?") == QMessageBox.Yes:
            self.store.load_demo()


def set_autostart(enabled):
    import os
    import sys
    if os.name != "nt" or not getattr(sys, "frozen", False):
        return
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
        if enabled:
            winreg.SetValueEx(key, "MecaPro", 0, winreg.REG_SZ, f'"{sys.executable}" --bandeja')
        else:
            try:
                winreg.DeleteValue(key, "MecaPro")
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
    except OSError:
        pass
