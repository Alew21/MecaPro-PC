"""Taller inteligente: alineación, pronóstico, simulador de fallas, fugas, repuestos, LOTO, ciclo de vida,
estetoscopio (micrófono del PC), rondas con etiquetas QR y registro por voz (dictado de Windows)."""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import QDate, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDateEdit, QFileDialog, QFormLayout, QGridLayout,
                               QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QMessageBox, QPlainTextEdit,
                               QSplitter, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from . import catalog as K
from . import data as D
from . import drawings as Dw
from . import pdf
from . import theme as T
from .pages_library import BearingPicker, Tiles, fmt, num
from .pages_maint import Page, ask_save, item, make_table, selected_id
from .pages_tools import scroll


def equipment_combo(store, allow_none=False):
    cb = QComboBox()
    if allow_none:
        cb.addItem("— Sin equipo —", None)
    for e in store.equipos:
        cb.addItem(store.equipo_label(e["id"]), e["id"])
    return cb


def refill_equipment(cb, store, allow_none=False):
    cur = cb.currentData()
    cb.blockSignals(True)
    cb.clear()
    if allow_none:
        cb.addItem("— Sin equipo —", None)
    for e in store.equipos:
        cb.addItem(store.equipo_label(e["id"]), e["id"])
    idx = cb.findData(cur)
    cb.setCurrentIndex(max(idx, 0))
    cb.blockSignals(False)


# =============================================================================== Alineación

class AlignmentTab(QWidget):
    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        left = T.Card("Datos", "Lecturas totales (TIR) con cero a las 12 (vertical) o a las 9 (horizontal); positivo = el vástago entra.")
        f = QFormLayout()
        self.method = QComboBox()
        self.method.addItems(["Relojes invertidos", "Borde y cara"])
        self.rpm = num(1780, "rpm", 1, 1e5, 0)
        self.span = num(150, "mm", 1, 1e5, 1)
        self.front = num(200, "mm", 0, 1e5, 1)
        self.feet = num(300, "mm", 1, 1e5, 1)
        self.dia = num(120, "mm", 1, 1e5, 1)
        self.v1, self.v2 = num(.20, "mm", -50, 50, 3), num(-.10, "mm", -50, 50, 3)
        self.h1, self.h2 = num(.05, "mm", -50, 50, 3), num(.12, "mm", -50, 50, 3)
        self.labels = {}
        for key, w, lbl in (("m", self.method, "Método"), ("rpm", self.rpm, "Velocidad"), ("span", self.span, "Distancia entre relojes"),
                            ("dia", self.dia, "Diámetro de lectura de cara"), ("front", self.front, "Reloj móvil → pata delantera"),
                            ("feet", self.feet, "Pata delantera → trasera"), ("v1", self.v1, "Vertical · reloj sobre la FIJA (6)"),
                            ("v2", self.v2, "Vertical · reloj sobre la MÓVIL (6)"), ("h1", self.h1, "Horizontal · reloj sobre la FIJA (3)"),
                            ("h2", self.h2, "Horizontal · reloj sobre la MÓVIL (3)")):
            lb = QLabel(lbl)
            self.labels[key] = lb
            f.addRow(lb, w)
        left.add(f)
        self.fix = QCheckBox("Animar la corrección")
        left.add(self.fix)
        left.add(T.label("Corrige primero el pie cojo, luego vertical (calces) y después horizontal. Máximo 3–4 calces por pata.", "muted", True))
        lay.addWidget(scroll(left), 2)
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        self.dv = Dw.AlignmentDrawing(True)
        self.dh = Dw.AlignmentDrawing(False)
        rl.addWidget(self.dv, 1)
        rl.addWidget(self.dh, 1)
        self.vt, self.ht = Tiles(4), Tiles(4)
        self.vtitle, self.htitle = T.label("", "h2"), T.label("", "h2")
        rl.addWidget(self.vtitle)
        rl.addWidget(self.vt)
        rl.addWidget(self.htitle)
        rl.addWidget(self.ht)
        self.tol = T.label("", "muted", True)
        rl.addWidget(self.tol)
        lay.addWidget(right, 3)
        for w in (self.rpm, self.span, self.front, self.feet, self.dia, self.v1, self.v2, self.h1, self.h2):
            w.valueChanged.connect(self.calc)
        self.method.currentIndexChanged.connect(self.calc)
        self.fix.toggled.connect(self.calc)
        self.calc()

    def corr(self, c, vertical):
        if abs(c) < .005:
            return "Sin corrección"
        if vertical:
            return f"Agregar {c:.2f} mm de calces" if c > 0 else f"Quitar {-c:.2f} mm de calces"
        return f"Mover {c:.2f} mm hacia las 3" if c > 0 else f"Mover {-c:.2f} mm hacia las 9"

    def calc(self, *_):
        rev = self.method.currentIndex() == 0
        self.labels["span"].setVisible(rev)
        self.span.setVisible(rev)
        self.labels["dia"].setVisible(not rev)
        self.dia.setVisible(not rev)
        self.labels["front"].setText("Reloj móvil → pata delantera" if rev else "Centro del acople → pata delantera")
        for k, a, b in (("v1", "Vertical · reloj sobre la FIJA (6)", "Vertical · borde (6)"), ("v2", "Vertical · reloj sobre la MÓVIL (6)", "Vertical · cara (abajo − arriba)"),
                        ("h1", "Horizontal · reloj sobre la FIJA (3)", "Horizontal · borde (3)"), ("h2", "Horizontal · reloj sobre la MÓVIL (3)", "Horizontal · cara (3 − 9)")):
            self.labels[k].setText(a if rev else b)
        if rev:
            v = K.align_reverse(self.v1.value(), self.v2.value(), self.span.value(), self.front.value(), self.feet.value())
            h = K.align_reverse(self.h1.value(), self.h2.value(), self.span.value(), self.front.value(), self.feet.value())
        else:
            v = K.align_rimface(self.v1.value(), self.v2.value(), self.dia.value(), self.front.value(), self.feet.value())
            h = K.align_rimface(self.h1.value(), self.h2.value(), self.dia.value(), self.front.value(), self.feet.value())
        self.dv.set_plane(v, self.fix.isChecked())
        self.dh.set_plane(h, self.fix.isChecked())
        rpm = self.rpm.value()
        for plane, tiles, title, vert in ((v, self.vt, self.vtitle, True), (h, self.ht, self.htitle, False)):
            verdict, lvl = K.align_verdict(plane, rpm)
            col = (T.GREEN, T.AMBER, T.RED)[lvl]
            title.setText(f"Plano {'vertical' if vert else 'horizontal'} · <span style='color:{col}'>{verdict}</span>")
            tiles.set([("Desplazamiento", f"{plane['offset']:.3f} mm", col), ("Angularidad", f"{plane['angle']:.3f} mm/100", col),
                       ("Pata delantera", self.corr(plane["front"], vert)), ("Pata trasera", self.corr(plane["rear"], vert))])
        t = K.align_tol(rpm)
        self.tol.setText(f"Tolerancias orientativas a {rpm:.0f} rpm: desplazamiento {t[0]} / {t[1]} mm · angularidad {t[2]} / {t[3]} mm/100 (excelente / aceptable).")


