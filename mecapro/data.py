"""Datos de MecaPro para PC: equipos, plan de mantenimiento, órdenes de trabajo, RCA y AMEF.

Todo se guarda en un archivo JSON en %APPDATA%\\MecaPro (o ~/.mecapro fuera de Windows),
con copia de respaldo automática antes de cada escritura.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path


def resource(*parts) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base.joinpath("mecapro", *parts)


def data_dir() -> Path:
    if os.environ.get("MECAPRO_DATA"):
        p = Path(os.environ["MECAPRO_DATA"])
    elif os.name == "nt":
        p = Path(os.environ.get("APPDATA", Path.home())) / "MecaPro"
    else:
        p = Path.home() / ".mecapro"
    p.mkdir(parents=True, exist_ok=True)
    return p


def load_static():
    with open(resource("assets", "datos.json"), encoding="utf-8") as f:
        return json.load(f)


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def today() -> date:
    return date.today()


def parse_date(s):
    if not s:
        return None
    if isinstance(s, date):
        return s
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def fmt_date(d) -> str:
    d = parse_date(d)
    return d.strftime("%d/%m/%Y") if d else "—"


TASK_TYPES = ["Preventivo", "Predictivo", "Lubricación", "Inspección", "Calibración", "Limpieza", "Ajuste / apriete"]
CRITICALITY = ["A · Crítico", "B · Importante", "C · General"]
OT_STATES = ["Abierta", "En proceso", "En espera de repuestos", "Cerrada", "Cancelada"]
OT_TYPES = ["Preventiva", "Correctiva", "Predictiva", "Mejora", "Inspección"]
PRIORITIES = ["Emergencia", "Alta", "Media", "Baja"]
FREQ_PRESETS = {"Diaria": 1, "Semanal": 7, "Quincenal": 15, "Mensual": 30, "Bimestral": 60, "Trimestral": 90,
                "Semestral": 180, "Anual": 365, "Bianual": 730}
EQUIP_TYPES = ["Bomba centrífuga", "Motor eléctrico", "Reductor", "Compresor", "Ventilador", "Banda transportadora",
               "Intercambiador de calor", "Caldera", "Unidad hidráulica", "Válvula", "Tanque", "Torre de enfriamiento",
               "Agitador", "Molino", "Generador", "Grúa / polipasto", "Otro"]
ISHIKAWA_M = ["Máquina", "Método", "Material", "Mano de obra", "Medición", "Medio ambiente"]


DEFAULT = {"version": 2, "equipos": [], "tareas": [], "ordenes": [], "rca": [], "amef": [], "ot_counter": 0,
           "lecturas": [], "repuestos": [], "loto": [], "rutas": [], "rondas": [], "huellas": [],
           "settings": {"aviso_dias": 7, "gemini_key": "", "claude_key": "", "proveedor": "gemini",
                        "modelo_gemini": "gemini-3.8-flash", "modelo_claude": "claude-sonnet-5-5",
                        "planta": "Mi planta", "responsable": "", "auto_ot": True, "notificar": True,
                        "inicio_windows": False}}


class Store:
    def __init__(self, path: Path | None = None):
        self.path = path or data_dir() / "mecapro.json"
        self.d = json.loads(json.dumps(DEFAULT))
        self.listeners = []
        if self.path.exists():
            try:
                with open(self.path, encoding="utf-8") as f:
                    loaded = json.load(f)
                self.d.update({k: v for k, v in loaded.items() if k != "settings"})
                self.d["settings"].update(loaded.get("settings", {}))
            except (OSError, ValueError):
                shutil.copy(self.path, self.path.with_suffix(".danado.json"))

    # ------------------------------------------------------------------ persistencia
    def save(self):
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.d, f, ensure_ascii=False, indent=1)
        if self.path.exists():
            shutil.copy(self.path, self.path.with_suffix(".respaldo.json"))
        os.replace(tmp, self.path)
        for cb in list(self.listeners):
            cb()

    def on_change(self, cb):
        self.listeners.append(cb)

    @property
    def settings(self):
        return self.d["settings"]

    # ------------------------------------------------------------------ equipos
    @property
    def equipos(self):
        return self.d["equipos"]

    def equipo(self, eid):
        return next((e for e in self.equipos if e["id"] == eid), None)

    def equipo_label(self, eid):
        e = self.equipo(eid)
        return f'{e.get("tag", "")} · {e.get("nombre", "")}'.strip(" ·") if e else "—"

    def upsert_equipo(self, e):
        e.setdefault("id", new_id())
        e.setdefault("log", [])
        e.setdefault("creado", today().isoformat())
        idx = next((i for i, x in enumerate(self.equipos) if x["id"] == e["id"]), None)
        if idx is None:
            self.equipos.append(e)
        else:
            self.equipos[idx] = e
        self.save()
        return e

    def delete_equipo(self, eid):
        self.d["equipos"] = [e for e in self.equipos if e["id"] != eid]
        self.d["tareas"] = [t for t in self.tareas if t["equipo_id"] != eid]
        self.save()

    def add_log(self, eid, texto, tipo="Nota", horas=0.0, costo=0.0, fecha=None):
        e = self.equipo(eid)
        if not e:
            return
        e.setdefault("log", []).insert(0, {"id": new_id(), "fecha": (fecha or today()).isoformat()
                                           if not isinstance(fecha, str) else fecha,
                                           "tipo": tipo, "texto": texto, "horas": horas, "costo": costo})

    # ------------------------------------------------------------------ plan de mantenimiento
    @property
    def tareas(self):
        return self.d["tareas"]

    def tarea(self, tid):
        return next((t for t in self.tareas if t["id"] == tid), None)

    def upsert_tarea(self, t):
        t.setdefault("id", new_id())
        t.setdefault("activa", True)
        idx = next((i for i, x in enumerate(self.tareas) if x["id"] == t["id"]), None)
        if idx is None:
            self.tareas.append(t)
        else:
            self.tareas[idx] = t
        self.save()
        return t

    def delete_tarea(self, tid):
        self.d["tareas"] = [t for t in self.tareas if t["id"] != tid]
        self.save()

    @staticmethod
    def next_due(t):
        last = parse_date(t.get("ultima")) or parse_date(t.get("inicio")) or today()
        if not t.get("ultima") and t.get("inicio"):
            return last
        return last + timedelta(days=max(int(t.get("frecuencia_dias", 30)), 1))

    def task_status(self, t, ref: date | None = None):
        """Devuelve (estado, días restantes): 'Vencida', 'Próxima' o 'Al día'."""
        ref = ref or today()
        days = (self.next_due(t) - ref).days
        if days < 0:
            return "Vencida", days
        if days <= int(self.settings.get("aviso_dias", 7)):
            return "Próxima", days
        return "Al día", days

    def open_ot_for_task(self, tid):
        return next((o for o in self.ordenes if o.get("tarea_id") == tid and o["estado"] not in ("Cerrada", "Cancelada")), None)

    def alerts(self):
        out = []
        for t in self.tareas:
            if not t.get("activa", True):
                continue
            st, days = self.task_status(t)
            if st != "Al día":
                out.append((t, st, days))
        out.sort(key=lambda x: x[2])
        return out

    def occurrences(self, start: date, end: date):
        """Fechas programadas de todas las tareas activas entre start y end (para el calendario)."""
        res = {}
        for t in self.tareas:
            if not t.get("activa", True):
                continue
            d = self.next_due(t)
            step = max(int(t.get("frecuencia_dias", 30)), 1)
            while d < start:
                d += timedelta(days=step)
            n = 0
            while d <= end and n < 400:
                res.setdefault(d, []).append(t)
                d += timedelta(days=step)
                n += 1
        return res

    # ------------------------------------------------------------------ órdenes de trabajo
    @property
    def ordenes(self):
        return self.d["ordenes"]

    def orden(self, oid):
        return next((o for o in self.ordenes if o["id"] == oid), None)

    def new_ot(self, **kw):
        self.d["ot_counter"] = int(self.d.get("ot_counter", 0)) + 1
        o = {"id": new_id(), "numero": f'OT-{self.d["ot_counter"]:04d}', "estado": "Abierta",
             "creada": today().isoformat(), "programada": today().isoformat(), "tipo": "Correctiva",
             "prioridad": "Media", "descripcion": "", "equipo_id": None, "tarea_id": None, "tecnico": "",
             "horas": 0.0, "costo": 0.0, "trabajo": "", "repuestos": "", "cerrada": None, "checklist": []}
        o.update(kw)
        self.ordenes.insert(0, o)
        self.save()
        return o

    def ot_from_task(self, t):
        existing = self.open_ot_for_task(t["id"])
        if existing:
            return existing, False
        st, _ = self.task_status(t)
        o = self.new_ot(equipo_id=t["equipo_id"], tarea_id=t["id"], tipo="Preventiva",
                        prioridad="Alta" if st == "Vencida" else "Media", descripcion=t.get("descripcion", ""),
                        programada=self.next_due(t).isoformat(), tecnico=t.get("responsable", ""),
                        repuestos=t.get("repuestos", ""),
                        checklist=[{"texto": x, "hecho": False} for x in t.get("pasos", []) if x.strip()])
        return o, True

    def auto_generate_ots(self):
        created = []
        for t, st, _ in self.alerts():
            o, new = self.ot_from_task(t)
            if new:
                created.append(o)
        return created

    def update_ot(self, o):
        idx = next((i for i, x in enumerate(self.ordenes) if x["id"] == o["id"]), None)
        if idx is not None:
            self.ordenes[idx] = o
        self.save()

    def close_ot(self, o, fecha: date | None = None):
        fecha = fecha or today()
        o["estado"] = "Cerrada"
        o["cerrada"] = fecha.isoformat()
        t = self.tarea(o.get("tarea_id")) if o.get("tarea_id") else None
        if t:
            t["ultima"] = fecha.isoformat()
        if o.get("equipo_id"):
            texto = f'{o["numero"]} · {o.get("descripcion", "")}'
            if o.get("trabajo"):
                texto += f' — {o["trabajo"]}'
            self.add_log(o["equipo_id"], texto, tipo=o.get("tipo", "OT"), horas=float(o.get("horas") or 0),
                         costo=float(o.get("costo") or 0), fecha=fecha.isoformat())
        self.update_ot(o)

    def delete_ot(self, oid):
        self.d["ordenes"] = [o for o in self.ordenes if o["id"] != oid]
        self.save()

    # ------------------------------------------------------------------ indicadores
    def stats(self):
        al = self.alerts()
        open_ots = [o for o in self.ordenes if o["estado"] not in ("Cerrada", "Cancelada")]
        closed = [o for o in self.ordenes if o["estado"] == "Cerrada"]
        prev = [o for o in closed if o.get("tipo") == "Preventiva"]
        on_time = [o for o in prev if parse_date(o.get("cerrada")) and parse_date(o.get("programada"))
                   and parse_date(o["cerrada"]) <= parse_date(o["programada"]) + timedelta(days=2)]
        corr = [o for o in self.ordenes if o.get("tipo") == "Correctiva"]
        return dict(equipos=len(self.equipos), tareas=len([t for t in self.tareas if t.get("activa", True)]),
                    vencidas=len([a for a in al if a[1] == "Vencida"]), proximas=len([a for a in al if a[1] == "Próxima"]),
                    ot_abiertas=len(open_ots), ot_cerradas=len(closed),
                    cumplimiento=(len(on_time) / len(prev)) if prev else None,
                    horas=sum(float(o.get("horas") or 0) for o in closed),
                    costo=sum(float(o.get("costo") or 0) for o in closed),
                    ratio_prev=(len(prev) / (len(prev) + len([o for o in corr if o["estado"] == "Cerrada"])))
                    if closed else None)

    def monthly_ots(self, months=6):
        ref = today().replace(day=1)
        keys = []
        y, m = ref.year, ref.month
        for _ in range(months):
            keys.insert(0, (y, m))
            m -= 1
            if m == 0:
                y, m = y - 1, 12
        out = {k: {"Preventiva": 0, "Correctiva": 0, "Otras": 0} for k in keys}
        for o in self.ordenes:
            d = parse_date(o.get("cerrada") or o.get("creada"))
            if d and (d.year, d.month) in out:
                k = o.get("tipo") if o.get("tipo") in ("Preventiva", "Correctiva") else "Otras"
                out[(d.year, d.month)][k] += 1
        return out

    # ------------------------------------------------------------------ RCA y AMEF
    @property
    def rca(self):
        return self.d["rca"]

    def upsert(self, coll, item):
        item.setdefault("id", new_id())
        lst = self.d[coll]
        idx = next((i for i, x in enumerate(lst) if x["id"] == item["id"]), None)
        if idx is None:
            lst.insert(0, item)
        else:
            lst[idx] = item
        self.save()
        return item

    def delete(self, coll, iid):
        self.d[coll] = [x for x in self.d[coll] if x["id"] != iid]
        self.save()

    @staticmethod
    def new_rca():
        return {"id": new_id(), "titulo": "Nuevo análisis", "equipo_id": None, "fecha": today().isoformat(),
                "problema": "", "impacto": "", "ishikawa": {m: [] for m in ISHIKAWA_M}, "whys": ["", "", "", "", ""],
                "causa_raiz": "", "acciones": [], "estado": "Abierto"}

    @property
    def amef(self):
        return self.d["amef"]

    # ------------------------------------------------------------------ taller
    def readings(self, eid):
        return sorted([r for r in self.d["lecturas"] if r["equipo_id"] == eid], key=lambda r: r["fecha"])

    def add_reading(self, eid, value, fecha=None, temp=None, nota=""):
        self.d["lecturas"].append({"id": new_id(), "equipo_id": eid, "fecha": (fecha or today()).isoformat(),
                                   "valor": float(value), "temp": temp, "nota": nota})
        self.save()

    # ------------------------------------------------------------------ Excel
    EQ_COLS = [("tag", "TAG"), ("nombre", "Nombre"), ("tipo", "Tipo"), ("ubicacion", "Ubicación"),
               ("fabricante", "Fabricante"), ("modelo", "Modelo"), ("serie", "Serie"), ("potencia", "Potencia kW"),
               ("rpm", "RPM"), ("criticidad", "Criticidad"), ("notas", "Notas")]
    TASK_COLS = [("equipo", "Equipo (TAG)"), ("descripcion", "Tarea"), ("tipo", "Tipo"),
                 ("frecuencia_dias", "Frecuencia (días)"), ("ultima", "Última ejecución"),
                 ("responsable", "Responsable"), ("duracion_h", "Duración h"), ("repuestos", "Repuestos")]

    def export_excel(self, path):
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        head = PatternFill("solid", fgColor="0B1730")
        hfont = Font(bold=True, color="33D6F5")

        def sheet(ws, cols, rows):
            ws.append([c[1] for c in cols])
            for c in ws[1]:
                c.fill, c.font = head, hfont
                c.alignment = Alignment(horizontal="center", vertical="center")
            for r in rows:
                ws.append(r)
            for i, c in enumerate(cols, 1):
                width = max([len(str(c[1]))] + [len(str(r[i - 1] or "")) for r in rows]) + 2
                ws.column_dimensions[get_column_letter(i)].width = min(width, 50)
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions

        ws = wb.active
        ws.title = "Equipos"
        sheet(ws, self.EQ_COLS, [[e.get(k, "") for k, _ in self.EQ_COLS] for e in self.equipos])
        rows = []
        for t in self.tareas:
            e = self.equipo(t["equipo_id"])
            st, days = self.task_status(t)
            rows.append([e.get("tag") if e else "", t.get("descripcion"), t.get("tipo"), t.get("frecuencia_dias"),
                         t.get("ultima") or "", t.get("responsable", ""), t.get("duracion_h", ""),
                         t.get("repuestos", ""), self.next_due(t).isoformat(), st])
        sheet(wb.create_sheet("Plan"), self.TASK_COLS + [("prox", "Próxima fecha"), ("estado", "Estado")], rows)
        ot_cols = [("numero", "N.º"), ("equipo", "Equipo"), ("tipo", "Tipo"), ("prioridad", "Prioridad"),
                   ("descripcion", "Descripción"), ("estado", "Estado"), ("creada", "Creada"),
                   ("programada", "Programada"), ("cerrada", "Cerrada"), ("tecnico", "Técnico"), ("horas", "Horas"),
                   ("costo", "Costo"), ("trabajo", "Trabajo realizado")]
        sheet(wb.create_sheet("Órdenes de trabajo"), ot_cols,
              [[self.equipo_label(o.get("equipo_id")) if k == "equipo" else o.get(k, "") for k, _ in ot_cols]
               for o in self.ordenes])
        wb.save(path)

    def import_excel(self, path):
        from openpyxl import load_workbook

        wb = load_workbook(path, data_only=True)
        added_e = added_t = 0
        by_tag = {str(e.get("tag", "")).strip().upper(): e for e in self.equipos if e.get("tag")}
        if "Equipos" in wb.sheetnames:
            ws = wb["Equipos"]
            hdr = [str(c.value or "").strip() for c in ws[1]]
            keymap = {lbl: k for k, lbl in self.EQ_COLS}
            for row in ws.iter_rows(min_row=2, values_only=True):
                rec = {keymap[h]: ("" if v is None else v) for h, v in zip(hdr, row) if h in keymap}
                if not rec.get("tag") and not rec.get("nombre"):
                    continue
                tag = str(rec.get("tag", "")).strip().upper()
                if tag and tag in by_tag:
                    by_tag[tag].update(rec)
                else:
                    rec.update(id=new_id(), log=[], creado=today().isoformat())
                    self.equipos.append(rec)
                    if tag:
                        by_tag[tag] = rec
                    added_e += 1
        if "Plan" in wb.sheetnames:
            ws = wb["Plan"]
            hdr = [str(c.value or "").strip() for c in ws[1]]
            keymap = {lbl: k for k, lbl in self.TASK_COLS}
            for row in ws.iter_rows(min_row=2, values_only=True):
                rec = {keymap[h]: v for h, v in zip(hdr, row) if h in keymap}
                e = by_tag.get(str(rec.get("equipo") or "").strip().upper())
                if not e or not rec.get("descripcion"):
                    continue
                ult = rec.get("ultima")
                if isinstance(ult, datetime):
                    ult = ult.date().isoformat()
                elif isinstance(ult, date):
                    ult = ult.isoformat()
                self.tareas.append({"id": new_id(), "equipo_id": e["id"], "descripcion": str(rec["descripcion"]),
                                    "tipo": rec.get("tipo") or "Preventivo",
                                    "frecuencia_dias": int(float(rec.get("frecuencia_dias") or 30)),
                                    "ultima": str(ult)[:10] if ult else None, "responsable": rec.get("responsable") or "",
                                    "duracion_h": rec.get("duracion_h") or 0, "repuestos": rec.get("repuestos") or "",
                                    "activa": True, "pasos": []})
                added_t += 1
        self.save()
        return added_e, added_t

    # ------------------------------------------------------------------ plantillas de plan
    TEMPLATES = {
        "Bomba centrífuga": [("Inspección de fugas en sello mecánico y empaques", "Inspección", 7),
                             ("Medición de vibración (ISO 10816-3) y temperatura de rodamientos", "Predictivo", 30),
                             ("Relubricación de rodamientos", "Lubricación", 90),
                             ("Verificación de alineación láser bomba-motor", "Preventivo", 180),
                             ("Revisión de impulsor, anillos de desgaste y holguras", "Preventivo", 365)],
        "Motor eléctrico": [("Limpieza de carcasa y rejilla del ventilador", "Limpieza", 30),
                            ("Medición de vibración, corriente y temperatura", "Predictivo", 30),
                            ("Relubricación de rodamientos", "Lubricación", 120),
                            ("Prueba de aislamiento (megger)", "Predictivo", 180),
                            ("Reapriete de bornera y revisión de conexiones", "Ajuste / apriete", 180)],
        "Reductor": [("Verificación de nivel y fugas de aceite", "Inspección", 7),
                     ("Análisis de aceite (ISO 4406, viscosidad, agua)", "Predictivo", 90),
                     ("Medición de vibración y temperatura", "Predictivo", 30),
                     ("Cambio de aceite", "Lubricación", 365)],
        "Compresor": [("Purga de condensado y revisión de fugas", "Inspección", 1),
                      ("Limpieza / cambio de filtro de aire", "Preventivo", 30),
                      ("Cambio de aceite y filtro de aceite", "Lubricación", 180),
                      ("Cambio de separador aire-aceite", "Preventivo", 365)],
        "Ventilador": [("Inspección de balanceo y vibración", "Predictivo", 30),
                       ("Revisión y tensión de bandas", "Ajuste / apriete", 30),
                       ("Relubricación de chumaceras", "Lubricación", 90),
                       ("Limpieza del rodete", "Limpieza", 90)],
        "Banda transportadora": [("Inspección de banda, empalmes y raspadores", "Inspección", 7),
                                 ("Revisión de rodillos y alineación de la banda", "Inspección", 15),
                                 ("Lubricación de chumaceras de poleas", "Lubricación", 30),
                                 ("Revisión del reductor de accionamiento", "Preventivo", 90)],
        "Unidad hidráulica": [("Nivel y temperatura de aceite, fugas", "Inspección", 1),
                              ("Revisión de indicador de saturación de filtros", "Inspección", 7),
                              ("Análisis de aceite (ISO 4406)", "Predictivo", 90),
                              ("Cambio de filtros", "Preventivo", 180)],
    }

    def apply_template(self, eid, kind):
        n = 0
        for desc, tipo, freq in self.TEMPLATES.get(kind, []):
            self.tareas.append({"id": new_id(), "equipo_id": eid, "descripcion": desc, "tipo": tipo,
                                "frecuencia_dias": freq, "ultima": None, "inicio": today().isoformat(),
                                "responsable": "", "duracion_h": 1, "repuestos": "", "activa": True, "pasos": []})
            n += 1
        self.save()
        return n

    def load_demo(self):
        demo = [("B-101", "Bomba de agua de proceso", "Bomba centrífuga", "Sala de bombas", "Goulds", "3196 MTX", 30, 3550, CRITICALITY[0]),
                ("M-101", "Motor bomba B-101", "Motor eléctrico", "Sala de bombas", "WEG", "W22 200L", 30, 3550, CRITICALITY[0]),
                ("R-201", "Reductor transportador", "Reductor", "Línea 2", "SEW", "KA77", 7.5, 1750, CRITICALITY[1]),
                ("C-301", "Compresor de aire", "Compresor", "Cuarto de compresores", "Atlas Copco", "GA 37", 37, 2950, CRITICALITY[1]),
                ("BT-202", "Banda transportadora L2", "Banda transportadora", "Línea 2", "—", "—", 7.5, 0, CRITICALITY[2])]
        for i, (tag, nom, tipo, ub, fab, mod, pot, rpm, cr) in enumerate(demo):
            e = {"id": new_id(), "tag": tag, "nombre": nom, "tipo": tipo, "ubicacion": ub, "fabricante": fab,
                 "modelo": mod, "serie": "", "potencia": pot, "rpm": rpm, "criticidad": cr, "notas": "", "log": [],
                 "creado": today().isoformat()}
            self.equipos.append(e)
            for j, (desc, tt, freq) in enumerate(self.TEMPLATES.get(tipo, [])):
                last = today() - timedelta(days=freq - 3 + (i * 7 + j * 11) % (freq + 5)) if freq > 1 else today()
                self.tareas.append({"id": new_id(), "equipo_id": e["id"], "descripcion": desc, "tipo": tt,
                                    "frecuencia_dias": freq, "ultima": last.isoformat(), "responsable": "",
                                    "duracion_h": 1, "repuestos": "", "activa": True, "pasos": []})
        self.save()
