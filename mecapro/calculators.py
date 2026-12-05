"""Definición declarativa de las calculadoras de ingeniería (entradas, cálculo, resultados y gráfica)."""
from __future__ import annotations

import math

from . import engine as E

NUM, CHOICE, BOOL = "num", "choice", "bool"


def f(v, d=2, unit=""):
    if v is None:
        return "—"
    if isinstance(v, str):
        return v
    if v != v:
        return "—"
    if math.isinf(v):
        return "∞"
    a = abs(v)
    if a != 0 and (a >= 1e7 or a < 1e-3):
        s = f"{v:.3e}"
    else:
        s = f"{v:,.{d}f}".replace(",", " ")
    return f"{s} {unit}".strip()


def sf(n):
    """Resultado de factor de seguridad con color semáforo."""
    if n is None or n != n:
        return ("—", None)
    col = "red" if n < 1 else ("amber" if n < 1.5 else "green")
    return (f(n, 2), col)


def N(key, label, default, unit="", step=None):
    return (NUM, key, label, default, unit, step)


def C(key, label, options, default=None):
    return (CHOICE, key, label, list(options), default or list(options)[0])


def B(key, label, default=False):
    return (BOOL, key, label, default)


MATERIAL_PRESET = "material"


# --------------------------------------------------------------------------- cálculos

def c_stress(v):
    r = E.plane_stress(v["sx"], v["sy"], v["txy"])
    n_vm = v["sy_mat"] / r["vm"] if r["vm"] > 0 else math.inf
    n_tr = v["sy_mat"] / (2 * r["tau_abs"]) if r["tau_abs"] > 0 else math.inf
    res = [("σ₁", f(r["s1"], 2, "MPa")), ("σ₂", f(r["s2"], 2, "MPa")), ("Ángulo principal θp", f(r["theta"], 2, "°")),
           ("τ máx en el plano", f(r["r"], 2, "MPa")), ("τ máx absoluto", f(r["tau_abs"], 2, "MPa")),
           ("von Mises σ'", f(r["vm"], 2, "MPa")), ("n (von Mises)",) + sf(n_vm), ("n (Tresca)",) + sf(n_tr)]

    def plot(ax):
        t = [i * math.pi / 90 for i in range(181)]
        ax.plot([r["c"] + r["r"] * math.cos(a) for a in t], [r["r"] * math.sin(a) for a in t], lw=2.2, color="#33D6F5")
        ax.plot([v["sx"], v["sy"]], [-v["txy"], v["txy"]], "o-", color="#FFB547", lw=1.5)
        ax.plot([r["s1"], r["s2"]], [0, 0], "o", color="#3DDC97", ms=7)
        ax.axhline(0, color="#22315A", lw=1)
        ax.axvline(0, color="#22315A", lw=1)
        ax.set_aspect("equal", adjustable="datalim")
        ax.set_xlabel("σ (MPa)")
        ax.set_ylabel("τ (MPa)  (horario +)")
        ax.set_title("Círculo de Mohr")
        ax.invert_yaxis()
    return res, plot


def c_section(v):
    r = E.circular_section(v["d"], v["di"], v["axial"], v["m"], v["t"])
    return [("Área", f(r["area"], 1, "mm²")), ("I", f(r["inertia"], 0, "mm⁴")), ("J", f(r["polar"], 0, "mm⁴")),
            ("σ axial", f(r["sa"], 2, "MPa")), ("σ flexión", f(r["sb"], 2, "MPa")), ("τ torsión", f(r["tau"], 2, "MPa")),
            ("σ' von Mises", f(r["vm"], 2, "MPa")), ("n von Mises",) + sf(v["sy"] / r["vm"] if r["vm"] else math.inf),
            ("n Tresca",) + sf(v["sy"] / r["tresca"] if r["tresca"] else math.inf)], None