# =============================================================================== Pronóstico

class PrognosisTab(QWidget):
    def __init__(self, store):
        super().__init__()
        self.store = store
        lay = QHBoxLayout(self)
        left = T.Card("Lecturas de vibración")
        self.eq = equipment_combo(store)
        left.add(self.eq)
        f = QFormLayout()
        self.alarm = num(4.5, "mm/s", .1, 100, 2)
        self.val = num(0, "mm/s", 0, 1000, 2)
        self.dt = QDateEdit(QDate.currentDate())
        self.dt.setCalendarPopup(True)
        self.dt.setDisplayFormat("dd/MM/yyyy")
        f.addRow("Alarma (2,8 · 4,5 · 7,1 · 11)", self.alarm)
        f.addRow("Nueva lectura", self.val)
        f.addRow("Fecha", self.dt)
        left.add(f)
        left.add(T.hrow(T.button("＋ Agregar lectura", "primary", self.add), T.button("Quitar", "danger", self.remove), None))
        self.table = make_table(["Fecha", "mm/s", "Nota"], 2)
        left.add(self.table, 1)
        lay.addWidget(left, 2)
        right = T.Card("Tendencia y pronóstico")
        self.fig = Figure(figsize=(6, 3.4), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.fig)
        right.add(self.canvas, 1)
        self.tiles = Tiles(4)
        right.add(self.tiles)
        self.msg = T.label("", None, True)
        right.add(self.msg)
        right.add(T.label("Ajuste lineal o exponencial (el de mejor R²) proyectado hasta la alarma. Mide siempre en el mismo punto y dirección.", "muted", True))
        lay.addWidget(right, 3)
        self.eq.currentIndexChanged.connect(self.refresh)
        self.alarm.valueChanged.connect(self.refresh)
        store.on_change(self.refresh)
        self.refresh()

    def add(self):
        eid = self.eq.currentData()
        if eid and self.val.value() > 0:
            d = self.dt.date()
            self.store.add_reading(eid, self.val.value(), date(d.year(), d.month(), d.day()))
            self.val.setValue(0)

    def remove(self):
        rid = selected_id(self.table)
        if rid:
            self.store.d["lecturas"] = [r for r in self.store.d["lecturas"] if r["id"] != rid]
            self.store.save()

    def refresh(self, *_):
        refill_equipment(self.eq, self.store)
        eid = self.eq.currentData()
        rs = self.store.readings(eid) if eid else []
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        for r in reversed(rs):
            i = self.table.rowCount()
            self.table.insertRow(i)
            self.table.setItem(i, 0, item(D.fmt_date(r["fecha"]), r["id"]))
            self.table.setItem(i, 1, item(fmt(r["valor"], 2), color=T.RED if r["valor"] >= self.alarm.value() else T.ACCENT))
            self.table.setItem(i, 2, item(r.get("nota", "")))
        self.table.setSortingEnabled(True)
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        alarm = self.alarm.value()
        if len(rs) >= 1:
            dates = [D.parse_date(r["fecha"]) for r in rs]
            vals = [r["valor"] for r in rs]
            ax.plot(dates, vals, "o-", color=T.ACCENT, lw=2, label="Medido")
        ax.axhline(alarm, color=T.RED, ls="--", lw=1.4, label="Alarma")
        ax.set_ylabel("mm/s")
        res = None
        if len(rs) >= 3:
            d0 = D.parse_date(rs[0]["fecha"])
            days = [(D.parse_date(r["fecha"]) - d0).days for r in rs]
            res = K.prognosis(days, [r["valor"] for r in rs], alarm)
        if res:
            end = res["day"] if res["day"] and res["day"] > days[-1] else days[-1] + 60
            end = min(end, days[-1] + 365)
            xs = [end * i / 30 for i in range(31)]
            ax.plot([d0 + timedelta(days=x) for x in xs], [res["value"](x) for x in xs], "--", color=T.AMBER, lw=2, label="Tendencia")
            if res["day"] is not None:
                adate = d0 + timedelta(days=res["day"])
                left = (adate - date.today()).days
                self.tiles.set([("Fecha estimada de alarma", adate.strftime("%d/%m/%Y"), T.AMBER),
                                ("Días restantes", str(max(left, 0)), T.RED if left < 30 else T.GREEN),
                                ("Modelo", "Exponencial" if res["exp"] else "Lineal", T.VIOLET),
                                ("Confianza R²", fmt(res["r2"], 2), T.GREEN if res["r2"] > .8 else (T.AMBER if res["r2"] > .5 else T.RED))])
                self.msg.setText("La tendencia ya superó la alarma: programa la intervención." if left <= 0 else "")
                self.msg.setStyleSheet(f"color: {T.RED}; font-weight: 700;")
            else:
                self.tiles.set([("Fecha estimada de alarma", "No se alcanza", T.GREEN), ("Modelo", "Exponencial" if res["exp"] else "Lineal", T.VIOLET),
                                ("Confianza R²", fmt(res["r2"], 2))])
                self.msg.setText("La vibración está estable o bajando.")
                self.msg.setStyleSheet(f"color: {T.GREEN}; font-weight: 700;")
        else:
            self.tiles.set([("Pronóstico", "Agrega al menos 3 lecturas", T.MUTED)])
            self.msg.setText("")
        ax.legend(fontsize=8, facecolor=T.CARD, edgecolor=T.LINE, labelcolor=T.TEXT)
        self.fig.autofmt_xdate()
        self.fig.tight_layout()
        self.canvas.draw_idle()


