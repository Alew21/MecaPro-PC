import os, sys, tempfile, shutil
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["MECAPRO_DATA"]=tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PySide6.QtWidgets import QApplication
app=QApplication([])
from mecapro import data as D, pdf, security, calculators as C
st=D.Store(); st.load_demo()
t=st.tareas[0]; print("before", st.task_status(t), st.next_due(t))
o,new=st.ot_from_task(t); st.close_ot(o)
print("after", st.task_status(t), st.next_due(t), st.equipo(t["equipo_id"])["log"][0]["texto"][:40])
st.export_excel(os.path.join(tempfile.gettempdir(),"x.xlsx"))
st2=D.Store(D.data_dir()/"b.json"); print("import", st2.import_excel(os.path.join(tempfile.gettempdir(),"x.xlsx")), len(st2.tareas))
pdf.save_pdf(os.path.join(tempfile.gettempdir(),"ot.pdf"), pdf.ot_html(st,o)); print("pdf", os.path.getsize(os.path.join(tempfile.gettempdir(),"ot.pdf")))
print(security.check_password(st,"MecaPro2026"), security.check_password(st,"x"))
security.set_password(st,"nueva1"); print(security.check_password(st,"nueva1"), security.check_password(st,"MecaPro2026"))
from mecapro import engine as E
for s in C.SPECS:
    v={}
    for i in s["inputs"]:
        v[i[1]] = i[3] if i[0]!="choice" else i[4]
    res,plot=s["fn"](v)
    print(s["id"], len(res), "plot" if plot else "")
st3=D.Store(st.path); print("reload ok", len(st3.equipos), len(st3.ordenes))
# Interfaz completa sin pantalla
from mecapro import theme as T
from mecapro.main import MainWindow
app.setStyleSheet(T.QSS)
w = MainWindow(st, D.load_static())
w.unlock()
for k in ["panel", "equipos", "plan", "ordenes", "rca", "amef", "calc", "materiales", "biblioteca", "ia", "ajustes"]:
    w.go(k)
    app.processEvents()
for s in C.SPECS:
    w.calc.open_by_id(s["id"])
    app.processEvents()
assert abs(E.plane_stress(80, -40, 30)["vm"] - 117.898) < 0.01
assert E.fit(50, 7, "g", 6)["es"] == -9
print("AUTOPRUEBA OK")

# Versión 2.0: biblioteca, normas y taller
from mecapro import catalog as K
assert len(K.BEARINGS) == 550 and len(K.STANDARDS) == 189
b = K.find_bearing("6205")
assert b and abs(b.C - 14.8) < 1.5, b.C
g1, g2 = K.InvoluteGear(3, 18), K.InvoluteGear(3, 40)
assert 1.4 < K.contact_ratio(g1, g2) < 1.8
v = K.align_reverse(0.2, -0.1, 150, 200, 300)
assert abs(v["front"] - 0.01667) < 1e-3
lam, s_, p_ = K.spares(4, 20000, 30, 24, .95)
assert s_ >= 1 and p_ >= .95
assert 50 < K.leak_flow(1, 7) * 1000 < 70
for k in ["libtec", "normas", "taller"]:
    w.go(k)
    app.processEvents()
for i in range(w.taller.tabs.count()):
    w.taller.tabs.setCurrentIndex(i)
    app.processEvents()
w.go("calc", ("rodamientos", b))
app.processEvents()
print("AUTOPRUEBA 2.0 OK")
