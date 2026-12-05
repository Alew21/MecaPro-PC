"""Motor de cálculo de MecaPro (mismas fórmulas que la app de iPhone).

Referencias: Shigley (Diseño en ingeniería mecánica, 9.ª/10.ª ed.), ISO 281, ISO 286-1,
ISO 898-1, ISO 4406, ISO 10816-3, AISC.
"""
from __future__ import annotations

import math

INF = float("inf")


def inv(x: float) -> float:
    if x != x:
        return float("nan")
    return INF if x <= 0 else 1.0 / x


# ----------------------------------------------------------------------------- Unidades

def _lin(symbol, name, factor):
    return (symbol, name, lambda v, f=factor: v * f, lambda v, f=factor: v / f)


UNITS = {
    "Longitud": [_lin("m", "metro", 1), _lin("mm", "milímetro", 1e-3), _lin("cm", "centímetro", 1e-2),
                 _lin("µm", "micrómetro", 1e-6), _lin("km", "kilómetro", 1e3), _lin("in", "pulgada", 0.0254),
                 _lin("ft", "pie", 0.3048), _lin("yd", "yarda", 0.9144), _lin("mi", "milla", 1609.344)],
    "Masa": [_lin("kg", "kilogramo", 1), _lin("g", "gramo", 1e-3), _lin("t", "tonelada", 1e3),
             _lin("lb", "libra", 0.45359237), _lin("oz", "onza", 0.028349523125), _lin("slug", "slug", 14.59390294)],
    "Fuerza": [_lin("N", "newton", 1), _lin("kN", "kilonewton", 1e3), _lin("MN", "meganewton", 1e6),
               _lin("kgf", "kilogramo-fuerza", 9.80665), _lin("lbf", "libra-fuerza", 4.4482216152605),
               _lin("kip", "kilolibra", 4448.2216152605)],
    "Presión y esfuerzo": [_lin("MPa", "megapascal", 1e6), _lin("Pa", "pascal", 1), _lin("kPa", "kilopascal", 1e3),
                           _lin("GPa", "gigapascal", 1e9), _lin("bar", "bar", 1e5), _lin("atm", "atmósfera", 101325),
                           _lin("psi", "lbf/in²", 6894.757293168), _lin("ksi", "kilolibra/in²", 6894757.293168),
                           _lin("kgf/cm²", "kgf/cm²", 98066.5), _lin("mmHg", "mm de mercurio", 133.322387415),
                           _lin("mca", "metro columna de agua", 9806.65)],
    "Par": [_lin("N·m", "newton-metro", 1), _lin("N·mm", "newton-milímetro", 1e-3), _lin("kN·m", "kilonewton-metro", 1e3),
            _lin("kgf·m", "kgf-metro", 9.80665), _lin("lbf·ft", "libra-pie", 1.3558179483314),
            _lin("lbf·in", "libra-pulgada", 0.1129848290276)],
    "Potencia": [_lin("kW", "kilovatio", 1e3), _lin("W", "vatio", 1), _lin("hp", "caballo de fuerza", 745.69987158227),
                 _lin("CV", "caballo de vapor", 735.49875), _lin("BTU/h", "BTU por hora", 0.29307107017)],
    "Energía": [_lin("J", "julio", 1), _lin("kJ", "kilojulio", 1e3), _lin("kWh", "kilovatio-hora", 3.6e6),
                _lin("cal", "caloría", 4.184), _lin("kcal", "kilocaloría", 4184), _lin("BTU", "BTU", 1055.05585262)],
    "Temperatura": [("°C", "Celsius", lambda v: v + 273.15, lambda v: v - 273.15),
                    ("°F", "Fahrenheit", lambda v: (v - 32) * 5 / 9 + 273.15, lambda v: (v - 273.15) * 9 / 5 + 32),
                    ("K", "kelvin", lambda v: v, lambda v: v),
                    ("°R", "Rankine", lambda v: v * 5 / 9, lambda v: v * 9 / 5)],
    "Caudal": [_lin("L/min", "litros por minuto", 1 / 60000), _lin("m³/s", "m³ por segundo", 1),
               _lin("L/s", "litros por segundo", 1e-3), _lin("m³/h", "m³ por hora", 1 / 3600),
               _lin("gpm", "galón US por minuto", 6.30901964e-5), _lin("cfm", "pie³ por minuto", 4.71947443e-4)],
    "Velocidad angular": [_lin("rpm", "revoluciones por minuto", 2 * math.pi / 60), _lin("rad/s", "rad por segundo", 1),
                          _lin("Hz", "revoluciones por segundo", 2 * math.pi)],
}