def c_fatigue(v):
    r = E.fatigue(v["sut"], v["sy"], v["finish"], v["load"], v["d"], v["temp"], v["rel"], v["kf_misc"],
                  v["sa"], v["sm"], v["Kf"])
    res = [("ka · kb · kc", f"{r['ka']:.3f} · {r['kb']:.3f} · {r['kc']:.2f}"),
           ("kd · ke · kf", f"{r['kd']:.3f} · {r['ke']:.3f} · {r['kf']:.2f}"),
           ("Se' (probeta)", f(r["se_prime"], 1, "MPa")), ("Se (pieza)", f(r["se"], 1, "MPa")),
           ("n Goodman",) + sf(r["goodman"]), ("n Gerber",) + sf(r["gerber"]), ("n ASME elíptico",) + sf(r["asme"]),
           ("n Soderberg",) + sf(r["soderberg"]), ("n fluencia (Langer)",) + sf(r["langer"]),
           ("Vida estimada", "Vida infinita" if r["cycles"] is None else f(r["cycles"], 0, "ciclos"))]

    def plot(ax):
        se, sut, sy = r["se"], r["sut_e"], r["sy_e"]
        xs = [sut * i / 100 for i in range(101)]
        ax.plot([0, sut], [se, 0], color="#33D6F5", lw=2, label="Goodman")
        ax.plot(xs, [se * (1 - (x / sut) ** 2) for x in xs], color="#3DDC97", lw=2, label="Gerber")
        xa = [x for x in xs if x <= sy]
        ax.plot(xa, [se * math.sqrt(max(1 - (x / sy) ** 2, 0)) for x in xa], color="#A479FF", lw=2, label="ASME")
        ax.plot([0, sy], [se, 0], color="#FF6FB5", lw=1.5, ls="--", label="Soderberg")
        ax.plot([0, sy], [sy, 0], color="#FF7A59", lw=1.5, ls=":", label="Langer")
        ax.plot([max(r["sm"], 0)], [r["sa"]], "o", color="#FFB547", ms=9, label="Punto de carga")
        ax.set_xlim(0, sut * 1.05)
        ax.set_ylim(0, max(sy, se) * 1.1)
        ax.set_xlabel("σm (MPa)")
        ax.set_ylabel("σa (MPa)")
        ax.set_title("Diagrama de fatiga")
        ax.legend(fontsize=8, facecolor="#111A33", edgecolor="#22315A", labelcolor="#EAF1FF")
    return res, plot


def c_shaft(v):
    r = E.shaft(v["ma"], v["mm"], v["ta"], v["tm"], v["kf"], v["kfs"], v["se"], v["sut"], v["sy"], v["n"], v["dchk"])
    if not r:
        return [("Error", "Revisa Se, Sut y Sy")], None
    res = [("d mínimo Goodman", f(r["goodman"], 2, "mm")), ("d mínimo Gerber", f(r["gerber"], 2, "mm")),
           ("d mínimo ASME", f(r["asme"], 2, "mm")), ("d mínimo Soderberg", f(r["soderberg"], 2, "mm"))]
    if "sap" in r:
        res += [("σ'a", f(r["sap"], 1, "MPa")), ("σ'm", f(r["smp"], 1, "MPa")), ("n Goodman (d dado)",) + sf(r["n_goodman"]),
                ("n ASME (d dado)",) + sf(r["n_asme"]), ("n fluencia (d dado)",) + sf(r["n_yield"])]
    return res, None


def c_beam(v):
    inertia, c = E.section_props(v["sec"], v["b"], v["h"], v["d"], v["di"], v["ipe"], v["icm4"], v["cmm"])
    r = E.beam(v["case"], v["L"], v["F"], v["a"], v["w"], v["E"], inertia, c)
    if not r:
        return [("Error", "Datos inválidos")], None
    res = [(k, f(val / 1000, 2, "kN·m" if k == "M" else "kN")) for k, val in r["reactions"].items()]
    res += [("Cortante máx", f(r["vmax"] / 1000, 2, "kN")), ("Momento máx", f(r["mmax"] / 1000, 3, "kN·m")),
            ("Deflexión máx", f(r["ymax"] * 1000, 3, "mm")), ("L / δ", f(v["L"] / r["ymax"], 0) if r["ymax"] else "∞"),
            ("I sección", f(inertia, 0, "mm⁴")), ("σ flexión máx", f(r["sigma"], 1, "MPa")),
            ("n fluencia",) + sf(v["sy"] / r["sigma"] if r["sigma"] else math.inf)]

    def plot(axes):
        xs = [s[0] for s in r["samples"]]
        for ax, idx, col, name, sc in ((axes[0], 1, "#33D6F5", "V (kN)", 1e-3), (axes[1], 2, "#A479FF", "M (kN·m)", 1e-3),
                                       (axes[2], 3, "#3DDC97", "y (mm)", 1e3)):
            ys = [s[idx] * sc for s in r["samples"]]
            ax.fill_between(xs, ys, color=col, alpha=0.18)
            ax.plot(xs, ys, color=col, lw=2)
            ax.axhline(0, color="#22315A", lw=1)
            ax.set_ylabel(name)
        axes[2].set_xlabel("x (m)")
        axes[0].set_title("Diagramas de cortante, momento y deflexión")
    return res, ("multi3", plot)


def c_gears(v):
    r = E.gears(v["m"], v["z1"], v["z2"], v["phi"], v["rpm"], v["p"], v["b"], v["prof"], v["sall"])
    res = [("Relación i", f(r["ratio"], 3)), ("d₁ / d₂ primitivo", f"{r['d1']:.1f} / {r['d2']:.1f} mm"),
           ("da₁ / da₂ exterior", f"{r['da1']:.1f} / {r['da2']:.1f} mm"), ("Distancia entre centros", f(r["center"], 2, "mm")),
           ("Paso circular", f(r["pitch"], 3, "mm")), ("rpm salida", f(r["rpm2"], 1, "rpm")),
           ("Velocidad de paso", f(r["v"], 2, "m/s")), ("Par piñón / rueda", f"{r['t1']:.1f} / {r['t2']:.1f} N·m"),
           ("Wt tangencial", f(r["wt"], 0, "N")), ("Wr radial", f(r["wr"], 0, "N")),
           ("Relación de contacto", f(r["mc"], 3)), ("Z mín. sin interferencia", str(r["zmin"])),
           ("Kv · Y Lewis", f"{r['kv']:.3f} · {r['Y']:.3f}"), ("σ Lewis", f(r["sigma"], 1, "MPa")), ("n flexión",) + sf(r["n"])]
    if round(v["z1"]) < r["zmin"]:
        res.append(("⚠ Interferencia", f"Use al menos {r['zmin']} dientes"))
    return res, None


