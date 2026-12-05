"""Dibujos animados de la biblioteca técnica y las herramientas de taller (QPainter)."""
from __future__ import annotations

import math
import random
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF,
                           QRadialGradient)
from PySide6.QtWidgets import QSizePolicy, QWidget

from . import catalog as K
from . import theme as T

STEEL_L, STEEL_M, STEEL_D = QColor(204, 217, 237), QColor(140, 158, 189), QColor(77, 92, 122)
ELEMENT = QColor(237, 242, 255)


def steel(rect: QRectF):
    g = QLinearGradient(rect.topLeft(), rect.bottomRight())
    g.setColorAt(0, STEEL_L)
    g.setColorAt(0.5, STEEL_M)
    g.setColorAt(1, STEEL_D)
    return QBrush(g)


def ball_brush(cx, cy, r):
    g = QRadialGradient(QPointF(cx - r * .35, cy - r * .35), r * 1.4)
    g.setColorAt(0, ELEMENT)
    g.setColorAt(.6, STEEL_M)
    g.setColorAt(1, STEEL_D)
    return QBrush(g)


def poly(pts):
    return QPolygonF([QPointF(x, y) for x, y in pts])


def text(p, x, y, s, color=T.ACCENT, size=8.5, bold=True):
    f = p.font()
    f.setPointSizeF(size)
    f.setBold(bold)
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(QRectF(x - 90, y - 10, 180, 20), Qt.AlignCenter, s)


class Animated(QWidget):
    def __init__(self, fps=40, parent=None):
        super().__init__(parent)
        self.t0 = time.perf_counter()
        self.playing = True
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(int(1000 / fps))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    @property
    def t(self):
        return time.perf_counter() - self.t0 if self.playing else 0

    def set_playing(self, on):
        self.playing = on
        if on:
            self.t0 = time.perf_counter()
            self.timer.start()
        else:
            self.timer.stop()
        self.update()

    def hideEvent(self, e):
        self.timer.stop()
        super().hideEvent(e)

    def showEvent(self, e):
        if self.playing:
            self.timer.start()
        super().showEvent(e)

    def painter(self):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        return p


# ----------------------------------------------------------------------------- Rodamientos

class BearingFront(Animated):
    def __init__(self, bearing=None, animated=True, parent=None):
        super().__init__(40, parent)
        self.b = bearing
        self.setMinimumSize(120, 120)
        if not animated:
            self.set_playing(False)

    def set_bearing(self, b):
        self.b = b
        self.update()

    def paintEvent(self, e):
        if not self.b:
            return
        b = self.b
        p = self.painter()
        side = min(self.width(), self.height())
        s = side / (b.D * 1.12)
        cx, cy = self.width() / 2, self.height() / 2
        th = self.t * 1.2
        cage = th * b.defects()["ftf"]
        dw, dm = b.dw, b.dm

        def circ(r):
            return QRectF(cx - r * s, cy - r * s, 2 * r * s, 2 * r * s)

        halo = QRadialGradient(QPointF(cx, cy), b.D / 2 * 1.1 * s)
        c = QColor(T.ACCENT)
        c.setAlpha(45)
        halo.setColorAt(0, c)
        c.setAlpha(0)
        halo.setColorAt(1, c)
        p.setPen(Qt.NoPen)
        p.setBrush(halo)
        p.drawEllipse(circ(b.D / 2 * 1.06))
        thrust = b.family == "thrust"
        hk = b.designation.startswith("HK")
        outer_in = b.d / 2 * 1.02 if thrust else dm / 2 + dw * .32
        inner_out = b.d / 2 * 1.02 if thrust else dm / 2 - dw * .32
        ring = QPainterPath()
        ring.addEllipse(circ(b.D / 2))
        ring.addEllipse(circ(outer_in))
        ring.setFillRule(Qt.OddEvenFill)
        p.setBrush(steel(circ(b.D / 2)))
        p.setPen(QPen(QColor(255, 255, 255, 120), 1))
        p.drawPath(ring)
        if not thrust:
            ac = QColor(T.AMBER)
            ac.setAlpha(140)
            p.setPen(QPen(ac, max(1.5, dw * s * .28)))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(circ(dm / 2))
        n = b.z
        rad = dw / 2 * (0.98 if b.f["ball"] else 0.92) * s
        p.setPen(QPen(STEEL_D, 0.8))
        for k in range(n):
            a = cage + 2 * math.pi * k / n
            ex, ey = cx + dm / 2 * s * math.cos(a), cy + dm / 2 * s * math.sin(a)
            p.setBrush(ball_brush(ex, ey, rad))
            p.drawEllipse(QPointF(ex, ey), rad, rad)
            if not b.f["ball"]:
                spin = -th * dm / dw
                p.drawLine(QPointF(ex, ey), QPointF(ex + rad * .75 * math.cos(spin), ey + rad * .75 * math.sin(spin)))
        if not hk and inner_out > b.d / 2:
            ring2 = QPainterPath()
            ring2.addEllipse(circ(inner_out))
            ring2.addEllipse(circ(b.d / 2))
            ring2.setFillRule(Qt.OddEvenFill)
            p.setBrush(steel(circ(b.D / 2)))
            p.setPen(QPen(QColor(255, 255, 255, 120), 1))
            p.drawPath(ring2)
            p.setPen(QPen(QColor(T.ACCENT), 2.5))
            rm = (b.d / 2 + inner_out) / 2
            p.drawLine(QPointF(cx + b.d / 2 * s * math.cos(th), cy + b.d / 2 * s * math.sin(th)),
                       QPointF(cx + rm * 1.05 * s * math.cos(th), cy + rm * 1.05 * s * math.sin(th)))
        pen = QPen(QColor(T.ACCENT), 1, Qt.DashLine)
        p.setPen(pen)
        p.setBrush(QColor(255, 255, 255, 12))
        p.drawEllipse(circ(b.d / 2 * .985))


