"""Planos 015 a 019 de la instalación eléctrica (DXF + PDF A2) sobre la geometría del modelo IFC,
con el cajetín, las capas y el formato de los planos del proyecto (copiados del plano 011 del DXF
'Planos Ref PI OT 26-27 V22 - Instalaciones.dxf')."""
import os, math, copy
import ezdxf
from ezdxf import bbox
from ezdxf.addons import Importer
from ezdxf.enums import TextEntityAlignment as TA
import geo, lighting, emergency, elec, prot

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "BT", "Planos_BT")
os.makedirs(OUT, exist_ok=True)
SRC_DXF = os.path.join(ROOT, "Planos Ref PI OT 26-27 V22 - Instalaciones.dxf")
FECHA = "28/11/2026"

O = prot.run(verbose=False); R = O["R"]; DI = O["DI"]; E = O["earth"]; BUS = O["bus"]
LR = lighting.run(verbose=False); EMR = emergency.run(verbose=False)
ALLC = R["feeders"] + R["C"]; BY = {c["id"]: c for c in ALLC}

_SRC = ezdxf.readfile(SRC_DXF)
_CAJ = []
for e in _SRC.modelspace():
    if e.dxf.layer.startswith("ENDG"):
        b = bbox.extents([e])
        if b.has_data and b.extmin.x >= 883 and b.extmax.x <= 906.5 and b.extmin.y >= 17.4 and b.extmax.y <= 27.0:
            _CAJ.append(e)
CAJ_X1, CAJ_Y0 = 906.0, 17.557

LAYERS = {  # nombre: color ACI
    "A-FACHADA": 8, "A-TABIQUERIA": 8, "A-CARPINTERIA": 9, "A-VENTANAS-ALTAS": 151, "A-TEXTOS": 8, "A-SUPERFICIES": 8,
    "A-RECINTO-EXT": 9,
    "BT-CUADROS": 1, "BT-TOMAS": 5, "BT-FUERZA": 214, "BT-CIRCUITOS": 6, "BT-CIRC-CLIMA": 134, "BT-ALUMBRADO": 32, "BT-EMERGENCIA": 94,
    "BT-EVACUACION": 96, "BT-BANDEJAS": 30, "BT-TUBOS": 6, "BT-TIERRA": 3, "BT-EQUIPOT": 92, "BT-TEXTOS": 7, "BT-TABLAS": 7,
    "BT-LEYENDA": 7, "BT-UNIFILAR": 7, "BT-UNIF-PROT": 1, "BT-UNIF-TEXTOS": 7, "BT-MARCO": 7,
}

def f(x, d=2):
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