def c_bolts(v):
    r = E.bolts(v["thread"], v["cls"], v["perm"], v["k"], v["P"], v["n"], v["c"])
    return [("Sp / Sut / Sy", f"{r['sp']} / {r['sut']} / {r['sy']} MPa"), ("At", f(r["at"], 1, "mm²")),
            ("Carga de prueba Fp", f(r["fp"] / 1000, 2, "kN")), ("Precarga Fi", f(r["fi"] / 1000, 2, "kN")),
            ("Par de apriete", f(r["torque"], 1, "N·m")), ("Carga por perno", f(r["p"] / 1000, 2, "kN")),
            ("Fuerza en perno Fb", f(r["fb"] / 1000, 2, "kN")), ("n fluencia",) + sf(r["n_yield"]),
            ("n carga", ) + sf(r["n_load"]), ("n separación",) + sf(r["n_sep"])], None


def c_springs(v):
    r = E.springs(v["mat"], v["ends"], v["d"], v["D"], v["na"], E.SPRING_MAT[v["mat"]][3], v["F"], v["L0"])
    if not r:
        return [("Error", "Revisa d, D y Na")], None
    res = [("Índice C", f(r["c"], 2)), ("Kb (Bergsträsser)", f(r["kb"], 4)), ("Rigidez k", f(r["k"], 3, "N/mm")),
           ("Deflexión", f(r["y"], 2, "mm")), ("τ", f(r["tau"], 1, "MPa")), ("Sut alambre", f(r["sut"], 0, "MPa")),
           ("Ssy", f(r["ssy"], 0, "MPa")), ("n carga",) + sf(r["n"]), ("Espiras totales", f(r["nt"], 1)),
           ("Longitud sólida", f(r["ls"], 2, "mm"))]
    if "ns" in r:
        res += [("Fuerza a sólido", f(r["fs"], 1, "N")), ("n a sólido",) + sf(r["ns"])]
    if r["c"] < 4 or r["c"] > 12:
        res.append(("⚠ Índice", "Recomendado 4 ≤ C ≤ 12"))
    return res, None


def c_pipe(v):
    nu, rho = E.FLUIDS[v["fluid"]]
    r = E.pipe(v["q"], v["d"], v["L"], E.ROUGHNESS[v["rough"]], nu, rho)
    return [("Velocidad", f(r["v"], 3, "m/s")), ("Reynolds", f(r["re"], 0)), ("Régimen", r["regime"]),
            ("Factor f (Darcy)", f(r["f"], 5)), ("Caída de presión", f(r["dp"] / 1000, 3, "kPa")),
            ("Pérdida hf", f(r["hf"], 3, "m")), ("Potencia perdida", f(r["power"], 1, "W"))], None


def c_iso(v):
    codes = [E.iso4406(v[k]) for k in ("c4", "c6", "c14")]
    code = "/".join(str(c) for c in codes)
    tgt = [int(x) for x in v["target"].split("/")]
    ok = all(a <= b for a, b in zip(codes, tgt))
    return [("Código ISO 4406", code), ("Objetivo", v["target"]),
            ("Estado", ("Cumple el objetivo", "green") if ok else ("Fuera de objetivo: filtrar", "red"))], None


def c_bearing(v):
    r = E.bearing_life(v["type"] == "Bolas", v["C"], v["C0"], v["Fr"], v["Fa"], v["X"], v["Y"], v["rpm"], v["rel"],
                       v["aiso"], v["Lh"])
    if not r:
        return [("Error", "Revisa C y cargas")], None
    return [("Carga equivalente P", f(r["p"], 2, "kN")), ("L10", f(r["l10"], 1, "millones de rev")),
            ("L10h", f(r["l10h"], 0, "h")), ("Lnm ajustada", f(r["lnm"], 0, "h")),
            ("C requerida para la vida objetivo", f(r["creq"], 2, "kN")),
            ("s0 estático",) + (sf(r["s0"]) if r["s0"] else ("—",)),
            ("Estado", ("Cumple la vida objetivo", "green") if r["lnm"] >= v["Lh"] else ("No cumple", "red"))], None


