"""Biblioteca técnica (rodamientos, engranes, cadenas, bandas, chumaceras) y Normas ISO con herramientas."""
from __future__ import annotations

import html
import math

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem, QSplitter, QTabWidget, QTextBrowser,
                               QVBoxLayout, QWidget)

from . import catalog as K
from . import drawings as Dw
from . import theme as T
from .pages_maint import Page, item, make_table
from .pages_tools import NumBox, scroll


def num(value, suffix="", lo=0.0, hi=1e9, decimals=4):
    w = NumBox()
    w.setRange(lo, hi)
    w.setDecimals(decimals)
    w.setValue(value)
    if suffix:
        w.setSuffix("  " + suffix)
    w.setKeyboardTracking(False)
    w.setMinimumWidth(130)
    return w


def fmt(v, d=3):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return "—"
    s = f"{v:,.{d}f}".replace(",", " ")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


class Tiles(QWidget):
    """Rejilla de resultados (etiqueta + valor grande coloreado)."""

    def __init__(self, cols=2, parent=None):
        super().__init__(parent)
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(8)
        self.cols = cols

    def set(self, rows):
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w:
                w.deleteLater()
        for i, r in enumerate(rows):
            name, val = r[0], r[1]
            col = r[2] if len(r) > 2 and r[2] else T.TEXT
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
            b.setStyleSheet(f"color: {col}; border: none; font-size: 12.5pt; font-weight: 700;")
            tl.addWidget(a)
            tl.addWidget(b)
            self.grid.addWidget(tile, i // self.cols, i % self.cols)


def chips(options, on_change, current=None):
    row = QHBoxLayout()
    row.setSpacing(6)
    btns = []

    def pick(o):
        for b, oo in btns:
            b.setChecked(oo == o)
        on_change(o)

    for o in options:
        b = T.button(str(o[1] if isinstance(o, tuple) else o))
        b.setCheckable(True)
        b.setStyleSheet(f"QPushButton:checked {{ background: {T.ACCENT2}; color: white; border-color: {T.ACCENT}; }} QPushButton {{ padding: 5px 10px; }}")
        key = o[0] if isinstance(o, tuple) else o
        b.setChecked(key == current)
        b.clicked.connect(lambda _=False, k=key: pick(k))
        btns.append((b, key))
        row.addWidget(b)
    row.addStretch(1)
    return row


# =============================================================================== Selector de rodamientos

class BearingPicker(QDialog):
    def __init__(self, parent=None, title="Elegir rodamiento de la biblioteca"):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(820, 560)
        self.choice = None
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.q = QLineEdit()
        self.q.setPlaceholderText("Referencia: 6205, 22312, NU 210…")
        self.fam = QComboBox()
        self.fam.addItem("Todos los tipos", None)
        for k, f in K.FAMILIES.items():
            self.fam.addItem(f["title"], k)
        self.bore = num(0, "mm d", 0, 2000, 1)
        self.bore.setToolTip("Diámetro del eje (0 = todos)")
        row.addWidget(self.q, 2)
        row.addWidget(self.fam, 1)
        row.addWidget(self.bore)
        lay.addLayout(row)
        split = QSplitter(Qt.Horizontal)
        self.table = make_table(["Designación", "Tipo", "d", "D", "B", "C kN"], 1)
        self.table.doubleClicked.connect(self.accept)
        self.table.itemSelectionChanged.connect(self.preview)
        split.addWidget(self.table)
        self.front = Dw.BearingFront()
        split.addWidget(self.front)
        split.setSizes([560, 240])
        lay.addWidget(split, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Usar este rodamiento")
        bb.button(QDialogButtonBox.Cancel).setText("Cancelar")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        for w in (self.q.textChanged, self.fam.currentIndexChanged, self.bore.valueChanged):
            w.connect(self.fill)
        self.fill()

    def fill(self, *_):
        res = K.search_bearings(self.q.text(), self.fam.currentData(), self.bore.value())[:300]
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        for b in res:
            r = self.table.rowCount()
            self.table.insertRow(r)
            for c, v in enumerate([b.designation, b.f["short"], b.d, b.D, b.B, round(b.C, 1)]):
                it = item(v, b.designation if c == 0 else None, T.ACCENT if c == 0 else None, c == 0)
                if isinstance(v, (int, float)):
                    it.setData(Qt.DisplayRole, v)
                self.table.setItem(r, c, it)
        self.table.setSortingEnabled(True)
        if res:
            self.table.selectRow(0)

    def current(self):
        r = self.table.currentRow()
        if r < 0:
            return None
        return K.find_bearing(self.table.item(r, 0).data(Qt.UserRole))

    def preview(self):
        b = self.current()
        if b:
            self.front.set_bearing(b)

    def accept(self):
        self.choice = self.current()
        if self.choice:
            super().accept()

    @staticmethod
    def pick(parent=None):
        dlg = BearingPicker(parent)
        return dlg.choice if dlg.exec() else None


# =============================================================================== Rodamientos

class BearingsTab(QWidget):
    calc_life = Signal(object)

    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        bar = QHBoxLayout()
        self.q = QLineEdit()
        self.q.setPlaceholderText("Buscar: 6205, 22210, NU 312, UC 208…")
        self.fam = QComboBox()
        self.fam.addItem("Todos los tipos", None)
        for k, f in K.FAMILIES.items():
            self.fam.addItem(f["title"], k)
        self.d = num(0, "d", 0, 2000, 1)
        self.D = num(0, "D", 0, 3000, 1)
        self.B = num(0, "B", 0, 500, 2)
        for w in (self.d, self.D, self.B):
            w.setToolTip("0 = cualquiera (búsqueda por medidas con ±0,5 mm)")
        bar.addWidget(self.q, 2)
        bar.addWidget(self.fam, 1)
        bar.addWidget(T.label("Medidas:", "muted"))
        bar.addWidget(self.d)
        bar.addWidget(self.D)
        bar.addWidget(self.B)
        lay.addLayout(bar)
        split = QSplitter(Qt.Horizontal)
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        self.count = T.label("", "muted")
        ll.addWidget(self.count)
        self.table = make_table(["Designación", "Tipo", "Serie", "d", "D", "B", "C kN", "C0 kN", "rpm máx"], 1)
        self.table.itemSelectionChanged.connect(self.show)
        ll.addWidget(self.table, 1)
        split.addWidget(left)
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        self.title = T.label("", "h1")
        self.sub = T.label("", "muted", True)
        rl.addWidget(self.title)
        rl.addWidget(self.sub)
        draw = QHBoxLayout()
        self.front = Dw.BearingFront()
        self.front.setMinimumSize(230, 230)
        self.section = Dw.BearingSection()
        self.section.setMinimumSize(260, 230)
        draw.addWidget(self.front, 1)
        draw.addWidget(self.section, 1)
        rl.addLayout(draw)
        vr = QHBoxLayout()
        vr.addWidget(T.label("Variante:", "muted"))
        self.var = QComboBox()
        self.var.currentIndexChanged.connect(self.variant_changed)
        vr.addWidget(self.var, 1)
        self.spin = QCheckBox("Girar")
        self.spin.setChecked(True)
        self.spin.toggled.connect(lambda on: self.front.set_playing(on))
        vr.addWidget(self.spin)
        rl.addLayout(vr)
        self.tiles = Tiles(4)
        rl.addWidget(self.tiles)
        fr = QHBoxLayout()
        fr.addWidget(T.label("Frecuencias de falla a", "muted"))
        self.rpm = num(1750, "rpm", 0, 100000, 0)
        self.rpm.valueChanged.connect(self.show)
        fr.addWidget(self.rpm)
        fr.addStretch(1)
        rl.addLayout(fr)
        self.freq = Tiles(4)
        rl.addWidget(self.freq)
        self.info = QTextBrowser()
        self.info.setMinimumHeight(150)
        rl.addWidget(self.info, 1)
        rl.addLayout(T.hrow(T.button("Calcular vida de este rodamiento", "primary", lambda: self.cur and self.calc_life.emit(self.cur)), None))
        split.addWidget(scroll(right))
        split.setSizes([560, 720])
        lay.addWidget(split, 1)
        self.cur = None
        for w in (self.q.textChanged, self.fam.currentIndexChanged, self.d.valueChanged, self.D.valueChanged, self.B.valueChanged):
            w.connect(self.fill)
        self.fill()

    def fill(self, *_):
        res = K.search_bearings(self.q.text(), self.fam.currentData(), self.d.value(), self.D.value(), self.B.value())
        self.count.setText(f"{len(res)} rodamientos (de {len(K.BEARINGS)})")
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        for b in res:
            r = self.table.rowCount()
            self.table.insertRow(r)
            vals = [b.designation, b.f["short"], b.series, b.d, b.D, b.B, round(b.C, 1), round(b.C0, 1), int(b.speed)]
            for c, v in enumerate(vals):
                it = item(v, b.designation if c == 0 else None, T.ACCENT if c == 0 else None, c == 0)
                if isinstance(v, (int, float)):
                    it.setData(Qt.DisplayRole, v)
                self.table.setItem(r, c, it)
        self.table.setSortingEnabled(True)
        if res and self.table.currentRow() < 0:
            self.table.selectRow(0)

    def select(self, designation):
        self.q.setText(designation)
        self.table.selectRow(0)

    def variant_changed(self, i):
        if self.cur:
            self.section.set_bearing(self.cur, max(i, 0))

    def show(self, *_):
        r = self.table.currentRow()
        if r < 0:
            return
        b = K.find_bearing(self.table.item(r, 0).data(Qt.UserRole))
        if not b:
            return
        changed = b is not self.cur
        self.cur = b
        f = b.f
        self.title.setText(b.designation)
        self.sub.setText(f"{f['title']} · serie {b.series}")
        self.front.set_bearing(b)
        if changed:
            self.var.blockSignals(True)
            self.var.clear()
            self.var.addItems(f["variants"])
            self.var.blockSignals(False)
            self.section.set_bearing(b, 0)
        self.tiles.set([("Agujero d", f"{b.d:g} mm"), ("Exterior D", f"{b.D:g} mm", T.ACCENT2), ("Ancho B", f"{b.B:g} mm", T.VIOLET),
                        ("Elementos", f"{b.z} × {fmt(b.dw, 2)} mm", T.AMBER), ("C ≈", f"{fmt(b.C, 1)} kN", T.GREEN), ("C0 ≈", f"{fmt(b.C0, 1)} kN", T.GREEN),
                        ("Velocidad ≈", f"{int(b.speed):,} rpm".replace(",", " "), T.CORAL), ("Masa ≈", f"{fmt(b.mass, 3)} kg", T.PINK)])
        hz = self.rpm.value() / 60
        df = b.defects()
        self.freq.set([("BPFO · pista ext.", f"{fmt(df['bpfo'] * hz, 1)} Hz", T.CORAL), ("BPFI · pista int.", f"{fmt(df['bpfi'] * hz, 1)} Hz", T.AMBER),
                       ("BSF · elemento", f"{fmt(df['bsf'] * hz, 1)} Hz", T.VIOLET), ("FTF · jaula", f"{fmt(df['ftf'] * hz, 2)} Hz", T.ACCENT)])
        n1 = K.nu1(self.rpm.value(), b.dm)
        eq = "".join(f"<tr><td style='color:{T.MUTED}'>{m}</td><td>{html.escape(v)}</td></tr>" for m, v in b.equivalents())
        self.info.setHtml(
            f"<p>{html.escape(f['text'])}</p><p style='color:{T.MUTED}'><b>Usos:</b> {html.escape(f['uses'])}</p>"
            f"<p><b>Ajuste eje:</b> {b.shaft_fit} · <b>Alojamiento:</b> {b.housing_fit}<br>"
            f"<b>Grasa para relubricar:</b> {fmt(b.grease, 2)} g · <b>Viscosidad mínima ν₁</b> a {int(self.rpm.value())} rpm: {fmt(n1, 2)} mm²/s</p>"
            + (f"<p><b>Equivalencias sellado / blindado</b></p><table cellspacing=6>{eq}</table>" if eq else "")
            + f"<p style='color:{T.AMBER}'>C, C0, velocidad, masa y geometría interna son estimaciones (±15 %): confírmalas con el fabricante. "
              "Con sellos 2RS la velocidad baja ~40 %.</p>")


# =============================================================================== Engranes

class GearsTab(QWidget):
    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        left = T.Card("Generador de engranes", "Perfil de evolvente real. Círculo primitivo (azul), base (ámbar) y línea de acción (verde).")
        self.mesh = Dw.GearMesh()
        left.add(self.mesh, 1)
        form = QFormLayout()
        self.m = QComboBox()
        for m in K.MODULES:
            self.m.addItem(f"{m:g} mm", m)
        self.m.setCurrentIndex(K.MODULES.index(3))
        self.z1 = num(18, "dientes", 6, 300, 0)
        self.z2 = num(40, "dientes", 6, 600, 0)
        self.al = QComboBox()
        self.al.addItems(["14.5", "20", "25"])
        self.al.setCurrentIndex(1)
        self.be = num(0, "°", 0, 35, 1)
        self.circ = QCheckBox("Mostrar círculos y línea de acción")
        self.circ.setChecked(True)
        form.addRow("Módulo (ISO 54)", self.m)
        form.addRow("Piñón z₁", self.z1)
        form.addRow("Rueda z₂", self.z2)
        form.addRow("Ángulo de presión α", self.al)
        form.addRow("Ángulo de hélice β", self.be)
        form.addRow("", self.circ)
        left.add(form)
        lay.addWidget(left, 3)
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        self.pair = Tiles(2)
        c1 = T.Card("Resultados del par")
        c1.add(self.pair)
        self.warn = T.label("", None, True)
        self.warn.setStyleSheet(f"color: {T.AMBER}; font-weight: 600;")
        c1.add(self.warn)
        rl.addWidget(c1)
        self.t1, self.t2 = Tiles(2), Tiles(2)
        c2 = T.Card("Piñón")
        c2.add(self.t1)
        c3 = T.Card("Rueda")
        c3.add(self.t2)
        rl.addWidget(c2)
        rl.addWidget(c3)
        types = T.Card("Tipos de engranes")
        tabs = QTabWidget()
        demos = {"Recto": lambda: Dw.GearMesh(3, 16, 32), "Helicoidal": lambda: Dw.HelicalSide(20), "Doble helicoidal": lambda: Dw.HelicalSide(25, True),
                 "Interno": lambda: Dw.InternalMesh(), "Cremallera": lambda: Dw.RackPinion(), "Planetario": lambda: Dw.Planetary()}
        for name, axes, ratio, eff, desc in K.GEAR_TYPES:
            w = QWidget()
            wl = QVBoxLayout(w)
            if name in demos:
                d = demos[name]()
                d.setMinimumHeight(200)
                wl.addWidget(d, 1)
            wl.addWidget(T.label(f"<b>{axes}</b> · relación {ratio} · eficiencia {eff}<br>{desc}", "muted", True))
            tabs.addTab(w, name)
        types.add(tabs)
        mods = T.Card("Módulos ISO 54 y paso diametral")
        mods.add(T.label("Serie I: " + " · ".join(f"{m:g}" for m in K.MODULES) + "<br>Serie II: " + " · ".join(f"{m:g}" for m in K.MODULES_II)
                         + "<br>DP → m: " + " · ".join(f"{a:g}→{b:g}" for a, b in K.DP), "muted", True))
        rl.addWidget(types)
        rl.addWidget(mods)
        lay.addWidget(scroll(right), 4)
        for w in (self.m.currentIndexChanged, self.z1.valueChanged, self.z2.valueChanged, self.al.currentIndexChanged, self.be.valueChanged):
            w.connect(self.update_all)
        self.circ.toggled.connect(self.update_all)
        self.update_all()

    def update_all(self, *_):
        m, z1, z2 = self.m.currentData(), int(self.z1.value()), int(self.z2.value())
        al, be = float(self.al.currentText()), self.be.value()
        self.mesh.set(m, z1, z2, al, be, self.circ.isChecked())
        g1, g2 = K.InvoluteGear(m, z1, al, be), K.InvoluteGear(m, z2, al, be)
        cr = K.contact_ratio(g1, g2)
        self.pair.set([("Relación i", fmt(z2 / z1, 4)), ("Distancia entre centros", f"{fmt(g1.r + g2.r, 3)} mm", T.ACCENT2),
                       ("Relación de contacto εα", fmt(cr, 3), T.GREEN if cr >= 1.2 else T.AMBER), ("Módulo transversal", f"{fmt(g1.mt, 4)} mm", T.VIOLET)])
        d1 = g1.data()
        w = []
        if z1 < d1["zmin"]:
            w.append(f"⚠ Socavado: usa al menos {math.ceil(d1['zmin'])} dientes en el piñón o desplazamiento positivo.")
        if cr < 1.2:
            w.append("⚠ Relación de contacto baja (< 1,2): ruidoso.")
        self.warn.setText("<br>".join(w))
        for tiles, g in ((self.t1, g1), (self.t2, g2)):
            d = g.data()
            rows = [("d primitivo", f"{fmt(d['d'], 4)} mm"), ("da exterior", f"{fmt(d['da'], 4)} mm", T.ACCENT2), ("df pie", f"{fmt(d['df'], 4)} mm", T.VIOLET),
                    ("db base", f"{fmt(d['db'], 4)} mm", T.AMBER), ("Paso p", f"{fmt(d['p'], 4)} mm"), ("Espesor s", f"{fmt(d['s'], 4)} mm")]
            if be == 0:
                rows.append((f"Cota W sobre {d['k']} dientes", f"{fmt(d['W'], 5)} mm", T.GREEN))
            tiles.set(rows)


# =============================================================================== Cadenas, bandas, chumaceras, sufijos

class ChainsBeltsTab(QWidget):
    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        c = T.Card("Cadenas de rodillos (ANSI B29.1 / ISO 606)")
        self.chain = Dw.ChainSide()
        c.add(self.chain)
        self.ch_combo = QComboBox()
        for ch in K.CHAINS:
            self.ch_combo.addItem(f"{ch[0]} · ISO {ch[1]} · p = {ch[2]:g} mm", ch)
        self.ch_combo.setCurrentIndex(4)
        c.add(self.ch_combo)
        self.ch_tiles = Tiles(3)
        c.add(self.ch_tiles)
        zr = QHBoxLayout()
        zr.addWidget(T.label("Rueda de", "muted"))
        self.zs = num(17, "dientes", 6, 150, 0)
        zr.addWidget(self.zs)
        zr.addStretch(1)
        c.add(zr)
        self.sp = T.label("", "muted", True)
        c.add(self.sp)
        lay.addWidget(c, 1)
        b = T.Card("Bandas en V")
        self.belt = Dw.VBeltSection()
        b.add(self.belt)
        self.b_combo = QComboBox()
        for bt in K.VBELTS:
            self.b_combo.addItem(f"{bt[0]} · {bt[1]}", bt)
        self.b_combo.setCurrentIndex(2)
        b.add(self.b_combo)
        self.b_tiles = Tiles(2)
        b.add(self.b_tiles)
        b.add(T.label("Sincrónicas: " + " · ".join(f"<b>{n}</b> p {p:g} mm" for n, _, p, _ in K.SYNC), "muted", True))
        lay.addWidget(b, 1)
        self.ch_combo.currentIndexChanged.connect(self.upd)
        self.zs.valueChanged.connect(self.upd)
        self.b_combo.currentIndexChanged.connect(self.upd)
        self.upd()

    def upd(self, *_):
        ch = self.ch_combo.currentData()
        self.chain.c = ch
        self.ch_tiles.set([("Paso", f"{ch[2]:g} mm"), ("Rodillo", f"{ch[3]:g} mm", T.ACCENT2), ("Ancho interior", f"{ch[4]:g} mm", T.VIOLET),
                           ("Pasador", f"{ch[5]:g} mm", T.AMBER), ("Placa", f"{ch[6]:g} mm", T.PINK), ("Rotura mín.", f"{ch[7]:g} kN", T.GREEN)])
        z = self.zs.value()
        dp = ch[2] / math.sin(math.pi / z)
        self.sp.setText(f"Diámetro primitivo {fmt(dp, 2)} mm · exterior ≈ {fmt(ch[2] * (0.6 + 1 / math.tan(math.pi / z)), 2)} mm · "
                        f"masa {ch[8]:g} kg/m · carga de trabajo orientativa {fmt(ch[7] / 8, 2)} kN (FS 8)")
        bt = self.b_combo.currentData()
        self.belt.belt = bt
        self.belt.update()
        self.b_tiles.set([("Ancho superior", f"{bt[2]:g} mm"), ("Altura", f"{bt[3]:g} mm", T.ACCENT2), ("Ancho primitivo", f"{bt[4]:g} mm", T.GREEN),
                          ("Polea mínima", f"{bt[5]:g} mm", T.AMBER), ("Potencia típica", bt[6], T.VIOLET)])


class PillowTab(QWidget):
    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        c = T.Card("Chumaceras UCP (ISO 3228)")
        self.draw = Dw.PillowBlock()
        self.draw.setMinimumHeight(260)
        c.add(self.draw, 1)
        self.combo = QComboBox()
        for pb in K.PILLOW:
            self.combo.addItem(f"{pb[0]} · inserto {pb[1]} · eje {pb[2]} mm", pb)
        self.combo.setCurrentIndex(4)
        c.add(self.combo)
        self.tiles = Tiles(3)
        c.add(self.tiles)
        c.add(T.label("Medidas típicas; pueden variar ±1 mm entre fabricantes. Otras formas: UCF, UCFL, UCT, UCFC.", "muted", True))
        lay.addWidget(c, 1)
        s = T.Card("Sufijos y equivalencias entre marcas")
        tb = QTextBrowser()
        rows = "".join(f"<tr><td style='color:{T.AMBER}'><b>{html.escape(a)}</b></td><td>{html.escape(b)}</td></tr>" for a, b in K.SUFFIXES)
        br = "".join(f"<tr><td>{html.escape(r[0])}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]}</td><td>{r[4]}</td></tr>" for r in K.BRANDS)
        tb.setHtml(f"<h3>Cómo se lee: 6205-2RS C3</h3><p>6 = ranura profunda · 2 = serie ligera · 05 → 25 mm · 2RS sellos · C3 juego mayor</p>"
                   f"<table cellspacing=6>{rows}</table><h3>Equivalencias</h3><table cellspacing=6><tr style='color:{T.ACCENT}'>"
                   f"<td></td><td>SKF</td><td>FAG</td><td>NSK</td><td>NTN</td></tr>{br}</table>")
        s.add(tb, 1)
        lay.addWidget(s, 1)
        self.combo.currentIndexChanged.connect(self.upd)
        self.upd()

    def upd(self, *_):
        pb = self.combo.currentData()
        self.draw.b = pb
        self.tiles.set([("Eje d", f"{pb[2]} mm"), ("Altura H", f"{pb[3]:g} mm", T.ACCENT2), ("Entre agujeros J", f"{pb[4]:g} mm", T.AMBER),
                        ("Largo L", f"{pb[5]:g} mm", T.VIOLET), ("Base A", f"{pb[6]:g} mm", T.GREEN), ("Tornillos", f"M{pb[7] - 2:g}", T.CORAL)])


class LibraryPage(Page):
    def __init__(self, store):
        super().__init__(store, "Biblioteca técnica", "Referencia sin internet",
                         f"{len(K.BEARINGS)} rodamientos ISO dibujados, generador de engranes, cadenas, bandas, chumaceras y sufijos.")
        self.tabs = QTabWidget()
        self.bearings = BearingsTab()
        self.tabs.addTab(self.bearings, "Rodamientos")
        self.tabs.addTab(GearsTab(), "Engranes")
        self.tabs.addTab(ChainsBeltsTab(), "Cadenas y bandas")
        self.tabs.addTab(PillowTab(), "Chumaceras y sufijos")
        self.root.addWidget(self.tabs, 1)


# =============================================================================== Normas ISO

class StandardsPage(Page):
    def __init__(self, store):
        super().__init__(store, "Normas ISO y tablas", "Referencia sin internet",
                         f"{len(K.STANDARDS)} normas resumidas en {len(K.STANDARD_AREAS)} áreas y herramientas de consulta rápida.")
        tabs = QTabWidget()
        tabs.addTab(self.standards_tab(), "Normas")
        tabs.addTab(self.threads_tab(), "Roscas")
        tabs.addTab(self.tolerance_tab(), "ISO 2768")
        tabs.addTab(self.balance_tab(), "Balanceo")
        tabs.addTab(self.visc_tab(), "Viscosidad")
        tabs.addTab(self.tables_tab(), "Rugosidad · IP · limpieza · corrosión")
        self.root.addWidget(tabs, 1)

    def standards_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        bar = QHBoxLayout()
        self.sq = QLineEdit()
        self.sq.setPlaceholderText("Buscar: 4406, balanceo, ajuste, soldadura…")
        self.area = QComboBox()
        self.area.addItem("Todas las áreas")
        self.area.addItems(K.STANDARD_AREAS)
        bar.addWidget(self.sq, 2)
        bar.addWidget(self.area, 1)
        lay.addLayout(bar)
        self.sview = QTextBrowser()
        lay.addWidget(self.sview, 1)
        lay.addWidget(T.label("Resúmenes de consulta escritos para MecaPro, no el texto oficial. Para cumplimiento usa la edición vigente (iso.org, ICONTEC).", "muted", True))
        self.sq.textChanged.connect(self.fill_std)
        self.area.currentIndexChanged.connect(self.fill_std)
        self.fill_std()
        return w

    def fill_std(self, *_):
        q = self.sq.text().lower()
        a = self.area.currentText() if self.area.currentIndex() > 0 else None
        out, cur = [], None
        for s in K.STANDARDS:
            if a and s["area"] != a:
                continue
            if q and q not in (s["code"] + s["title"] + s["summary"]).lower():
                continue
            if s["area"] != cur:
                cur = s["area"]
                out.append(f"<h2 style='color:{T.AMBER}'>{html.escape(cur)}</h2>")
            key = f"<br><span style='color:{T.AMBER}'>{html.escape(s['key'])}</span>" if s["key"] else ""
            out.append(f"<p><b style='color:{T.ACCENT}'>{html.escape(s['code'])}</b> · <b>{html.escape(s['title'])}</b><br>"
                       f"<span style='color:{T.MUTED}'>{html.escape(s['summary'])}</span>{key}</p>")
        self.sview.setHtml("".join(out) or "<p>Sin resultados.</p>")

    def threads_tab(self):
        w = QWidget()
        lay = QHBoxLayout(w)
        c = T.Card("Rosca métrica ISO 261")
        self.th = QComboBox()
        for t in K.THREADS:
            self.th.addItem(f"M{t[0]:g} × {t[1]:g}", t)
        self.th.setCurrentIndex(9)
        c.add(self.th)
        self.prof = Dw.ThreadProfile()
        c.add(self.prof)
        self.th_tiles = Tiles(2)
        c.add(self.th_tiles)
        c.add(T.label("Par con K = 0,20 y precarga del 75 % de la carga de prueba (ISO 898-1), rosca seca. Con lubricante reduce ~25 %.", "muted", True))
        lay.addWidget(c, 1)
        t = make_table(["Rosca", "Paso", "Finos", "Broca", "As mm²", "Llave", "Allen", "Par 8.8 N·m"], 0)
        t.setSortingEnabled(False)
        for d, p, fine, wr, al in K.THREADS:
            r = t.rowCount()
            t.insertRow(r)
            td = K.thread_data(d, p)
            for col, v in enumerate([f"M{d:g}", p, " · ".join(f"{x:g}" for x in fine), fmt(td["tap"], 2), fmt(td["As"], 1), wr, al, fmt(td["t88"], 1)]):
                t.setItem(r, col, item(v, None, T.ACCENT if col == 0 else None, col == 0))
        right = QVBoxLayout()
        right.addWidget(t, 2)
        pt = make_table(["Rosca G (ISO 228)", "Ø mayor mm", "Hilos/in", "Broca mm"], 0)
        pt.setSortingEnabled(False)
        for n, mj, tpi, dr in K.PIPE:
            r = pt.rowCount()
            pt.insertRow(r)
            for col, v in enumerate([n, mj, tpi, dr]):
                pt.setItem(r, col, item(v))
        right.addWidget(pt, 1)
        lay.addLayout(right, 2)
        self.th.currentIndexChanged.connect(self.upd_thread)
        self.upd_thread()
        return w

    def upd_thread(self, *_):
        d, p, fine, wr, al = self.th.currentData()
        td = K.thread_data(d, p)
        self.prof.pitch = p
        self.prof.update()
        self.th_tiles.set([("Broca para machuelo", f"{fmt(td['tap'], 2)} mm", T.GREEN), ("Núcleo d₃", f"{fmt(td['d3'], 3)} mm", T.ACCENT2),
                           ("Área resistente As", f"{fmt(td['As'], 2)} mm²", T.VIOLET), ("Llave / Allen", f"{wr:g} / {al:g} mm", T.AMBER),
                           ("Par 8.8", f"{fmt(td['t88'], 1)} N·m", T.GREEN), ("Par 10.9", f"{fmt(td['t109'], 1)} N·m", T.AMBER),
                           ("Par 12.9", f"{fmt(td['t129'], 1)} N·m", T.CORAL), ("Pasos finos", " · ".join(f"{x:g}" for x in fine))])

    def tolerance_tab(self):
        w = QWidget()
        lay = QHBoxLayout(w)
        c = T.Card("ISO 2768-1 · lineales y angulares")
        f = QFormLayout()
        self.ts = num(50, "mm", 0.5, 4000, 2)
        self.tc = QComboBox()
        for k, n in (("f", "f · fina"), ("m", "m · media"), ("c", "c · grosera"), ("v", "v · muy grosera")):
            self.tc.addItem(n, k)
        self.tc.setCurrentIndex(1)
        f.addRow("Cota nominal", self.ts)
        f.addRow("Clase", self.tc)
        c.add(f)
        self.tol_tiles = Tiles(2)
        c.add(self.tol_tiles)
        self.ang = T.label("", "muted", True)
        c.add(self.ang)
        lay.addWidget(c, 1)
        g = T.Card("ISO 2768-2 · geométricas (H, K, L)")
        tb = QTextBrowser()
        rows = "".join(f"<tr><td>{r}</td><td>{K.FLAT['H'][i]}</td><td>{K.FLAT['K'][i]}</td><td>{K.FLAT['L'][i]}</td></tr>" for i, r in enumerate(K.FLAT_RANGES))
        prow = "".join(f"<tr><td>{r}</td><td>{K.PERP['H'][i]} / {K.SYM['H'][i]}</td><td>{K.PERP['K'][i]} / {K.SYM['K'][i]}</td>"
                       f"<td>{K.PERP['L'][i]} / {K.SYM['L'][i]}</td></tr>" for i, r in enumerate(K.PERP_RANGES))
        hdr = f"<tr style='color:{T.ACCENT}'><td>Longitud mm</td><td>H</td><td>K</td><td>L</td></tr>"
        tb.setHtml(f"<h3>Rectitud y planitud (mm)</h3><table cellspacing=8>{hdr}{rows}</table><h3>Perpendicularidad / simetría (mm)</h3>"
                   f"<table cellspacing=8>{hdr}{prow}</table><p>Cabeceo circular: H 0,1 · K 0,2 · L 0,5 mm</p><p>En el plano: «ISO 2768-mK».</p>")
        g.add(tb, 1)
        lay.addWidget(g, 1)
        self.ts.valueChanged.connect(self.upd_tol)
        self.tc.currentIndexChanged.connect(self.upd_tol)
        self.upd_tol()
        return w

    def upd_tol(self, *_):
        s, c = self.ts.value(), self.tc.currentData()
        lt, ct = K.linear_tol(s, c), K.chamfer_tol(s, c)
        self.tol_tiles.set([("Tolerancia lineal", f"±{lt:g} mm" if lt else "No definida", T.ACCENT),
                            ("Radios y chaflanes", f"±{ct:g} mm" if ct else "—", T.ACCENT2),
                            ("Rango admisible", f"{fmt(s - lt, 4)} – {fmt(s + lt, 4)} mm" if lt else "—", T.GREEN)])
        self.ang.setText("Angulares (lado corto mm): " + " · ".join(f"{r}: {v}" for r, v in zip(K.ANG_RANGES, K.ANGULAR[c])))

    def balance_tab(self):
        w = QWidget()
        lay = QHBoxLayout(w)
        c = T.Card("Desbalance residual permisible · ISO 21940-11")
        f = QFormLayout()
        self.bm = num(25, "kg", 0.001, 1e6, 3)
        self.bn = num(1780, "rpm", 1, 1e6, 0)
        self.bg = QComboBox()
        for g, ex in K.BALANCE:
            self.bg.addItem(f"G {g:g}", (g, ex))
        self.bg.setCurrentIndex(3)
        self.br = num(150, "mm", 1, 1e5, 1)
        f.addRow("Masa del rotor", self.bm)
        f.addRow("Velocidad", self.bn)
        f.addRow("Grado", self.bg)
        f.addRow("Radio de corrección", self.br)
        c.add(f)
        self.bex = T.label("", "muted", True)
        c.add(self.bex)
        self.b_tiles = Tiles(2)
        c.add(self.b_tiles)
        c.add(T.label("U = 9549 · G · m / n. Reparto en 2 planos válido para rotores simétricos.", "muted", True))
        lay.addWidget(c, 1)
        lay.addStretch(1)
        for x in (self.bm.valueChanged, self.bn.valueChanged, self.bg.currentIndexChanged, self.br.valueChanged):
            x.connect(self.upd_bal)
        self.upd_bal()
        return w

    def upd_bal(self, *_):
        g, ex = self.bg.currentData()
        e = 9549 * g / self.bn.value()
        u = e * self.bm.value()
        self.bex.setText(ex)
        self.b_tiles.set([("U per total", f"{fmt(u, 1)} g·mm"), ("Excentricidad e per", f"{fmt(e, 2)} µm", T.ACCENT2),
                          ("Por plano (2 planos)", f"{fmt(u / 2, 1)} g·mm", T.VIOLET), ("Masa por plano en r", f"{fmt(u / 2 / self.br.value(), 3)} g", T.GREEN)])

    def visc_tab(self):
        w = QWidget()
        lay = QHBoxLayout(w)
        c = T.Card("Viscosidad en servicio y κ (ISO 281)")
        f = QFormLayout()
        self.v40 = num(68, "cSt a 40 °C", 1, 1e5, 2)
        self.v100 = num(8.7, "cSt a 100 °C", .5, 1e4, 2)
        self.vt = num(60, "°C", -40, 300, 1)
        self.vn = num(1500, "rpm", 1, 1e6, 0)
        self.vdm = num(70, "mm dm", 1, 5000, 1)
        f.addRow("Viscosidad a 40 °C", self.v40)
        f.addRow("Viscosidad a 100 °C", self.v100)
        f.addRow("Temperatura de operación", self.vt)
        f.addRow("Velocidad del rodamiento", self.vn)
        f.addRow("Diámetro medio (d + D)/2", self.vdm)
        c.add(f)
        c.add(T.hrow(T.button("Tomar dm de un rodamiento…", None, self.pick_dm), None))
        self.v_tiles = Tiles(2)
        c.add(self.v_tiles)
        self.vmsg = T.label("", None, True)
        c.add(self.vmsg)
        lay.addWidget(c, 1)
        vg = T.Card("Grados ISO VG (ISO 3448)")
        vg.add(T.label("<br>".join(f"<b>ISO VG {v:g}</b>: {fmt(v * .9, 2)} – {fmt(v * 1.1, 2)} cSt a 40 °C" for v in K.VG), "muted", True))
        lay.addWidget(scroll(vg), 1)
        for x in (self.v40, self.v100, self.vt, self.vn, self.vdm):
            x.valueChanged.connect(self.upd_visc)
        self.upd_visc()
        return w

    def pick_dm(self):
        b = BearingPicker.pick(self)
        if b:
            self.vdm.setValue(b.dm)

    def upd_visc(self, *_):
        try:
            nu = K.visc_at(self.vt.value(), self.v40.value(), self.v100.value())
        except (ValueError, OverflowError):
            nu = float("nan")
        n1 = K.nu1(self.vn.value(), self.vdm.value())
        k = nu / n1 if n1 else float("nan")
        near = min(K.VG, key=lambda v: abs(math.log(v) - math.log(self.v40.value())))
        col = T.GREEN if 1 <= k <= 4 else (T.AMBER if k > 4 else T.RED)
        self.v_tiles.set([("Viscosidad en servicio", f"{fmt(nu, 2)} cSt"), ("Grado más cercano", f"VG {near:g}", T.AMBER),
                          ("Requerida ν₁", f"{fmt(n1, 2)} cSt", T.ACCENT2), ("κ = ν/ν₁", fmt(k, 2), col)])
        self.vmsg.setStyleSheet(f"color: {col}; font-weight: 600;")
        self.vmsg.setText("κ < 1: película insuficiente; sube el grado VG." if k < 1 else
                          ("1 ≤ κ ≤ 4: lubricación adecuada (ideal 2–4)." if k <= 4 else "κ > 4: más viscoso de lo necesario: más fricción y calor."))

    def tables_tab(self):
        tb = QTextBrowser()
        rough = "".join(f"<tr><td style='color:{T.ACCENT}'><b>{n}</b></td><td>Ra {ra:g} µm</td><td>{p}</td><td style='color:{T.MUTED}'>{u}</td></tr>" for n, ra, p, u in K.ROUGH)
        ip1 = "".join(f"<tr><td><b>{i}</b></td><td>{t}</td></tr>" for i, t in enumerate(K.IP_SOLID))
        ip2 = "".join(f"<tr><td><b>{c}</b></td><td>{t}</td></tr>" for c, t in K.IP_WATER)
        cl = "".join(f"<tr><td>{a}</td><td style='color:{T.ACCENT}'><b>{b}</b></td></tr>" for a, b in K.CLEANLINESS)
        co = "".join(f"<tr><td style='color:{T.CORAL}'><b>{a} · {b}</b></td><td>{c}</td></tr>" for a, b, c in K.CORROSIVITY)
        tb.setHtml(f"<h2>Rugosidad Ra ↔ grado N</h2><table cellspacing=6>{rough}</table><p>Rz ≈ 4 a 7 × Ra.</p>"
                   f"<h2>Grados IP (IEC 60529)</h2><table><tr><td valign=top><b>1.er dígito · sólidos</b><table cellspacing=4>{ip1}</table></td>"
                   f"<td valign=top><b>2.º dígito · agua</b><table cellspacing=4>{ip2}</table></td></tr></table>"
                   f"<h2>Limpieza objetivo ISO 4406</h2><table cellspacing=6>{cl}</table>"
                   f"<h2>Corrosividad ISO 12944-2</h2><table cellspacing=6>{co}</table>"
                   "<h2>Preparación de superficie ISO 8501-1</h2><p>St 2 manual · St 3 mecánica · Sa 1 ligero · Sa 2 a fondo · "
                   "<b>Sa 2½ muy a fondo (lo más pedido)</b> · Sa 3 metal blanco</p>")
        return tb