def convert(category: str, value: float, src: str):
    units = UNITS[category]
    base = next(u for u in units if u[0] == src)[2](value)
    return [(u[0], u[1], u[3](base)) for u in units]


# ----------------------------------------------------------------------------- Esfuerzos

def plane_stress(sx, sy, txy):
    c = (sx + sy) / 2
    r = math.hypot((sx - sy) / 2, txy)
    s1, s2 = c + r, c - r
    theta = 0.5 * math.degrees(math.atan2(2 * txy, sx - sy))
    vm = math.sqrt(max(sx * sx - sx * sy + sy * sy + 3 * txy * txy, 0))
    tau_abs = max(abs(s1 - s2), abs(s1), abs(s2)) / 2
    return dict(c=c, r=r, s1=s1, s2=s2, theta=theta, vm=vm, tau_abs=tau_abs)


def circular_section(d, di, axial_kn, moment_nm, torque_nm):
    di = min(max(di, 0), d * 0.999)
    area = math.pi / 4 * (d * d - di * di)
    inertia = math.pi / 64 * (d ** 4 - di ** 4)
    polar = 2 * inertia
    sa = axial_kn * 1000 / area if area > 0 else float("nan")
    sb = moment_nm * 1000 * (d / 2) / inertia if inertia > 0 else float("nan")
    tt = torque_nm * 1000 * (d / 2) / polar if polar > 0 else float("nan")
    smax = abs(sa) + abs(sb)
    return dict(area=area, inertia=inertia, polar=polar, sa=sa, sb=sb, tau=tt,
                vm=math.sqrt(smax ** 2 + 3 * tt ** 2), tresca=math.sqrt(smax ** 2 + 4 * tt ** 2))


# ----------------------------------------------------------------------------- Fatiga

FINISH = {"Esmerilado": (1.58, -0.085), "Maquinado o estirado en frío": (4.51, -0.265),
          "Laminado en caliente": (57.7, -0.718), "Como sale de forja": (272, -0.995)}
LOAD_KC = {"Flexión": 1.0, "Axial": 0.85, "Torsión": 0.59}
RELIABILITY_KE = {"50 %": 1.0, "90 %": 0.897, "95 %": 0.868, "99 %": 0.814, "99,9 %": 0.753,
                  "99,99 %": 0.702, "99,999 %": 0.659, "99,9999 %": 0.620}


def marin_ka(sut, finish):
    a, b = FINISH[finish]
    return min(a * sut ** b, 1.0) if sut > 0 else 1.0


def marin_kb(d, load):
    if load == "Axial" or d <= 2.79:
        return 1.0
    if d <= 51:
        return 1.24 * d ** -0.107
    return 1.51 * min(d, 254) ** -0.157


def marin_kd(temp_c):
    tf = temp_c * 9 / 5 + 32
    if tf <= 70:
        return 1.0
    t = min(tf, 1000)
    return 0.975 + 0.432e-3 * t - 0.115e-5 * t ** 2 + 0.104e-8 * t ** 3 - 0.595e-12 * t ** 4


def fraction_f(sut):
    if sut < 490:
        return 0.9
    s = min(sut, 1400)
    return 1.06 - 4.1e-4 * s + 1.5e-7 * s * s


def gerber_n(sa, sm, se, sut):
    if sa <= 0 and sm <= 0:
        return INF
    if sm <= 0:
        return se / sa
    if sa <= 0:
        return sut / sm
    k = 2 * sm * se / (sut * sa)
    return 0.5 * (sut / sm) ** 2 * (sa / se) * (-1 + math.sqrt(1 + k * k))


def fatigue(sut, sy, finish, load, d, temp, reliability, kf_misc, sigma_a, sigma_m, Kf):
    r = dict(ka=marin_ka(sut, finish), kb=marin_kb(d, load), kc=LOAD_KC[load], kd=marin_kd(temp),
             ke=RELIABILITY_KE[reliability], kf=kf_misc)
    r["se_prime"] = 0.5 * sut if sut <= 1400 else 700
    r["se"] = r["ka"] * r["kb"] * r["kc"] * r["kd"] * r["ke"] * r["kf"] * r["se_prime"]
    sut_e = 0.67 * sut if load == "Torsión" else sut
    sy_e = 0.577 * sy if load == "Torsión" else sy
    r["sut_e"], r["sy_e"] = sut_e, sy_e
    sa = abs(sigma_a) * Kf
    sm = sigma_m * Kf
    smp = max(sm, 0)
    se = r["se"]
    r["sa"], r["sm"] = sa, sm
    r["goodman"] = inv(sa / se + smp / sut_e) if se > 0 else 0
    r["soderberg"] = inv(sa / se + smp / sy_e) if se > 0 else 0
    r["asme"] = inv(math.hypot(sa / se, smp / sy_e)) if se > 0 else 0
    r["langer"] = inv((sa + abs(sm)) / sy_e)
    r["gerber"] = gerber_n(sa, smp, se, sut_e) if se > 0 else 0
    r["sigma_rev"] = INF if smp >= sut_e else sa / (1 - smp / sut_e)
    r["cycles"] = None
    if r["sigma_rev"] > se > 0:
        fs = fraction_f(sut) * sut_e
        a = fs * fs / se
        b = -math.log10(fs / se) / 3
        r["cycles"] = (r["sigma_rev"] / a) ** (1 / b) if math.isfinite(r["sigma_rev"]) and b < 0 else 0
    return r