class BearingSection(QWidget):
    """Sección transversal con cotas d, D y B."""

    def __init__(self, bearing=None, parent=None):
        super().__init__(parent)
        self.b = bearing
        self.variant = 0
        self.setMinimumSize(200, 200)

    def set_bearing(self, b, variant=0):
        self.b, self.variant = b, variant
        self.update()

    def paintEvent(self, e):
        if not self.b:
            return
        b = self.b
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        mx, my = 60, 26
        s = min((self.width() - 2 * mx) / b.B, (self.height() - 2 * my) / b.D)
        x0 = self.width() / 2 - b.B * s / 2
        ya = self.height() / 2

        def P(x, y, m):
            return (x0 + x * s, ya + y * s if m else ya - y * s)

        def fill_ring(pts, m):
            pg = poly([P(x, y, m) for x, y in pts])
            path = QPainterPath()
            path.addPolygon(pg)
            path.closeSubpath()
            p.setBrush(steel(path.boundingRect()))
            p.setPen(QPen(QColor(255, 255, 255, 170), 1))
            p.drawPath(path)
            p.save()
            p.setClipPath(path)
            p.setPen(QPen(QColor(0, 0, 0, 80), .8))
            r = path.boundingRect()
            x = r.left() - r.height()
            while x < r.right():
                p.drawLine(QPointF(x, r.bottom()), QPointF(x + r.height(), r.top()))
                x += 6
            p.restore()

        def element(path_or_pts, m, circle=None):
            if circle:
                cxp, cyp = P(circle[0], circle[1], m)
                r = circle[2] * s
                p.setBrush(ball_brush(cxp, cyp, r))
                p.setPen(QPen(QColor(255, 255, 255, 200), 1))
                p.drawEllipse(QPointF(cxp, cyp), r, r)
            else:
                pg = poly([P(x, y, m) for x, y in path_or_pts])
                br = pg.boundingRect()
                p.setBrush(ball_brush(br.center().x(), br.center().y(), max(br.width(), br.height()) / 2))
                p.setPen(QPen(QColor(255, 255, 255, 200), 1))
                p.drawPolygon(pg)

        def arc(cx, cy, r, a1, a2, n=18):
            return [(cx + r * math.cos(a1 + (a2 - a1) * i / n), cy + r * math.sin(a1 + (a2 - a1) * i / n)) for i in range(n + 1)]

        d, D, B, dm, dw = b.d, b.D, b.B, b.dm, b.dw
        cy, cx = dm / 2, B / 2
        p.setPen(QPen(QColor(T.ACCENT), 1, Qt.DashDotLine))
        p.drawLine(QPointF(x0 - 24, ya), QPointF(x0 + B * s + 24, ya))
        for m in (False, True):
            fam = b.family
            if fam in ("deepGroove", "angular", "insert"):
                wide = fam == "insert"
                ob0, ob1 = (B * .2, B * .8) if wide else (0, B)
                ro, ri, rg = cy + dw * .3, cy - dw * .3, dw / 2 * 1.04
                dx = math.sqrt(max(rg * rg - (ro - cy) ** 2, 0))
                a1 = math.atan2(ro - cy, dx)
                outer = [(ob0, D / 2), (ob1, D / 2), (ob1, cy + dw * .08 if fam == "angular" else ro)] + arc(cx, cy, rg, a1, math.pi - a1) + [(ob0, ro)]
                fill_ring(outer, m)
                b1 = math.atan2(ri - cy, dx)
                inner = [(0, d / 2), (B, d / 2), (B, ri)] + arc(cx, cy, rg, b1, -math.pi - b1) + [(0, cy - dw * .08 if fam == "angular" else ri)]
                fill_ring(inner, m)
                element(None, m, (cx, cy, dw / 2))
                if fam == "deepGroove" and self.variant in (1, 2):
                    col = STEEL_M if self.variant == 1 else QColor(217, 64, 77)
                    for xs in (B * .06, B * .94):
                        t = B * .05
                        p.setBrush(col)
                        p.setPen(Qt.NoPen)
                        p.drawPolygon(poly([P(xs - t, ri + dw * .05, m), P(xs + t, ri + dw * .05, m), P(xs + t, ro + dw * .1, m), P(xs - t, ro + dw * .1, m)]))
                if fam == "angular":
                    a = math.radians(40)
                    p.setPen(QPen(QColor(T.CORAL), 1.2, Qt.DashLine))
                    p.drawLine(QPointF(*P(cx - dw * .9 * math.sin(a), cy - dw * .9 * math.cos(a), m)),
                               QPointF(*P(cx + dw * .9 * math.sin(a), cy + dw * .9 * math.cos(a), m)))
            elif fam == "selfAligning":
                rs = math.sqrt((B * .22) ** 2 + (cy + dw / 2) ** 2)
                st = math.atan2(cy + dw * .75, B * .5)
                fill_ring([(0, D / 2), (B, D / 2)] + arc(cx, 0, rs, st, math.pi - st), m)
                ri = cy - dw * .3
                inner = [(0, d / 2), (B, d / 2), (B, ri)]
                for bx in (B * .72, B * .28):
                    rg = dw / 2 * 1.04
                    dx = math.sqrt(max(rg * rg - (ri - cy) ** 2, 0))
                    b1 = math.atan2(ri - cy, dx)
                    inner += arc(bx, cy, rg, b1, -math.pi - b1, 10)
                fill_ring(inner + [(0, ri)], m)
                for bx in (B * .28, B * .72):
                    element(None, m, (bx, cy, dw / 2))
            elif fam == "cylindrical":
                L = b.length
                top, bot, xa, xb = cy + dw / 2, cy - dw / 2, cx - b.length / 2, cx + b.length / 2
                v = self.variant
                outer = [(0, D / 2), (B, D / 2)]
                outer += ([(B, cy + dw * .15), (xb + B * .02, cy + dw * .15), (xb + B * .02, top), (xa - B * .02, top), (xa - B * .02, cy + dw * .15), (0, cy + dw * .15)]
                          if v != 3 else [(B, top), (0, top)])
                fill_ring(outer, m)
                inner = [(0, d / 2), (B, d / 2)]
                inner += [(B, cy - dw * .15), (xb + B * .02, cy - dw * .15), (xb + B * .02, bot)] if v in (2, 3) else [(B, bot)]
                inner += [(xa - B * .02, bot), (xa - B * .02, cy - dw * .15), (0, cy - dw * .15)] if v in (1, 2, 3) else [(0, bot)]
                fill_ring(inner, m)
                element([(xa, bot), (xb, bot), (xb, top), (xa, top)], m)
                _ = L
            elif fam == "spherical":
                rs = math.sqrt((B * .25) ** 2 + (cy + dw / 2) ** 2)
                st = math.atan2(cy + dw * .8, B * .5)
                fill_ring([(0, D / 2), (B, D / 2)] + arc(cx, 0, rs, st, math.pi - st), m)
                rl = cy - dw * .62
                fill_ring([(0, d / 2), (B, d / 2), (B, rl + dw * .05), (B * .53, cy - dw * .45), (B * .53, cy - dw * .25), (B * .47, cy - dw * .25),
                           (B * .47, cy - dw * .45), (0, rl + dw * .05)], m)
                for side in (-1, 1):
                    ang = math.radians(10 * side)
                    rcx, L = cx + side * B * .24, b.length * 1.25
                    half = L / 2
                    pts = [(-half + L * i / 12, dw / 2 * (1 - .18 * ((-half + L * i / 12) / half) ** 2)) for i in range(13)]
                    pts += [(u, -v) for u, v in reversed(pts)]
                    element([(rcx + u * math.cos(ang) - v * math.sin(ang), cy + u * math.sin(ang) + v * math.cos(ang)) for u, v in pts], m)
            elif fam == "tapered":
                ca, cb, na, nb = cy + dw * .22, cy + dw * .78, cy - dw * .68, cy - dw * .12
                fill_ring([(B * .1, D / 2), (B, D / 2), (B, cb), (B * .1, ca)], m)
                fill_ring([(0, d / 2), (B * .92, d / 2), (B * .92, nb), (B * .86, nb), (B * .86, nb + dw * .12), (B * .8, nb + dw * .12), (B * .8, nb), (0, na)], m)
                lerp = lambda a, c, t: a + (c - a) * t  # noqa: E731
                element([(B * .16, lerp(na, nb, .16) + dw * .02), (B * .78, lerp(na, nb, .78) + dw * .02),
                         (B * .78, lerp(ca, cb, .78) - dw * .02), (B * .16, lerp(ca, cb, .16) - dw * .02)], m)
            elif fam == "thrust":
                H = B
                fill_ring([(0, d / 2), (H * .36, d / 2), (H * .36, cy + dw * .75), (0, cy + dw * .75)], m)
                fill_ring([(H * .64, cy - dw * .75), (H, cy - dw * .75), (H, D / 2), (H * .64, D / 2)], m)
                element(None, m, (H / 2, cy, min(dw / 2, H * .42)))
            else:  # agujas
                L = b.length
                top, bot, xa, xb = cy + dw / 2, cy - dw / 2, cx - L / 2, cx + L / 2
                if b.designation.startswith("HK"):
                    fill_ring([(0, D / 2), (B, D / 2), (B, top - dw * .1), (B * .95, top - dw * .1), (B * .95, top), (B * .05, top), (B * .05, top - dw * .1), (0, top - dw * .1)], m)
                else:
                    fill_ring([(0, D / 2), (B, D / 2), (B, top - dw * .4), (xb + B * .02, top - dw * .4), (xb + B * .02, top), (xa - B * .02, top), (xa - B * .02, top - dw * .4), (0, top - dw * .4)], m)
                    fill_ring([(0, d / 2), (B, d / 2), (B, bot), (0, bot)], m)
                element([(xa, bot), (xb, bot), (xb, top), (xa, top)], m)
        # cotas
        p.setPen(QPen(QColor(T.ACCENT), 1))
        for x, r, lbl in ((x0 - 28, D / 2, f"D {D:g}"), (x0 + B * s + 28, d / 2, f"d {d:g}")):
            p.drawLine(QPointF(x, ya - r * s), QPointF(x, ya + r * s))
            text(p, x, ya - 10, lbl)
            p.setPen(QPen(QColor(T.ACCENT), 1))
        yb = ya - D / 2 * s - 12
        p.drawLine(QPointF(x0, yb), QPointF(x0 + B * s, yb))
        text(p, x0 + B * s / 2, yb - 10, f"B {B:g}")