# =============================================================================== Simulador de fallas

class SimulatorTab(QWidget):
    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        self.list = QListWidget()
        self.list.addItems(list(K.FAULTS))
        self.list.setMaximumWidth(220)
        left.addWidget(self.list)
        lay.addLayout(left)
        mid = T.Card()
        self.mach = Dw.FaultMachine()
        self.spec = Dw.FaultSpectrum()
        mid.add(self.mach, 1)
        mid.add(self.spec, 1)
        lay.addWidget(mid, 3)
        right = QVBoxLayout()
        self.sym, self.conf, self.fix = T.Card("Cómo se reconoce"), T.Card("Cómo confirmarlo"), T.Card("Cómo corregirlo")
        self.l1, self.l2, self.l3 = T.label("", None, True), T.label("", "muted", True), T.label("", None, True)
        self.l3.setStyleSheet(f"color: {T.GREEN};")
        for c, lab in ((self.sym, self.l1), (self.conf, self.l2), (self.fix, self.l3)):
            c.add(lab)
            right.addWidget(c)
        right.addStretch(1)
        lay.addLayout(right, 2)
        self.list.currentTextChanged.connect(self.show)
        self.list.setCurrentRow(0)

    def show(self, name):
        if name not in K.FAULTS:
            return
        f = K.FAULTS[name]
        self.mach.fault = self.spec.fault = name
        self.l1.setText(f["sym"])
        self.l2.setText(f["conf"])
        self.l3.setText(f["fix"])


# =============================================================================== Fugas de aire

class LeaksTab(QWidget):
    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        left = T.Card("Fugas encontradas")
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Diámetro mm", "Cantidad"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        for d, n in ((1, 6), (3, 2)):
            self.add_row(d, n)
        left.add(self.table, 1)
        row = QHBoxLayout()
        self.hole = QComboBox()
        for d in K.LEAK_HOLES:
            self.hole.addItem(f"Ø {d:g} mm", d)
        row.addWidget(self.hole)
        row.addWidget(T.button("＋ Agregar fuga", "primary", lambda: (self.add_row(self.hole.currentData(), 1), self.calc())))
        row.addWidget(T.button("Quitar", "danger", lambda: (self.table.removeRow(self.table.currentRow()), self.calc())))
        left.add(row)
        f = QFormLayout()
        self.p = num(7, "bar", .5, 40, 2)
        self.h = num(6000, "h/año", 1, 8760, 0)
        self.price = num(750, "$/kWh", 0, 1e5, 1)
        self.sp = num(6.5, "kW/(m³/min)", 1, 20, 2)
        f.addRow("Presión de la red", self.p)
        f.addRow("Horas de operación", self.h)
        f.addRow("Precio de la energía", self.price)
        f.addRow("Potencia específica del compresor", self.sp)
        left.add(f)
        lay.addWidget(left, 2)
        right = T.Card("Costo de tus fugas")
        right.add(Dw.LeakJet())
        self.big = QLabel()
        self.big.setStyleSheet(f"font-size: 30pt; font-weight: 800; color: {T.AMBER};")
        right.add(self.big)
        right.add(T.label("al año", "muted"))
        self.tiles = Tiles(2)
        right.add(self.tiles)
        self.per = T.label("", "muted", True)
        right.add(self.per)
        right.add(T.label("Orificio en flujo crítico, coeficiente de descarga 0,8. Busca fugas con el estetoscopio (silbido) o agua jabonosa.", "muted", True))
        lay.addWidget(right, 3)
        self.table.itemChanged.connect(self.calc)
        for w in (self.p, self.h, self.price, self.sp):
            w.valueChanged.connect(self.calc)
        self.calc()

    def add_row(self, d, n):
        self.table.blockSignals(True)
        r = self.table.rowCount()
        self.table.insertRow(r)
        self.table.setItem(r, 0, QTableWidgetItem(f"{d:g}"))
        self.table.setItem(r, 1, QTableWidgetItem(f"{n:g}"))
        self.table.blockSignals(False)

    def calc(self, *_):
        total = 0.0
        for r in range(self.table.rowCount()):
            try:
                d = float(self.table.item(r, 0).text().replace(",", "."))
                n = float(self.table.item(r, 1).text().replace(",", "."))
            except (AttributeError, ValueError):
                continue
            total += K.leak_flow(d, self.p.value()) * n
        kw = total * self.sp.value()
        kwh = kw * self.h.value()
        cost = kwh * self.price.value()
        self.big.setText(f"$ {cost:,.0f}".replace(",", "."))
        self.tiles.set([("Aire perdido", f"{fmt(total * 1000, 1)} L/min"), ("Potencia desperdiciada", f"{fmt(kw, 2)} kW", T.CORAL),
                        ("Energía", f"{kwh:,.0f} kWh/año".replace(",", "."), T.VIOLET), ("CO₂ aprox.", f"{fmt(kwh * .13 / 1000, 2)} t/año", T.GREEN)])
        parts = []
        for d in K.LEAK_HOLES:
            q = K.leak_flow(d, self.p.value())
            parts.append(f"Ø{d:g}: {fmt(q * 1000, 1)} L/min = $ {q * self.sp.value() * self.h.value() * self.price.value():,.0f}".replace(",", "."))
        self.per.setText("Por fuga a esta presión · " + " · ".join(parts))


# =============================================================================== Repuestos