# ------------------------------------------------------------------------------------------------ hoja
class Sheet:
    def __init__(self, num, titulo1, titulo2, escala, X0=31.0, Y0=61.0, W=59.4, H=42.0):
        self.doc = ezdxf.new("R2018", setup=True)
        self.doc.units = 6
        self.doc.header["$INSUNITS"] = 6
        for n, c in LAYERS.items():
            self.doc.layers.add(n, color=c)
        self.msp = self.doc.modelspace()
        self.X0, self.Y0, self.W, self.H = X0, Y0, W, H
        self.num = num
        # marco a 10 mm del borde (A2 a 1/100: 1 m de dibujo = 10 mm de papel)
        m = 1.0
        self.msp.add_lwpolyline([(X0 + m, Y0 + m), (X0 + W - m, Y0 + m), (X0 + W - m, Y0 + H - m), (X0 + m, Y0 + H - m)], close=True,
                                dxfattribs={"layer": "BT-MARCO", "lineweight": 50})
        self.cajetin(num, titulo1, titulo2, escala)

    def cajetin(self, num, t1, t2, esc):
        before = set(e.dxf.handle for e in self.msp)
        imp = Importer(_SRC, self.doc)
        imp.import_entities(_CAJ, self.msp)
        imp.finalize()
        new = [e for e in self.msp if e.dxf.handle not in before]
        dx = (self.X0 + self.W - 1.3) - CAJ_X1; dy = (self.Y0 + 1.3) - CAJ_Y0
        rep = {"Protección contra incendios:": t1, "red de BIE y grupo de bombeo": t2, "26/11/2026": FECHA, "1/100": esc, "011": num,
               "Proyecto Básico adaptación de nave industrial a gimnasio": "Proyecto de Ejecución: adaptación de nave industrial a gimnasio",
               "GRUPO:": "GRUPO: Equipo 01"}
        for e in new:
            e.translate(dx, dy, 0)
            if e.dxftype() == "TEXT" and e.dxf.text in rep:
                e.dxf.text = rep[e.dxf.text]

    def txt(self, x, y, s, h=0.20, layer="BT-TEXTOS", rot=0, align=TA.LEFT, color=None):
        t = self.msp.add_text(s, height=h, rotation=rot, dxfattribs={"layer": layer, **({"color": color} if color else {})})
        t.set_placement((x, y), align=align)
        return t

    def line(self, pts, layer, lw=25, ltype=None, color=None):
        at = {"layer": layer, "lineweight": lw}
        if ltype: at["linetype"] = ltype
        if color: at["color"] = color
        return self.msp.add_lwpolyline(pts, dxfattribs=at)

    def rect(self, x0, y0, x1, y1, layer, lw=18, fill=None):
        self.msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": layer, "lineweight": lw})
        if fill is not None:
            h = self.msp.add_hatch(color=fill, dxfattribs={"layer": layer})
            h.paths.add_polyline_path([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], is_closed=True)

    def circle(self, x, y, r, layer, fill=None, lw=18):
        self.msp.add_circle((x, y), r, dxfattribs={"layer": layer, "lineweight": lw})
        if fill is not None:
            h = self.msp.add_hatch(color=fill, dxfattribs={"layer": layer})
            h.paths.add_edge_path().add_arc((x, y), r, 0, 360)

    def table(self, x, y, header, rows, widths, h=0.16, rowh=0.36, title=None):
        """Tabla dibujada (línea y texto) con la esquina superior izquierda en (x, y)."""
        if title:
            self.txt(x, y + 0.15, title, h=0.22, layer="BT-TABLAS")
        W = sum(widths); n = len(rows) + 1
        for i in range(n + 1):
            self.line([(x, y - i * rowh), (x + W, y - i * rowh)], "BT-TABLAS", lw=13)
        cx = x
        for w in [0] + widths:
            cx += w
            self.line([(cx if w else x, y), (cx if w else x, y - n * rowh)], "BT-TABLAS", lw=13)
        for j, row in enumerate([header] + rows):
            cx = x
            for w, v in zip(widths, row):
                self.txt(cx + 0.06, y - j * rowh - rowh * 0.68, str(v), h=h, layer="BT-TABLAS")
                cx += w
        return y - n * rowh

    # --------------------------------------------------------------------------- base arquitectónica (IFC)
    def base(self, labels=True):
        msp = self.msp
        for w in geo.WALLS:
            if w.is_empty: continue
            for poly in (w.geoms if hasattr(w, "geoms") else [w]):
                pts = list(poly.exterior.coords)
                msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "A-TABIQUERIA", "lineweight": 18})
                h = msp.add_hatch(color=252, dxfattribs={"layer": "A-TABIQUERIA"})
                h.paths.add_polyline_path(pts, is_closed=True, flags=1)
                for ring in poly.interiors:
                    h.paths.add_polyline_path(list(ring.coords), is_closed=True, flags=16)
        for name, p in geo.DOORS:
            x0, y0, x1, y1 = p.bounds
            msp.add_lwpolyline(list(p.exterior.coords), close=True, dxfattribs={"layer": "A-CARPINTERIA", "lineweight": 13})
        for name, p, z in geo.WINDOWS:
            msp.add_lwpolyline(list(p.exterior.coords), close=True, dxfattribs={"layer": "A-VENTANAS-ALTAS", "lineweight": 13})
        rec = geo.RECIBIDOR
        msp.add_lwpolyline(list(rec.exterior.coords), close=True, dxfattribs={"layer": "A-VENTANAS-ALTAS", "lineweight": 13})
        r = geo.RECINTO
        msp.add_lwpolyline(list(r.exterior.coords), close=True, dxfattribs={"layer": "A-RECINTO-EXT", "lineweight": 25, "linetype": "DASHED"})
        self.txt(r.bounds[0] + 0.15, r.bounds[1] + 0.15, "RECINTO EXTERIOR DE CLIMATIZACIÓN 8,00 × 3,00 (valla de lamas h = 2,00)", h=0.16, layer="A-TEXTOS")
        if labels:
            for n, p in geo.ROOMS.items():
                c = p.representative_point()
                if n == "Sala de actividades":
                    c = type(c)(52.5, 87.6)
                if n == "Zona de acceso y recepción":
                    c = type(c)(41.3, 85.8)
                self.txt(c.x, c.y + 0.12, n.upper(), h=0.20 if p.area > 50 else 0.13, layer="A-TEXTOS", align=TA.MIDDLE_CENTER, color=8)
                self.txt(c.x, c.y - 0.16, f"Sup. {f(p.area,2)} m²", h=0.13 if p.area > 50 else 0.10, layer="A-SUPERFICIES", align=TA.MIDDLE_CENTER, color=8)
        self.txt(52.0, 99.6, "Fachada C/ Esteban Salazar Chapela", h=0.30, layer="A-TEXTOS", align=TA.MIDDLE_CENTER, color=8)
        self.txt(36.2, 81.0, "C/ Hernán Hesse", h=0.30, layer="A-TEXTOS", rot=76, align=TA.MIDDLE_CENTER, color=8)
        self.txt(68.9, 88.0, "COLINDANTE: NAVE INDUSTRIAL", h=0.22, layer="A-TEXTOS", rot=90, align=TA.MIDDLE_CENTER, color=8)
        self.txt(46.0, 76.6, "Fachada trasera", h=0.22, layer="A-TEXTOS", align=TA.MIDDLE_CENTER, color=8)
        # norte (girado 27°, Anejo IX)
        nx, ny = 34.6, 75.0
        a = math.radians(27)
        self.circle(nx, ny, 0.55, "A-TEXTOS")
        tip = (nx + 0.75 * math.sin(-a), ny + 0.75 * math.cos(-a)); tail = (nx - 0.75 * math.sin(-a), ny - 0.75 * math.cos(-a))
        self.line([tail, tip], "A-TEXTOS", lw=35)
        self.txt(tip[0], tip[1] + 0.15, "N", h=0.25, layer="A-TEXTOS", align=TA.BOTTOM_CENTER)

    def title(self, s1, s2):
        self.txt(self.X0 + 1.8, self.Y0 + self.H - 2.0, s1, h=0.45)
        self.txt(self.X0 + 1.8, self.Y0 + self.H - 2.6, s2, h=0.22)

    # --------------------------------------------------------------------------- símbolos
    def sym_cuadro(self, x, y, name, w=0.9, h=0.35):
        self.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, "BT-CUADROS", lw=35, fill=1)
        self.txt(x, y + h / 2 + 0.08, name, h=0.20, layer="BT-CUADROS", align=TA.BOTTOM_CENTER)

    def sym_toma(self, x, y, ded=False, label=None):
        r = 0.16
        arc = self.msp.add_arc((x, y), r, 0, 180, dxfattribs={"layer": "BT-TOMAS", "lineweight": 25})
        self.line([(x - r, y), (x + r, y)], "BT-TOMAS", lw=25)
        self.line([(x, y + r), (x, y + r + 0.12)], "BT-TOMAS", lw=25)
        if ded:
            self.circle(x, y + 0.06, 0.05, "BT-TOMAS", fill=5)
        if label:
            self.txt(x + 0.2, y - 0.05, label, h=0.12, layer="BT-TOMAS")

    def sym_equipo(self, x, y, name, w=0.7, h=0.45, layer="BT-FUERZA", label=None):
        self.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, layer, lw=25)
        self.line([(x - w / 2, y - h / 2), (x + w / 2, y + h / 2)], layer, lw=13)
        self.txt(x, y + h / 2 + 0.05, name, h=0.14, layer=layer, align=TA.BOTTOM_CENTER)
        if label:
            self.txt(x, y - h / 2 - 0.05, label, h=0.11, layer=layer, align=TA.TOP_CENTER)

    def sym_lum(self, x, y, tipo):
        L = "BT-ALUMBRADO"
        if tipo == "CAMP":
            self.circle(x, y, 0.30, L, lw=25); d = 0.21
            self.line([(x - d, y - d), (x + d, y + d)], L); self.line([(x - d, y + d), (x + d, y - d)], L)
        elif tipo == "PAN":
            self.rect(x - 0.30, y - 0.30, x + 0.30, y + 0.30, L, lw=25); self.line([(x - 0.3, y - 0.3), (x + 0.3, y + 0.3)], L)
        elif tipo == "LIN":
            self.rect(x - 0.70, y - 0.08, x + 0.70, y + 0.08, L, lw=25)
        elif tipo in ("DW", "DWE"):
            self.circle(x, y, 0.14, L, lw=25); self.line([(x - 0.14, y), (x + 0.14, y)], L); self.line([(x, y - 0.14), (x, y + 0.14)], L)
        elif tipo == "EST":
            self.rect(x - 0.70, y - 0.10, x + 0.70, y + 0.10, L, lw=25); self.line([(x - 0.7, y), (x + 0.7, y)], L)
        elif tipo == "APL":
            self.circle(x, y, 0.16, L, lw=25); self.line([(x - 0.16, y), (x + 0.16, y)], L); self.circle(x, y, 0.05, L, fill=32)

    def sym_emer(self, x, y, t):
        L = "BT-EMERGENCIA"
        if t == "E-K":
            self.circle(x, y, 0.09, L, fill=3)
        else:
            w = 0.36 if t != "E160" else 0.28
            self.rect(x - w / 2, y - 0.08, x + w / 2, y + 0.08, L, lw=25)
            h = self.msp.add_hatch(color=94, dxfattribs={"layer": L})
            h.paths.add_polyline_path([(x - w / 2, y - 0.08), (x, y - 0.08), (x, y + 0.08), (x - w / 2, y + 0.08)], is_closed=True)

    def circuit_tag(self, x, y, s, layer="BT-CIRCUITOS"):
        self.txt(x, y, s, h=0.13, layer=layer)

    def save(self, name):
        p = os.path.join(OUT, name + ".dxf")
        self.doc.saveas(p)
        return p