# ----------------------------------------------------------------------------- Ejes

def shaft(ma, mm, ta, tm, kf, kfs, se, sut, sy, n, d_check):
    ma, mm, ta, tm = kf * ma * 1000, kf * mm * 1000, kfs * ta * 1000, kfs * tm * 1000
    A = math.sqrt(4 * ma * ma + 3 * ta * ta)
    B = math.sqrt(4 * mm * mm + 3 * tm * tm)
    k = 16 * n / math.pi
    r = {}
    if min(se, sut, sy) <= 0:
        return r
    r["goodman"] = (k * (A / se + B / sut)) ** (1 / 3)
    r["soderberg"] = (k * (A / se + B / sy)) ** (1 / 3)
    if A > 0:
        q = 2 * B * se / (A * sut)
        r["gerber"] = (8 * n * A / (math.pi * se) * (1 + math.sqrt(1 + q * q))) ** (1 / 3)
    else:
        r["gerber"] = (k * B / sut) ** (1 / 3)
    r["asme"] = (k * math.sqrt((2 * ma / se) ** 2 + 3 * (ta / se) ** 2 + (2 * mm / sy) ** 2 + 3 * (tm / sy) ** 2)) ** (1 / 3)
    if d_check > 0:
        d3 = math.pi * d_check ** 3
        sap, smp = 16 * A / d3, 16 * B / d3
        smax = 16 * math.sqrt(4 * (ma + mm) ** 2 + 3 * (ta + tm) ** 2) / d3
        r.update(sap=sap, smp=smp, smax=smax, n_goodman=inv(sap / se + smp / sut),
                 n_asme=inv(math.hypot(sap / se, smp / sy)), n_yield=inv(smax / sy))
    return r


# ----------------------------------------------------------------------------- Vigas

BEAM_CASES = ["Voladizo · carga en el extremo", "Voladizo · carga distribuida",
              "Simplemente apoyada · carga puntual", "Simplemente apoyada · carga distribuida",
              "Doblemente empotrada · carga distribuida"]

IPE = {"IPE 100": (100, 171, 8.1), "IPE 120": (120, 318, 10.4), "IPE 140": (140, 541, 12.9),
       "IPE 160": (160, 869, 15.8), "IPE 180": (180, 1317, 18.8), "IPE 200": (200, 1943, 22.4),
       "IPE 220": (220, 2772, 26.2), "IPE 240": (240, 3892, 30.7), "IPE 270": (270, 5790, 36.1),
       "IPE 300": (300, 8356, 42.2)}


def section_props(kind, b, h, d, di, ipe, i_cm4, c_mm):
    if kind == "Rectangular":
        return b * h ** 3 / 12, h / 2
    if kind == "Circular maciza":
        return math.pi * d ** 4 / 64, d / 2
    if kind == "Tubo circular":
        di = min(max(di, 0), d * 0.999)
        return math.pi * (d ** 4 - di ** 4) / 64, d / 2
    if kind == "Perfil IPE":
        hh, ix, _ = IPE[ipe]
        return ix * 1e4, hh / 2
    return i_cm4 * 1e4, c_mm