class SparesTab(QWidget):
    def __init__(self, store):
        super().__init__()
        self.store = store
        lay = QHBoxLayout(self)
        calc = T.Card("Stock mínimo (Poisson)")
        f = QFormLayout()
        self.u = num(4, "unidades", 1, 1e5, 0)
        self.mtbf = num(20000, "h", 1, 1e7, 0)
        self.lead = num(30, "días", 1, 3650, 0)
        self.hpd = num(24, "h/día", 1, 24, 1)
        self.svc = num(95, "%", 50, 99.99, 2)
        for lbl, w in (("Unidades instaladas", self.u), ("MTBF de la pieza", self.mtbf), ("Tiempo de reposición", self.lead),
                       ("Operación diaria", self.hpd), ("Nivel de servicio", self.svc)):
            f.addRow(lbl, w)
            w.valueChanged.connect(self.calc)
        calc.add(f)
        self.res = QLabel()
        self.res.setStyleSheet(f"font-size: 30pt; font-weight: 800; color: {T.GREEN};")
        calc.add(self.res)
        self.det = T.label("", "muted", True)
        calc.add(self.det)
        self.fig = Figure(figsize=(4, 2.2), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.fig)
        calc.add(self.canvas, 1)
        lay.addWidget(calc, 2)
        inv = T.Card("Inventario de repuestos")
        self.alert = T.label("", None, True)
        inv.add(self.alert)
        self.table = make_table(["Repuesto", "Código", "Ubicación", "Existencias", "Mínimo"], 0)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.doubleClicked.connect(self.edit)
        inv.add(self.table, 1)
        inv.add(T.hrow(T.button("＋ Repuesto", "primary", self.new), T.button("＋ Desde la biblioteca", None, self.from_lib),
                       T.button("Editar", None, self.edit), T.button("Quitar", "danger", self.remove), None))
        lay.addWidget(inv, 3)
        store.on_change(self.fill)
        self.calc()
        self.fill()

    def calc(self, *_):
        lam, s, prob = K.spares(self.u.value(), self.mtbf.value(), self.lead.value(), self.hpd.value(), self.svc.value() / 100)
        self.res.setText(f"{s} en bodega")
        self.det.setText(f"Fallas esperadas durante la reposición: {fmt(lam, 3)} · probabilidad de no quedarte sin repuesto: {fmt(prob * 100, 2)} %")
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        mk = max(s + 3, int(lam * 2) + 3, 6)
        ax.bar(range(mk + 1), [K.poisson(k, lam) for k in range(mk + 1)], color=[T.GREEN if k <= s else T.CORAL for k in range(mk + 1)])
        ax.set_xlabel("Fallas durante la reposición")
        self.fig.tight_layout()
        self.canvas.draw_idle()

    def fill(self):
        sp = self.store.d["repuestos"]
        low = [x for x in sp if float(x.get("stock", 0)) < float(x.get("minimo", 0))]
        self.alert.setText(f"⚠ {len(low)} repuestos por debajo del mínimo." if low else "")
        self.alert.setStyleSheet(f"color: {T.RED}; font-weight: 700;")
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        for x in sp:
            r = self.table.rowCount()
            self.table.insertRow(r)
            lowc = T.RED if x in low else T.GREEN
            for c, v in enumerate([x["nombre"], x.get("codigo", ""), x.get("ubicacion", ""), fmt(float(x.get("stock", 0)), 1), fmt(float(x.get("minimo", 0)), 1)]):
                self.table.setItem(r, c, item(v, x["id"] if c == 0 else None, lowc if c == 3 else None, c == 0))
        self.table.setSortingEnabled(True)

    def dialog(self, x):
        from PySide6.QtWidgets import QDialog, QDialogButtonBox
        dlg = QDialog(self)
        dlg.setWindowTitle("Repuesto")
        f = QFormLayout(dlg)
        n, c, u = QLineEdit(x.get("nombre", "")), QLineEdit(x.get("codigo", "")), QLineEdit(x.get("ubicacion", ""))
        st, mi = num(float(x.get("stock", 0)), "", 0, 1e6, 1), num(float(x.get("minimo", 1)), "", 0, 1e6, 1)
        for lbl, w in (("Nombre", n), ("Código", c), ("Ubicación", u), ("Existencias", st), ("Mínimo", mi)):
            f.addRow(lbl, w)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        f.addRow(bb)
        if dlg.exec():
            x.update(nombre=n.text().strip() or "Sin nombre", codigo=c.text().strip(), ubicacion=u.text().strip(), stock=st.value(), minimo=mi.value())
            x.setdefault("id", D.new_id())
            lst = self.store.d["repuestos"]
            if x not in lst:
                lst.append(x)
            self.store.save()

    def new(self):
        self.dialog({})

    def from_lib(self):
        b = BearingPicker.pick(self)
        if b:
            self.dialog({"nombre": f"Rodamiento {b.designation}", "codigo": b.designation, "minimo": 1})

    def edit(self):
        rid = selected_id(self.table)
        x = next((s for s in self.store.d["repuestos"] if s["id"] == rid), None)
        if x:
            self.dialog(x)

    def remove(self):
        rid = selected_id(self.table)
        if rid:
            self.store.d["repuestos"] = [s for s in self.store.d["repuestos"] if s["id"] != rid]
            self.store.save()


# =============================================================================== LOTO