def route2d(c):
    return [(p[0], p[1]) for p in c["route"]]


def draw_circuit(S, c, layer="BT-CIRCUITOS", tag=True, color=None):
    """Tronco (route) y derivaciones ortogonales a cada receptor, como en el cálculo (elec.length_and_moment)."""
    rt = route2d(c)
    S.line(rt, layer, lw=18, color=color)
    end = rt[-1]
    for (x, y, z, P) in c["loads"]:
        S.line([end, (x, end[1]), (x, y)], layer, lw=13, color=color)
    if tag:
        mx, my = rt[-1]
        S.circuit_tag(mx + 0.1, my + 0.1, f"{c['id']}", layer)


def legend(S, x, y, items, title="LEYENDA"):
    S.txt(x, y, title, h=0.26, layer="BT-LEYENDA")
    yy = y - 0.6
    for fn, label in items:
        fn(x + 0.4, yy)
        S.txt(x + 1.0, yy - 0.07, label, h=0.15, layer="BT-LEYENDA")
        yy -= 0.48
    return yy


def cuadros(S):
    S.sym_cuadro(elec.N["CGMP"][0] + 0.55, elec.N["CGMP"][1], "CGMP", w=0.6)
    S.sym_cuadro(elec.N["CPM"][0] - 0.55, elec.N["CPM"][1], "CPM", w=0.6)
    S.sym_cuadro(elec.N["CSCL"][0] - 0.2, elec.N["CSCL"][1], "CS-CLIMA", w=0.7)
    S.sym_cuadro(elec.N["CSACS"][0] - 0.35, elec.N["CSACS"][1], "CS-ACS", w=0.6)
    S.sym_cuadro(elec.N["CPCI"][0] - 0.35, elec.N["CPCI"][1], "C-PCI", w=0.6)


# ================================================================================================ 015
def plano_015():
    S = Sheet("015", "Baja tensión: fuerza y", "tomas de corriente", "1/100")
    S.base()
    S.title("BAJA TENSIÓN: FUERZA Y TOMAS DE CORRIENTE", "PLANTA E 1/100 · Geometría: modelo IFC Builder v9 · Potencias: Anejos V, VII y IX (tabla 85)")
    cuadros(S)
    for c in R["C"]:
        if c["cuadro"] == "CGMP" and c["tipo"] in ("F", "M"):
            draw_circuit(S, c)
            for (x, y, z, P) in c["loads"]:
                S.sym_toma(x, y, ded=c["tipo"] == "M")
            x, y = c["loads"][-1][:2]
            S.circuit_tag(x + 0.22, y - 0.32, f"{c['id']} · {c['n']}G{str(c['S']).replace('.',',')} · {c['In']} A")
    # equipos de climatización, ACS y PCI
    for c in R["C"]:
        if c["cuadro"] in ("CS-CLIMA", "CS-ACS", "C-PCI"):
            draw_circuit(S, c, layer="BT-CIRC-CLIMA", tag=False)
    for k, (x, y) in geo.EQUIPOS_EXT.items():
        P = {"UTA-01": "4,40 kW III", "VRF-A": "14,50 kW III", "VRF-B": "14,50 kW III", "SP-ZM": "3,60 kW III", "MS-1": "2,80 kW I", "MS-2": "2,40 kW I"}[k]
        S.sym_equipo(x, y, k, w=0.9 if k == "UTA-01" else 0.6, h=0.5, label=P)
    for k, (x, y, z) in geo.UNID_INT.items():
        S.sym_equipo(x, y, k, w=0.8, h=0.5, label="0,45 kW I (+4,50)" if k != "UI-ZM" else "desde SP-ZM")
    for cid in ("T1", "T2"):
        x, y = BY[cid]["loads"][0][:2]; S.sym_equipo(x, y, "ACS-" + cid[-1], w=0.6, h=0.6, label="6 kW III")
    for cid, n in (("P1", "BP 4 kW"), ("P2", "BJ 0,75")):
        x, y = BY[cid]["loads"][0][:2]; S.sym_equipo(x, y, n, w=0.55, h=0.4)
    for cid, n in (("C1", "C1"), ("C2", "C2"), ("C3", "C3"), ("C4", "C4"), ("C5", "C5"), ("C6", "C6")):
        x, y = BY[cid]["loads"][0][:2]; S.circuit_tag(x + 0.32, y - 0.1, f"{n} {BY[cid]['n']}G{str(BY[cid]['S']).replace('.',',')}", "BT-CIRC-CLIMA")
    S.circuit_tag(45.2, 82.0, "C7/C8 (UI de la sala, +4,50)", "BT-CIRC-CLIMA")
    # tabla de receptores de fuerza
    rows = []
    for c in R["C"]:
        if c["tipo"] in ("F", "M", "R", "C") or c["cuadro"] in ("CS-CLIMA", "CS-ACS", "C-PCI"):
            rows.append([c["cuadro"], c["id"], c["desc"][:58], f(c["P"] / 1000, 2), c.get("fase", ""), f"{c['n']}G{str(c['S']).replace('.',',')}", f"{c['In']} A"])
    yend = S.table(69.6, 100.9, ["Cuadro", "Circ.", "Receptores", "P (kW)", "Fase", "Cable RZ1-K", "In"], rows,
                   [1.3, 0.7, 9.6, 1.0, 1.3, 1.6, 0.9], h=0.13, rowh=0.30, title="CIRCUITOS DE FUERZA Y TOMAS DE CORRIENTE")
    legend(S, 69.6, yend - 0.6, [
        (lambda x, y: S.sym_toma(x, y), "Base de enchufe 2P+T 16 A (h = 1,20 m salvo indicación)"),
        (lambda x, y: S.sym_toma(x, y, ded=True), "Toma dedicada 2P+T 16 A (cintas de correr)"),
        (lambda x, y: S.sym_equipo(x, y, "", w=0.5, h=0.3), "Receptor de fuerza / equipo de climatización, ACS o PCI"),
        (lambda x, y: S.sym_cuadro(x, y, "", w=0.5, h=0.25), "Cuadro eléctrico"),
        (lambda x, y: S.line([(x - 0.35, y), (x + 0.35, y)], "BT-CIRCUITOS", lw=18), "Circuito desde el CGMP (RZ1-K (AS) 0,6/1 kV)"),
        (lambda x, y: S.line([(x - 0.35, y), (x + 0.35, y)], "BT-CIRC-CLIMA", lw=18), "Circuito desde CS-CLIMA, CS-ACS o cuadro PCI"),
    ])
    S.txt(69.6, 74.0, "Vestuarios: tomas fuera de los volúmenes 0 a 2 (ITC-BT-27). Recinto y locales húmedos: IP55/IP65 (ITC-BT-30).", h=0.13)
    S.txt(69.6, 73.6, "Todos los circuitos terminales con magnetotérmico-diferencial de 30 mA (ITC-BT-24 apdo. 3.6; ITC-BT-28).", h=0.13)
    return S.save("015_BT_fuerza_tomas")


