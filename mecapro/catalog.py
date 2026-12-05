"""Biblioteca técnica y herramientas ISO (mismos datos y fórmulas que MecaPro para iPhone 5.0).

Dimensiones de rodamientos según los planes ISO 15/355/104 (iguales en todas las marcas).
C, C0, velocidad límite y masa son ESTIMACIONES (ISO 281 / ISO 76 con geometría típica, ±15 %).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .data import load_static

_STATIC = load_static()

# ----------------------------------------------------------------------------- Familias de rodamientos

FAMILIES = {
    "deepGroove": dict(title="Bolas de ranura profunda", short="Ranura profunda", ball=True, kC=79.2, kC0=13.2, ndm=700_000, fill=0.66, angle=0, rows=1,
                       variants=["Abierto", "ZZ · 2 placas metálicas", "2RS · 2 sellos de caucho", "C3 · juego radial mayor", "N · ranura para anillo elástico"],
                       uses="Motores eléctricos, bombas, ventiladores, electrodomésticos, ruedas, reductores pequeños.",
                       text="El rodamiento más usado. Soporta carga radial y axial moderada en ambos sentidos, alta velocidad, silencioso y económico. Abierto, con placas (ZZ/2Z) o sellos (2RS)."),
    "angular": dict(title="Bolas de contacto angular", short="Contacto angular", ball=True, kC=109.7, kC0=24.2, ndm=600_000, fill=0.68, angle=40, rows=1,
                    variants=["B · 40°", "BE · 40° reforzado", "AC · 25°", "Par DB", "Par DF"],
                    uses="Bombas centrífugas (lado acople), husillos, compresores, sinfines.",
                    text="Contacto a 40° (B) o 25° (AC): cargas combinadas con alta componente axial en un sentido; se montan en pares DB, DF o DT."),
    "selfAligning": dict(title="Bolas autoalineables", short="Autoalineables", ball=True, kC=35.9, kC0=2.85, ndm=600_000, fill=0.64, angle=12, rows=2,
                         variants=["Agujero cilíndrico", "K · agujero cónico 1:12", "2RS · sellado"],
                         uses="Ejes largos de transmisión, ventiladores, maquinaria textil y agrícola.",
                         text="Dos hileras de bolas y pista exterior esférica: admite 2–3° de desalineación. Baja fricción, menor capacidad."),
    "cylindrical": dict(title="Rodillos cilíndricos", short="Cilíndricos", ball=False, kC=105, kC0=38, ndm=650_000, fill=0.75, angle=0, rows=1,
                        variants=["NU · aro interior sin pestañas", "NJ · una pestaña interior", "NUP · fijo en ambos sentidos", "N · aro exterior sin pestañas"],
                        uses="Motores grandes, reductores, laminadores, bombas grandes.",
                        text="Contacto lineal: muy alta capacidad radial y velocidad. NU permite desplazamiento axial; NJ y NUP guían axialmente."),
    "spherical": dict(title="Rodillos a rótula", short="Rótula", ball=False, kC=114.8, kC0=41.3, ndm=480_000, fill=0.78, angle=10, rows=2,
                      variants=["E · alta capacidad", "K · agujero cónico 1:12", "W33 · ranura de lubricación", "C3 · juego mayor"],
                      uses="Cribas, molinos, poleas de banda, ventiladores de tiro, prensas.",
                      text="Dos hileras de rodillos abombados: máxima capacidad radial con autoalineación; resisten impactos."),
    "tapered": dict(title="Rodillos cónicos", short="Cónicos", ball=False, kC=115.4, kC0=40.1, ndm=480_000, fill=0.72, angle=15, rows=1,
                    variants=["Simple (cono + copa)", "Par en O (DB)", "Par en X (DF)"],
                    uses="Ruedas, diferenciales, reductores, cabezales.",
                    text="Cargas radiales y axiales combinadas elevadas en un sentido; se montan en pares con juego ajustable."),
    "thrust": dict(title="Axiales de bolas", short="Axiales", ball=True, kC=163.5, kC0=93.9, ndm=360_000, fill=0.72, angle=90, rows=1,
                   variants=["Simple efecto", "Con arandela esférica"],
                   uses="Mesas giratorias, gatos, ganchos de grúa, ejes verticales.",
                   text="Solo carga axial en un sentido; no admiten carga radial ni alta velocidad; requieren carga axial mínima."),
    "needle": dict(title="Agujas", short="Agujas", ball=False, kC=86.4, kC0=29.2, ndm=430_000, fill=0.70, angle=0, rows=1,
                   variants=["Con aro interior", "Sin aro interior"],
                   uses="Cajas de cambios, bielas, balancines, bombas de pistones.",
                   text="Rodillos delgados: alta capacidad radial en sección mínima. HK: casquillo embutido, el eje templado es la pista."),
    "insert": dict(title="Insertos Y (chumaceras)", short="Insertos UC", ball=True, kC=79.2, kC0=13.2, ndm=270_000, fill=0.62, angle=0, rows=1,
                   variants=["UC · prisionero", "UK · manguito", "SA · collar excéntrico"],
                   uses="Bandas transportadoras, ventiladores, transportadores, maquinaria agrícola.",
                   text="Bolas con aro interior extendido y prisionero; exterior esférico para autoalinearse en soportes UCP, UCF, UCFL, UCT."),
}


@dataclass
class Bearing:
    designation: str
    series: str
    family: str
    d: float
    D: float
    B: float

    @property
    def f(self):
        return FAMILIES[self.family]

    @property
    def dm(self):
        return (self.d + self.D) / 2

    @property
    def dw(self):
        k = {"deepGroove": .30, "angular": .30, "insert": .30, "selfAligning": .25, "cylindrical": .25, "spherical": .24,
             "tapered": .22, "thrust": .32, "needle": .12}[self.family]
        return k * (self.D - self.d)

    @property
    def length(self):
        k = {"cylindrical": .62, "spherical": .36, "tapered": .62, "needle": .80}.get(self.family)
        return k * self.B if k else self.dw

    @property
    def z(self):
        k = {"deepGroove": .59, "angular": .59, "insert": .59, "selfAligning": .66, "thrust": .70, "cylindrical": .80,
             "tapered": .80, "spherical": .85, "needle": .90}[self.family]
        return max(6 if self.f["ball"] else 8, int(round(k * math.pi * self.dm / self.dw)))

    @property
    def C(self):
        dw, z, i = self.dw, self.z, self.f["rows"]
        ca = math.cos(math.radians(self.f["angle"]))
        if self.f["ball"]:
            dwf = dw ** 1.8 if dw <= 25.4 else 3.647 * dw ** 1.4
            raw = z ** (2 / 3) * dwf if self.family == "thrust" else (i * ca) ** 0.7 * z ** (2 / 3) * dwf
        else:
            raw = (i * self.length * ca) ** (7 / 9) * z ** 0.75 * dw ** (29 / 27)
        return self.f["kC"] * raw / 1000

    @property
    def C0(self):
        dw, z, i = self.dw, self.z, self.f["rows"]
        ca = math.cos(math.radians(self.f["angle"]))
        if self.family == "thrust":
            raw = z * dw * dw
        elif self.f["ball"]:
            raw = i * z * dw * dw * ca
        else:
            raw = (1 - dw * ca / self.dm) * i * z * self.length * dw
        return self.f["kC0"] * raw / 1000

    @property
    def speed(self):
        n = self.f["ndm"] / self.dm
        return round(n, -2) if n >= 1000 else round(n, -1)

    @property
    def mass(self):
        return math.pi / 4 * (self.D ** 2 - self.d ** 2) * self.B / 1000 * 7.85 * self.f["fill"] / 1000

    @property
    def grease(self):
        return 0.005 * self.D * self.B

    def defects(self):
        a = 0 if self.f["angle"] == 90 else self.f["angle"]
        r = self.dw / self.dm * math.cos(math.radians(a))
        n = self.z
        return dict(ftf=0.5 * (1 - r), bpfo=n / 2 * (1 - r), bpfi=n / 2 * (1 + r), bsf=self.dm / (2 * self.dw) * (1 - r * r))

    @property
    def shaft_fit(self):
        if self.family == "thrust":
            return "j6 (arandela de eje)"
        if self.designation.startswith("HK"):
            return "Eje h6 templado ≥ 58 HRC"
        if self.family == "insert":
            return "h7–h9 (prisionero)"
        return "j5 / k5" if self.d <= 40 else ("k5 / m5" if self.d <= 100 else "m5 / m6")

    @property
    def housing_fit(self):
        return "N7 (casquillo a presión)" if self.designation.startswith("HK") else "H7 (aro exterior fijo)"

    def equivalents(self):
        if self.family != "deepGroove":
            return []
        b = self.designation
        return [("SKF", f"{b}-2RS1 · {b}-2Z"), ("FAG", f"{b}-2RSR · {b}-2ZR"), ("NSK", f"{b}DDU · {b}ZZ"),
                ("NTN", f"{b}LLU · {b}ZZ"), ("Timken", f"{b}-2RS · {b}-ZZ")]


BEARINGS = [Bearing(**b) for b in _STATIC["bearings"]]


def find_bearing(designation):
    return next((b for b in BEARINGS if b.designation == designation), None)


def search_bearings(text="", family=None, d=0, D=0, B=0, tol=0.5):
    q = text.lower().replace(" ", "").replace("-2rs", "").replace("-zz", "").replace("2rs", "").replace("zz", "")
    out = []
    for b in BEARINGS:
        if q and q not in b.designation.lower().replace(" ", ""):
            continue
        if family and b.family != family:
            continue
        if d > 0 and abs(b.d - d) > tol:
            continue
        if D > 0 and abs(b.D - D) > tol:
            continue
        if B > 0 and abs(b.B - B) > max(tol, 0.3):
            continue
        out.append(b)
    return out


SUFFIXES = [("Z / ZZ / 2Z", "Una o dos placas metálicas sin contacto; engrasado de por vida."),
            ("RS / 2RS / 2RS1 / DDU / LLU", "Uno o dos sellos de caucho con contacto: más estanco, menos velocidad."),
            ("RZ / 2RZ / LLB", "Sellos de caucho de baja fricción (sin contacto)."),
            ("C2", "Juego radial menor que el normal."), ("CN", "Juego radial normal (sin sufijo)."),
            ("C3", "Juego radial mayor: ajustes con apriete, motores, temperatura."),
            ("C4 / C5", "Juego aún mayor: alta temperatura, cribas vibratorias."),
            ("K", "Agujero cónico 1:12 para manguito de fijación (H) o desmontaje (AH)."),
            ("N / NR", "Ranura para anillo elástico (NR: anillo incluido)."), ("E", "Diseño interno de mayor capacidad."),
            ("M / MA / MB", "Jaula de latón mecanizado."), ("J", "Jaula de chapa de acero."),
            ("TN9 / P / PH", "Jaula de poliamida 66 con fibra de vidrio (máx. ~120 °C)."),
            ("W33", "Ranura y 3 agujeros de lubricación en el aro exterior."),
            ("B / AC / A", "Ángulo de contacto: B = 40°, AC = 25°, A = 30°."),
            ("DB / DF / DT", "Par apareado en O, en X o en tándem."), ("P6 / P5 / P4", "Clases de precisión superiores a la normal.")]

BRANDS = [("Dos placas metálicas", "2Z", "2ZR", "ZZ", "ZZ"), ("Dos sellos de contacto", "2RS1", "2RSR", "DDU", "LLU"),
          ("Sellos sin contacto", "2RZ", "2RSR-L", "VV", "LLB"), ("Juego C3", "C3", "C3", "C3", "C3"),
          ("Jaula de latón", "M / MA", "M / MA", "M", "L1"), ("Jaula de poliamida", "TN9", "TVH / TVP", "TYN / EW", "T2"),
          ("Rótula alta capacidad", "E", "E1", "EAE4", "EAD1"), ("Contacto angular 40°", "BE", "B", "BW", "B")]

# ----------------------------------------------------------------------------- Chumaceras, cadenas, bandas

PILLOW = [("UCP 204", "UC 204", 20, 33.3, 96, 127, 38, 13), ("UCP 205", "UC 205", 25, 36.5, 105, 140, 38, 13),
          ("UCP 206", "UC 206", 30, 42.9, 121, 165, 48, 17), ("UCP 207", "UC 207", 35, 47.6, 127, 167, 48, 17),
          ("UCP 208", "UC 208", 40, 49.2, 137, 184, 54, 17), ("UCP 209", "UC 209", 45, 54.0, 146, 190, 54, 17),
          ("UCP 210", "UC 210", 50, 57.2, 159, 206, 60, 20), ("UCP 211", "UC 211", 55, 63.5, 171, 219, 60, 20),
          ("UCP 212", "UC 212", 60, 69.8, 184, 241, 70, 20), ("UCP 213", "UC 213", 65, 76.2, 203, 265, 70, 25)]

CHAINS = [("ANSI 25", "04C", 6.35, 3.30, 3.18, 2.31, 6.0, 4.1, 0.14), ("ANSI 35", "06C", 9.525, 5.08, 4.77, 3.58, 9.0, 9.3, 0.33),
          ("ANSI 40", "08A", 12.7, 7.92, 7.85, 3.97, 12.0, 16.5, 0.62), ("ANSI 50", "10A", 15.875, 10.16, 9.40, 5.09, 15.0, 27.1, 1.02),
          ("ANSI 60", "12A", 19.05, 11.91, 12.57, 5.96, 18.0, 37.8, 1.50), ("ANSI 80", "16A", 25.4, 15.88, 15.75, 7.94, 24.0, 64.5, 2.60),
          ("ANSI 100", "20A", 31.75, 19.05, 18.90, 9.54, 30.0, 106.8, 3.91), ("ANSI 120", "24A", 38.1, 22.23, 25.22, 11.11, 35.7, 151.2, 5.62),
          ("ANSI 140", "28A", 44.45, 25.40, 25.22, 12.71, 41.0, 204.6, 7.50), ("ANSI 160", "32A", 50.8, 28.58, 31.55, 14.29, 47.8, 258.0, 10.10)]

VBELTS = [("Z", "Clásica", 10, 6, 8.5, 50, "hasta 1,5 kW"), ("A", "Clásica", 13, 8, 11, 75, "0,7 – 4 kW"), ("B", "Clásica", 17, 11, 14, 125, "2 – 8 kW"),
          ("C", "Clásica", 22, 14, 19, 200, "5 – 20 kW"), ("D", "Clásica", 32, 19, 27, 355, "15 – 50 kW"), ("E", "Clásica", 38, 23, 32, 500, "30 – 80 kW"),
          ("SPZ", "Estrecha", 9.7, 8, 8.5, 63, "1 – 5 kW"), ("SPA", "Estrecha", 12.7, 10, 11, 90, "2 – 10 kW"),
          ("SPB", "Estrecha", 16.3, 13, 14, 140, "5 – 25 kW"), ("SPC", "Estrecha", 22, 18, 19, 224, "15 – 70 kW"),
          ("3V", "Estrecha RMA", 9.5, 8, 8.9, 67, "1 – 6 kW"), ("5V", "Estrecha RMA", 16, 13.5, 15.2, 180, "5 – 35 kW"),
          ("8V", "Estrecha RMA", 25.4, 23, 25.4, 315, "30 – 150 kW")]

SYNC = [("MXL", "Trapezoidal", 2.032, "Instrumentos"), ("XL", "Trapezoidal", 5.08, "Máquinas ligeras"), ("L", "Trapezoidal", 9.525, "Máquinas medianas"),
        ("H", "Trapezoidal", 12.7, "Industria general"), ("XH", "Trapezoidal", 22.225, "Cargas pesadas"), ("T5", "Métrico T", 5, "Posicionamiento"),
        ("T10", "Métrico T", 10, "Ejes lineales"), ("AT10", "Métrico AT", 10, "Mayor rigidez"), ("HTD 3M", "Curvilíneo", 3, "Robótica"),
        ("HTD 5M", "Curvilíneo", 5, "Máquinas herramienta"), ("HTD 8M", "Curvilíneo", 8, "Potencia"), ("HTD 14M", "Curvilíneo", 14, "Potencia alta")]

# ----------------------------------------------------------------------------- Engranes

GEAR_TYPES = [
    ("Recto", "Ejes paralelos", "1 – 6", "97 – 99 %", "Dientes paralelos al eje: sencillos y sin empuje axial; más ruidosos a alta velocidad."),
    ("Helicoidal", "Ejes paralelos", "1 – 8", "97 – 99 %", "Dientes inclinados β: contacto progresivo, más suaves y silenciosos; generan fuerza axial Wa = Wt·tan β."),
    ("Doble helicoidal", "Ejes paralelos", "1 – 10", "97 – 99 %", "Dos hélices opuestas: se anulan las fuerzas axiales. Turbinas, laminadores."),
    ("Interno", "Ejes paralelos", "1,5 – 8", "97 – 99 %", "Dientes en el interior de un aro: giro en el mismo sentido, compacto; base de los planetarios."),
    ("Cremallera", "Giro ↔ traslación", "avance π·m·z por vuelta", "95 – 98 %", "Radio infinito: convierte giro en movimiento lineal. CNC, puertas, elevadores."),
    ("Cónico", "Ejes que se cortan", "1 – 5", "95 – 98 %", "Conos de paso para ejes a 90°: rectos, espirales o hipoides."),
    ("Sinfín y corona", "Ejes que se cruzan", "5 – 100", "40 – 90 %", "Relaciones altas en una etapa; autobloqueo con ángulo de avance pequeño; más deslizamiento."),
    ("Planetario", "Coaxial", "3 – 12", "95 – 98 %", "Sol, planetas y corona: altísima densidad de par. Corona fija: i = 1 + Zc/Zs."),
]
MODULES = [0.5, 0.6, 0.8, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 16, 20, 25, 32, 40, 50]
MODULES_II = [0.7, 0.9, 1.125, 1.375, 1.75, 2.25, 2.75, 3.5, 4.5, 5.5, 7, 9, 11, 14, 18, 22, 28, 36, 45]
DP = [(32, 0.794), (24, 1.058), (20, 1.270), (16, 1.588), (12, 2.117), (10, 2.540), (8, 3.175), (6, 4.233), (5, 5.080),
      (4, 6.350), (3, 8.467), (2.5, 10.16), (2, 12.70), (1.5, 16.93), (1, 25.40)]


def inv(a):
    return math.tan(a) - a


class InvoluteGear:
    def __init__(self, m, z, alpha=20.0, beta=0.0, x=0.0, internal=False):
        self.m, self.z, self.alpha, self.beta, self.x, self.internal = m, int(z), alpha, beta, x, internal
        self.mt = m / math.cos(math.radians(beta))
        self.at = math.atan(math.tan(math.radians(alpha)) / math.cos(math.radians(beta)))
        self.r = self.mt * self.z / 2
        self.rb = self.r * math.cos(self.at)
        if internal:
            self.ra, self.rf = self.r - m * (1 - x), self.r + m * (1.25 + x)
        else:
            self.ra, self.rf = self.r + m * (1 + x), self.r - m * (1.25 - x)

    def half(self, r):
        base = math.pi / (2 * self.z) + 2 * self.x * math.tan(self.at) / self.z + inv(self.at)
        rr = max(r, self.rb)
        return base - inv(math.acos(min(self.rb / rr, 1)))

    def outline(self, samples=7, backlash=0.015):
        step = 2 * math.pi / self.z
        pts = []
        r0, r1 = (self.ra, self.rf) if self.internal else (max(self.rf, .1), self.ra)
        for k in range(self.z):
            c = k * step + (step / 2 if self.internal else 0)
            right, left = [], []
            for s in range(samples + 1):
                r = r0 + (r1 - r0) * s / samples
                h = (math.pi / self.z - self.half(r)) if self.internal else self.half(max(r, self.rb))
                h = max(h - backlash / self.z, .002)
                right.append((c - h, r))
                left.append((c + h, r))
            seq = (list(reversed(right)) + left) if self.internal else (right + list(reversed(left)))
            pts += [(r * math.cos(a), r * math.sin(a)) for a, r in seq]
        return pts

    def data(self):
        a = math.radians(self.alpha)
        k = max(2, int(round(self.z * a / math.pi + 0.5)))
        w = self.m * math.cos(a) * (math.pi * (k - 0.5) + self.z * inv(a)) + 2 * self.x * self.m * math.sin(a)
        return dict(d=2 * self.r, da=2 * self.ra, df=2 * self.rf, db=2 * self.rb, p=math.pi * self.m,
                    s=self.m * (math.pi / 2 + 2 * self.x * math.tan(a)), h=2.25 * self.m, k=k, W=w,
                    zmin=2 * (1 - self.x) / math.sin(self.at) ** 2 * math.cos(math.radians(self.beta)))


def contact_ratio(g1, g2):
    a = g1.r + g2.r
    l = math.sqrt(max(g1.ra ** 2 - g1.rb ** 2, 0)) + math.sqrt(max(g2.ra ** 2 - g2.rb ** 2, 0)) - a * math.sin(g1.at)
    return l / (math.pi * g1.mt * math.cos(g1.at))


# ----------------------------------------------------------------------------- Normas y tablas ISO

STANDARDS = _STATIC["standards"]
STANDARD_AREAS = _STATIC["standard_areas"]

THREADS = [(1.6, .35, [.2], 3.2, 1.5), (2, .4, [.25], 4, 1.5), (2.5, .45, [.35], 5, 2), (3, .5, [.35], 5.5, 2.5), (4, .7, [.5], 7, 3),
           (5, .8, [.5], 8, 4), (6, 1, [.75], 10, 5), (8, 1.25, [1, .75], 13, 6), (10, 1.5, [1.25, 1], 16, 8), (12, 1.75, [1.5, 1.25], 18, 10),
           (14, 2, [1.5], 21, 12), (16, 2, [1.5], 24, 14), (18, 2.5, [2, 1.5], 27, 14), (20, 2.5, [2, 1.5], 30, 17), (22, 2.5, [2, 1.5], 34, 17),
           (24, 3, [2], 36, 19), (27, 3, [2], 41, 19), (30, 3.5, [2], 46, 22), (33, 3.5, [2], 50, 24), (36, 4, [3], 55, 27),
           (42, 4.5, [3], 65, 32), (48, 5, [3], 75, 36), (56, 5.5, [4], 85, 41), (64, 6, [4], 95, 46)]


def thread_data(d, p):
    As = math.pi / 4 * (d - 0.938194 * p) ** 2
    return dict(tap=d - p, d3=d - 1.226869 * p, d2=d - 0.649519 * p, As=As,
                t88=0.2 * 0.75 * As * (580 if d <= 16 else 600) * d / 1000, t109=0.2 * 0.75 * As * 830 * d / 1000,
                t129=0.2 * 0.75 * As * 970 * d / 1000)


PIPE = [("G 1/8", 9.728, 28, 8.8), ("G 1/4", 13.157, 19, 11.8), ("G 3/8", 16.662, 19, 15.25), ("G 1/2", 20.955, 14, 19),
        ("G 3/4", 26.441, 14, 24.5), ("G 1", 33.249, 11, 30.75), ("G 1 1/4", 41.910, 11, 39.5), ("G 1 1/2", 47.803, 11, 45.25), ("G 2", 59.614, 11, 57)]

LIN_RANGES = [(0.5, 3), (3, 6), (6, 30), (30, 120), (120, 400), (400, 1000), (1000, 2000), (2000, 4000)]
LINEAR = {"f": [.05, .05, .1, .15, .2, .3, .5, None], "m": [.1, .1, .2, .3, .5, .8, 1.2, 2],
          "c": [.2, .3, .5, .8, 1.2, 2, 3, 4], "v": [None, .5, 1, 1.5, 2.5, 4, 6, 8]}
CHAMFER = {"f": [.2, .5, 1], "m": [.2, .5, 1], "c": [.4, 1, 2], "v": [.4, 1, 2]}
ANG_RANGES = ["≤ 10", "10 – 50", "50 – 120", "120 – 400", "> 400"]
ANGULAR = {"f": ["±1°", "±0°30′", "±0°20′", "±0°10′", "±0°5′"], "m": ["±1°", "±0°30′", "±0°20′", "±0°10′", "±0°5′"],
           "c": ["±1°30′", "±1°", "±0°30′", "±0°15′", "±0°10′"], "v": ["±3°", "±2°", "±1°", "±0°30′", "±0°20′"]}
FLAT_RANGES = ["≤ 10", "10 – 30", "30 – 100", "100 – 300", "300 – 1000", "1000 – 3000"]
FLAT = {"H": [.02, .05, .1, .2, .3, .4], "K": [.05, .1, .2, .4, .6, .8], "L": [.1, .2, .4, .8, 1.2, 1.6]}
PERP_RANGES = ["≤ 100", "100 – 300", "300 – 1000", "1000 – 3000"]
PERP = {"H": [.2, .3, .4, .5], "K": [.4, .6, .8, 1], "L": [.6, 1, 1.5, 2]}
SYM = {"H": [.5, .5, .5, .5], "K": [.6, .6, .8, 1], "L": [.6, 1, 1.5, 2]}
RUNOUT = {"H": .1, "K": .2, "L": .5}


def linear_tol(size, cls):
    for i, (a, b) in enumerate(LIN_RANGES):
        if a - 1e-9 < size <= b:
            return LINEAR[cls][i]
    return None


def chamfer_tol(size, cls):
    for i, (a, b) in enumerate([(0.5, 3), (3, 6), (6, 1e9)]):
        if a - 1e-9 < size <= b:
            return CHAMFER[cls][i]
    return None


BALANCE = [(0.4, "Husillos de rectificadoras de precisión, giroscopios."), (1, "Rectificadoras, accionamientos de grabadoras."),
           (2.5, "Turbinas, turbocompresores, máquinas herramienta, motores con requisitos especiales."),
           (6.3, "Bombas, ventiladores, motores estándar, maquinaria de proceso en general."),
           (16, "Ejes cardán, maquinaria agrícola, trituradoras."), (40, "Ruedas y llantas de vehículos."),
           (100, "Cigüeñales de motores diésel rápidos."), (250, "Cigüeñales de motores diésel de 4 cilindros.")]

VG = [2, 3, 5, 7, 10, 15, 22, 32, 46, 68, 100, 150, 220, 320, 460, 680, 1000, 1500, 2200, 3200]


def visc_at(t, nu40, nu100):
    t1, t2 = math.log10(313.15), math.log10(373.15)
    y1, y2 = math.log10(math.log10(nu40 + .7)), math.log10(math.log10(nu100 + .7))
    b = (y1 - y2) / (t2 - t1)
    a = y1 + b * t1
    return 10 ** (10 ** (a - b * math.log10(t + 273.15))) - .7


def nu1(rpm, dm):
    if rpm <= 0 or dm <= 0:
        return float("nan")
    return 45000 * rpm ** -0.83 * dm ** -0.5 if rpm < 1000 else 4500 * rpm ** -0.5 * dm ** -0.5


ROUGH = [("N1", .025, "Superacabado, lapeado fino", "Bloques patrón"), ("N2", .05, "Lapeado, bruñido fino", "Calibres"),
         ("N3", .1, "Lapeado, rectificado fino", "Pistas de rodamientos"), ("N4", .2, "Rectificado fino, bruñido", "Muñones, cilindros hidráulicos"),
         ("N5", .4, "Rectificado", "Asientos de precisión, vástagos, retenes"), ("N6", .8, "Rectificado, torneado fino", "Asientos de rodamientos, flancos"),
         ("N7", 1.6, "Torneado y fresado de acabado", "Alojamientos, ajustes"), ("N8", 3.2, "Torneado, fresado", "Contacto sin movimiento, chaveteros"),
         ("N9", 6.3, "Desbaste", "Apoyos no críticos"), ("N10", 12.5, "Desbaste, taladrado", "Superficies libres"),
         ("N11", 25, "Aserrado", "Sin función"), ("N12", 50, "Fundición, oxicorte", "En bruto")]

IP_SOLID = ["Sin protección", "Objetos > 50 mm", "Objetos > 12,5 mm (dedos)", "Objetos > 2,5 mm", "Objetos > 1 mm", "Protegido contra polvo", "Estanco al polvo"]
IP_WATER = [("0", "Sin protección"), ("1", "Goteo vertical"), ("2", "Goteo inclinado 15°"), ("3", "Lluvia"), ("4", "Salpicaduras"),
            ("5", "Chorros de agua"), ("6", "Chorros potentes"), ("7", "Inmersión temporal"), ("8", "Inmersión continua"),
            ("9K", "Lavado a alta presión y temperatura")]
CORROSIVITY = [("C1", "Muy baja", "Interiores con calefacción y aire limpio."), ("C2", "Baja", "Rural poco contaminada; interiores con condensación ocasional."),
               ("C3", "Media", "Urbana e industrial moderada; costa de baja salinidad; alimentos."),
               ("C4", "Alta", "Industrial y costera moderada; plantas químicas, piscinas."),
               ("C5", "Muy alta", "Industrial con alta humedad; costa con alta salinidad."), ("CX", "Extrema", "Offshore e industria extrema.")]
CLEANLINESS = [("Servoválvulas", "16/14/11"), ("Válvulas proporcionales", "17/15/12"), ("Bombas de pistones variables", "17/15/13"),
               ("Bombas de paletas", "18/16/13"), ("Bombas de engranes", "19/17/14"), ("Válvulas direccionales", "19/17/14"),
               ("Cilindros", "20/18/15"), ("Rodamientos de bolas", "15/13/10"), ("Rodamientos de rodillos", "16/14/12"),
               ("Cojinetes de deslizamiento", "17/15/13"), ("Reductores industriales", "17/15/12"), ("Turbinas de vapor", "17/15/12"),
               ("Aceite nuevo en tambor (típico)", "21/19/16")]

# ----------------------------------------------------------------------------- Herramientas de taller


def align_reverse(rs, rm, span, to_front, feet):
    s = max(span, 1)
    y0, y1 = rs / 2, -rm / 2
    k = (y1 - y0) / s
    f, r = s + to_front, s + to_front + feet
    y = lambda x: y0 + k * x  # noqa: E731
    return dict(offset=y(s / 2), angle=k * 100, front=-y(f), rear=-y(r))


def align_rimface(rim, face, dia, to_front, feet):
    y0, k = -rim / 2, face / max(dia, 1)
    y = lambda x: y0 + k * x  # noqa: E731
    return dict(offset=y0, angle=k * 100, front=-y(to_front), rear=-y(to_front + feet))


def align_tol(rpm):
    for lim, t in ((1000, (.07, .13, .06, .10)), (2000, (.05, .10, .05, .08)), (3000, (.03, .07, .04, .07)), (4000, (.02, .05, .03, .06))):
        if rpm < lim:
            return t
    return (.01, .03, .02, .04)


def align_verdict(p, rpm):
    t = align_tol(rpm)
    o, a = abs(p["offset"]), abs(p["angle"])
    if o <= t[0] and a <= t[2]:
        return "Excelente", 0
    if o <= t[1] and a <= t[3]:
        return "Aceptable", 1
    return "Corregir", 2


LEAK_HOLES = [0.5, 1, 1.5, 2, 3, 4, 5, 6]


def leak_flow(d, bar, cd=0.8, temp=20):
    area = math.pi / 4 * (d / 1000) ** 2
    p0 = (bar + 1.01325) * 1e5
    return 0.0404 * cd * area * p0 / math.sqrt(temp + 273.15) / 1.204 * 60


def poisson(k, lam):
    if lam <= 0:
        return 1.0 if k == 0 else 0.0
    return math.exp(-lam) * lam ** k / math.factorial(k)


def spares(units, mtbf, lead, hpd, service):
    if mtbf <= 0:
        return 0, 0, 1
    lam = units * lead * hpd / mtbf
    s, acc = 0, poisson(0, lam)
    while acc < service and s < 200:
        s += 1
        acc += poisson(s, lam)
    return lam, s, min(acc, 1)


def lcc(new_price, new_maint, new_energy, old_maint, growth, old_energy, downtime, salvage, rate, years):
    keep, rep = 0.0, new_price - salvage
    rows, be = [(0, 0.0, rep)], None
    for y in range(1, max(int(years), 1) + 1):
        df = (1 + rate / 100) ** y
        keep += (old_maint * (1 + growth / 100) ** (y - 1) + old_energy + downtime) / df
        rep += (new_maint + new_energy) / df
        rows.append((y, keep, rep))
        if be is None and rep <= keep:
            be = y
    return rows, be, keep, rep


def linfit(x, y):
    n = len(x)
    if n < 2:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    if sxx <= 0:
        return None
    b = sxy / sxx
    return my - b * mx, b, (sxy * sxy / (sxx * syy) if syy > 0 else 1)


def prognosis(days, values, alarm):
    lin = linfit(days, values)
    if not lin:
        return None
    best = dict(a=lin[0], b=lin[1], r2=lin[2], exp=False)
    if all(v > 0 for v in values):
        ex = linfit(days, [math.log(v) for v in values])
        if ex and ex[2] > lin[2] + 0.02:
            best = dict(a=math.exp(ex[0]), b=ex[1], r2=ex[2], exp=True)
    if best["exp"]:
        val = lambda d: best["a"] * math.exp(best["b"] * d)  # noqa: E731
        day = math.log(alarm / best["a"]) / best["b"] if best["b"] > 0 and best["a"] > 0 else None
    else:
        val = lambda d: best["a"] + best["b"] * d  # noqa: E731
        day = (alarm - best["a"]) / best["b"] if best["b"] > 0 else None
    best["value"], best["day"] = val, day
    return best


FAULTS = {
    "Desbalance": dict(peaks=[(1, 1, "1X"), (2, .12, "2X"), (3, .05, "3X")], noise=.03,
                       sym="Pico dominante a 1X radial; poca vibración axial; fase estable con ~90° entre horizontal y vertical.",
                       conf="Mide fase en ambos apoyos; si la amplitud crece con el cuadrado de la velocidad, es desbalance.",
                       fix="Limpiar el rotor y balancear (Normas ISO → Balanceo)."),
    "Desalineación": dict(peaks=[(1, .6, "1X"), (2, .9, "2X"), (3, .35, "3X")], noise=.03,
                          sym="1X y 2X altos (a menudo 2X > 1X); vibración axial alta; fase axial ~180° a través del acople.",
                          conf="Mide axial y fase a través del acople; verifica con relojes o láser.",
                          fix="Corregir pie cojo y alinear con la herramienta de Alineación."),
    "Holgura mecánica": dict(peaks=[(.5, .25, "½X"), (1, .5, "1X"), (1.5, .2, "1½X"), (2, .45, "2X"), (3, .4, "3X"), (4, .35, "4X"), (5, .3, "5X"), (6, .25, "6X")],
                             noise=.08, sym="Muchos armónicos de 1X y subarmónicos; forma de onda con impactos; fase inestable.",
                             conf="Revisa pernos, pie cojo y holguras de rodamiento en eje y alojamiento.", fix="Apretar al par, corregir pie cojo, cambiar piezas gastadas."),
    "Rodamiento dañado": dict(peaks=[(1, .3, "1X"), (3.58, .5, "BPFO"), (7.16, .35, "2×BPFO"), (10.74, .22, "3×BPFO")], noise=.12,
                              sym="Picos no sincrónicos (BPFO, BPFI, BSF) y armónicos; mejor en envolvente; ruido de alta frecuencia.",
                              conf="Compara con las frecuencias de la Biblioteca; usa el estetoscopio.", fix="Planificar el cambio y buscar la causa raíz (lubricación, montaje, carga)."),
    "Engrane dañado": dict(peaks=[(1, .4, "1X"), (20, .8, "GMF"), (19, .3, "GMF−1X"), (21, .3, "GMF+1X"), (40, .35, "2GMF")], noise=.03,
                           sym="Frecuencia de engrane con bandas laterales a la velocidad del eje dañado.",
                           conf="Busca impactos una vez por vuelta en la forma de onda; inspecciona con boroscopio.", fix="Cambiar el par; revisar lubricante y contacto."),
    "Falla eléctrica": dict(peaks=[(1, .35, "1X"), (2, .9, "2FL")], noise=.03,
                            sym="Pico a 2× frecuencia de línea (120 Hz) que desaparece al cortar la energía.",
                            conf="Corta la energía y observa si el pico cae al instante; análisis de corriente.", fix="Revisar entrehierro, voltajes y barras del rotor."),
    "Cavitación": dict(peaks=[(1, .3, "1X"), (5, .35, "Paso álabes")], noise=.35,
                       sym="Ruido aleatorio de banda ancha en alta frecuencia; sonido de grava.",
                       conf="Compara NPSH disponible y requerido; revisa filtros de succión.", fix="Aumentar NPSH disponible o reducir caudal."),
    "Banda floja": dict(peaks=[(.4, .7, "1X banda"), (.8, .4, "2X banda"), (1, .3, "1X")], noise=.03,
                        sym="Picos por debajo de 1X a la frecuencia de la banda y armónicos.", conf="Revisa tensión, desgaste y alineación de poleas.",
                        fix="Tensionar, alinear y cambiar el juego completo."),
}

ENERGY = {"Eléctrica": "Intentar arrancar y medir ausencia de tensión con multímetro probado.",
          "Neumática": "Manómetro en 0 bar después de purgar.", "Hidráulica": "Manómetro en 0 bar; acumuladores descargados.",
          "Mecánica": "Partes detenidas y calzadas; resortes liberados.", "Térmica": "Superficie < 45 °C medida.",
          "Química": "Línea drenada, lavada y con brida ciega.", "Gravedad": "Carga apoyada en el piso o soportes.",
          "Vapor": "Válvulas bloqueadas, purga abierta, presión 0."}
LOTO_STEPS = ["Identificar todas las energías del equipo.", "Avisar a operadores y personas afectadas.", "Apagar con el mando normal.",
              "Aislar cada fuente de energía.", "Poner candado y tarjeta personal en cada punto.", "Liberar o retener energías almacenadas.",
              "Verificar energía cero: intentar arrancar y medir.", "Hacer el trabajo.", "Retirar herramientas, reinstalar guardas y avisar.",
              "Retirar candados (cada quien el suyo) y energizar."]