class LotoTab(QWidget):
    def __init__(self, store):
        super().__init__()
        self.store = store
        lay = QHBoxLayout(self)
        left = T.Card("Procedimientos")
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self.load)
        left.add(self.list, 1)
        left.add(T.hrow(T.button("＋ Nuevo", "primary", self.new), T.button("Eliminar", "danger", self.remove)))
        steps = T.Card("Pasos generales")
        steps.add(T.label("<br>".join(f"<b>{i + 1}.</b> {s}" for i, s in enumerate(K.LOTO_STEPS)), "muted", True))
        lv = QVBoxLayout()
        lv.addWidget(left, 1)
        lv.addWidget(steps)
        lay.addLayout(lv, 2)
        right = T.Card("Procedimiento")
        f = QFormLayout()
        self.title = QLineEdit()
        self.eq = equipment_combo(store, True)
        f.addRow("Título", self.title)
        f.addRow("Equipo", self.eq)
        right.add(f)
        self.pts = QTableWidget(0, 5)
        self.pts.setHorizontalHeaderLabels(["Energía", "Ubicación del aislamiento", "Dispositivo", "Verificación", "Foto"])
        self.pts.horizontalHeader().setStretchLastSection(False)
        for i, w in enumerate([120, 200, 150, 280, 120]):
            self.pts.setColumnWidth(i, w)
        self.pts.verticalHeader().setVisible(False)
        right.add(self.pts, 1)
        right.add(T.hrow(T.button("＋ Punto de energía", None, self.add_point), T.button("Foto del punto…", None, self.photo),
                         T.button("Quitar punto", "danger", lambda: self.pts.removeRow(self.pts.currentRow())), None,
                         T.button("Guardar", "primary", self.save), T.button("PDF", None, self.export)))
        lay.addWidget(right, 5)
        self.cur = None
        self.fill()

    def fill(self):
        self.list.blockSignals(True)
        self.list.clear()
        for l in self.store.d["loto"]:
            self.list.addItem(f"{l['titulo']}\n{len(l['puntos'])} puntos · {self.store.equipo_label(l.get('equipo_id'))}")
        self.list.blockSignals(False)
        if self.store.d["loto"]:
            idx = next((i for i, l in enumerate(self.store.d["loto"]) if self.cur and l["id"] == self.cur["id"]), 0)
            self.list.setCurrentRow(idx)
            self.load(idx)

    def new(self):
        l = {"id": D.new_id(), "titulo": "Nuevo procedimiento", "equipo_id": None, "puntos": [], "fecha": D.today().isoformat()}
        self.store.d["loto"].insert(0, l)
        self.store.save()
        self.cur = l
        self.fill()

    def remove(self):
        if self.cur and QMessageBox.question(self, "Eliminar", "¿Eliminar este procedimiento?") == QMessageBox.Yes:
            self.store.d["loto"] = [l for l in self.store.d["loto"] if l["id"] != self.cur["id"]]
            self.store.save()
            self.cur = None
            self.fill()

    def load(self, row):
        if row < 0 or row >= len(self.store.d["loto"]):
            return
        self.cur = self.store.d["loto"][row]
        refill_equipment(self.eq, self.store, True)
        self.title.setText(self.cur["titulo"])
        self.eq.setCurrentIndex(max(self.eq.findData(self.cur.get("equipo_id")), 0))
        self.pts.setRowCount(0)
        for p in self.cur["puntos"]:
            self.add_point(p)

    def add_point(self, p=None):
        p = p if isinstance(p, dict) else {"energia": "Eléctrica", "ubicacion": "", "dispositivo": "Candado y tarjeta",
                                           "verificacion": K.ENERGY["Eléctrica"], "foto": ""}
        r = self.pts.rowCount()
        self.pts.insertRow(r)
        cb = QComboBox()
        cb.addItems(list(K.ENERGY))
        cb.setCurrentText(p["energia"])
        self.pts.setCellWidget(r, 0, cb)
        for c, k in ((1, "ubicacion"), (2, "dispositivo"), (3, "verificacion"), (4, "foto")):
            self.pts.setItem(r, c, QTableWidgetItem(p.get(k, "")))

    def collect(self):
        if not self.cur:
            return None
        self.cur["titulo"] = self.title.text() or "Sin título"
        self.cur["equipo_id"] = self.eq.currentData()
        pts = []
        for r in range(self.pts.rowCount()):
            g = lambda c: self.pts.item(r, c).text() if self.pts.item(r, c) else ""  # noqa: E731
            pts.append({"energia": self.pts.cellWidget(r, 0).currentText(), "ubicacion": g(1), "dispositivo": g(2),
                        "verificacion": g(3) or K.ENERGY[self.pts.cellWidget(r, 0).currentText()], "foto": g(4)})
        self.cur["puntos"] = pts
        return self.cur

    def photo(self):
        r = self.pts.currentRow()
        if r < 0:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Foto del punto de bloqueo", "", "Imágenes (*.jpg *.jpeg *.png)")
        if path:
            self.pts.setItem(r, 4, QTableWidgetItem(path))

    def save(self):
        if self.collect():
            self.store.save()
            self.fill()

    def export(self):
        l = self.collect()
        if not l:
            return
        self.store.save()
        path = ask_save(self, "Procedimiento LOTO", f"LOTO {l['titulo']}.pdf", "PDF (*.pdf)")
        if not path:
            return
        body = "<h2>Pasos generales</h2><ol>" + "".join(f"<li>{pdf.esc(s)}</li>" for s in K.LOTO_STEPS) + "</ol>"
        for i, p in enumerate(l["puntos"], 1):
            body += f"<h2>Punto {i}: energía {pdf.esc(p['energia'])}</h2>" + pdf.kv(
                [("Aislamiento", p["ubicacion"]), ("Dispositivo", p["dispositivo"]), ("Verificación", p["verificacion"])])
            if p.get("foto"):
                from pathlib import Path
                body += f'<p><img width="300" src="{Path(p["foto"]).as_uri()}"></p>'
        body += ('<table class="sig" width="100%"><tr><td>_____________________<br>Ejecutante</td>'
                 '<td>_____________________<br>Supervisor</td></tr></table>')
        pdf.save_pdf(path, pdf.document(f"Bloqueo y etiquetado: {l['titulo']}", self.store.equipo_label(l.get("equipo_id")), body,
                                        self.store.settings.get("planta", "")))
        QMessageBox.information(self, "PDF", "Procedimiento LOTO guardado.")


# =============================================================================== Reparar o reemplazar

class LCCTab(QWidget):
    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        c = T.Card("Datos (pesos por año)")
        f = QFormLayout()
        self.w = {}
        for key, lbl, v, suf in (("np", "Equipo nuevo · precio instalado", 120e6, "$"), ("nm", "Nuevo · mantenimiento anual", 4e6, "$"),
                                 ("ne", "Nuevo · energía anual", 30e6, "$"), ("om", "Actual · mantenimiento hoy", 18e6, "$"),
                                 ("og", "Actual · aumento anual", 12, "%"), ("oe", "Actual · energía anual", 36e6, "$"),
                                 ("od", "Actual · costo de paradas", 10e6, "$"), ("sv", "Valor de venta del actual", 8e6, "$"),
                                 ("r", "Tasa de descuento", 10, "%"), ("y", "Horizonte", 10, "años")):
            w = num(v, suf, 0, 1e13, 0 if suf == "$" else 1)
            w.valueChanged.connect(self.calc)
            self.w[key] = w
            f.addRow(lbl, w)
        c.add(f)
        lay.addWidget(c, 2)
        r = T.Card("Decisión")
        self.dec = QLabel()
        self.dec.setStyleSheet("font-size: 20pt; font-weight: 800;")
        r.add(self.dec)
        self.be = T.label("", None, True)
        r.add(self.be)
        self.fig = Figure(figsize=(5, 3), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.fig)
        r.add(self.canvas, 1)
        self.tiles = Tiles(3)
        r.add(self.tiles)
        lay.addWidget(r, 3)
        self.calc()

    def calc(self, *_):
        g = lambda k: self.w[k].value()  # noqa: E731
        rows, be, keep, rep = K.lcc(g("np"), g("nm"), g("ne"), g("om"), g("og"), g("oe"), g("od"), g("sv"), g("r"), g("y"))
        replace = rep < keep
        self.dec.setText("Conviene REEMPLAZAR" if replace else "Conviene SEGUIR REPARANDO")
        self.dec.setStyleSheet(f"font-size: 20pt; font-weight: 800; color: {T.GREEN if replace else T.AMBER};")
        self.be.setText(f"El equipo nuevo se paga en el año {be}." if be else f"En {int(g('y'))} años el nuevo no alcanza a pagarse.")
        money = lambda v: f"$ {v:,.0f}".replace(",", ".")  # noqa: E731
        self.tiles.set([("Seguir (valor presente)", money(keep), T.AMBER), ("Reemplazar (valor presente)", money(rep), T.GREEN),
                        ("Diferencia", money(abs(keep - rep)), T.ACCENT)])
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        ax.plot([r[0] for r in rows], [r[1] / 1e6 for r in rows], color=T.AMBER, lw=2.5, label="Seguir reparando")
        ax.plot([r[0] for r in rows], [r[2] / 1e6 for r in rows], color=T.GREEN, lw=2.5, label="Reemplazar")
        ax.set_xlabel("Año")
        ax.set_ylabel("Millones $ (acumulado, VP)")
        ax.legend(fontsize=8, facecolor=T.CARD, edgecolor=T.LINE, labelcolor=T.TEXT)
        self.fig.tight_layout()
        self.canvas.draw_idle()