# ================================================================================================ 016
def plano_016():
    S = Sheet("016", "Alumbrado normal y", "de emergencia", "1/100")
    S.base()
    S.title("ALUMBRADO NORMAL Y DE EMERGENCIA", "PLANTA E 1/100 · Cálculo punto por punto (Anejo X, apdos. 11 y 12) · UNE-EN 12464-1, CTE DB-HE 3, DB-SUA 4, ITC-BT-28")
    cuadros(S)
    circ_of = {}
    for c in R["C"]:
        if c["tipo"] == "L":
            for (x, y, z, P) in c["loads"]:
                circ_of[(round(x, 2), round(y, 2))] = c["id"]
    for name, r in LR.items():
        for (x, y) in r["lums"]:
            S.sym_lum(x, y, r["tipo"])
            S.txt(x + 0.22, y + 0.18, circ_of.get((round(x, 2), round(y, 2)), ""), h=0.11, layer="BT-ALUMBRADO")
    for (x, y, z) in elec.APL_EXT:
        S.sym_lum(x, y, "APL"); S.txt(x + 0.2, y + 0.15, "A8", h=0.11, layer="BT-ALUMBRADO")
    S.sym_lum(55.7, 76.0, "APL"); S.txt(55.9, 76.15, "C10", h=0.11, layer="BT-ALUMBRADO")
    for c in R["C"]:
        if c["tipo"] == "L" and c["id"] in ("A1", "A2", "A3"):
            S.line(route2d(c), "BT-CIRCUITOS", lw=18)
    for e in emergency.EMER:
        S.sym_emer(e[2], e[3], e[1]); S.txt(e[2] + 0.2, e[3] - 0.25, e[0], h=0.10, layer="BT-EMERGENCIA")
    for rn, pl in emergency.RUTAS.items():
        S.line(pl, "BT-EVACUACION", lw=25, ltype="DASHED")
        x1, y1 = pl[-1]; x0, y0 = pl[-2]; a = math.atan2(y1 - y0, x1 - x0)
        S.line([(x1 - 0.35 * math.cos(a - 0.4), y1 - 0.35 * math.sin(a - 0.4)), (x1, y1), (x1 - 0.35 * math.cos(a + 0.4), y1 - 0.35 * math.sin(a + 0.4))], "BT-EVACUACION", lw=25)
        S.txt(pl[0][0], pl[0][1] - 0.3, rn.split()[0], h=0.14, layer="BT-EVACUACION")
    rows = []
    for name, r in LR.items():
        rows.append([name[:26], r["tipo"], str(r["N"]), f(r["A"], 1), str(r["E_req"]), f(r["Em"], 0), f(r["U0"], 2), f(r["VEEI"], 2) + "/" + f(r["VEEI_lim"], 1)])
    y = S.table(69.6, 100.9, ["Recinto", "Lum.", "N", "S (m²)", "E exig.", "Em (lx)", "U0", "VEEI/lím."], rows, [5.2, 0.9, 0.6, 1.2, 1.1, 1.2, 0.9, 1.7],
                h=0.13, rowh=0.30, title="ALUMBRADO NORMAL: RESULTADOS (MF = 0,80)")
    rows = [["A1-A3", "Sala de actividades: 3 × 5 campanas (ITC-BT-28: ≤ 1/3 por línea)"],
            ["A4-A6", "Zona de máquinas, acceso, recibidor, vestuarios, aseos y masaje (reparto alterno)"],
            ["A7", "Administración, cuarto de ACS y sala de bombas"], ["A8", "Exterior, con reloj astronómico"],
            ["AE1-AE4", "Emergencias: ≤ 12 aparatos por línea; la sala repartida en AE1 y AE2"]]
    y = S.table(69.6, y - 0.6, ["Circuito", "Alcance"], rows, [1.6, 11.2], h=0.13, rowh=0.30, title="CIRCUITOS DE ALUMBRADO")
    amin = min(v["Emin"] for v in EMR["antipanico"].values()); rmin = min(v["Emin"] for v in EMR["rutas"].values()); pmin = min(v["E"] for v in EMR["puntos"].values())
    S.txt(69.6, y - 0.4, f"EMERGENCIA (1 h, UNE-EN 1838, solo luz directa): antipánico Emín = {f(amin,1)} lx ≥ 0,5; recorridos Emín = {f(rmin,1)} lx ≥ 1; BIE y cuadros ≥ {f(pmin,1)} lx ≥ 5", h=0.13)
    legend(S, 69.6, y - 1.0, [
        (lambda x, y: S.sym_lum(x, y, "CAMP"), "Campana LED 100 W 15.000 lm a +5,20 (sala)"),
        (lambda x, y: S.sym_lum(x, y, "PAN"), "Panel LED 600×600 34 W 4.250 lm (falso techo)"),
        (lambda x, y: S.sym_lum(x, y, "LIN"), "Lineal LED suspendida 38 W 4.800 lm a +3,00 (recepción)"),
        (lambda x, y: S.sym_lum(x, y, "DWE"), "Downlight LED 15/18 W (IP65 clase II en vestuarios)"),
        (lambda x, y: S.sym_lum(x, y, "EST"), "Estanca LED 36 W 4.600 lm IP65"),
        (lambda x, y: S.sym_lum(x, y, "APL"), "Proyector LED exterior 30 W, FHS = 0 %"),
        (lambda x, y: S.sym_emer(x, y, "E-K"), "Kit de emergencia en campana (500 lm, 1 h)"),
        (lambda x, y: S.sym_emer(x, y, "E300"), "Emergencia autónoma 300 lm (160 lm, menor)"),
        (lambda x, y: S.line([(x - 0.35, y), (x + 0.35, y)], "BT-EVACUACION", lw=25, ltype="DASHED"), "Recorrido de evacuación (Anejo III)"),
    ])
    return S.save("016_BT_alumbrado_normal_emergencia")


