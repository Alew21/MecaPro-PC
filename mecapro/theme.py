"""Tema oscuro de MecaPro (misma paleta que la app de iPhone) y componentes visuales reutilizables."""
from __future__ import annotations

import math

from PySide6.QtCore import (QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt, QTimer, Property, Signal)
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QHBoxLayout, QLabel,
                               QPushButton, QSizePolicy, QVBoxLayout, QWidget)

BG = "#080B17"
BG2 = "#0C1226"
CARD = "#111A33"
CARD2 = "#162244"
LINE = "#22315A"
TEXT = "#EAF1FF"
MUTED = "#8B9BC4"
ACCENT = "#33D6F5"
ACCENT2 = "#5C85FF"
GREEN = "#3DDC97"
AMBER = "#FFB547"
CORAL = "#FF7A59"
RED = "#FF4D6A"
VIOLET = "#A479FF"
PINK = "#FF6FB5"
PALETTE = [ACCENT, ACCENT2, GREEN, AMBER, VIOLET, CORAL, PINK, RED]

QSS = f"""
* {{ font-family: 'Segoe UI', 'Inter', 'Noto Sans', sans-serif; font-size: 10.5pt; color: {TEXT}; }}
QMainWindow, #root {{ background: {BG}; }}
QWidget#page {{ background: transparent; }}
QToolTip {{ background: {CARD2}; color: {TEXT}; border: 1px solid {LINE}; padding: 6px; border-radius: 6px; }}
QLabel#h1 {{ font-size: 21pt; font-weight: 700; }}
QLabel#h2 {{ font-size: 13.5pt; font-weight: 650; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#kicker {{ color: {ACCENT}; font-size: 9pt; font-weight: 700; letter-spacing: 2px; }}
QFrame#card {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 16px; }}
QFrame#sidebar {{ background: {BG2}; border-right: 1px solid {LINE}; }}
QPushButton {{ background: {CARD2}; border: 1px solid {LINE}; border-radius: 10px; padding: 8px 16px; font-weight: 600; }}
QPushButton:hover {{ border-color: {ACCENT}; background: #1B2A52; }}
QPushButton:pressed {{ background: #0F1A36; }}
QPushButton:disabled {{ color: #556189; border-color: #1A2545; }}
QPushButton#primary {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 {ACCENT}, stop:1 {ACCENT2});
    color: #04101F; border: none; }}
QPushButton#primary:hover {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #5BE3FA, stop:1 #7C9DFF); }}
QPushButton#danger {{ background: #3A1424; border-color: #6B2340; color: #FFB3C1; }}
QPushButton#nav {{ background: transparent; border: none; border-radius: 10px; text-align: left; padding: 9px 14px;
    color: {MUTED}; font-weight: 600; }}
QPushButton#nav:hover {{ background: #142045; color: {TEXT}; }}
QPushButton#nav:checked {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #173A63, stop:1 #101B38);
    color: {TEXT}; border-left: 3px solid {ACCENT}; }}
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit {{
    background: #0A1124; border: 1px solid {LINE}; border-radius: 9px; padding: 6px 9px; selection-background-color: {ACCENT2}; }}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QDateEdit:focus {{
    border-color: {ACCENT}; }}
QComboBox::drop-down, QDateEdit::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{ background: {CARD2}; border: 1px solid {LINE}; selection-background-color: #1F3466; outline: 0; }}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0; border: none; }}
QTableWidget, QTableView, QTreeWidget, QListWidget {{ background: #0A1124; alternate-background-color: #0D1530;
    border: 1px solid {LINE}; border-radius: 12px; gridline-color: #18244A; outline: 0; }}
QTableWidget::item, QTreeWidget::item, QListWidget::item {{ padding: 5px; }}
QTableWidget::item:selected, QTreeWidget::item:selected, QListWidget::item:selected {{ background: #1C3260; }}
QHeaderView::section {{ background: {CARD2}; color: {MUTED}; border: none; border-bottom: 1px solid {LINE};
    padding: 7px; font-weight: 700; }}
QTableCornerButton::section {{ background: {CARD2}; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #263764; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #33508F; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #263764; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QTabWidget::pane {{ border: 1px solid {LINE}; border-radius: 12px; top: -1px; background: {CARD}; }}
QTabBar::tab {{ background: transparent; color: {MUTED}; padding: 8px 16px; margin-right: 4px; border-radius: 8px; font-weight: 600; }}
QTabBar::tab:selected {{ background: {CARD2}; color: {TEXT}; }}
QTabBar::tab:hover {{ color: {TEXT}; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 5px; border: 1px solid {LINE}; background: #0A1124; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; }}
QCalendarWidget QWidget {{ alternate-background-color: #0D1530; }}
QCalendarWidget QAbstractItemView {{ background: #0A1124; selection-background-color: {ACCENT2}; border-radius: 10px; }}
QCalendarWidget QToolButton {{ background: transparent; color: {TEXT}; font-weight: 700; padding: 6px; border-radius: 6px; }}
QCalendarWidget QToolButton:hover {{ background: {CARD2}; }}
QCalendarWidget #qt_calendar_navigationbar {{ background: {CARD2}; border-radius: 10px; }}
QMenu {{ background: {CARD2}; border: 1px solid {LINE}; padding: 6px; border-radius: 8px; }}
QMenu::item {{ padding: 6px 20px; border-radius: 6px; }}
QMenu::item:selected {{ background: #1F3466; }}
QMessageBox, QDialog {{ background: {BG2}; }}
QSplitter::handle {{ background: {LINE}; }}
QProgressBar {{ background: #0A1124; border: 1px solid {LINE}; border-radius: 6px; height: 10px; text-align: center; }}
QProgressBar::chunk {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {ACCENT}, stop:1 {ACCENT2}); border-radius: 5px; }}
"""