# =============================================================================== Estetoscopio (micrófono del PC)

class PulseLevel(Dw.Animated):
    def __init__(self, parent=None):
        super().__init__(30, parent)
        self.level = 0.0
        self.setMinimumSize(160, 160)

    def paintEvent(self, e):
        p = self.painter()
        cx, cy = self.width() / 2, self.height() / 2
        base = min(self.width(), self.height()) / 2 * .45
        for k in range(3):
            ph = (self.t * .8 + k / 3) % 1
            c = QColor(T.ACCENT)
            c.setAlphaF((1 - ph) * .6)
            p.setPen(QPen(c, 3))
            r = base * (1 + ph * (.4 + self.level))
            p.drawEllipse(QRectF_(cx, cy, r))
        c = QColor(T.ACCENT)
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        r0 = base * (.85 + .25 * self.level)
        p.drawEllipse(QRectF_(cx, cy, r0))


def QRectF_(cx, cy, r):
    from PySide6.QtCore import QRectF
    return QRectF(cx - r, cy - r, 2 * r, 2 * r)


class StethoscopeTab(QWidget):
    BANDS = 40
    FMIN, FMAX = 50.0, 16000.0

    def __init__(self, store):
        super().__init__()
        self.store = store
        self.stream = None
        self.buf = None
        self.bands = [-90.0] * self.BANDS
        lay = QHBoxLayout(self)
        c = T.Card("Estetoscopio con el micrófono del PC", "Usa un micrófono de contacto o de diadema apoyado en la carcasa (o la punta de un destornillador).")
        self.eq = equipment_combo(store, True)
        c.add(self.eq)
        self.pulse = PulseLevel()
        c.add(self.pulse)
        self.spec = Dw.SpectrumBars()
        c.add(self.spec, 1)
        self.lvl = T.label("", "muted")
        c.add(self.lvl)
        c.add(T.hrow(T.button("Escuchar / detener", "primary", self.toggle), T.button("Guardar huella sana", None, self.save_sig), None))
        self.msg = T.label("", None, True)
        c.add(self.msg)
        lay.addWidget(c, 3)
        r = T.Card("Comparación con la huella sana")
        self.tiles = Tiles(2)
        r.add(self.tiles)
        self.verdict = T.label("", None, True)
        r.add(self.verdict)
        r.add(T.label("Mide siempre en el mismo punto, misma velocidad y mismo micrófono. Un micrófono común capta hasta ~16–20 kHz: "
                      "detecta cambios claros pero no reemplaza un equipo de ultrasonido.", "muted", True))
        lay.addWidget(r, 2)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.analyze)
        self.eq.currentIndexChanged.connect(lambda *_: self.spec.set_data(self.bands, self.baseline()))

    def baseline(self):
        eid = self.eq.currentData()
        sigs = [s for s in self.store.d["huellas"] if s.get("equipo_id") == eid]
        return sigs[0]["bandas"] if sigs else None

    def toggle(self):
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
            self.timer.stop()
            return
        try:
            import numpy as np
            import sounddevice as sd
        except Exception as ex:  # noqa: BLE001
            self.msg.setText(f"No se pudo usar el micrófono ({ex}).")
            return
        self.np = np
        self.rate = 48000
        self.buf = np.zeros(8192, dtype=np.float32)

        def cb(indata, frames, t, status):
            x = indata[:, 0]
            n = len(x)
            self.buf = np.roll(self.buf, -n)
            self.buf[-n:] = x

        try:
            self.stream = sd.InputStream(channels=1, samplerate=self.rate, callback=cb, blocksize=1024)
            self.stream.start()
            self.timer.start(100)
            self.msg.setText("")
        except Exception as ex:  # noqa: BLE001
            self.stream = None
            self.msg.setText(f"Micrófono no disponible: {ex}")

    def analyze(self):
        np = self.np
        x = self.buf[-4096:]
        rms = float(np.sqrt(np.mean(x * x)) + 1e-9)
        spec = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
        freqs = np.fft.rfftfreq(len(x), 1 / self.rate)
        r = math.log(self.FMAX / self.FMIN)
        out = []
        for i in range(self.BANDS):
            lo = self.FMIN * math.exp(r * i / self.BANDS)
            hi = self.FMIN * math.exp(r * (i + 1) / self.BANDS)
            pw = float(spec[(freqs >= lo) & (freqs < hi)].sum())
            out.append(max(10 * math.log10(pw / (4096 * 4096) + 1e-12), -90))
        self.bands = [0.6 * a + 0.4 * b for a, b in zip(self.bands, out)]
        lv = 20 * math.log10(rms)
        self.pulse.level = min(max((lv + 70) / 60, 0), 1)
        self.lvl.setText(f"Nivel {lv + 100:.1f} dB rel. · pico {freqs[int(np.argmax(spec[5:]) + 5)]:.0f} Hz")
        base = self.baseline()
        self.spec.set_data(self.bands, base)
        if base:
            diffs = [self.bands[i] - base[i] for i in range(self.BANDS) if self.FMIN * math.exp(r * (i + .5) / self.BANDS) >= 500]
            mean, worst = sum(diffs) / len(diffs), max(diffs)
            col = T.GREEN if mean < 3 and worst < 6 else (T.AMBER if mean < 6 and worst < 10 else T.RED)
            self.tiles.set([("Cambio promedio", f"{mean:+.1f} dB", col), ("Mayor aumento", f"{worst:+.1f} dB", col)])
            self.verdict.setText("Suena igual que cuando estaba sano." if col == T.GREEN else
                                 ("Cambio moderado: programa vibración o ultrasonido." if col == T.AMBER else "Cambio fuerte: revisa lubricación y rodamientos."))
            self.verdict.setStyleSheet(f"color: {col}; font-weight: 700;")
        else:
            self.tiles.set([("Huella sana", "No guardada para este equipo", T.MUTED)])

    def save_sig(self):
        if not self.stream:
            self.msg.setText("Primero inicia la escucha.")
            return
        self.store.d["huellas"].append({"id": D.new_id(), "equipo_id": self.eq.currentData(), "fecha": datetime.now().isoformat(timespec="minutes"),
                                        "bandas": list(self.bands)})
        self.store.save()
        self.msg.setText("Huella sana guardada.")

    def hideEvent(self, e):
        if self.stream:
            self.toggle()
        super().hideEvent(e)