def beam(case, L, F, a, w, E, inertia, c):
    """L m, F kN, a m, w kN/m, E GPa, I mm⁴, c mm. Devuelve muestras (x, V N, M N·m, y m)."""
    if L <= 0 or E <= 0 or inertia <= 0:
        return None
    f, q = F * 1000, w * 1000
    ei = E * 1e9 * inertia * 1e-12
    pos = min(max(a, 0), L)
    b = L - pos

    def ev(x, right=False):
        if case == BEAM_CASES[0]:
            return f, f * (x - L), f * x * x * (x - 3 * L) / (6 * ei)
        if case == BEAM_CASES[1]:
            return q * (L - x), -q * (L - x) ** 2 / 2, q * x * x * (4 * L * x - x * x - 6 * L * L) / (24 * ei)
        if case == BEAM_CASES[2]:
            r1, r2 = f * b / L, f * pos / L
            if x < pos or (x == pos and not right):
                return r1, r1 * x, f * b * x * (x * x + b * b - L * L) / (6 * ei * L)
            return -r2, f * pos * (L - x) / L, f * pos * (L - x) * (x * x + pos * pos - 2 * L * x) / (6 * ei * L)
        if case == BEAM_CASES[3]:
            return q * (L / 2 - x), q * x * (L - x) / 2, q * x * (2 * L * x * x - x ** 3 - L ** 3) / (24 * ei)
        return q * (L / 2 - x), q * (6 * L * x - 6 * x * x - L * L) / 12, -q * x * x * (L - x) ** 2 / (24 * ei)

    xs = [L * i / 200 for i in range(201)]
    if case == BEAM_CASES[2]:
        xs = sorted(set(xs + [pos]))
    samples = []
    for x in xs:
        samples.append((x,) + ev(x))
        if case == BEAM_CASES[2] and x == pos:
            samples.append((x,) + ev(x, True))
    vmax = max(abs(s[1]) for s in samples)
    mmax = max(abs(s[2]) for s in samples)
    ymax = max(abs(s[3]) for s in samples)
    if case == BEAM_CASES[2]:
        mmax = max(mmax, f * pos * b / L)
    reactions = {
        BEAM_CASES[0]: dict(R=f, M=f * L), BEAM_CASES[1]: dict(R=q * L, M=q * L * L / 2),
        BEAM_CASES[2]: dict(R1=f * b / L, R2=f * pos / L), BEAM_CASES[3]: dict(R1=q * L / 2, R2=q * L / 2),
        BEAM_CASES[4]: dict(R1=q * L / 2, R2=q * L / 2, M=q * L * L / 12)}[case]
    sigma = mmax * 1000 * c / inertia
    return dict(samples=samples, vmax=vmax, mmax=mmax, ymax=ymax, sigma=sigma, reactions=reactions)


# ----------------------------------------------------------------------------- Engranes

LEWIS = [(12, .245), (13, .261), (14, .277), (15, .290), (16, .296), (17, .303), (18, .309), (19, .314),
         (20, .322), (21, .328), (22, .331), (24, .337), (26, .346), (28, .353), (30, .359), (34, .371),
         (38, .384), (43, .397), (50, .409), (60, .422), (75, .435), (100, .447), (150, .460), (300, .472),
         (400, .480)]

KV = {"Perfil fundido": lambda v: (3.05 + v) / 3.05, "Cortado o fresado": lambda v: (6.1 + v) / 6.1,
      "Fresa madre o cepillado": lambda v: (3.56 + math.sqrt(v)) / 3.56,
      "Rasurado o esmerilado": lambda v: math.sqrt((5.56 + math.sqrt(v)) / 5.56)}


def lewis_y(z):
    if z <= LEWIS[0][0]:
        return LEWIS[0][1]
    if z >= LEWIS[-1][0]:
        return LEWIS[-1][1]
    for (z0, y0), (z1, y1) in zip(LEWIS, LEWIS[1:]):
        if z <= z1:
            return y0 + (z - z0) / (z1 - z0) * (y1 - y0)
    return LEWIS[-1][1]


def min_pinion(ratio, phi_deg):
    s2 = math.sin(math.radians(phi_deg)) ** 2
    m = max(ratio, 1)
    return math.ceil(2 / ((1 + 2 * m) * s2) * (m + math.sqrt(m * m + (1 + 2 * m) * s2)))