# ----------------------------------------------------------------------------- Engranes

def gear_path(g: K.InvoluteGear, cx, cy, ang, scale, bore=True):
    path = QPainterPath()
    pts = g.outline()
    ca, sa = math.cos(ang), math.sin(ang)
    first = True
    for x, y in pts:
        xr, yr = x * ca - y * sa, x * sa + y * ca
        q = QPointF(cx + xr * scale, cy - yr * scale)
        if first:
            path.moveTo(q)
            first = False
        else:
            path.lineTo(q)
    path.closeSubpath()
    if g.internal:
        ro = (g.rf + 2.5 * g.m) * scale
        path.addEllipse(QPointF(cx, cy), ro, ro)
    elif bore:
        rb = max(g.rf * .32, g.m) * scale
        path.addEllipse(QPointF(cx, cy), rb, rb)
    path.setFillRule(Qt.OddEvenFill)
    return path


def draw_gear(p, g, cx, cy, ang, scale, c1, c2, circles=False):
    path = gear_path(g, cx, cy, ang, scale)
    r = path.boundingRect()
    grad = QLinearGradient(r.topLeft(), r.bottomRight())
    grad.setColorAt(0, QColor(c1))
    grad.setColorAt(1, QColor(c2))
    p.setBrush(QBrush(grad))
    p.setPen(QPen(QColor(255, 255, 255, 140), .8))
    p.drawPath(path)
    if circles:
        for rr, col in ((g.r, T.ACCENT), (g.rb, T.AMBER)):
            p.setPen(QPen(QColor(col), 1, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(cx, cy), rr * scale, rr * scale)
    if not g.internal:
        p.setPen(QPen(QColor(255, 255, 255, 180), 2))
        r1, r2 = max(g.rf * .32, g.m) * scale, g.rf * .8 * scale
        p.drawLine(QPointF(cx + r1 * math.cos(ang), cy - r1 * math.sin(ang)), QPointF(cx + r2 * math.cos(ang), cy - r2 * math.sin(ang)))


class GearMesh(Animated):
    def __init__(self, m=3, z1=18, z2=40, alpha=20, beta=0, circles=True, parent=None):
        super().__init__(40, parent)
        self.setMinimumHeight(220)
        self.set(m, z1, z2, alpha, beta, circles)

    def set(self, m, z1, z2, alpha=20, beta=0, circles=True):
        self.g1 = K.InvoluteGear(max(m, .1), max(int(z1), 6), alpha, beta)
        self.g2 = K.InvoluteGear(max(m, .1), max(int(z2), 6), alpha, beta)
        self.circles = circles
        self.update()

    def paintEvent(self, e):
        p = self.painter()
        g1, g2 = self.g1, self.g2
        a = g1.r + g2.r
        tw = g1.ra + a + g2.ra
        th = 2 * max(g1.ra, g2.ra)
        sc = min(self.width() / (tw * 1.06), self.height() / (th * 1.08))
        cy = self.height() / 2
        x1 = (self.width() - tw * sc) / 2 + g1.ra * sc
        x2 = x1 + a * sc
        t1 = self.t * .7 * 20 / g1.z
        t2 = math.pi - math.pi / g2.z - g1.z * t1 / g2.z
        draw_gear(p, g1, x1, cy, t1, sc, T.AMBER, T.CORAL, self.circles)
        draw_gear(p, g2, x2, cy, t2, sc, T.ACCENT, T.ACCENT2, self.circles)
        if self.circles:
            px = x1 + g1.r * sc
            L = 3.2 * g1.m * sc
            p.setPen(QPen(QColor(T.GREEN), 1.2))
            p.drawLine(QPointF(px - L * math.sin(g1.at), cy - L * math.cos(g1.at)), QPointF(px + L * math.sin(g1.at), cy + L * math.cos(g1.at)))


class Planetary(Animated):
    def __init__(self, m=2, zs=18, zp=18, n=3, parent=None):
        super().__init__(40, parent)
        self.m, self.zs, self.zp, self.n = m, zs, zp, n
        self.setMinimumHeight(240)

    def paintEvent(self, e):
        p = self.painter()
        zs, zp = self.zs, self.zp
        zr = zs + 2 * zp
        sun, pl, ring = K.InvoluteGear(self.m, zs), K.InvoluteGear(self.m, zp), K.InvoluteGear(self.m, zr, internal=True)
        outer = ring.rf + 2.5 * self.m
        sc = min(self.width(), self.height()) / (2 * outer * 1.04)
        cx, cy = self.width() / 2, self.height() / 2
        a = sun.r + pl.r
        ths = self.t * .6
        phic = ths * zs / (zs + zr)
        thp = lambda phi: phi + math.pi - (math.pi - zs * (phi - ths)) / zp  # noqa: E731
        th00 = math.pi - math.pi / zp
        thr = -(zp * (0 - th00)) / zr
        draw_gear(p, ring, cx, cy, thr, sc, STEEL_M, STEEL_D)
        p.setPen(QPen(QColor(T.GREEN), max(4, self.m * sc * 1.4), Qt.SolidLine, Qt.RoundCap))
        for k in range(self.n):
            phi = phic + 2 * math.pi * k / self.n
            p.drawLine(QPointF(cx, cy), QPointF(cx + a * sc * math.cos(phi), cy - a * sc * math.sin(phi)))
        for k in range(self.n):
            phi = phic + 2 * math.pi * k / self.n
            draw_gear(p, pl, cx + a * sc * math.cos(phi), cy - a * sc * math.sin(phi), thp(phi), sc, T.ACCENT, T.ACCENT2)
        draw_gear(p, sun, cx, cy, ths, sc, T.AMBER, T.CORAL)


class RackPinion(Animated):
    def __init__(self, m=3, z=16, parent=None):
        super().__init__(40, parent)
        self.m, self.z = m, z
        self.setMinimumHeight(220)

    def paintEvent(self, e):
        p = self.painter()
        g = K.InvoluteGear(self.m, self.z)
        sc = self.height() / (g.ra * 2 + 4 * self.m) * .95
        pcx, pcy = self.width() / 2, self.height() * .05 + g.ra * sc
        travel = math.sin(self.t * .5) * 2.2
        draw_gear(p, g, pcx, pcy, -travel + math.pi / 2, sc, T.AMBER, T.CORAL)
        yp = pcy + g.r * sc
        shift = travel * g.r * sc
        pitch = math.pi * self.m * sc
        ha, hf, ta = self.m * sc, 1.25 * self.m * sc, math.tan(math.radians(20))
        base = yp + hf + 2.2 * self.m * sc
        x = pcx + shift - pitch * (int(self.width() / pitch) + 2)
        pts = [(x, base)]
        while x < self.width() + pitch:
            xc = x + pitch / 2
            pts += [(xc - (pitch / 4 + hf * ta), yp + hf), (xc - (pitch / 4 - ha * ta), yp - ha), (xc + (pitch / 4 - ha * ta), yp - ha), (xc + (pitch / 4 + hf * ta), yp + hf)]
            x += pitch
        pts.append((x, base))
        grad = QLinearGradient(0, yp - ha, 0, base)
        grad.setColorAt(0, QColor(T.ACCENT))
        grad.setColorAt(1, QColor(T.ACCENT2))
        p.setBrush(QBrush(grad))
        p.setPen(QPen(QColor(255, 255, 255, 120), .8))
        p.drawPolygon(poly(pts))


class HelicalSide(Animated):
    def __init__(self, beta=20, herring=False, parent=None):
        super().__init__(30, parent)
        self.beta, self.herring = beta, herring
        self.setMinimumHeight(200)

    def paintEvent(self, e):
        p = self.painter()
        r = QRectF(self.width() * .1, self.height() * .1, self.width() * .8, self.height() * .8)
        g = QLinearGradient(0, r.top(), 0, r.bottom())
        g.setColorAt(0, STEEL_D)
        g.setColorAt(.5, STEEL_L)
        g.setColorAt(1, STEEL_D)
        path = QPainterPath()
        path.addRoundedRect(r, 10, 10)
        p.fillPath(path, QBrush(g))
        p.save()
        p.setClipPath(path)
        pitch = r.height() / 7
        tb = math.tan(math.radians(self.beta))
        y = r.top() - r.height() - pitch + (self.t * 20) % pitch
        while y < r.bottom() + r.height():
            p.setPen(QPen(QColor(0, 0, 0, 110), pitch * .35))
            if self.herring:
                mid = r.center().x()
                p.drawPolyline(poly([(r.left(), y), (mid, y + (mid - r.left()) * tb), (r.right(), y)]))
            else:
                p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y + r.width() * tb))
            y += pitch
        p.restore()
        text(p, self.width() / 2, self.height() * .05, f"β = {self.beta:g}°", T.AMBER, 10)