# ================================================================================================ 017
def plano_017():
    S = Sheet("017", "Canalizaciones principales", "y cuadros eléctricos", "1/100")
    S.base()
    S.title("CANALIZACIONES PRINCIPALES Y UBICACIÓN DE CUADROS", "PLANTA E 1/100 · Recorridos medidos sobre el modelo IFC (Anejo X, apdos. 6 y 13)")
    cuadros(S)
    N = elec.N
    def tray(pts, w=0.30, label=None):
        import shapely.geometry as sg
        ls = sg.LineString(pts); p = ls.buffer(w / 2, cap_style=2, join_style=2)
        S.line(list(p.exterior.coords), "BT-BANDEJAS", lw=25)
        S.line(pts, "BT-BANDEJAS", lw=9, ltype="CENTER")
        if label:
            S.txt(pts[0][0] + 0.2, pts[0][1] + 0.25, label, h=0.15, layer="BT-BANDEJAS")
    tray([(42.0, 85.2), (42.0, 93.1)], label="B1 300×60 +3,60")
    tray([(42.0, 93.1), (42.0, 95.2), (38.2, 95.2), (38.2, 97.6)])
    tray([(42.0, 95.2), (52.8, 95.2)], label="B1 sobre forjado +3,50")
    tray([(45.0, 77.45), (67.95, 77.45), (67.95, 84.6)], label="B2 300×60 +3,20 (bajo V1)")
    for x in (46.72, 51.72, 56.72, 61.72, 66.72):
        ys = [y for (xx, y) in LR["Sala de actividades"]["lums"] if abs(xx - x) < 0.01]
        tray([(x, 77.45), (x, max(ys))], w=0.12)
    S.txt(46.9, 82.6, "Bandejas de rejilla 100×60 a +5,20 (filas de campanas)", h=0.13, layer="BT-BANDEJAS", rot=90)
    # tubos principales y derivación individual
    S.line([(N["CPM"][0], N["CPM"][1]), (N["CGMP"][0], N["CGMP"][1])], "BT-TUBOS", lw=50)
    S.txt(36.3, 84.5, f"DI: 4×1×{DI['S']} + TT {f(DI['Spe'],0)} RZ1-K (AS), tubo Ø{DI['tubo']}, L = {f(DI['L'],2)} m", h=0.14, layer="BT-TUBOS")
    S.line([(N["CPM"][0] - 0.55, N["CPM"][1]), (33.2, N["CPM"][1])], "BT-TUBOS", lw=35, ltype="DASHED")
    S.txt(33.0, 83.5, "Acometida subterránea (distribuidora)", h=0.13, layer="BT-TUBOS")
    for fid, col in (("L-CLIMA", 4), ("L-ACS", 6), ("L-PCI", 1)):
        c = BY[fid]
        S.line(route2d(c), "BT-CIRCUITOS", lw=35, color=col)
        x, y = route2d(c)[-2]
        S.txt(x + 0.15, y + 0.15, f"{fid}: {('SZ1-K (AS+) 5G6' if fid=='L-PCI' else ('RZ1-K 4×25+TT16' if fid=='L-CLIMA' else 'RZ1-K 5G6'))}", h=0.14, layer="BT-CIRCUITOS", color=col)
    S.txt(59.6, 76.4, "Pasamuros fachada trasera (+3,20)", h=0.12, layer="BT-TUBOS")
    S.circle(59.4, 77.03, 0.12, "BT-TUBOS", fill=6)
    S.txt(38.3, 98.4, "Sellado EI 60", h=0.12, layer="BT-TUBOS")
    rows = [["CPM", "Fachada C/ Hernán Hesse (39,20; 84,00)", "CGP 250 A, gG 160 A, medida indirecta TI", "Poliéster IP43 IK09"],
            ["CGMP", "Administración (39,60; 84,00), h 1,00-2,00", "IGA 4P 125 A 25 kA; SPD tipo 2; POP", "Metálico IP40 IK08"],
            ["CS-CLIMA", "Recinto exterior (59,40; 75,70)", f"L-CLIMA 80 A; Icc {f(BUS['CS-CLIMA']['Icc3']/1000,2)} kA", "Poliéster IP65 IK10"],
            ["CS-ACS", "Cuarto de ACS (39,10; 95,00)", f"L-ACS 20 A; Icc {f(BUS['CS-ACS']['Icc3']/1000,2)} kA", "Poliéster IP55"],
            ["C-PCI", "Sala de bombas (39,80; 97,60)", "L-PCI 16 A solo magn., antes del IGA", "Fabricante (UNE 23500)"]]
    y = S.table(69.6, 100.9, ["Cuadro", "Ubicación (coord. modelo)", "Alimentación", "Envolvente"], rows, [1.6, 4.6, 4.6, 2.8], h=0.13, rowh=0.30, title="CUADROS ELÉCTRICOS")
    rows = [["B1", "Perforada 300×60 acero galv.", "+3,60 / +3,50", "Admin. → servicios"],
            ["B2", "Perforada 300×60 acero galv.", "+3,20", "Fachada trasera → ZM"],
            ["Rejilla", "100×60", "+5,20", "Filas de campanas"],
            ["Tubos", "Rígido libre de halógenos Ø20-40", "Plenum +3,03-3,10", "≥ 30 cm de tuberías de agua"]]
    y = S.table(69.6, y - 0.7, ["Ref.", "Tipo", "Cota", "Recorrido"], rows, [1.3, 5.0, 2.7, 4.6], h=0.13, rowh=0.30, title="CANALIZACIONES (ITC-BT-20/21; UNE-EN 61537/61386)")
    legend(S, 69.6, y - 0.7, [
        (lambda x, y: S.rect(x - 0.35, y - 0.08, x + 0.35, y + 0.08, "BT-BANDEJAS", lw=25), "Bandeja portacables"),
        (lambda x, y: S.line([(x - 0.35, y), (x + 0.35, y)], "BT-TUBOS", lw=50), "Derivación individual en tubo empotrado"),
        (lambda x, y: S.line([(x - 0.35, y), (x + 0.35, y)], "BT-CIRCUITOS", lw=35, color=4), "Línea a cuadro secundario"),
        (lambda x, y: S.sym_cuadro(x, y, "", w=0.5, h=0.25), "Cuadro eléctrico"),
    ])
    return S.save("017_BT_canalizaciones_cuadros")