def c_belts(v):
    r = E.belts(v["d"], v["D"], v["C"], v["rpm"], v["p"], v["mu"])
    return [("Relación", f(r["ratio"], 3)), ("rpm conducida", f(r["rpm2"], 1)), ("Velocidad de banda", f(r["v"], 2, "m/s")),
            ("Longitud de banda", f(r["length"], 1, "mm")), ("Ángulo de abrazo menor", f(r["wrap_s"], 1, "°")),
            ("F1 / F2", f"{r['f1']:.0f} / {r['f2']:.0f} N"), ("Tensión inicial", f(r["fi"], 0, "N")),
            ("Carga sobre el eje", f(r["load"], 0, "N"))], None


def c_chains(v):
    r = E.chains(v["size"], v["z1"], v["z2"], v["C"], v["rpm"], v["p"])
    res = [("Relación", f(r["ratio"], 3)), ("rpm salida", f(r["rpm2"], 1)), ("Dp piñón / rueda", f"{r['d1']:.1f} / {r['d2']:.1f} mm"),
           ("Velocidad", f(r["v"], 2, "m/s")), ("Eslabones (par)", str(r["links"])), ("Centros reales", f(r["center"], 1, "mm")),
           ("Tensión", f(r["tension"], 0, "N")), ("Variación cordal", f(r["chordal"], 2, "%"))]
    if r["z1"] < 17:
        res.append(("⚠ Piñón", "Se recomiendan ≥ 17 dientes"))
    return res, None


def c_keys(v):
    w, h = E.key_size(v["d"])
    if v["auto"]:
        v["w"], v["h"] = w, h
    r = E.keys(v["d"], v["T"], v["w"], v["h"], v["L"], v["sy"], v["n"])
    return [("Chaveta DIN 6885 sugerida", f"{w} × {h} mm"), ("Fuerza en la chaveta", f(r["F"], 0, "N")),
            ("τ cortante", f(r["tau"], 1, "MPa")), ("σ aplastamiento", f(r["sigma"], 1, "MPa")),
            ("n cortante",) + sf(r["n_shear"]), ("n aplastamiento",) + sf(r["n_bearing"]),
            ("Longitud mínima", f(r["lmin"], 1, "mm"))], None


def c_welds(v):
    r = E.welds(v["F"], v["h"], v["L"], v["el"], v["n"])
    return [("Garganta t", f(r["throat"], 2, "mm")), ("τ en garganta", f(r["tau"], 1, "MPa")),
            ("τ permisible (AWS 0,30 Sut)", f(r["allow"], 1, "MPa")), ("n código",) + sf(r["n_code"]),
            ("n estático", ) + sf(r["n_static"]), ("Longitud requerida", f(r["lreq"], 1, "mm"))], None


def c_fits(v):
    hole, letter, sg, desc = E.FIT_PRESETS[v["fit"]]
    r = E.fit(v["d"], hole, letter, sg)
    if not r:
        return [("Error", "Diámetro fuera de 1–500 mm")], None
    return [("Tipo", r["kind"]), ("Uso típico", desc), ("Rango ISO", f"{r['range'][0]}–{r['range'][1]} mm"),
            ("Agujero ES / EI", f"+{r['ES']} / {r['EI']} µm"), ("Eje es / ei", f"{r['es']:+d} / {r['ei']:+d} µm"),
            ("Agujero", f"{v['d'] + r['EI'] / 1000:.3f} – {v['d'] + r['ES'] / 1000:.3f} mm"),
            ("Eje", f"{v['d'] + r['ei'] / 1000:.3f} – {v['d'] + r['es'] / 1000:.3f} mm"),
            ("Holgura máx / mín", f"{r['cmax']:+d} / {r['cmin']:+d} µm")], None


def c_cyl(v):
    r = E.cylinder(v["D"], v["d"], v["p"], v["q"], v["s"], v["eta"], v["mount"], 200)
    res = [("Área pistón / anular", f"{r['ap']:.0f} / {r['ar']:.0f} mm²"), ("Fuerza de empuje", f(r["fe"] / 1000, 2, "kN")),
           ("Fuerza de retracción", f(r["fr"] / 1000, 2, "kN")), ("Velocidad salida", f(r["ve"], 3, "m/s")),
           ("Velocidad retorno", f(r["vr"], 3, "m/s")), ("Tiempo salida / retorno", f"{r['te']:.2f} / {r['tr']:.2f} s"),
           ("Potencia hidráulica", f(r["power"], 2, "kW"))]
    if r["pcr"]:
        res += [("Carga de pandeo Euler", f(r["pcr"] / 1000, 1, "kN")), ("n pandeo",) + sf(r["nb"])]
    return res, None


def c_pump(v):
    r = E.pump(v["q"], v["H"], v["rho"], v["etap"] / 100, v["etam"] / 100, v["alt"], v["pv"], v["zs"], v["hf"], v["npshr"])
    return [("Potencia hidráulica", f(r["ph"], 2, "kW")), ("Potencia al eje", f(r["shaft"], 2, "kW")),
            ("Potencia eléctrica", f(r["elec"], 2, "kW")), ("Presión atmosférica", f(r["patm"], 2, "kPa")),
            ("NPSH disponible", f(r["npsha"], 2, "m")),
            ("Margen NPSH", (f(r["margin"], 2, "m"), "green" if r["margin"] >= 1 else ("amber" if r["margin"] >= 0 else "red")))], None