class InternalMesh(Animated):
    def __init__(self, m=2, zp=14, zr=42, parent=None):
        super().__init__(40, parent)
        self.m, self.zp, self.zr = m, zp, zr
        self.setMinimumHeight(240)

    def paintEvent(self, e):
        p = self.painter()
        ring, pin = K.InvoluteGear(self.m, self.zr, internal=True), K.InvoluteGear(self.m, self.zp)
        sc = min(self.width(), self.height()) / (2 * (ring.rf + 2.5 * self.m) * 1.04)
        cx, cy = self.width() / 2, self.height() / 2
        thr = self.t * .25
        draw_gear(p, ring, cx, cy, thr, sc, T.VIOLET, T.ACCENT2)
        draw_gear(p, pin, cx + (ring.r - pin.r) * sc, cy, self.zr * thr / self.zp, sc, T.AMBER, T.CORAL)


class ChainSide(Animated):
    def __init__(self, chain=None, parent=None):
        super().__init__(40, parent)
        self.c = chain or K.CHAINS[4]
        self.setMinimumHeight(120)

    def paintEvent(self, e):
        p = self.painter()
        _, _, pitch, roller, _, pin, plate, _, _ = self.c
        sc = self.height() * .8 / plate
        pp, cy = pitch * sc, self.height() / 2
        off = (self.t * 25) % (2 * pp)
        x, k = -2 * pp + off, 0
        while x < self.width() + 2 * pp:
            ph = plate * sc * (1 if k % 2 == 0 else .92)
            g = QLinearGradient(0, cy - ph / 2, 0, cy + ph / 2)
            g.setColorAt(0, STEEL_L if k % 2 == 0 else STEEL_M)
            g.setColorAt(1, STEEL_M if k % 2 == 0 else STEEL_D)
            p.setBrush(QBrush(g))
            p.setPen(QPen(QColor(255, 255, 255, 90), .8))
            p.drawRoundedRect(QRectF(x - ph * .45, cy - ph / 2, pp + ph * .9, ph), ph / 2, ph / 2)
            x += pp
            k += 1
        x = -2 * pp + off
        while x < self.width() + 2 * pp:
            r = roller / 2 * sc
            p.setBrush(ball_brush(x, cy, r))
            p.drawEllipse(QPointF(x, cy), r, r)
            p.setBrush(STEEL_D)
            p.drawEllipse(QPointF(x, cy), pin / 2 * sc, pin / 2 * sc)
            x += pp