# =============================================================================== Rondas

class RoundsTab(QWidget):
    def __init__(self, store):
        super().__init__()
        self.store = store
        lay = QHBoxLayout(self)
        left = T.Card("Rutas")
        self.routes = QListWidget()
        self.routes.currentRowChanged.connect(self.load_route)
        left.add(self.routes, 1)
        left.add(T.hrow(T.button("＋ Ruta", "primary", self.new_route), T.button("Equipos…", None, self.edit_route),
                        T.button("Eliminar", "danger", self.del_route)))
        left.add(T.button("Etiquetas QR de los equipos (PDF)", None, self.qr_labels))
        self.hist = QListWidget()
        left.add(T.label("Historial", "h2"))
        left.add(self.hist, 1)
        lay.addWidget(left, 2)
        right = T.Card("Registro de la ronda", "Llena vibración (mm/s), temperatura (°C), estado y observación. Las lecturas alimentan el pronóstico.")
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Equipo", "Vibración mm/s", "Temperatura °C", "Normal", "Observación", "id"])
        self.table.setColumnHidden(5, True)
        self.table.horizontalHeader().setStretchLastSection(False)
        for i, w in enumerate([240, 120, 120, 70, 320]):
            self.table.setColumnWidth(i, w)
        self.table.verticalHeader().setVisible(False)
        right.add(self.table, 1)
        right.add(T.hrow(None, T.button("Guardar ronda", "primary", self.save_run)))
        lay.addWidget(right, 4)
        store.on_change(self.fill)
        self.fill()

    def fill(self):
        cur = self.routes.currentRow()
        self.routes.blockSignals(True)
        self.routes.clear()
        for r in self.store.d["rutas"]:
            self.routes.addItem(f"{r['nombre']} · {len(r['equipos'])} equipos")
        self.routes.blockSignals(False)
        if self.store.d["rutas"]:
            self.routes.setCurrentRow(min(max(cur, 0), len(self.store.d["rutas"]) - 1))
            self.load_route(self.routes.currentRow())
        self.hist.clear()
        for run in self.store.d["rondas"][:30]:
            bad = len([c for c in run["checks"] if not c["ok"]])
            self.hist.addItem(f"{run['fecha'][:16].replace('T', ' ')} · {run['ruta']} · {len(run['checks'])} equipos" + (f" · ⚠ {bad}" if bad else ""))

    def route(self):
        i = self.routes.currentRow()
        return self.store.d["rutas"][i] if 0 <= i < len(self.store.d["rutas"]) else None

    def new_route(self):
        name, ok = QInputDialog.getText(self, "Nueva ruta", "Nombre:")
        if ok and name.strip():
            self.store.d["rutas"].append({"id": D.new_id(), "nombre": name.strip(), "equipos": [e["id"] for e in self.store.equipos]})
            self.store.save()

    def edit_route(self):
        r = self.route()
        if not r:
            return
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QListWidgetItem
        dlg = QDialog(self)
        dlg.setWindowTitle("Equipos de la ruta")
        v = QVBoxLayout(dlg)
        lst = QListWidget()
        for e in self.store.equipos:
            it = QListWidgetItem(self.store.equipo_label(e["id"]))
            it.setData(Qt.UserRole, e["id"])
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if e["id"] in r["equipos"] else Qt.Unchecked)
            lst.addItem(it)
        v.addWidget(lst)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        v.addWidget(bb)
        if dlg.exec():
            r["equipos"] = [lst.item(i).data(Qt.UserRole) for i in range(lst.count()) if lst.item(i).checkState() == Qt.Checked]
            self.store.save()

    def del_route(self):
        r = self.route()
        if r and QMessageBox.question(self, "Eliminar", f"¿Eliminar la ruta {r['nombre']}?") == QMessageBox.Yes:
            self.store.d["rutas"] = [x for x in self.store.d["rutas"] if x["id"] != r["id"]]
            self.store.save()

    def load_route(self, *_):
        r = self.route()
        self.table.setRowCount(0)
        if not r:
            return
        for eid in r["equipos"]:
            i = self.table.rowCount()
            self.table.insertRow(i)
            name = QTableWidgetItem(self.store.equipo_label(eid))
            name.setFlags(name.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(i, 0, name)
            self.table.setItem(i, 1, QTableWidgetItem(""))
            self.table.setItem(i, 2, QTableWidgetItem(""))
            ok = QTableWidgetItem()
            ok.setFlags(ok.flags() | Qt.ItemIsUserCheckable)
            ok.setCheckState(Qt.Checked)
            self.table.setItem(i, 3, ok)
            self.table.setItem(i, 4, QTableWidgetItem(""))
            self.table.setItem(i, 5, QTableWidgetItem(eid))

    def save_run(self):
        r = self.route()
        if not r:
            return
        checks = []
        for i in range(self.table.rowCount()):
            eid = self.table.item(i, 5).text()

            def val(c):
                try:
                    return float(self.table.item(i, c).text().replace(",", "."))
                except (AttributeError, ValueError):
                    return None
            vib, tmp = val(1), val(2)
            ok = self.table.item(i, 3).checkState() == Qt.Checked
            note = self.table.item(i, 4).text() if self.table.item(i, 4) else ""
            if vib is None and tmp is None and ok and not note:
                continue
            checks.append({"equipo_id": eid, "vib": vib, "temp": tmp, "ok": ok, "nota": note})
            if vib:
                self.store.d["lecturas"].append({"id": D.new_id(), "equipo_id": eid, "fecha": D.today().isoformat(), "valor": vib,
                                                 "temp": tmp, "nota": f"Ronda {r['nombre']}"})
            if not ok or note:
                self.store.add_log(eid, f"Ronda {r['nombre']}: " + ("ANORMAL. " if not ok else "") + note, tipo="Inspección")
        self.store.d["rondas"].insert(0, {"id": D.new_id(), "ruta": r["nombre"], "fecha": datetime.now().isoformat(timespec="minutes"), "checks": checks})
        self.store.save()
        QMessageBox.information(self, "Ronda", f"Ronda guardada con {len(checks)} registros.")

    def qr_labels(self):
        try:
            import segno
        except ImportError:
            QMessageBox.warning(self, "QR", "Falta el componente de códigos QR.")
            return
        if not self.store.equipos:
            return
        path = ask_save(self, "Etiquetas QR", "Etiquetas_QR_MecaPro.pdf", "PDF (*.pdf)")
        if not path:
            return
        from PySide6.QtCore import QMarginsF, QRectF
        from PySide6.QtGui import QFont, QPageLayout, QPageSize, QPdfWriter
        w = QPdfWriter(path)
        w.setResolution(150)
        w.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF(10, 10, 10, 10), QPageLayout.Millimeter))
        p = QPainter(w)
        page = w.pageLayout().paintRectPixels(150)
        cols, cw, ch = 3, page.width() / 3, 300
        for i, e in enumerate(self.store.equipos):
            k = i % (cols * int(page.height() // ch))
            if i and k == 0:
                w.newPage()
            x, y = (k % cols) * cw, (k // cols) * ch
            q = segno.make(f"MECAPRO:EQ:{e['id']}", error="m")
            mat = list(q.matrix)
            n = len(mat)
            cell = 200 / n
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("black"))
            for r_, row in enumerate(mat):
                for c_, v in enumerate(row):
                    if v:
                        p.drawRect(QRectF(x + 20 + c_ * cell, y + 10 + r_ * cell, cell + .3, cell + .3))
            p.setPen(QColor("black"))
            p.setFont(QFont("Arial", 9, QFont.Bold))
            p.drawText(QRectF(x, y + 215, cw, 60), Qt.AlignHCenter | Qt.TextWordWrap, self.store.equipo_label(e["id"]))
        p.end()
        QMessageBox.information(self, "QR", "Etiquetas guardadas. Imprímelas y pégalas en cada equipo (se leen con MecaPro del iPhone).")


# =============================================================================== Registro por voz

class VoiceTab(QWidget):
    def __init__(self, store):
        super().__init__()
        self.store = store
        lay = QVBoxLayout(self)
        c = T.Card("Registro por voz", "Haz clic en el cuadro y presiona  Windows + H  para dictar (dictado de Windows en español). "
                                       "Habla con naturalidad: «Cambié el rodamiento lado acople, estaba picado, se alineó».")
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText("Presiona Windows + H y habla…")
        self.text.setMinimumHeight(220)
        f = self.text.font()
        f.setPointSize(13)
        self.text.setFont(f)
        c.add(self.text, 1)
        form = QFormLayout()
        self.eq = equipment_combo(store)
        self.kind = QComboBox()
        self.kind.addItems(["Correctivo", "Preventivo", "Predictivo", "Inspección", "Lubricación"])
        self.hours = num(1, "h", 0, 1000, 1)
        form.addRow("Equipo", self.eq)
        form.addRow("Tipo", self.kind)
        form.addRow("Horas", self.hours)
        c.add(form)
        c.add(T.hrow(T.button("Guardar en el historial del equipo", "primary", self.save),
                     T.button("Crear OT correctiva con este texto", None, self.make_ot), None))
        lay.addWidget(c, 1)

    def save(self):
        refill_equipment(self.eq, self.store)
        eid, txt = self.eq.currentData(), self.text.toPlainText().strip()
        if eid and txt:
            self.store.add_log(eid, txt, tipo=self.kind.currentText(), horas=self.hours.value())
            self.store.save()
            self.text.clear()
            QMessageBox.information(self, "Guardado", "Registro guardado en el historial del equipo.")

    def make_ot(self):
        eid, txt = self.eq.currentData(), self.text.toPlainText().strip()
        if txt:
            o = self.store.new_ot(equipo_id=eid, tipo="Correctiva", prioridad="Alta", descripcion=txt)
            self.text.clear()
            QMessageBox.information(self, "OT", f"Se creó la orden {o['numero']}.")


# =============================================================================== Página

class FieldPage(Page):
    def __init__(self, store):
        super().__init__(store, "Taller inteligente", "Herramientas de campo y confiabilidad",
                         "Alineación, pronóstico, simulador de fallas, estetoscopio, rondas, fugas, repuestos, LOTO, reparar o reemplazar y registro por voz.")
        self.tabs = QTabWidget()
        self.tabs.addTab(AlignmentTab(), "Alineación")
        self.tabs.addTab(PrognosisTab(store), "Pronóstico")
        self.tabs.addTab(SimulatorTab(), "Simulador de fallas")
        self.tabs.addTab(StethoscopeTab(store), "Estetoscopio")
        self.tabs.addTab(RoundsTab(store), "Rondas")
        self.tabs.addTab(LeaksTab(), "Fugas de aire")
        self.tabs.addTab(SparesTab(store), "Repuestos")
        self.tabs.addTab(LotoTab(store), "Bloqueo LOTO")
        self.tabs.addTab(LCCTab(), "Reparar o reemplazar")
        self.tabs.addTab(VoiceTab(store), "Registro por voz")
        self.root.addWidget(self.tabs, 1)

    def open_tab(self, name):
        for i in range(self.tabs.count()):
            if self.tabs.tabText(i) == name:
                self.tabs.setCurrentIndex(i)