def gears(m, z1, z2, phi, rpm1, p_kw, face, profile, s_allow):
    z1, z2 = max(int(round(z1)), 1), max(int(round(z2)), 1)
    ph = math.radians(phi)
    d1, d2 = m * z1, m * z2
    r = dict(ratio=z2 / z1, d1=d1, d2=d2, da1=d1 + 2 * m, da2=d2 + 2 * m, df1=d1 - 2.5 * m, df2=d2 - 2.5 * m,
             db1=d1 * math.cos(ph), db2=d2 * math.cos(ph), center=(d1 + d2) / 2, pitch=math.pi * m,
             rpm2=rpm1 * z1 / z2, v=math.pi * d1 * rpm1 / 60000)
    p = p_kw * 1000
    w1 = rpm1 * 2 * math.pi / 60
    r["t1"] = p / w1 if w1 > 0 else 0
    r["t2"] = r["t1"] * r["ratio"]
    r["wt"] = p / r["v"] if r["v"] > 0 else 0
    r["wr"] = r["wt"] * math.tan(ph)
    r["zmin"] = min_pinion(r["ratio"], phi)
    ra1, rb1, ra2, rb2 = r["da1"] / 2, r["db1"] / 2, r["da2"] / 2, r["db2"] / 2
    line = math.sqrt(max(ra1 ** 2 - rb1 ** 2, 0)) + math.sqrt(max(ra2 ** 2 - rb2 ** 2, 0)) - r["center"] * math.sin(ph)
    r["mc"] = line / (math.pi * m * math.cos(ph))
    r["Y"] = lewis_y(z1)
    r["kv"] = KV[profile](r["v"])
    r["sigma"] = r["kv"] * r["wt"] / (face * m * r["Y"]) if face > 0 and m > 0 else 0
    r["n"] = s_allow / r["sigma"] if r["sigma"] > 0 else INF
    return r


# ----------------------------------------------------------------------------- Pernos

THREADS = {"M5 × 0,8": (5, 14.2), "M6 × 1": (6, 20.1), "M8 × 1,25": (8, 36.6), "M10 × 1,5": (10, 58.0),
           "M12 × 1,75": (12, 84.3), "M14 × 2": (14, 115), "M16 × 2": (16, 157), "M20 × 2,5": (20, 245),
           "M24 × 3": (24, 353), "M30 × 3,5": (30, 561), "M36 × 4": (36, 817)}
CLASSES = {"4.6": (225, 400, 240), "4.8": (310, 420, 340), "5.8": (380, 520, 420), "8.8": None,
           "9.8": (650, 900, 720), "10.9": (830, 1040, 940), "12.9": (970, 1220, 1100)}
K_FACTOR = {"General (0,20)": 0.20, "Sin recubrimiento, negro (0,30)": 0.30, "Galvanizado (0,20)": 0.20,
            "Lubricado (0,18)": 0.18, "Cadmiado (0,16)": 0.16}


def bolts(thread, cls, permanent, kname, load_kn, count, c):
    d, at = THREADS[thread]
    sp, sut, sy = CLASSES[cls] or ((580, 800, 640) if d <= 16 else (600, 830, 660))
    fp = at * sp
    fi = (0.90 if permanent else 0.75) * fp
    torque = K_FACTOR[kname] * fi * d / 1000
    p = load_kn * 1000 / max(round(count), 1)
    c = min(max(c, 0), 1)
    return dict(sp=sp, sut=sut, sy=sy, at=at, fp=fp, fi=fi, torque=torque, p=p, fb=c * p + fi,
                fm=(1 - c) * p - fi, n_yield=fp / (c * p + fi), n_load=(fp - fi) / (c * p) if c * p > 0 else INF,
                n_sep=fi / (p * (1 - c)) if p * (1 - c) > 0 else INF)


# ----------------------------------------------------------------------------- Resortes

SPRING_MAT = {"Alambre de piano A228": (2211, 0.145, 0.45, 81.0), "Estirado duro A227": (1783, 0.190, 0.45, 79.3),
              "Templado en aceite A229": (1855, 0.187, 0.50, 77.2), "Cromo-vanadio A232": (2005, 0.168, 0.50, 77.2),
              "Cromo-silicio A401": (1974, 0.108, 0.50, 77.2)}
SPRING_ENDS = ["Simples", "Simples y esmerilados", "Escuadrados", "Escuadrados y esmerilados"]


def springs(mat, ends, d, D, na, g, force, l0):
    if d <= 0 or D <= d or na <= 0 or g <= 0:
        return None
    a, m, ratio, _ = SPRING_MAT[mat]
    c = D / d
    kb = (4 * c + 2) / (4 * c - 3)
    k = d ** 4 * g * 1000 / (8 * D ** 3 * na)
    tau = kb * 8 * force * D / (math.pi * d ** 3)
    sut = a / d ** m
    ssy = ratio * sut
    nt = {"Simples": na, "Simples y esmerilados": na + 1}.get(ends, na + 2)
    ls = d * (nt + 1) if ends in ("Simples", "Escuadrados") else d * nt
    r = dict(c=c, kb=kb, k=k, y=force / k, tau=tau, sut=sut, ssy=ssy, n=ssy / tau if tau > 0 else INF, nt=nt, ls=ls)
    if l0 > ls:
        fs = k * (l0 - ls)
        taus = kb * 8 * fs * D / (math.pi * d ** 3)
        r.update(fs=fs, taus=taus, ns=ssy / taus if taus > 0 else INF)
    return r