# ================================================================================================ 018
def plano_018():
    S = Sheet("018", "Red de puesta a tierra", "y equipotencialidad", "1/100")
    S.base()
    S.title("RED DE PUESTA A TIERRA Y EQUIPOTENCIALIDAD", "PLANTA E 1/100 · ITC-BT-18, ITC-BT-24 y ITC-BT-27 · Esquema TT")
    cuadros(S)
    off = 0.6   # zanja a 0,60 m del paramento exterior
    pts = [(68.39, 77.03 - off), (41.00 - off * 0.97, 77.03 - off), (35.53 - off * 0.97, 99.03 + off), (68.39, 99.03 + off)]
    S.line(pts, "BT-TIERRA", lw=50)
    for (x, y) in [pts[0], pts[1], pts[2], pts[3]]:
        S.circle(x, y, 0.22, "BT-TIERRA", lw=35); S.line([(x - 0.15, y), (x + 0.15, y)], "BT-TIERRA"); S.line([(x, y - 0.15), (x, y + 0.15)], "BT-TIERRA")
        S.txt(x + 0.28, y + 0.1, "Pica 2 m Ø14", h=0.13, layer="BT-TIERRA")
    ax, ay = 38.4, 84.0 - 0.0
    S.rect(ax - 0.3, ay - 0.3, ax + 0.3, ay + 0.3, "BT-TIERRA", lw=35)
    S.txt(ax - 2.6, ay - 0.8, "Arqueta 40×40 con puente de comprobación", h=0.13, layer="BT-TIERRA")
    S.line([(37.25, 84.0), (ax - 0.3, ay)], "BT-TIERRA", lw=35)
    S.line([(ax + 0.3, ay), (elec.N["CGMP"][0] + 0.3, elec.N["CGMP"][1])], "BT-TIERRA", lw=35)
    S.txt(39.9, 83.3, "Conductor de tierra Cu 35 mm² → borne principal (CGMP)", h=0.13, layer="BT-TIERRA")
    eq = [((42.0, 89.2), "Bandeja B1"), ((50.0, 77.45), "Bandeja B2"), ((42.6, 92.6), "Red BIE (acero)"), ((55.0, 77.03), "Conductos UTA / líneas frig."),
          ((52.0, 73.6), "Bancadas y valla del recinto"), ((38.5, 97.4), "Grupo PCI: equipot. supl. 6 mm²"), ((37.6, 95.0), "Termos y tuberías ACS 4 mm²"),
          ((43.6, 96.0), "Vestuario M: equipot. supl. 4 mm²"), ((50.5, 96.0), "Vestuario F: equipot. supl. 4 mm²"), ((68.0, 95.0), "Estructura metálica de la nave")]
    for (x, y), t in eq:
        S.line([(elec.N["CGMP"][0] + 0.3, elec.N["CGMP"][1]), (x, elec.N["CGMP"][1]) if False else (x, y)], "BT-EQUIPOT", lw=13, ltype="DASHED")
        S.circle(x, y, 0.1, "BT-EQUIPOT", fill=92); S.txt(x + 0.15, y + 0.12, t, h=0.12, layer="BT-EQUIPOT")
    rows = [["Resistividad (supuesto S-BT12, ITC-BT-18 tabla 4)", f"ρ = {f(E['rho'],0)} Ω·m"],
            ["Conductor enterrado Cu desnudo 35 mm² a 0,80 m", f"L = {f(E['L_hh'],2)} + {f(E['L_sc'],2)} + {f(E['L_tr'],2)} = {f(E['Lcond'],2)} m"],
            ["R conductor = 2ρ/L (ITC-BT-18 tabla 5)", f"{f(E['Rcond'],2)} Ω"], ["R pica = ρ/L (4 picas de 2 m)", f"{f(E['Rpica'],0)} Ω c/u"],
            ["R total (paralelo)", f"RA = {f(E['Rt'],2)} Ω"], ["Límite: RA·Ia ≤ 24 V (Ia = 0,30 A)", f"RA ≤ {f(E['Ra_max_hum'],0)} Ω  → CUMPLE"],
            ["Equipotencial principal (ITC-BT-18 apdo. 3.5)", "25 mm² Cu"], ["Conductor de tierra (ITC-BT-18 tabla 1)", "35 mm² Cu desnudo"],
            ["Protección DI / L-CLIMA / circuitos (tabla 2)", f"{f(DI['Spe'],0)} / 16 / = fase mm²"]]
    y = S.table(69.6, 100.9, ["Concepto", "Valor"], rows, [8.4, 5.2], h=0.13, rowh=0.32, title="CÁLCULO DE LA PUESTA A TIERRA")
    legend(S, 69.6, y - 0.7, [
        (lambda x, y: S.line([(x - 0.35, y), (x + 0.35, y)], "BT-TIERRA", lw=50), "Electrodo: Cu desnudo 35 mm² enterrado a 0,80 m"),
        (lambda x, y: S.circle(x, y, 0.18, "BT-TIERRA", lw=35), "Pica de acero-cobre 2 m Ø 14 mm"),
        (lambda x, y: S.line([(x - 0.35, y), (x + 0.35, y)], "BT-EQUIPOT", lw=13, ltype="DASHED"), "Conexión equipotencial (principal 25 mm² / suplementaria)"),
    ])
    S.txt(69.6, 74.0, "Medianera con la nave colindante: sin electrodo (no accesible). Medir RA tras la ejecución y revisar cada año (ITC-BT-18 apdo. 12).", h=0.13)
    return S.save("018_BT_puesta_a_tierra")


# ================================================================================================ 019 unifilares
def unif_breaker(S, x, y, txt1, txt2=None):
    L = "BT-UNIF-PROT"
    S.line([(x, y), (x, y - 0.25)], "BT-UNIFILAR", lw=25)
    S.line([(x, y - 0.25), (x + 0.22, y - 0.62)], L, lw=35)
    S.line([(x - 0.08, y - 0.25), (x + 0.08, y - 0.25)], L, lw=25)
    S.rect(x - 0.06, y - 0.48, x + 0.06, y - 0.36, L, lw=13)
    S.line([(x, y - 0.62), (x, y - 0.85)], "BT-UNIFILAR", lw=25)
    S.txt(x + 0.28, y - 0.40, txt1, h=0.12, layer="BT-UNIF-TEXTOS")
    if txt2: S.txt(x + 0.28, y - 0.58, txt2, h=0.12, layer="BT-UNIF-TEXTOS")
    return y - 0.85