def shadow(w, color=ACCENT, blur=32, alpha=60):
    eff = QGraphicsDropShadowEffect(w)
    c = QColor(color)
    c.setAlpha(alpha)
    eff.setColor(c)
    eff.setBlurRadius(blur)
    eff.setOffset(0, 6)
    w.setGraphicsEffect(eff)
    return eff


def label(text, kind=None, wrap=False):
    lb = QLabel(text)
    if kind:
        lb.setObjectName(kind)
    lb.setWordWrap(wrap)
    return lb


def button(text, kind=None, slot=None, tip=None):
    b = QPushButton(text)
    if kind:
        b.setObjectName(kind)
    b.setCursor(Qt.PointingHandCursor)
    if slot:
        b.clicked.connect(slot)
    if tip:
        b.setToolTip(tip)
    return b


class Card(QFrame):
    def __init__(self, title=None, subtitle=None, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(18, 16, 18, 16)
        self.lay.setSpacing(10)
        if title:
            self.lay.addWidget(label(title, "h2"))
        if subtitle:
            self.lay.addWidget(label(subtitle, "muted", True))

    def add(self, w, stretch=0):
        if isinstance(w, QWidget):
            self.lay.addWidget(w, stretch)
        else:
            self.lay.addLayout(w, stretch)
        return w


def fade_in(w, ms=380, delay=0):
    eff = QGraphicsOpacityEffect(w)
    eff.setOpacity(0)
    w.setGraphicsEffect(eff)
    anim = QPropertyAnimation(eff, b"opacity", w)
    anim.setDuration(ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.OutCubic)
    anim.finished.connect(lambda: w.setGraphicsEffect(None))
    QTimer.singleShot(delay, anim.start)
    w._fade = anim


class StatTile(QFrame):
    """Tarjeta de indicador con número animado y barra de color."""

    def __init__(self, title, color=ACCENT, suffix="", decimals=0, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.color, self.suffix, self.decimals = QColor(color), suffix, decimals
        self._shown = 0.0
        self.target = 0.0
        self.text_override = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        self.t = label(title.upper(), "muted")
        f = self.t.font()
        f.setPointSizeF(8.5)
        f.setBold(True)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
        self.t.setFont(f)
        self.v = QLabel("0")
        self.v.setStyleSheet(f"font-size: 24pt; font-weight: 750; color: {color};")
        self.sub = label("", "muted")
        lay.addWidget(self.t)
        lay.addWidget(self.v)
        lay.addWidget(self.sub)
        self.setMinimumHeight(118)
        self.anim = QPropertyAnimation(self, b"shown", self)
        self.anim.setDuration(900)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_shown(self):
        return self._shown

    def set_shown(self, v):
        self._shown = v
        if self.text_override is None:
            self.v.setText(f"{v:,.{self.decimals}f}{self.suffix}".replace(",", " "))

    shown = Property(float, get_shown, set_shown)

    def set_value(self, value, sub="", text=None):
        self.sub.setText(sub)
        self.text_override = text
        if text is not None:
            self.v.setText(text)
            return
        self.anim.stop()
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(float(value))
        self.anim.start()

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        g = QLinearGradient(0, 0, self.width(), 0)
        c1 = QColor(self.color)
        c2 = QColor(self.color)
        c2.setAlpha(0)
        g.setColorAt(0, c1)
        g.setColorAt(1, c2)
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawRoundedRect(QRectF(16, 3, self.width() * 0.55, 3), 1.5, 1.5)


class Ring(QWidget):
    """Anillo de progreso animado (factor de seguridad, cumplimiento, OEE…)."""

    def __init__(self, size=120, color=ACCENT, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.color = QColor(color)
        self._v = 0.0
        self.caption = ""
        self.center = ""
        self.anim = QPropertyAnimation(self, b"val", self)
        self.anim.setDuration(1000)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_v(self):
        return self._v

    def set_v(self, v):
        self._v = v
        self.update()

    val = Property(float, get_v, set_v)

    def set_fraction(self, f, center="", caption="", color=None):
        if color:
            self.color = QColor(color)
        self.center, self.caption = center, caption
        self.anim.stop()
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(max(0.0, min(float(f), 1.0)))
        self.anim.start()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(10, 10, self.width() - 20, self.height() - 20)
        p.setPen(QPen(QColor(LINE), 10, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(r, 0, 360 * 16)
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0, self.color.lighter(130))
        g.setColorAt(1, self.color)
        pen = QPen(g, 10, Qt.SolidLine, Qt.RoundCap)
        p.setPen(pen)
        p.drawArc(r, 90 * 16, int(-360 * 16 * self._v))
        p.setPen(QColor(TEXT))
        f = p.font()
        f.setPointSizeF(15)
        f.setBold(True)
        p.setFont(f)
        p.drawText(self.rect().adjusted(0, -10, 0, -10), Qt.AlignCenter, self.center)
        f.setPointSizeF(8)
        f.setBold(False)
        p.setFont(f)
        p.setPen(QColor(MUTED))
        p.drawText(self.rect().adjusted(0, 26, 0, 26), Qt.AlignCenter, self.caption)


class GearLogo(QWidget):
    """Engrane animado que gira (logo de la barra lateral y la pantalla de bloqueo)."""

    def __init__(self, size=44, teeth=12, speed=0.6, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.teeth, self.speed, self.angle = teeth, speed, 0.0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    def _tick(self):
        self.angle = (self.angle + self.speed) % 360
        self.update()

    @staticmethod
    def gear_path(cx, cy, r_out, r_in, teeth, hole):
        path = QPainterPath()
        pts = []
        for i in range(teeth):
            base = 2 * math.pi * i / teeth
            step = 2 * math.pi / teeth
            for frac, rad in ((0, r_in), (0.09, r_out), (0.41, r_out), (0.54, r_in)):
                a = base + frac * step
                pts.append(QPointF(cx + rad * math.cos(a), cy + rad * math.sin(a)))
        path.moveTo(pts[0])
        for pt in pts[1:]:
            path.lineTo(pt)
        path.closeSubpath()
        path.addEllipse(QPointF(cx, cy), hole, hole)
        path.setFillRule(Qt.OddEvenFill)
        return path

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = self.width()
        p.translate(s / 2, s / 2)
        p.rotate(self.angle)
        g = QLinearGradient(-s / 2, -s / 2, s / 2, s / 2)
        g.setColorAt(0, QColor(ACCENT))
        g.setColorAt(1, QColor(ACCENT2))
        p.setBrush(g)
        p.setPen(Qt.NoPen)
        p.drawPath(self.gear_path(0, 0, s * 0.48, s * 0.38, self.teeth, s * 0.14))


class GlowBackground(QWidget):
    """Fondo con resplandores suaves que se desplazan lentamente."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.t = 0.0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(40)

    def _tick(self):
        self.t += 0.01
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(BG))
        w, h = self.width(), self.height()
        for (cx, cy, rad, col, ph) in ((0.85, 0.1, 0.55, ACCENT, 0), (0.1, 0.9, 0.6, ACCENT2, 2), (0.5, 0.5, 0.4, VIOLET, 4)):
            x = w * (cx + 0.05 * math.sin(self.t + ph))
            y = h * (cy + 0.05 * math.cos(self.t * 0.8 + ph))
            g = QRadialGradient(QPointF(x, y), max(w, h) * rad)
            c = QColor(col)
            c.setAlpha(34)
            g.setColorAt(0, c)
            c.setAlpha(0)
            g.setColorAt(1, c)
            p.fillRect(self.rect(), g)


class Badge(QLabel):
    COLORS = {"Vencida": RED, "Próxima": AMBER, "Al día": GREEN, "Abierta": ACCENT, "En proceso": ACCENT2,
              "En espera de repuestos": AMBER, "Cerrada": GREEN, "Cancelada": MUTED, "Emergencia": RED, "Alta": CORAL,
              "Media": AMBER, "Baja": GREEN}

    def __init__(self, text, color=None, parent=None):
        super().__init__(text, parent)
        c = QColor(color or self.COLORS.get(text, ACCENT))
        self.setStyleSheet(f"background: rgba({c.red()},{c.green()},{c.blue()},40); color: {c.name()};"
                           f"border: 1px solid rgba({c.red()},{c.green()},{c.blue()},110); border-radius: 9px;"
                           "padding: 2px 9px; font-weight: 700; font-size: 9pt;")
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)


def hrow(*widgets, spacing=10, stretch_last=False):
    lay = QHBoxLayout()
    lay.setSpacing(spacing)
    lay.setContentsMargins(0, 0, 0, 0)
    for w in widgets:
        if w is None:
            lay.addStretch(1)
        elif isinstance(w, QWidget):
            lay.addWidget(w)
        else:
            lay.addLayout(w)
    if stretch_last:
        lay.addStretch(1)
    return lay


class ClickableCard(QFrame):
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setCursor(Qt.PointingHandCursor)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(e)

    def enterEvent(self, e):
        self.setStyleSheet(f"QFrame#card {{ border-color: {ACCENT}; background: {CARD2}; }}")
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.setStyleSheet("")
        super().leaveEvent(e)