class VBeltSection(QWidget):
    def __init__(self, belt=None, parent=None):
        super().__init__(parent)
        self.belt = belt or K.VBELTS[2]
        self.setMinimumHeight(180)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        name, kind, top, h, pw, dmin, power = self.belt
        w, H = self.width(), self.height()
        sc = min(w * .55 / top, H * .6 / h)
        cx, y0 = w / 2, H * .2
        bot = max(top - 2 * h * math.tan(math.radians(20)), top * .25)
        pts = [(cx - top / 2 * sc, y0), (cx + top / 2 * sc, y0), (cx + bot / 2 * sc, y0 + h * sc), (cx - bot / 2 * sc, y0 + h * sc)]
        groove = [(pts[0][0] - 28, y0 - 6), (pts[0][0] - 4, y0 - 6), (pts[3][0] - 3, pts[3][1] + 10), (pts[2][0] + 3, pts[2][1] + 10),
                  (pts[1][0] + 4, y0 - 6), (pts[1][0] + 28, y0 - 6), (pts[1][0] + 28, H * .97), (pts[0][0] - 28, H * .97)]
        gp = poly(groove)
        p.setBrush(steel(gp.boundingRect()))
        p.setPen(QPen(QColor(255, 255, 255, 120), 1))
        p.drawPolygon(gp)
        g = QLinearGradient(0, y0, 0, y0 + h * sc)
        g.setColorAt(0, QColor(64, 64, 64))
        g.setColorAt(1, QColor(30, 30, 30))
        p.setBrush(QBrush(g))
        p.setPen(QPen(QColor(255, 255, 255, 180), 1))
        p.drawPolygon(poly(pts))
        yp = y0 + h * .3 * sc
        p.setBrush(QColor(T.AMBER))
        p.setPen(Qt.NoPen)
        for i in range(7):
            x = cx - pw / 2 * sc * .85 + pw * sc * .85 * i / 6
            p.drawEllipse(QPointF(x, yp), max(1.5, h * .05 * sc), max(1.5, h * .05 * sc))
        text(p, cx, y0 - 16, f"{top:g} mm")
        text(p, pts[1][0] + 46, y0 + h * sc / 2, f"h {h:g}")
        text(p, cx, pts[2][1] + 22, "40°", T.AMBER)