def unif_rcd(S, x, y, txt):
    L = "BT-UNIF-PROT"
    S.line([(x, y), (x, y - 0.2)], "BT-UNIFILAR", lw=25)
    S.msp.add_ellipse((x, y - 0.35), major_axis=(0.2, 0), ratio=0.6, dxfattribs={"layer": L, "lineweight": 25})
    S.line([(x, y - 0.2), (x, y - 0.5)], "BT-UNIFILAR", lw=25)
    S.line([(x, y - 0.5), (x, y - 0.7)], "BT-UNIFILAR", lw=25)
    S.txt(x + 0.28, y - 0.42, txt, h=0.12, layer="BT-UNIF-TEXTOS")
    return y - 0.7

def unif_circuit(S, x, y, c, th=0.16, sp=0.25):
    poles = "4P" if c["fases"] == 3 else "2P"
    br = f"{poles} {c['In']}A {'MA' if c['id']=='L-PCI' else c['curve']}"
    yy = unif_breaker(S, x, y, br, f"{c['pdc'] if c['cuadro'] not in ('CGMP','CGMP*') else 10} kA")
    d = c["dif"]
    if d[1]:
        yy = unif_rcd(S, x, yy, f"{d[2]}mA {d[3]}{' S' if 'Selectivo' in d[4] else ''}")
    S.line([(x, yy), (x, yy - 0.5)], "BT-UNIFILAR", lw=25)
    for k in range(3 if c["fases"] == 3 else 1):
        S.line([(x - 0.08, yy - 0.18 - 0.07 * k), (x + 0.08, yy - 0.10 - 0.07 * k)], "BT-UNIFILAR", lw=13)
    yy -= 0.5
    S.rect(x - 0.3, yy - 0.44, x + 0.3, yy, "BT-UNIFILAR", lw=25)
    S.txt(x, yy - 0.22, c["id"], h=0.18, layer="BT-UNIF-TEXTOS", align=TA.MIDDLE_CENTER)
    cab = ("SZ1-K(AS+) 5G6" if c["id"] == "L-PCI" else ("RZ1-K 4×25+TT16" if c["id"] == "L-CLIMA" else f"RZ1-K {c['n']}G{str(c['S']).replace('.',',')}"))
    import textwrap
    dl = textwrap.wrap(c["desc"], 36)[:3]
    lines = dl + [cab + f"  ({c['metodo']})  {c.get('fase','') or 'III'}", f"L = {f(c['Lmax'],1)} m · P = {f(c['P']/1000,2)} kW",
             f"Ib = {f(c['Ib'],1)} A · Iz = {f(c['Iz'],1)} A", f"ΔU = {f(c['dup'],2)} % · acum. {f(c['dup_acum'],2)} %",
             f"Icc {f(c['Iccmax']/1000,2)} kA / {f(c['Iccmin'],0)} A"]
    ty = yy - 0.6
    x0 = x - (len(lines) - 1) * sp / 2
    for i, t in enumerate(lines):
        S.txt(x0 + i * sp, ty, t, h=th, layer="BT-UNIF-TEXTOS", rot=90, align=TA.RIGHT)

def bus(S, x0, x1, y, label):
    S.line([(x0, y), (x1, y)], "BT-UNIFILAR", lw=70)
    S.txt(x0, y + 0.18, label, h=0.20, layer="BT-UNIF-TEXTOS")

def spd(S, x, y, label="Limitador tipo 2"):
    yy = unif_breaker(S, x, y, "4P 32A C", "10 kA")
    S.line([(x - 0.15, yy), (x + 0.15, yy), (x, yy - 0.3), (x - 0.15, yy)], "BT-UNIF-PROT", lw=25)
    S.txt(x - 0.6, yy - 0.5, label, h=0.15, layer="BT-UNIF-TEXTOS", rot=90, align=TA.RIGHT)
    S.txt(x - 0.35, yy - 0.5, "In 20 kA · Up ≤ 1,5 kV", h=0.15, layer="BT-UNIF-TEXTOS", rot=90, align=TA.RIGHT)