# ----------------------------------------------------------------------------- Fluidos

FLUIDS = {"Agua a 20 °C": (1.004, 998), "Aceite ISO VG 32 a 40 °C": (32, 870), "Aceite ISO VG 46 a 40 °C": (46, 875),
          "Aceite ISO VG 68 a 40 °C": (68, 880), "Aire a 20 °C, 1 atm": (15.1, 1.204)}
ROUGHNESS = {"Tubo estirado, cobre, PVC": 0.0015, "Acero comercial": 0.045, "Hierro galvanizado": 0.15,
             "Hierro fundido": 0.26, "Concreto": 1.0}


def colebrook(re_, rel):
    sj = math.log10(rel / 3.7 + 5.74 / re_ ** 0.9)
    f = 0.25 / sj ** 2
    for _ in range(30):
        f = 1 / (-2 * math.log10(rel / 3.7 + 2.51 / (re_ * math.sqrt(f)))) ** 2
    return f


def pipe(q_lmin, d_mm, length, eps_mm, nu_cst, rho):
    q, d = q_lmin / 60000, d_mm / 1000
    v = q / (math.pi * d * d / 4)
    re_ = v * d / (nu_cst * 1e-6)
    if re_ <= 0:
        return dict(v=0, re=0, regime="Sin flujo", f=0, dp=0, hf=0, power=0)
    if re_ < 2300:
        regime, f = "Laminar", 64 / re_
    else:
        regime = "Transición (f aproximado)" if re_ < 4000 else "Turbulento"
        f = colebrook(re_, eps_mm / d_mm)
    dp = f * (length / d) * rho * v * v / 2
    return dict(v=v, re=re_, regime=regime, f=f, dp=dp, hf=dp / (rho * 9.80665), power=dp * q)


ISO_UPPER = [0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64, 1.3, 2.5, 5, 10, 20, 40, 80, 160, 320, 640, 1300, 2500,
             5000, 1e4, 2e4, 4e4, 8e4, 1.6e5, 3.2e5, 6.4e5, 1.3e6, 2.5e6]


def iso4406(count):
    if count <= 0:
        return 0
    for i, u in enumerate(ISO_UPPER):
        if count <= u:
            return i
    return 29


# ----------------------------------------------------------------------------- Rodamientos y transmisiones

A1 = {"90 %": 1.0, "95 %": 0.64, "96 %": 0.55, "97 %": 0.47, "98 %": 0.37, "99 %": 0.25}


def bearing_life(ball, c, c0, fr, fa, x, y, rpm, rel, aiso, life_h):
    p = x * fr + y * fa
    if p <= 0 or c <= 0:
        return None
    a = 3.0 if ball else 10 / 3
    l10 = (c / p) ** a
    l10h = l10 * 1e6 / (60 * rpm) if rpm > 0 else 0
    factor = A1[rel] * aiso
    creq = p * (life_h * 60 * rpm / 1e6 / factor) ** (1 / a) if factor > 0 and rpm > 0 else 0
    p0 = max(fr, 0.6 * fr + 0.5 * fa)
    return dict(p=p, l10=l10, l10h=l10h, lnm=factor * l10h, creq=creq, s0=c0 / p0 if c0 > 0 and p0 > 0 else None)


def belts(d, D, C, rpm, p_kw, f):
    small, large = min(d, D), max(d, D)
    phi = math.asin(min((large - small) / (2 * C), 1))
    th = math.pi - 2 * phi
    v = math.pi * d * rpm / 60000
    r = dict(ratio=D / d, rpm2=rpm * d / D, v=v, length=2 * C + math.pi * (large + small) / 2 + (large - small) ** 2 / (4 * C),
             wrap_s=math.degrees(th), wrap_l=math.degrees(math.pi + 2 * phi), f1=0, f2=0, fi=0, load=0)
    if v > 0:
        e = math.exp(f * th)
        r["f2"] = p_kw * 1000 / v / (e - 1)
        r["f1"] = r["f2"] * e
        r["fi"] = (r["f1"] + r["f2"]) / 2
        r["load"] = math.sqrt(r["f1"] ** 2 + r["f2"] ** 2 - 2 * r["f1"] * r["f2"] * math.cos(th))
    return r


CHAINS = {"ANSI 25": 6.35, "ANSI 35": 9.525, "ANSI 40": 12.7, "ANSI 50": 15.875, "ANSI 60": 19.05,
          "ANSI 80": 25.4, "ANSI 100": 31.75, "ANSI 120": 38.1, "ANSI 140": 44.45, "ANSI 160": 50.8}


