"""MecaPro para Windows: ventana principal, bloqueo, panel, bandeja del sistema y alertas."""
from __future__ import annotations

import sys

from PySide6.QtCore import QLocale, QEasingCurve, QPropertyAnimation, QRect, Qt, QTimer
from PySide6.QtGui import QAction, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPushButton, QStackedWidget,
                               QSystemTrayIcon, QVBoxLayout, QWidget)

from . import data as D
from . import theme as T
from .pages_maint import EquiposPage, OrdenesPage, PlanPage
from .pages_tools import (AMEFPage, AssistantPage, CalculatorsPage, FigureCanvasQTAgg, Figure, LibraryPage,
                          MaterialsPage, RCAPage, SettingsPage, scroll)
from .pages_field import FieldPage
from .pages_library import LibraryPage as TechLibraryPage
from .pages_library import StandardsPage
from .security import check_password

VERSION = "2.0"


# =============================================================================== Bloqueo

class LockScreen(T.GlowBackground):
    def __init__(self, store, on_unlock):
        super().__init__()
        self.store, self.on_unlock = store, on_unlock
        outer = QVBoxLayout(self)
        outer.addStretch(1)
        box = QFrame()
        box.setObjectName("card")
        box.setFixedWidth(400)
        bl = QVBoxLayout(box)
        bl.setContentsMargins(34, 34, 34, 30)
        bl.setSpacing(12)
        logo = T.GearLogo(84, 14, 0.8)
        bl.addWidget(logo, 0, Qt.AlignHCenter)
        t = T.label("MecaPro", "h1")
        t.setAlignment(Qt.AlignCenter)
        bl.addWidget(t)
        s = T.label("Ingeniería mecánica y mantenimiento", "muted")
        s.setAlignment(Qt.AlignCenter)
        bl.addWidget(s)
        self.pw = QLineEdit()
        self.pw.setEchoMode(QLineEdit.Password)
        self.pw.setPlaceholderText("Clave maestra")
        self.pw.returnPressed.connect(self.try_unlock)
        self.pw.setMinimumHeight(40)
        bl.addWidget(self.pw)
        b = T.button("Desbloquear", "primary", self.try_unlock)
        b.setMinimumHeight(40)
        bl.addWidget(b)
        self.err = T.label("", "muted")
        self.err.setAlignment(Qt.AlignCenter)
        self.err.setStyleSheet(f"color: {T.RED};")
        bl.addWidget(self.err)
        T.shadow(box, T.ACCENT, 60, 70)
        outer.addWidget(box, 0, Qt.AlignHCenter)
        outer.addStretch(1)
        v = T.label(f"v{VERSION} · Uso personal", "muted")
        v.setAlignment(Qt.AlignCenter)
        outer.addWidget(v)
        self.box = box
        QTimer.singleShot(50, self.pw.setFocus)

    def try_unlock(self):
        if check_password(self.store, self.pw.text()):
            self.err.setText("")
            self.on_unlock()
        else:
            self.err.setText("Clave incorrecta")
            self.pw.selectAll()
            g = self.box.geometry()
            a = QPropertyAnimation(self.box, b"geometry", self)
            a.setDuration(380)
            for i, dx in enumerate([0, -14, 12, -9, 7, -4, 0]):
                a.setKeyValueAt(i / 6, QRect(g.x() + dx, g.y(), g.width(), g.height()))
            a.start()
            self._shake = a


# =============================================================================== Panel