class PillowBlock(Animated):
    def __init__(self, block=None, parent=None):
        super().__init__(30, parent)
        self.b = block or K.PILLOW[1]
        self.setMinimumHeight(200)

    def paintEvent(self, e):
        p = self.painter()
        name, insert, d, H, J, L, A, N = self.b
        w, h = self.width(), self.height()
        sc = min(w * .92 / L, h * .88 / (H * 2.05))
        cx, base = w / 2, h * .94
        cy = base - H * sc
        hub = H * .95 * sc
        path = QPainterPath()
        path.moveTo(cx - L / 2 * sc, base)
        path.lineTo(cx + L / 2 * sc, base)
        path.lineTo(cx + L / 2 * sc, base - H * .32 * sc)
        path.lineTo(cx + hub * .9, base - H * .42 * sc)
        path.arcTo(QRectF(cx - hub, cy - hub, 2 * hub, 2 * hub), -25, 230)
        path.lineTo(cx - L / 2 * sc, base - H * .32 * sc)
        path.closeSubpath()
        g = QLinearGradient(0, cy - hub, 0, base)
        g.setColorAt(0, QColor(64, 82, 115))
        g.setColorAt(1, QColor(31, 41, 66))
        p.setBrush(QBrush(g))
        p.setPen(QPen(QColor(255, 255, 255, 150), 1))
        p.drawPath(path)
        p.setBrush(QColor(T.BG))
        for sgn in (-1, 1):
            hx, r = cx + sgn * J / 2 * sc, N / 2 * sc
            p.drawRoundedRect(QRectF(hx - r * 1.3, base - H * .16 * sc - r, r * 2.6, 2 * r), r, r)
        ins = next((b for b in K.BEARINGS if b.family == "insert" and b.d == d), None)
        Dout = ins.D if ins else d * 2.1
        ro = Dout / 2 * sc
        p.setBrush(steel(QRectF(cx - ro, cy - ro, 2 * ro, 2 * ro)))
        p.drawEllipse(QPointF(cx, cy), ro, ro)
        for k in range(9):
            a = self.t * .4 + 2 * math.pi * k / 9
            rm, rb = (Dout + d) / 4 * sc, (Dout - d) * .14 * sc
            p.setBrush(QColor(ELEMENT))
            p.drawEllipse(QPointF(cx + rm * math.cos(a), cy + rm * math.sin(a)), rb, rb)
        p.setBrush(STEEL_M)
        p.drawEllipse(QPointF(cx, cy), d / 2 * 1.45 * sc, d / 2 * 1.45 * sc)
        p.setBrush(QColor(T.BG))
        p.setPen(QPen(QColor(T.ACCENT), 1))
        p.drawEllipse(QPointF(cx, cy), d / 2 * sc, d / 2 * sc)
        text(p, cx + L / 2 * sc - 30, cy, f"H {H:g}")
        text(p, cx, base - 8, f"J {J:g}", T.AMBER)
        text(p, cx, cy, f"d {d:g}", T.TEXT)


class ThreadProfile(QWidget):
    def __init__(self, pitch=1.75, parent=None):
        super().__init__(parent)
        self.pitch = pitch
        self.setMinimumHeight(110)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        P, H = self.pitch, .866025 * self.pitch
        n = 3
        w, h = self.width(), self.height()
        sc = min(w / (P * n), h * .75 / H)
        x0, yb = (w - P * n * sc) / 2, h * .86
        pts = [(x0, yb)]
        for i in range(n):
            xs = x0 + i * P * sc
            pts += [(xs + P / 16 * sc, yb), (xs + (P / 2 - P / 16) * sc, yb - 5 / 8 * H * sc), (xs + (P / 2 + P / 16) * sc, yb - 5 / 8 * H * sc),
                    (xs + (P - P / 16) * sc, yb), (xs + P * sc, yb)]
        pts += [(x0 + P * n * sc, h), (x0, h)]
        pg = poly(pts)
        p.setBrush(steel(pg.boundingRect()))
        p.setPen(QPen(QColor(255, 255, 255, 170), 1))
        p.drawPolygon(pg)
        text(p, x0 + P * sc, yb - 5 / 8 * H * sc - 12, "60°", T.AMBER, 10)
        text(p, w / 2, h * .08, f"P = {P:g} mm", T.ACCENT, 10)