def chains(size, n1, n2, C, rpm, p_kw):
    p = CHAINS[size]
    z1, z2 = max(round(n1), 6), max(round(n2), 6)
    v = z1 * p * rpm / 60000
    cp = C / p
    raw = 2 * cp + (z1 + z2) / 2 + (z2 - z1) ** 2 / (4 * math.pi ** 2 * cp)
    links = math.ceil(raw)
    links += links % 2
    a = (z1 + z2) / 2 - links
    k = (z2 - z1) / (2 * math.pi)
    disc = a * a - 8 * k * k
    ang = math.pi / z1
    return dict(ratio=z2 / z1, rpm2=rpm * z1 / z2, d1=p / math.sin(math.pi / z1), d2=p / math.sin(math.pi / z2),
                v=v, links=links, center=p / 4 * (-a + math.sqrt(disc)) if disc >= 0 else 0,
                tension=p_kw * 1000 / v if v > 0 else 0,
                chordal=ang * (1 / math.sin(ang) - 1 / math.tan(ang)) * 100, z1=z1)


KEY_TABLE = [(8, 2, 2), (10, 3, 3), (12, 4, 4), (17, 5, 5), (22, 6, 6), (30, 8, 7), (38, 10, 8), (44, 12, 8),
             (50, 14, 9), (58, 16, 10), (65, 18, 11), (75, 20, 12), (85, 22, 14), (95, 25, 14), (110, 28, 16),
             (130, 32, 18)]


def key_size(d):
    for dmax, w, h in KEY_TABLE:
        if d <= dmax:
            return w, h
    return 36, 20


def keys(d, torque, w, h, length, sy, n_design):
    F = 2 * torque * 1000 / d
    tau = F / (w * length)
    sig = F / (length * h / 2)
    ssy = 0.577 * sy
    return dict(F=F, tau=tau, sigma=sig, n_shear=ssy / tau, n_bearing=sy / sig,
                lmin=max(n_design * F / (w * ssy), 2 * n_design * F / (h * sy)))


ELECTRODES = {"E60XX": (427, 345), "E70XX": (482, 393), "E80XX": (551, 462), "E90XX": (620, 531),
              "E100XX": (689, 600), "E120XX": (827, 737)}


def welds(force_kn, leg, length, electrode, n_design):
    sut, sy = ELECTRODES[electrode]
    t = 0.707 * leg
    tau = force_kn * 1000 / (t * length)
    allow = 0.30 * sut
    return dict(throat=t, tau=tau, allow=allow, n_code=allow / tau, n_static=0.577 * sy / tau,
                lreq=n_design * force_kn * 1000 / (t * allow))


FIT_RANGES = [(1, 3), (3, 6), (6, 10), (10, 18), (18, 30), (30, 50), (50, 80), (80, 120), (120, 180),
              (180, 250), (250, 315), (315, 400), (400, 500)]
FIT_PRESETS = {"H11/d11": (11, "d", 11, "Holgura amplia: piezas que giran libres"),
               "H9/d9": (9, "d", 9, "Giratorio libre: gran velocidad, cojinetes"),
               "H8/f7": (8, "f", 7, "Giratorio: cojinetes de deslizamiento"),
               "H7/g6": (7, "g", 6, "Deslizante preciso: guías, pasadores"),
               "H7/h6": (7, "h", 6, "Localización con holgura mínima"),
               "H7/js6": (7, "js", 6, "Transición: montaje a mano o mazo"),
               "H7/k6": (7, "k", 6, "Transición: poleas, engranes con cuña"),
               "H7/m6": (7, "m", 6, "Transición apretada: aros de rodamientos"),
               "H7/n6": (7, "n", 6, "Transición a interferencia: montaje a prensa")}


def it_grade(g, dm):
    i = 0.45 * dm ** (1 / 3) + 0.001 * dm
    return round({5: 7, 6: 10, 7: 16, 8: 25, 9: 40, 10: 64, 11: 100, 12: 160}[g] * i)


def _rd(v):
    return round(v / 5) * 5 if v > 45 else round(v)


