"""Informes PDF (órdenes de trabajo, plan, equipos, RCA, cálculos) con QTextDocument + QPdfWriter."""
from __future__ import annotations

import html
from datetime import datetime

from PySide6.QtCore import QMarginsF, QSizeF
from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument

CSS = """
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10pt; color: #14213D; }
h1 { font-size: 18pt; color: #0B1730; margin: 0; }
h2 { font-size: 12pt; color: #1F4E9E; margin-top: 14px; border-bottom: 1px solid #C9D6F0; }
.kicker { color: #0FA3C4; font-size: 8pt; font-weight: bold; letter-spacing: 2px; }
.muted { color: #6B7A99; }
table { border-collapse: collapse; width: 100%; }
th { background: #0B1730; color: #FFFFFF; padding: 5px; text-align: left; font-size: 9pt; }
td { border-bottom: 1px solid #DDE4F2; padding: 5px; font-size: 9.5pt; vertical-align: top; }
.box { border: 1px solid #C9D6F0; padding: 8px; }
.sig td { border: none; padding-top: 40px; text-align: center; }
"""


def esc(x):
    return html.escape("" if x is None else str(x))


def table(headers, rows):
    h = "".join(f"<th>{esc(x)}</th>" for x in headers)
    body = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table cellspacing="0">{"<tr>" + h + "</tr>"}{body}</table>'


def kv(rows):
    return '<table cellspacing="0">' + "".join(
        f'<tr><td width="38%"><b>{esc(k)}</b></td><td>{esc(v)}</td></tr>' for k, v in rows) + "</table>"


def document(title, subtitle, body_html, planta=""):
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    return (f"<html><head><style>{CSS}</style></head><body>"
            f'<div class="kicker">MECAPRO · {esc(planta).upper()}</div><h1>{esc(title)}</h1>'
            f'<div class="muted">{esc(subtitle)} · Generado el {now}</div>{body_html}</body></html>')


def save_pdf(path, html_text, landscape=False):
    w = QPdfWriter(str(path))
    w.setResolution(110)
    layout = QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Landscape if landscape else QPageLayout.Portrait,
                         QMarginsF(14, 14, 14, 14), QPageLayout.Millimeter)
    w.setPageLayout(layout)
    w.setTitle("MecaPro")
    doc = QTextDocument()
    doc.setHtml(html_text)
    rect = w.pageLayout().paintRectPixels(w.resolution())
    doc.setPageSize(QSizeF(rect.width(), rect.height()))
    doc.print_(w)


def ot_html(store, o):
    from .data import fmt_date
    e = store.equipo(o.get("equipo_id"))
    rows = [("Número", o["numero"]), ("Estado", o["estado"]), ("Tipo", o.get("tipo")), ("Prioridad", o.get("prioridad")),
            ("Equipo", store.equipo_label(o.get("equipo_id"))), ("Ubicación", e.get("ubicacion", "") if e else ""),
            ("Creada", fmt_date(o.get("creada"))), ("Programada", fmt_date(o.get("programada"))),
            ("Cerrada", fmt_date(o.get("cerrada"))), ("Técnico", o.get("tecnico") or ""),
            ("Horas", o.get("horas") or 0), ("Costo", o.get("costo") or 0)]
    body = "<h2>Datos de la orden</h2>" + kv(rows)
    body += f'<h2>Descripción del trabajo</h2><div class="box">{esc(o.get("descripcion"))}</div>'
    if o.get("checklist"):
        body += "<h2>Lista de verificación</h2>" + table(["", "Paso"], [["☑" if c.get("hecho") else "☐", c["texto"]]
                                                                         for c in o["checklist"]])
    body += f'<h2>Repuestos y materiales</h2><div class="box">{esc(o.get("repuestos")) or "&nbsp;"}</div>'
    body += f'<h2>Trabajo realizado / observaciones</h2><div class="box">{esc(o.get("trabajo")) or "<br><br><br>"}</div>'
    body += ('<h2>Seguridad</h2><div class="box">☐ Bloqueo y etiquetado (LOTO) aplicado &nbsp; ☐ EPP adecuado &nbsp; '
             '☐ Área señalizada &nbsp; ☐ Energías residuales liberadas</div>')
    body += ('<table class="sig" width="100%"><tr><td>_____________________<br>Ejecutó</td>'
             '<td>_____________________<br>Supervisó</td><td>_____________________<br>Recibió producción</td></tr></table>')
    return document(f"Orden de trabajo {o['numero']}", store.equipo_label(o.get("equipo_id")), body,
                    store.settings.get("planta", ""))