# ----------------------------------------------------------------------------- Taller

class AlignmentDrawing(Animated):
    def __init__(self, vertical=True, parent=None):
        super().__init__(30, parent)
        self.vertical = vertical
        self.plane = dict(offset=0, angle=0, front=0, rear=0)
        self.fix = False
        self.setMinimumHeight(170)

    def set_plane(self, plane, fix=False):
        self.plane, self.fix = plane, fix
        self.update()

    def paintEvent(self, e):
        p = self.painter()
        w, h = self.width(), self.height()
        cy, cxp = h * .45, w * .42
        mix = (.5 - .5 * math.cos(min(self.t % 4, 2) * math.pi / 2)) if self.fix else 0
        off = max(min(self.plane["offset"] * 60, 36), -36) * (1 - mix)
        slope = max(min(self.plane["angle"] / 100 * 60, .25), -.25) * (1 - mix)
        p.setBrush(QColor(90, 90, 100))
        p.setPen(Qt.NoPen)
        fixed = QRectF(w * .04, cy - h * .2, cxp - w * .1, h * .4)
        p.drawRoundedRect(fixed, 10, 10)
        text(p, fixed.center().x(), fixed.center().y(), "FIJA", T.TEXT)
        p.setPen(QPen(QColor(205, 205, 215), 8))
        p.drawLine(QPointF(fixed.right(), cy), QPointF(cxp, cy))
        p.setPen(QPen(QColor(T.GREEN), 1, Qt.DashDotLine))
        p.drawLine(QPointF(0, cy), QPointF(w, cy))
        sign = -1 if self.vertical else 1

        def mv(x, y):
            return (x, cy + sign * (off + slope * (x - cxp)) + y)

        m0, m1 = cxp + w * .06, w * .96
        p.setPen(QPen(QColor(205, 205, 215), 8))
        p.drawLine(QPointF(*mv(cxp, 0)), QPointF(*mv(m0, 0)))
        body = poly([mv(m0, -h * .2), mv(m1, -h * .2), mv(m1, h * .2), mv(m0, h * .2)])
        g = QLinearGradient(0, cy - h * .2, 0, cy + h * .2)
        g.setColorAt(0, QColor(T.ACCENT2))
        g.setColorAt(1, QColor(20, 110, 130))
        p.setBrush(QBrush(g))
        p.setPen(Qt.NoPen)
        p.drawPolygon(body)
        text(p, *mv((m0 + m1) / 2, 0), "MÓVIL", T.TEXT)
        hub = h * .26
        p.setBrush(QColor(T.AMBER))
        p.drawRoundedRect(QRectF(cxp - 9, cy - hub / 2, 18, hub), 4, 4)
        p.setPen(QPen(QColor(0, 0, 0, 120), 3))
        sy = cy - hub / 2 + hub * ((self.t * 2) % 1)
        p.drawLine(QPointF(cxp - 9, sy), QPointF(cxp + 9, sy))
        if self.vertical:
            for fx, c in ((m0 + (m1 - m0) * .2, self.plane["front"]), (m0 + (m1 - m0) * .8, self.plane["rear"])):
                x, y = mv(fx, h * .2)
                col = QColor(T.GREEN if c > 0 else T.CORAL)
                p.setPen(QPen(col, 3))
                y0 = y + 20
                p.drawLine(QPointF(x, y0 + (26 if c > 0 else 0)), QPointF(x, y0 + (0 if c > 0 else 26)))
                text(p, x, y0 + 36, ("+" if c >= 0 else "−") + f"{abs(c):.2f}", col.name())
        text(p, w / 2, 9, "Vista lateral (vertical)" if self.vertical else "Vista superior (horizontal)", T.MUTED, 8, False)