class Dashboard(QWidget):
    def __init__(self, store, go):
        super().__init__()
        self.setObjectName("page")
        self.store, self.go = store, go
        inner = QWidget()
        root = QVBoxLayout(inner)
        root.setContentsMargins(28, 22, 28, 22)
        root.setSpacing(16)
        head = QHBoxLayout()
        hv = QVBoxLayout()
        self.kicker = T.label("", "kicker")
        self.hello = T.label("Panel de mantenimiento", "h1")
        self.sub = T.label("", "muted")
        hv.addWidget(self.kicker)
        hv.addWidget(self.hello)
        hv.addWidget(self.sub)
        head.addLayout(hv, 1)
        head.addWidget(T.button("＋ Nueva OT", "primary", lambda: go("ordenes", "new")))
        head.addWidget(T.button("Generar OT pendientes", None, self.gen))
        root.addLayout(head)
        tiles = QGridLayout()
        tiles.setSpacing(14)
        self.t_eq = T.StatTile("Equipos", T.ACCENT)
        self.t_v = T.StatTile("Tareas vencidas", T.RED)
        self.t_p = T.StatTile("Próximas", T.AMBER)
        self.t_ot = T.StatTile("OT abiertas", T.ACCENT2)
        self.t_h = T.StatTile("Horas hombre", T.GREEN, " h", 1)
        for i, t in enumerate([self.t_eq, self.t_v, self.t_p, self.t_ot, self.t_h]):
            tiles.addWidget(t, 0, i)
        root.addLayout(tiles)
        mid = QHBoxLayout()
        mid.setSpacing(14)
        c_al = T.Card("Alertas del plan", "Tareas vencidas o dentro del período de aviso. Doble clic para generar la OT.")
        self.alerts = QListWidget()
        self.alerts.setMinimumHeight(260)
        self.alerts.itemDoubleClicked.connect(self.alert_ot)
        c_al.add(self.alerts, 1)
        mid.addWidget(c_al, 3)
        c_r = T.Card("Indicadores")
        rr = QHBoxLayout()
        self.r1 = T.Ring(130, T.GREEN)
        self.r2 = T.Ring(130, T.ACCENT)
        rr.addWidget(self.r1)
        rr.addWidget(self.r2)
        c_r.add(rr)
        self.kpi_txt = T.label("", "muted", True)
        c_r.add(self.kpi_txt)
        mid.addWidget(c_r, 2)
        root.addLayout(mid)
        low = QHBoxLayout()
        low.setSpacing(14)
        c_ch = T.Card("Órdenes de trabajo por mes")
        self.fig = Figure(figsize=(6, 2.6), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setMinimumHeight(240)
        c_ch.add(self.canvas)
        low.addWidget(c_ch, 3)
        c_q = T.Card("Accesos rápidos")
        g = QGridLayout()
        g.setSpacing(8)
        quick = [("📚  Rodamientos", "libtec", None), ("⟷  Alineación", "taller", "Alineación"), ("📈  Pronóstico", "taller", "Pronóstico"),
                 ("〰  Simulador de fallas", "taller", "Simulador de fallas"), ("⚙  Engranes", "calc", "engranes"),
                 ("◌  Vida de rodamientos", "calc", "rodamientos"), ("💨  Fugas de aire", "taller", "Fugas de aire"), ("✔  Normas ISO", "normas", None)]
        for i, (txt, key, arg) in enumerate(quick):
            b = T.button(txt, None, lambda _=False, k=key, a=arg: go(k, a))
            b.setStyleSheet("text-align: left; padding: 10px 14px;")
            g.addWidget(b, i // 2, i % 2)
        c_q.add(g)
        low.addWidget(c_q, 2)
        root.addLayout(low)
        root.addStretch(1)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(scroll(inner))
        store.on_change(self.refresh)

    def refresh(self):
        s = self.store.stats()
        planta = self.store.settings.get("planta") or "Mi planta"
        self.kicker.setText(planta.upper())
        resp = self.store.settings.get("responsable")
        self.hello.setText(f"Hola, {resp}" if resp else "Panel de mantenimiento")
        self.sub.setText(f"Hoy es {D.today().strftime('%d/%m/%Y')} · {s['tareas']} tareas activas en el plan")
        self.t_eq.set_value(s["equipos"], "activos registrados")
        self.t_v.set_value(s["vencidas"], "requieren atención" if s["vencidas"] else "todo al día")
        self.t_p.set_value(s["proximas"], f"en los próximos {self.store.settings.get('aviso_dias', 7)} días")
        self.t_ot.set_value(s["ot_abiertas"], f"{s['ot_cerradas']} cerradas")
        self.t_h.set_value(s["horas"], f"costo ${s['costo']:,.0f}".replace(",", "."))
        c = s["cumplimiento"]
        self.r1.set_fraction(c or 0, f"{c * 100:.0f}%" if c is not None else "—", "Cumplimiento PM",
                             T.GREEN if (c or 0) >= 0.9 else (T.AMBER if (c or 0) >= 0.7 else T.RED))
        rp = s["ratio_prev"]
        self.r2.set_fraction(rp or 0, f"{rp * 100:.0f}%" if rp is not None else "—", "Preventivo / total")
        self.kpi_txt.setText("Cumplimiento: OT preventivas cerradas a tiempo (±2 días). Meta de clase mundial: preventivo ≥ 80 % "
                             "del trabajo total.")
        self.alerts.clear()
        al = self.store.alerts()
        for t, st, days in al[:40]:
            ot = self.store.open_ot_for_task(t["id"])
            when = f"vencida hace {-days} días" if days < 0 else ("hoy" if days == 0 else f"en {days} días")
            it = QListWidgetItem(f"{'🔴' if st == 'Vencida' else '🟠'}  {self.store.equipo_label(t['equipo_id'])}  ·  {when}\n"
                                 f"      {t['descripcion']}" + (f"   [{ot['numero']}]" if ot else ""))
            it.setData(Qt.UserRole, t["id"])
            self.alerts.addItem(it)
        if not al:
            self.alerts.addItem("✅  No hay tareas vencidas ni próximas. Agrega equipos y su plan en las secciones de la izquierda."
                                if not self.store.tareas else "✅  Todo el plan está al día.")
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        mo = self.store.monthly_ots(6)
        names = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
        xs = [names[m - 1] for (_, m) in mo]
        p = [v["Preventiva"] for v in mo.values()]
        c_ = [v["Correctiva"] for v in mo.values()]
        o = [v["Otras"] for v in mo.values()]
        ax.bar(xs, p, color=T.ACCENT, label="Preventivas", width=0.55)
        ax.bar(xs, c_, bottom=p, color=T.CORAL, label="Correctivas", width=0.55)
        ax.bar(xs, o, bottom=[a + b for a, b in zip(p, c_)], color=T.VIOLET, label="Otras", width=0.55)
        ax.legend(fontsize=8, facecolor=T.CARD, edgecolor=T.LINE, labelcolor=T.TEXT, loc="upper left")
        ax.yaxis.get_major_locator().set_params(integer=True)
        self.fig.tight_layout()
        self.canvas.draw_idle()

    def gen(self):
        n = len(self.store.auto_generate_ots())
        QMessageBox.information(self, "Órdenes de trabajo", f"Se crearon {n} órdenes nuevas.")

    def alert_ot(self, it):
        tid = it.data(Qt.UserRole)
        t = self.store.tarea(tid) if tid else None
        if t:
            o, new = self.store.ot_from_task(t)
            QMessageBox.information(self, "OT", f"{'Se creó' if new else 'Ya existe'} la orden {o['numero']}.")


# =============================================================================== Ventana principal

NAV = [("panel", "◈  Panel"), (None, "GESTIÓN"), ("equipos", "▣  Equipos"), ("plan", "▦  Plan de mantenimiento"),
       ("ordenes", "✎  Órdenes de trabajo"), ("taller", "🛠  Taller inteligente"), (None, "CONFIABILIDAD"), ("rca", "⌬  Análisis RCA"), ("amef", "⚠  AMEF / FMEA"),
       (None, "INGENIERÍA"), ("calc", "⚙  Calculadoras"), ("materiales", "⬡  Materiales"), ("libtec", "📚  Biblioteca técnica"), ("normas", "✔  Normas ISO"),
       ("biblioteca", "📘  Guías de mantenimiento"),
       (None, "HERRAMIENTAS"), ("ia", "✦  Asistente IA"), ("ajustes", "⚙  Ajustes")]


class MainWindow(QMainWindow):
    def __init__(self, store, static, start_hidden=False):
        super().__init__()
        self.store = store
        self.setWindowTitle("MecaPro · Ingeniería mecánica y mantenimiento")
        self.setWindowIcon(QIcon(str(D.resource("assets", "icon.png"))))
        self.resize(1440, 900)
        self.setMinimumSize(1100, 700)
        self.outer = QStackedWidget()
        self.outer.setObjectName("root")
        self.setCentralWidget(self.outer)
        self.lock = LockScreen(store, self.unlock)
        self.outer.addWidget(self.lock)
        app = QWidget()
        h = QHBoxLayout(app)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(250)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 18, 14, 14)
        sl.setSpacing(3)
        brand = QHBoxLayout()
        brand.addWidget(T.GearLogo(38, 12, 0.5))
        bv = QVBoxLayout()
        bv.setSpacing(0)
        bv.addWidget(T.label("MecaPro", "h2"))
        bv.addWidget(T.label("Edición PC", "muted"))
        brand.addLayout(bv, 1)
        sl.addLayout(brand)
        sl.addSpacing(14)
        self.pages = QStackedWidget()
        self.nav = {}
        self.page_ix = {}
        materials, articles = static["materials"], static["articles"]
        self.dash = Dashboard(store, self.go)
        self.calc = CalculatorsPage(store, materials)
        self.ordenes = OrdenesPage(store)
        self.settings_page = SettingsPage(store)
        self.assistant = AssistantPage(store)
        self.libtec = TechLibraryPage(store)
        self.taller = FieldPage(store)
        builders = {"panel": self.dash, "equipos": EquiposPage(store), "plan": PlanPage(store), "ordenes": self.ordenes,
                    "rca": RCAPage(store), "amef": AMEFPage(store), "calc": self.calc, "materiales": MaterialsPage(store, materials),
                    "biblioteca": LibraryPage(store, articles), "ia": self.assistant, "ajustes": self.settings_page,
                    "libtec": self.libtec, "normas": StandardsPage(store), "taller": self.taller}
        self.libtec.bearings.calc_life.connect(lambda b: self.go("calc", ("rodamientos", b)))
        self.settings_page.changed.connect(self.assistant.render)
        for key, text in NAV:
            if key is None:
                sl.addSpacing(8)
                lb = T.label(text, "muted")
                lb.setStyleSheet(f"color: #56658F; font-size: 8pt; font-weight: 700; letter-spacing: 1.5px; padding-left: 10px;")
                sl.addWidget(lb)
                continue
            b = QPushButton(text)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.go(k))
            sl.addWidget(b)
            self.nav[key] = b
            self.page_ix[key] = self.pages.addWidget(builders[key])
        sl.addStretch(1)
        self.badge = T.label("", "muted", True)
        sl.addWidget(self.badge)
        sl.addWidget(T.button("🔒  Bloquear", None, self.lock_now))
        h.addWidget(side)
        h.addWidget(self.pages, 1)
        self.outer.addWidget(app)
        self.app_w = app
        self.go("panel")
        self.setup_tray(start_hidden)
        QShortcut(QKeySequence("Ctrl+L"), self, self.lock_now)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_alerts)
        self.timer.start(30 * 60 * 1000)
        self.notified = set()
        store.on_change(self.update_badge)

    def go(self, key, arg=None):
        for k, b in self.nav.items():
            b.setChecked(k == key)
        w = self.pages.widget(self.page_ix[key])
        self.pages.setCurrentIndex(self.page_ix[key])
        T.fade_in(w, 260)
        if key == "panel":
            self.dash.refresh()
        if key == "calc" and arg:
            if isinstance(arg, tuple):
                self.calc.open_by_id(arg[0], arg[1])
            else:
                self.calc.open_by_id(arg)
        if key == "taller" and arg:
            self.taller.open_tab(arg)
        if key == "ordenes" and arg == "new":
            self.ordenes.new()

    def unlock(self):
        self.outer.setCurrentWidget(self.app_w)
        self.lock.pw.clear()
        T.fade_in(self.app_w, 450)
        self.dash.refresh()
        self.update_badge()
        QTimer.singleShot(1200, self.check_alerts)

    def lock_now(self):
        self.outer.setCurrentWidget(self.lock)
        self.lock.pw.setFocus()

    def update_badge(self):
        s = self.store.stats()
        self.badge.setText(f"<span style='color:{T.RED}'>● {s['vencidas']} vencidas</span> &nbsp; "
                           f"<span style='color:{T.AMBER}'>● {s['proximas']} próximas</span><br>"
                           f"<span style='color:{T.ACCENT}'>● {s['ot_abiertas']} OT abiertas</span>")
        if hasattr(self, "tray"):
            self.tray.setToolTip(f"MecaPro · {s['vencidas']} vencidas, {s['proximas']} próximas")

    # ----------------------------------------------------------------- bandeja y alertas
    def setup_tray(self, start_hidden):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        m = QMenu()
        a1 = QAction("Abrir MecaPro", self)
        a1.triggered.connect(self.show_normal)
        a2 = QAction("Revisar alertas ahora", self)
        a2.triggered.connect(lambda: self.check_alerts(force=True))
        a3 = QAction("Salir", self)
        a3.triggered.connect(self.quit)
        for a in (a1, a2, a3):
            m.addAction(a)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(lambda r: r == QSystemTrayIcon.Trigger and self.show_normal())
        self.tray.messageClicked.connect(self.show_normal)
        self.tray.show()
        self._quitting = False

    def show_normal(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit(self):
        self._quitting = True
        QApplication.quit()

    def closeEvent(self, e):
        if hasattr(self, "tray") and not getattr(self, "_quitting", False):
            e.ignore()
            self.hide()
            if not getattr(self, "_told", False):
                self.tray.showMessage("MecaPro sigue activo", "Seguiré vigilando tu plan de mantenimiento desde la bandeja.",
                                      QSystemTrayIcon.Information, 4000)
                self._told = True
        else:
            e.accept()

    def check_alerts(self, force=False):
        s = self.store.settings
        created = self.store.auto_generate_ots() if s.get("auto_ot", True) else []
        al = self.store.alerts()
        key = (D.today().isoformat(), len(al), len(created))
        if not hasattr(self, "tray") or not s.get("notificar", True):
            return
        if not force and (key in self.notified or (not al and not created)):
            return
        self.notified.add(key)
        venc = len([a for a in al if a[1] == "Vencida"])
        if not al:
            self.tray.showMessage("MecaPro", "Todo el plan de mantenimiento está al día. ✅", QSystemTrayIcon.Information, 5000)
            return
        first = al[0][0]
        msg = f"{venc} vencidas · {len(al) - venc} próximas\nPrimera: {self.store.equipo_label(first['equipo_id'])} – {first['descripcion']}"
        if created:
            msg += f"\nSe generaron {len(created)} órdenes de trabajo."
        self.tray.showMessage("Mantenimiento pendiente", msg,
                              QSystemTrayIcon.Warning if venc else QSystemTrayIcon.Information, 8000)


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MecaPro.PC.1")
        except (AttributeError, OSError):
            pass
    app = QApplication(sys.argv)
    app.setApplicationName("MecaPro")
    app.setStyle("Fusion")
    QLocale.setDefault(QLocale(QLocale.Spanish, QLocale.Colombia))
    app.setStyleSheet(T.QSS)
    app.setQuitOnLastWindowClosed(False)
    store = D.Store()
    static = D.load_static()
    hidden = "--bandeja" in sys.argv
    w = MainWindow(store, static, hidden)
    if not hidden:
        w.show()
    if "--autotest" in sys.argv:
        QTimer.singleShot(1500, app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