def c_bfreq(v):
    r = E.bearing_freq(v["rpm"], v["n"], v["bd"], v["pd"], v["ang"])
    res = [("1× giro", f(r["f"], 2, "Hz")), ("FTF (jaula)", f(r["ftf"], 2, "Hz")), ("BPFO (pista exterior)", f(r["bpfo"], 2, "Hz")),
           ("BPFI (pista interior)", f(r["bpfi"], 2, "Hz")), ("BSF (elemento)", f(r["bsf"], 2, "Hz"))]

    def plot(ax):
        names = ["1×", "FTF", "BPFO", "BPFI", "BSF", "2×BPFO", "2×BPFI"]
        vals = [r["f"], r["ftf"], r["bpfo"], r["bpfi"], r["bsf"], 2 * r["bpfo"], 2 * r["bpfi"]]
        cols = ["#5C85FF", "#A479FF", "#33D6F5", "#FF7A59", "#3DDC97", "#33D6F5", "#FF7A59"]
        for nm, x, c in zip(names, vals, cols):
            ax.vlines(x, 0, 1 if "2×" not in nm else 0.55, color=c, lw=2.5)
            ax.text(x, 1.04 if "2×" not in nm else 0.6, nm, color=c, ha="center", fontsize=8)
        ax.set_ylim(0, 1.2)
        ax.set_yticks([])
        ax.set_xlabel("Frecuencia (Hz)")
        ax.set_title("Mapa de frecuencias de defecto")
    return res, plot


def c_lub(v):
    r = E.lubrication(v["fam"], v["d"], v["D"], v["B"], v["rpm"], v["T"])
    return [("Cantidad de grasa (G = 0,005·D·B)", f(r["grams"], 1, "g")), ("Intervalo de relubricación", f(r["interval"], 0, "h")),
            ("Equivalente a 24 h/día", f(r["interval"] / 24, 0, "días")), ("Factor por temperatura", f(r["factor"], 2))], None


def c_vib(v):
    zones = {"Clase I (≤ 15 kW)": (0.71, 1.8, 4.5), "Clase II (15–75 kW)": (1.12, 2.8, 7.1),
             "Grupo 2 rígido (15–300 kW)": (1.4, 2.8, 4.5), "Grupo 2 flexible (15–300 kW)": (2.3, 4.5, 7.1),
             "Grupo 1 rígido (> 300 kW)": (2.3, 4.5, 7.1), "Grupo 1 flexible (> 300 kW)": (3.5, 7.1, 11.0)}
    a, b, c = zones[v["cls"]]
    x = v["vel"]
    zone = ("A · Nueva / excelente", "green") if x <= a else (("B · Aceptable sin restricción", "green") if x <= b else
                                                              (("C · Insatisfactoria: planificar intervención", "amber") if x <= c
                                                               else ("D · Peligrosa: puede causar daño", "red")))

    def plot(ax):
        top = max(c * 1.4, x * 1.15)
        for lo, hi, col, nm in ((0, a, "#3DDC97", "A"), (a, b, "#7BE0B0", "B"), (b, c, "#FFB547", "C"), (c, top, "#FF4D6A", "D")):
            ax.barh(0, hi - lo, left=lo, color=col, alpha=0.75, height=0.5)
            ax.text((lo + hi) / 2, 0, nm, ha="center", va="center", color="#04101F", fontweight="bold")
        ax.plot([x], [0.42], "v", color="#EAF1FF", ms=14)
        ax.set_yticks([])
        ax.set_xlim(0, top)
        ax.set_xlabel("Velocidad RMS (mm/s)")
        ax.set_title("Zonas de severidad ISO 10816-3")
    return [("Zona", zone), ("Límites A/B · B/C · C/D", f"{a} · {b} · {c} mm/s")], plot


def c_kpi(v):
    r = E.kpi(v["op"], v["nf"], v["rep"], v["mis"])
    o = E.oee(v["plan"], v["down"], v["cyc"] / 60, v["tot"], v["good"])
    return [("MTBF", f(r["mtbf"], 1, "h")), ("MTTR", f(r["mttr"], 2, "h")), ("Disponibilidad inherente", f(r["a"] * 100, 2, "%")),
            ("Tasa de fallas λ", f(r["lam"], 5, "fallas/h")), (f"Confiabilidad a {v['mis']:.0f} h", f(r["r"] * 100, 2, "%")),
            ("OEE · Disponibilidad", f(o["a"] * 100, 1, "%")), ("OEE · Rendimiento", f(o["p"] * 100, 1, "%")),
            ("OEE · Calidad", f(o["q"] * 100, 1, "%")),
            ("OEE", (f(o["oee"] * 100, 1, "%"), "green" if o["oee"] >= 0.85 else ("amber" if o["oee"] >= 0.6 else "red")))], None