class FaultMachine(Animated):
    def __init__(self, parent=None):
        super().__init__(40, parent)
        self.fault = "Desbalance"
        self.setMinimumHeight(170)

    def paintEvent(self, e):
        p = self.painter()
        w, h = self.width(), self.height()
        a = self.t * 2 * math.pi * 1.2
        sx = sy = 0.0
        f = self.fault
        if f == "Desbalance":
            sx, sy = 5 * math.cos(a), 5 * math.sin(a)
        elif f == "Desalineación":
            sx, sy = 3 * math.cos(2 * a), 2 * math.sin(a)
        elif f == "Holgura mecánica":
            sy = -6 if abs(math.sin(a)) > .95 else 0
        elif f == "Rodamiento dañado":
            sy = (3 if math.sin(a * 3.58) > .97 else 0) + random.uniform(-.6, .6)
        elif f == "Engrane dañado":
            sy = math.sin(a * 20) * 1.5
        elif f == "Falla eléctrica":
            sy = math.sin(a * 4) * 2
        elif f == "Cavitación":
            sx, sy = random.uniform(-1.5, 1.5), random.uniform(-1.5, 1.5)
        else:
            sy = 3 * math.sin(a * .4)
        cx, cy = w / 2 + sx, h / 2 + sy
        p.setBrush(QColor(77, 77, 77))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(w * .25, h * .82, w * .5, h * .08), 4, 4)
        g = QLinearGradient(0, cy - h * .3, 0, cy + h * .3)
        g.setColorAt(0, QColor(T.ACCENT2))
        g.setColorAt(1, QColor(T.CARD))
        p.setBrush(QBrush(g))
        p.drawRoundedRect(QRectF(cx - h * .45, cy - h * .3, h * .9, h * .6), 14, 14)
        r = h * .21
        rg = QRadialGradient(QPointF(cx, cy), r)
        rg.setColorAt(0, QColor(190, 190, 200))
        rg.setColorAt(1, QColor(90, 90, 100))
        p.setBrush(QBrush(rg))
        p.drawEllipse(QPointF(cx, cy), r, r)
        p.setPen(QPen(QColor(0, 0, 0, 90), 3))
        for i in range(6):
            ang = a + i * math.pi / 3
            p.drawLine(QPointF(cx, cy), QPointF(cx + r * math.cos(ang), cy + r * math.sin(ang)))
        p.setPen(Qt.NoPen)
        if f == "Desbalance":
            p.setBrush(QColor(T.RED))
            p.drawEllipse(QPointF(cx + r * .7 * math.cos(a), cy + r * .7 * math.sin(a)), 8, 8)
        elif f == "Rodamiento dañado" and math.sin(a * 3.58) > .9:
            p.setBrush(QColor(T.AMBER))
            p.drawEllipse(QPointF(cx - r, cy), 10, 10)
        elif f == "Falla eléctrica":
            c = QColor(T.AMBER)
            c.setAlpha(int(80 + 80 * math.sin(a * 8)))
            p.setPen(QPen(c, 6))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(cx, cy), r, r)
        elif f == "Cavitación":
            p.setPen(QPen(QColor(255, 255, 255, 170), 1))
            p.setBrush(Qt.NoBrush)
            for _ in range(8):
                p.drawEllipse(QPointF(cx + random.uniform(-r, r), cy + random.uniform(-r, r)), 2.5, 2.5)


class FaultSpectrum(Animated):
    def __init__(self, parent=None):
        super().__init__(30, parent)
        self.fault = "Desbalance"
        self.setMinimumHeight(220)

    def paintEvent(self, e):
        p = self.painter()
        F = K.FAULTS[self.fault]
        w, h = self.width(), self.height()
        wh = h * .4
        pts = []
        for i in range(161):
            tt = self.t * .6 + i / 160 * 3
            v = sum(a * math.sin(2 * math.pi * o * tt) for o, a, _ in F["peaks"]) + F["noise"] * math.sin(i * 12.9898 + self.t * 40)
            pts.append((w * i / 160, wh / 2 - v * wh * .22))
        p.setPen(QPen(QColor(T.ACCENT), 1.6))
        p.drawPolyline(poly(pts))
        text(p, 60, 8, "Forma de onda", T.MUTED, 8, False)
        top, bottom = h * .48, h - 16
        mo = max(o for o, _, _ in F["peaks"]) * 1.15
        p.setPen(QPen(QColor(T.MUTED), 1))
        p.drawLine(QPointF(0, bottom), QPointF(w, bottom))
        grow = min((self.t % 6) / 1.2, 1)
        for o, a, lbl in F["peaks"]:
            x = w * o / mo
            hh = (bottom - top - 14) * a * grow
            p.setPen(QPen(QColor(T.AMBER), 4, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(x, bottom), QPointF(x, bottom - hh))
            text(p, x, bottom - hh - 9, lbl, T.AMBER, 7.5)
        text(p, 80, top, "Espectro (órdenes de 1X)", T.MUTED, 8, False)


class LeakJet(Animated):
    def __init__(self, parent=None):
        super().__init__(40, parent)
        self.setMinimumHeight(110)

    def paintEvent(self, e):
        p = self.painter()
        w, h = self.width(), self.height()
        g = QLinearGradient(0, h * .35, 0, h * .65)
        g.setColorAt(0, QColor(160, 160, 170))
        g.setColorAt(1, QColor(80, 80, 90))
        p.setBrush(QBrush(g))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(0, h * .35, w, h * .3), 8, 8)
        hx, hy = w * .45, h * .35
        for i in range(26):
            ph = (self.t * 1.4 + i / 26) % 1
            spread = ((i * 37) % 13 / 13 - .5) * 1.2
            c = QColor(T.ACCENT)
            c.setAlphaF(max(1 - ph, 0))
            p.setBrush(c)
            r = 2 + ph * 5
            p.drawEllipse(QPointF(hx + spread * ph * w * .25, hy - ph * h * .33), r, r)
        text(p, hx + 50, hy - h * .25 + 6 * math.sin(self.t * 2), "$ $ $", T.AMBER, 11)


class SpectrumBars(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.bands = []
        self.baseline = None
        self.setMinimumHeight(150)

    def set_data(self, bands, baseline=None):
        self.bands, self.baseline = bands, baseline
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        n = max(len(self.bands), 1)
        bw = w / n
        y = lambda db: h - min(max((db + 90) / 80, 0), 1) * h  # noqa: E731
        for i, v in enumerate(self.bands):
            t = min(max((v + 90) / 80, 0), 1)
            col = QColor(T.CORAL if t > .75 else (T.AMBER if t > .5 else T.ACCENT))
            g = QLinearGradient(0, y(v), 0, h)
            g.setColorAt(0, col)
            c2 = QColor(col)
            c2.setAlpha(60)
            g.setColorAt(1, c2)
            p.setBrush(QBrush(g))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(i * bw + 1, y(v), max(bw - 2, 1), h - y(v)), 2, 2)
        if self.baseline and len(self.baseline) == len(self.bands):
            p.setPen(QPen(QColor(T.GREEN), 2, Qt.DashLine))
            p.drawPolyline(poly([(i * bw + bw / 2, y(v)) for i, v in enumerate(self.baseline)]))