def fit(d, hole, letter, sg):
    rng = next((r for r in FIT_RANGES if 0 < d <= r[1]), None)
    if rng is None:
        return None
    dm = math.sqrt(rng[0] * rng[1])
    its, ith = it_grade(sg, dm), it_grade(hole, dm)
    if letter in "defg" and letter != "":
        coef = {"d": (16, .44), "e": (11, .41), "f": (5.5, .41), "g": (2.5, .34)}[letter]
        es = -_rd(coef[0] * dm ** coef[1])
        ei = es - its
    elif letter == "h":
        es, ei = 0, -its
    elif letter == "js":
        es = round(its / 2)
        ei = -es
    else:
        ei = {"k": round(0.6 * dm ** (1 / 3)) if 4 <= sg <= 7 else 0,
              "m": it_grade(7, dm) - it_grade(6, dm), "n": round(5 * dm ** 0.34)}[letter]
        es = ei + its
    cmax, cmin = ith - ei, 0 - es
    kind = "Ajuste con holgura" if cmin >= 0 else ("Ajuste con interferencia" if cmax <= 0 else "Ajuste de transición")
    return dict(range=rng, ES=ith, EI=0, es=es, ei=ei, cmax=cmax, cmin=cmin, kind=kind)


MOUNTS = {"Empotrado – libre (K = 2)": 2, "Articulado – articulado (K = 1)": 1,
          "Empotrado – articulado (K = 0,7)": 0.7, "Empotrado – guiado (K = 0,5)": 0.5}


def cylinder(bore, rod, p_bar, q_lmin, stroke, eff, mount, e_gpa):
    rod = min(max(rod, 0), bore * 0.99)
    ap, ar = math.pi * bore ** 2 / 4, math.pi * (bore ** 2 - rod ** 2) / 4
    q = q_lmin / 60000
    fe, fr = p_bar * 0.1 * ap * eff, p_bar * 0.1 * ar * eff
    ve, vr = q / (ap * 1e-6), q / (ar * 1e-6)
    r = dict(ap=ap, ar=ar, fe=fe, fr=fr, ve=ve, vr=vr, te=stroke / 1000 / ve if ve > 0 else 0,
             tr=stroke / 1000 / vr if vr > 0 else 0, power=p_bar * q_lmin / 600, pcr=0, nb=float("nan"))
    if rod > 0 and stroke > 0:
        le = MOUNTS[mount] * stroke
        r["pcr"] = math.pi ** 2 * e_gpa * 1000 * (math.pi * rod ** 4 / 64) / le ** 2
        r["nb"] = r["pcr"] / fe if fe > 0 else INF
    return r


def pump(q_m3h, head, rho, eta_p, eta_m, alt, pv, zs, hf, npshr):
    g = 9.80665
    ph = rho * g * q_m3h / 3600 * head / 1000
    patm = 101.325 * max(1 - 2.25577e-5 * alt, 0.01) ** 5.25588
    npsha = (patm - pv) * 1000 / (rho * g) + zs - hf
    shaft_ = ph / eta_p if eta_p > 0 else 0
    return dict(ph=ph, shaft=shaft_, elec=shaft_ / eta_m if eta_m > 0 else 0, patm=patm, npsha=npsha,
                margin=npsha - npshr)


# ----------------------------------------------------------------------------- Mantenimiento

def kpi(op_h, failures, repair_h, mission_h):
    n = max(failures, 0)
    mtbf = op_h / n if n > 0 else INF
    mttr = repair_h / n if n > 0 else 0
    a = mtbf / (mtbf + mttr) if math.isfinite(mtbf) else 1
    rel = math.exp(-mission_h / mtbf) if math.isfinite(mtbf) and mtbf > 0 else 1
    return dict(mtbf=mtbf, mttr=mttr, a=a, r=rel, lam=1 / mtbf if math.isfinite(mtbf) and mtbf > 0 else 0)


def oee(planned, downtime, ideal_cycle, total, good):
    run = max(planned - downtime, 0)
    a = run / planned if planned > 0 else 0
    p = min(ideal_cycle * total / run, 1) if run > 0 else 0
    q = good / total if total > 0 else 0
    return dict(a=a, p=p, q=q, oee=a * p * q)


def bearing_freq(rpm, n, bd, pd, angle):
    f = rpm / 60
    r = bd / pd * math.cos(math.radians(angle)) if pd > 0 else 0
    return dict(f=f, ftf=f / 2 * (1 - r), bpfo=n * f / 2 * (1 - r), bpfi=n * f / 2 * (1 + r),
                bsf=pd / (2 * bd) * f * (1 - r * r) if bd > 0 else 0)


LUB_K = {"Bolas (radial)": 10, "Rodillos cilíndricos": 5, "Rodillos a rótula o cónicos": 1}


def lubrication(family, d, D, B, rpm, temp):
    base = LUB_K[family] * (14e6 / (rpm * math.sqrt(d)) - 4 * d) if rpm > 0 and d > 0 else 0
    factor = 0.5 ** (max(temp - 70, 0) / 15)
    return dict(grams=0.005 * D * B, interval=base * factor, factor=factor)