def c_units(v):
    rows = E.convert(v["cat"], v["val"], v["src"])
    return [(f"{name} ({sym})", f(val, 6)) for sym, name, val in rows], None


# --------------------------------------------------------------------------- especificaciones

SPECS = [
    dict(id="esfuerzos", cat="Resistencia", title="Esfuerzos y círculo de Mohr", icon="◎",
         desc="Esfuerzo plano: principales, cortante máximo, von Mises y Tresca.", fn=c_stress, material=True,
         inputs=[N("sx", "σx", 80, "MPa"), N("sy", "σy", -40, "MPa"), N("txy", "τxy", 30, "MPa"), N("sy_mat", "Sy material", 350, "MPa")]),
    dict(id="seccion", cat="Resistencia", title="Sección circular combinada", icon="◉",
         desc="Eje macizo o hueco con carga axial, flexión y torsión.", fn=c_section, material=True,
         inputs=[N("d", "Diámetro exterior", 40, "mm"), N("di", "Diámetro interior", 0, "mm"), N("axial", "Carga axial", 10, "kN"),
                 N("m", "Momento flector", 400, "N·m"), N("t", "Par torsor", 300, "N·m"), N("sy", "Sy material", 350, "MPa")]),
    dict(id="fatiga", cat="Resistencia", title="Fatiga (Marin + criterios)", icon="∿",
         desc="Límite de resistencia corregido y Goodman, Gerber, ASME, Soderberg y Langer.", fn=c_fatigue, material=True,
         inputs=[N("sut", "Sut", 690, "MPa"), N("sy", "Sy", 580, "MPa"), C("finish", "Acabado", E.FINISH, "Maquinado o estirado en frío"),
                 C("load", "Tipo de carga", E.LOAD_KC), N("d", "Diámetro", 30, "mm"), N("temp", "Temperatura", 25, "°C"),
                 C("rel", "Confiabilidad", E.RELIABILITY_KE), N("kf_misc", "kf varios", 1.0), N("sa", "σa nominal", 150, "MPa"),
                 N("sm", "σm nominal", 100, "MPa"), N("Kf", "Kf concentración", 1.0)]),
    dict(id="ejes", cat="Diseño de elementos", title="Diseño de ejes (DE)", icon="⟷",
         desc="Diámetro mínimo con Goodman, Gerber, ASME y Soderberg (Shigley cap. 7).", fn=c_shaft,
         inputs=[N("ma", "Ma alternante", 70, "N·m"), N("mm", "Mm medio", 0, "N·m"), N("ta", "Ta alternante", 0, "N·m"),
                 N("tm", "Tm medio", 45, "N·m"), N("kf", "Kf", 1.7), N("kfs", "Kfs", 1.5), N("se", "Se", 200, "MPa"),
                 N("sut", "Sut", 700, "MPa"), N("sy", "Sy", 560, "MPa"), N("n", "n de diseño", 2.0),
                 N("dchk", "Verificar d (0 = no)", 0, "mm")]),
    dict(id="vigas", cat="Resistencia", title="Vigas: V, M y deflexión", icon="▬",
         desc="Cinco casos clásicos con perfiles IPE, rectangulares y tubulares.", fn=c_beam,
         inputs=[C("case", "Caso", E.BEAM_CASES, E.BEAM_CASES[2]), N("L", "Luz L", 3, "m"), N("F", "Carga puntual F", 10, "kN"),
                 N("a", "Posición a", 1.5, "m"), N("w", "Carga distribuida w", 5, "kN/m"), N("E", "E", 200, "GPa"),
                 C("sec", "Sección", ["Perfil IPE", "Rectangular", "Circular maciza", "Tubo circular", "Personalizada"]),
                 C("ipe", "Perfil IPE", E.IPE, "IPE 200"), N("b", "b (rect.)", 50, "mm"), N("h", "h (rect.)", 100, "mm"),
                 N("d", "d (circular)", 60, "mm"), N("di", "di (tubo)", 50, "mm"), N("icm4", "I personalizada", 1000, "cm⁴"),
                 N("cmm", "c personalizada", 100, "mm"), N("sy", "Sy", 250, "MPa")]),
    dict(id="engranes", cat="Transmisión", title="Engranes rectos", icon="⚙",
         desc="Geometría, fuerzas, relación de contacto, interferencia y esfuerzo de Lewis.", fn=c_gears,
         inputs=[N("m", "Módulo", 3, "mm"), N("z1", "Dientes piñón", 20), N("z2", "Dientes rueda", 60), N("phi", "Ángulo de presión", 20, "°"),
                 N("rpm", "rpm piñón", 1450, "rpm"), N("p", "Potencia", 7.5, "kW"), N("b", "Ancho de cara", 30, "mm"),
                 C("prof", "Fabricación", E.KV, "Fresa madre o cepillado"), N("sall", "σ permisible", 200, "MPa")]),
    dict(id="pernos", cat="Uniones", title="Pernos y apriete", icon="⬢",
         desc="Precarga, par de apriete y factores de seguridad (ISO 898-1).", fn=c_bolts,
         inputs=[C("thread", "Rosca", E.THREADS, "M12 × 1,75"), C("cls", "Clase", E.CLASSES, "8.8"), B("perm", "Unión permanente"),
                 C("k", "Factor K", E.K_FACTOR), N("P", "Carga externa total", 20, "kN"), N("n", "Número de pernos", 4),
                 N("c", "Rigidez C", 0.25)]),
    dict(id="soldaduras", cat="Uniones", title="Soldadura de filete", icon="⌇",
         desc="Esfuerzo en garganta y longitud requerida (AWS).", fn=c_welds,
         inputs=[N("F", "Fuerza", 50, "kN"), N("h", "Cateto", 6, "mm"), N("L", "Longitud total", 200, "mm"),
                 C("el", "Electrodo", E.ELECTRODES, "E70XX"), N("n", "n de diseño", 2)]),
    dict(id="chavetas", cat="Uniones", title="Chavetas (DIN 6885)", icon="▭",
         desc="Corte y aplastamiento, longitud mínima.", fn=c_keys,
         inputs=[N("d", "Diámetro del eje", 40, "mm"), N("T", "Par", 300, "N·m"), B("auto", "Usar sección DIN sugerida", True),
                 N("w", "Ancho b", 12, "mm"), N("h", "Altura h", 8, "mm"), N("L", "Longitud", 40, "mm"), N("sy", "Sy chaveta", 350, "MPa"),
                 N("n", "n de diseño", 2)]),
    dict(id="ajustes", cat="Tolerancias", title="Ajustes ISO 286", icon="⊟",
         desc="Desviaciones, límites y holguras de los ajustes más usados.", fn=c_fits,
         inputs=[N("d", "Diámetro nominal", 50, "mm"), C("fit", "Ajuste", E.FIT_PRESETS, "H7/g6")]),
    dict(id="resortes", cat="Diseño de elementos", title="Resortes de compresión", icon="≋",
         desc="Rigidez, esfuerzo corregido, longitud sólida y seguridad.", fn=c_springs,
         inputs=[C("mat", "Material", E.SPRING_MAT), C("ends", "Extremos", E.SPRING_ENDS, "Escuadrados y esmerilados"),
                 N("d", "Diámetro alambre", 2, "mm"), N("D", "Diámetro medio", 20, "mm"), N("na", "Espiras activas", 10),
                 N("F", "Fuerza", 50, "N"), N("L0", "Longitud libre", 60, "mm")]),
    dict(id="rodamientos", cat="Transmisión", title="Vida de rodamientos (ISO 281)", icon="◌",
         desc="L10, Lnm ajustada, capacidad requerida y seguridad estática.", fn=c_bearing,
         inputs=[C("type", "Tipo", ["Bolas", "Rodillos"]), N("C", "C dinámica", 30.7, "kN"), N("C0", "C0 estática", 16.6, "kN"),
                 N("Fr", "Fr radial", 3, "kN"), N("Fa", "Fa axial", 0, "kN"), N("X", "X", 1), N("Y", "Y", 0),
                 N("rpm", "Velocidad", 1500, "rpm"), C("rel", "Confiabilidad", E.A1), N("aiso", "a_ISO", 1),
                 N("Lh", "Vida objetivo", 20000, "h")]),
    dict(id="bandas", cat="Transmisión", title="Bandas en V / planas", icon="⊂⊃",
         desc="Longitud, abrazo, tensiones (Euler-Eytelwein) y carga sobre ejes.", fn=c_belts,
         inputs=[N("d", "Polea motriz", 125, "mm"), N("D", "Polea conducida", 250, "mm"), N("C", "Distancia entre centros", 500, "mm"),
                 N("rpm", "rpm motriz", 1750), N("p", "Potencia", 5.5, "kW"), N("mu", "Coef. efectivo f", 0.5)]),
    dict(id="cadenas", cat="Transmisión", title="Cadenas de rodillos", icon="⛓",
         desc="Eslabones, centros reales, velocidad y efecto cordal.", fn=c_chains,
         inputs=[C("size", "Cadena", E.CHAINS, "ANSI 60"), N("z1", "Dientes piñón", 17), N("z2", "Dientes rueda", 51),
                 N("C", "Centros aprox.", 760, "mm"), N("rpm", "rpm piñón", 300), N("p", "Potencia", 7.5, "kW")]),
    dict(id="cilindros", cat="Fluidos", title="Cilindros hidráulicos", icon="▥",
         desc="Fuerzas, velocidades, tiempos y pandeo del vástago.", fn=c_cyl,
         inputs=[N("D", "Diámetro pistón", 80, "mm"), N("d", "Diámetro vástago", 45, "mm"), N("p", "Presión", 160, "bar"),
                 N("q", "Caudal", 40, "L/min"), N("s", "Carrera", 500, "mm"), N("eta", "Eficiencia", 0.9),
                 C("mount", "Montaje", E.MOUNTS, "Articulado – articulado (K = 1)")]),
    dict(id="tuberias", cat="Fluidos", title="Pérdidas en tuberías", icon="⇶",
         desc="Darcy-Weisbach con Colebrook: Reynolds, f y caída de presión.", fn=c_pipe,
         inputs=[C("fluid", "Fluido", E.FLUIDS), N("q", "Caudal", 100, "L/min"), N("d", "Diámetro interno", 50, "mm"),
                 N("L", "Longitud", 30, "m"), C("rough", "Material", E.ROUGHNESS, "Acero comercial")]),
    dict(id="bombas", cat="Fluidos", title="Bombas: potencia y NPSH", icon="⟳",
         desc="Potencias hidráulica, al eje y eléctrica; NPSH disponible y margen.", fn=c_pump,
         inputs=[N("q", "Caudal", 50, "m³/h"), N("H", "Altura total", 40, "m"), N("rho", "Densidad", 998, "kg/m³"),
                 N("etap", "Eficiencia bomba", 72, "%"), N("etam", "Eficiencia motor", 93, "%"), N("alt", "Altitud", 0, "m"),
                 N("pv", "Presión de vapor", 2.34, "kPa"), N("zs", "Altura estática succión (+ carga)", 2, "m"),
                 N("hf", "Pérdidas en succión", 0.8, "m"), N("npshr", "NPSH requerido", 3.5, "m")]),
    dict(id="iso4406", cat="Fluidos", title="Limpieza ISO 4406", icon="⁘",
         desc="Código de contaminación por partículas y comparación con objetivo.", fn=c_iso,
         inputs=[N("c4", "Partículas ≥ 4 µm(c) por mL", 2500), N("c6", "≥ 6 µm(c) por mL", 640), N("c14", "≥ 14 µm(c) por mL", 40),
                 C("target", "Objetivo", ["16/14/11", "17/15/12", "18/16/13", "19/17/14", "20/18/15", "15/13/10"], "18/16/13")]),
    dict(id="vibracion", cat="Mantenimiento predictivo", title="Severidad de vibración", icon="〰",
         desc="Clasifica la velocidad RMS en las zonas A-D de ISO 10816-3.", fn=c_vib,
         inputs=[N("vel", "Velocidad RMS medida", 3.2, "mm/s"),
                 C("cls", "Clase de máquina", ["Clase I (≤ 15 kW)", "Clase II (15–75 kW)", "Grupo 2 rígido (15–300 kW)",
                                                "Grupo 2 flexible (15–300 kW)", "Grupo 1 rígido (> 300 kW)",
                                                "Grupo 1 flexible (> 300 kW)"], "Grupo 2 rígido (15–300 kW)")]),
    dict(id="frecuencias", cat="Mantenimiento predictivo", title="Frecuencias de falla de rodamientos", icon="ʌʌ",
         desc="BPFO, BPFI, BSF y FTF para análisis espectral.", fn=c_bfreq,
         inputs=[N("rpm", "Velocidad", 1780, "rpm"), N("n", "Elementos rodantes", 9), N("bd", "Diámetro elemento", 7.94, "mm"),
                 N("pd", "Diámetro primitivo", 39.04, "mm"), N("ang", "Ángulo de contacto", 0, "°")]),
    dict(id="lubricacion", cat="Mantenimiento predictivo", title="Relubricación de rodamientos", icon="⛁",
         desc="Cantidad de grasa e intervalo corregido por temperatura.", fn=c_lub,
         inputs=[C("fam", "Tipo de rodamiento", E.LUB_K), N("d", "Diámetro interior d", 50, "mm"), N("D", "Diámetro exterior D", 90, "mm"),
                 N("B", "Ancho B", 20, "mm"), N("rpm", "Velocidad", 1800, "rpm"), N("T", "Temperatura de operación", 70, "°C")]),
    dict(id="kpi", cat="Mantenimiento predictivo", title="MTBF, MTTR, disponibilidad y OEE", icon="◔",
         desc="Indicadores de confiabilidad y eficiencia global del equipo.", fn=c_kpi,
         inputs=[N("op", "Horas de operación", 4000, "h"), N("nf", "Número de fallas", 5), N("rep", "Horas totales de reparación", 20, "h"),
                 N("mis", "Tiempo de misión", 500, "h"), N("plan", "Tiempo planificado", 480, "min"), N("down", "Paradas", 47, "min"),
                 N("cyc", "Ciclo ideal", 1.0, "s/pieza"), N("tot", "Piezas totales", 19271), N("good", "Piezas buenas", 18848)]),
    dict(id="unidades", cat="Herramientas", title="Conversor de unidades", icon="⇄",
         desc="Longitud, fuerza, presión, par, potencia, energía, temperatura, caudal…", fn=c_units, dynamic_units=True,
         inputs=[C("cat", "Magnitud", E.UNITS), N("val", "Valor", 1), C("src", "Unidad de origen", [u[0] for u in E.UNITS["Longitud"]])]),
]