def plano_019(hoja):
    DX = 3.3
    if hoja == 1:
        S = Sheet("019-1", "Esquemas unifilares (1/2):", "CPM, DI y CGMP", "S/E")
        S.title("ESQUEMA UNIFILAR (HOJA 1/2): INSTALACIÓN DE ENLACE Y CUADRO GENERAL DE MANDO Y PROTECCIÓN",
                f"3 × 400/230 V 50 Hz · TT · P. contratada {f(O['IGA']['Pmax'],2)} kW · Icc3 CGP {f(O['Icc3_cgp']/1000,2)} kA · Icc3 CGMP {f(BUS['CGMP']['Icc3']/1000,2)} kA · ΔU DI {f(DI['dup'],3)} %")
        X0, Y0 = S.X0, S.Y0
        x = X0 + 2.6; y = Y0 + 38.6
        S.txt(x + 0.3, y + 0.1, "Red de la distribuidora (acometida subterránea)", h=0.16, layer="BT-UNIF-TEXTOS")
        S.line([(x, y + 0.2), (x, y - 0.3)], "BT-UNIFILAR", lw=35)
        S.rect(x - 0.12, y - 0.7, x + 0.12, y - 0.3, "BT-UNIF-PROT", lw=25)
        S.txt(x + 0.3, y - 0.55, "CGP 250 A · fusibles gG 160 A", h=0.16, layer="BT-UNIF-TEXTOS")
        S.line([(x, y - 0.7), (x, y - 1.0)], "BT-UNIFILAR", lw=35)
        S.rect(x - 0.3, y - 1.5, x + 0.3, y - 1.0, "BT-UNIF-PROT", lw=25); S.txt(x, y - 1.25, "kWh", h=0.15, layer="BT-UNIF-TEXTOS", align=TA.MIDDLE_CENTER)
        S.txt(x + 0.45, y - 1.3, "Medida indirecta (TI …/5 A) · CPM en fachada C/ Hernán Hesse", h=0.16, layer="BT-UNIF-TEXTOS")
        S.line([(x, y - 1.5), (x, y - 2.6)], "BT-UNIFILAR", lw=50)
        S.txt(x + 0.3, y - 1.85, f"DI: RZ1-K (AS) 4×1×{DI['S']} + TT{f(DI['Spe'],0)} mm² en tubo Ø{DI['tubo']} · L = {f(DI['L'],2)} m", h=0.16, layer="BT-UNIF-TEXTOS")
        S.txt(x + 0.3, y - 2.12, f"Ib = {f(DI['Ib'],1)} A · Iz = {f(DI['Iz'],1)} A ≥ {f(DI['Iz_req'],1)} A · ΔU = {f(DI['dup'],3)} %", h=0.16, layer="BT-UNIF-TEXTOS")
        yb0 = y - 2.6
        bus(S, x - 0.2, x + 2.2, yb0, "")
        S.txt(x + 1.0, yb0 + 0.18, "Antes del IGA", h=0.14, layer="BT-UNIF-TEXTOS")
        unif_circuit(S, x + 1.9, yb0, BY["L-PCI"])
        yy = unif_breaker(S, x, yb0, "IGA 4P 125 A", "Icu 25 kA")
        S.txt(x - 0.15, yy - 0.15, "POP → bobina", h=0.13, layer="BT-UNIF-TEXTOS", align=TA.RIGHT)
        S.line([(x, yy), (x, yy - 0.4), (x + 3.2, yy - 0.4)], "BT-UNIFILAR", lw=50)
        yb1 = yy - 0.4
        row1 = R["feeders"][:2] + [c for c in R["C"] if c["cuadro"] == "CGMP" and c["tipo"] in ("L", "E")]
        row2 = [c for c in R["C"] if c["cuadro"] == "CGMP" and c["tipo"] not in ("L", "E")]
        xs = [x + 4.6 + i * DX for i in range(len(row1))]
        bus(S, x + 3.2, xs[-1] + 0.5, yb1, "CGMP – Administración · barras 3F+N 160 A")
        for xi, c in zip(xs, row1): unif_circuit(S, xi, yb1, c)
        yb2 = yb1 - 11.2
        S.line([(x + 3.2, yb1), (x + 3.2, yb2)], "BT-UNIFILAR", lw=50)
        xs = [x + 4.6 + i * DX for i in range(len(row2) + 1)]
        bus(S, x + 3.2, xs[-1] + 0.5, yb2, "CGMP (continuación de barras)")
        spd(S, xs[0], yb2)
        for xi, c in zip(xs[1:], row2): unif_circuit(S, xi, yb2, c)
    else:
        S = Sheet("019-2", "Esquemas unifilares (2/2):", "CS-CLIMA, CS-ACS y C-PCI", "S/E")
        S.title("ESQUEMA UNIFILAR (HOJA 2/2): CUADROS SECUNDARIOS", "CS-CLIMA (recinto exterior) · CS-ACS (cuarto de ACS) · Cuadro del grupo PCI (sala de bombas)")
        X0, Y0 = S.X0, S.Y0
        blocks = [("CS-CLIMA", "L-CLIMA", X0 + 2.6, Y0 + 36.4, True), ("CS-ACS", "L-ACS", X0 + 2.6, Y0 + 24.0, False), ("C-PCI", "L-PCI", X0 + 22.0, Y0 + 24.0, False)]
        for q, fid, x, y, sp_ in blocks:
            fdr = BY[fid]
            S.txt(x - 0.3, y + 0.75, f"{q} · desde el CGMP por {fid} · Icc3 = {f(BUS[q]['Icc3']/1000,2)} kA · ΔU llegada = {f(fdr['dup'],2)} %", h=0.18, layer="BT-UNIF-TEXTOS")
            S.line([(x, y + 0.6), (x, y)], "BT-UNIFILAR", lw=50)
            yy = unif_breaker(S, x, y, "Int. general" if q != "C-PCI" else "Seccionador", "4P " + str(fdr["In"]) + " A")
            yb = yy - 0.3
            S.line([(x, yy), (x, yb)], "BT-UNIFILAR", lw=50)
            cs = [c for c in R["C"] if c["cuadro"] == q]
            xs = [x + 2.0 + i * DX for i in range(len(cs) + (1 if sp_ else 0))]
            bus(S, x - 0.2, xs[-1] + 0.5, yb, "")
            if sp_:
                spd(S, xs[0], yb, "Limitador tipo 2 · analizador de redes (RITE IT 1.2.4.4)")
                xs = xs[1:]
            for xi, c in zip(xs, cs): unif_circuit(S, xi, yb, c)
        S.txt(X0 + 22.0, Y0 + 13.0, "Cuadro PCI: suministro del fabricante del grupo (UNE 23500); relé diferencial 300 mA solo de señalización;", h=0.16, layer="BT-UNIF-TEXTOS")
        S.txt(X0 + 22.0, Y0 + 12.7, "arranque estrella-triángulo de la bomba principal (ITC-BT-47 apdo. 6); sobrecarga solo señalizada (UNE-HD 60364-4-43, 433.3).", h=0.16, layer="BT-UNIF-TEXTOS")
    S.txt(S.X0 + 1.8, S.Y0 + 1.6, "Cálculo: rutinas del Anejo X (UNE-HD 60364-5-52; UNE-EN 60909-0). Contrastar con el esquema unifilar exportado de CYPELEC REBT (BT/Guia_CYPELEC_baja_tension.md).", h=0.15)
    return S.save(f"019-{hoja}_BT_esquemas_unifilares")


# ------------------------------------------------------------------------------------------------ PDF
def to_pdf(dxf_path, S_X0=31.0, S_Y0=61.0, W=59.4, H=42.0):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy, ColorPolicy, LineweightPolicy
    d = ezdxf.readfile(dxf_path)
    fig = plt.figure(figsize=(594 / 25.4, 420 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.COLOR, lineweight_scaling=1.0,
                        min_lineweight=0.1)
    Frontend(RenderContext(d), MatplotlibBackend(ax), config=cfg).draw_layout(d.modelspace(), finalize=False)
    ax.set_xlim(S_X0, S_X0 + W); ax.set_ylim(S_Y0, S_Y0 + H); ax.set_aspect("equal"); ax.axis("off")
    pdf = dxf_path[:-4] + ".pdf"
    fig.savefig(pdf); fig.savefig(dxf_path[:-4] + ".png", dpi=80)
    plt.close(fig)
    return pdf


if __name__ == "__main__":
    import sys
    which = sys.argv[1:] or ["015", "016", "017", "018", "019"]
    for w in which:
        if w == "019":
            for h in (1, 2):
                p = plano_019(h); print(to_pdf(p))
        else:
            p = {"015": plano_015, "016": plano_016, "017": plano_017, "018": plano_018}[w]()
            print(to_pdf(p))
