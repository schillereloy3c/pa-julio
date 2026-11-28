"""Instalación eléctrica de baja tensión – previsión de cargas, cálculo de líneas, protecciones,
cortocircuito y puesta a tierra. Equipo 01 – Teretana Gimnasios.

Fuentes de datos (todas con su referencia en el anejo):
 - Geometría y recorridos: modelo IFC de IFC Builder (geo.py) – coordenadas en m.
 - Climatización y ventilación: Dictamen V8, Anejo IX, tabla 85 (equipos seleccionados con las cargas de
   CYPETHERM, listado CYPETHERM_Cargas_termicas_por_zona_v11.pdf).
 - ACS: Dictamen V8, Anejo V, tabla 47 / Anejo VIII tabla 62.  PCI: Anejo VII, tabla 60.
 - Alumbrado: lighting.py / emergency.py.
Normativa: REBT (RD 842/2002) e ITC-BT; UNE-HD 60364-5-52:2014 (intensidades admisibles, anexo B).
"""
import math, json
import geo, lighting, emergency

U = 400.0; U0 = 230.0
RHO20 = 1 / 56.0          # Ω·mm²/m, Cu a 20 °C (UNE-EN 60228)
ALPHA = 0.00393           # 1/K, Cu
X_KM = 0.08               # Ω/km, reactancia de cables de BT (valor usual; UNE-HD 60364-5-52, G.52.1 lo desprecia < 50 mm²)
SECS = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120]

# ---------------------------------------------------------------- UNE-HD 60364-5-52:2014, anexo B (Cu, XLPE 90 °C)
IZ = {  # (método, nº de conductores cargados) -> lista de Iz para SECS  (30 °C aire / 20 °C terreno)
    ("A1", 2): [19, 26, 35, 45, 61, 81, 106, 131, 158, 200, 241, 278],
    ("B1", 2): [23, 31, 42, 54, 75, 100, 133, 164, 198, 253, 306, 354],
    ("B2", 2): [22, 30, 40, 51, 69, 91, 119, 146, 175, 221, 265, 305],
    ("C", 2):  [24, 33, 45, 58, 80, 107, 138, 171, 209, 269, 328, 382],
    ("D1", 2): [25, 33, 43, 53, 71, 91, 116, 139, 164, 203, 239, 271],
    ("E", 2):  [26, 36, 49, 63, 86, 115, 149, 185, 225, 289, 352, 410],
    ("A1", 3): [17, 23, 31, 40, 54, 73, 95, 117, 141, 179, 216, 249],
    ("B1", 3): [20, 28, 37, 48, 66, 88, 117, 144, 175, 222, 269, 312],
    ("B2", 3): [19.5, 26, 35, 44, 60, 80, 105, 128, 154, 194, 233, 268],
    ("C", 3):  [22, 30, 40, 52, 71, 96, 119, 147, 179, 229, 278, 322],
    ("D1", 3): [21, 28, 36, 44, 58, 75, 96, 115, 135, 167, 197, 223],
    ("E", 3):  [23, 32, 42, 54, 75, 100, 127, 158, 192, 246, 298, 346],
}
TAB_IZ = {"A1": "B.52.3 / B.52.5", "B1": "B.52.3 / B.52.5", "B2": "B.52.3 / B.52.5", "C": "B.52.3 / B.52.5",
          "D1": "B.52.3 / B.52.5", "E": "B.52.12"}
FT_AIR = {25: 1.04, 30: 1.00, 35: 0.96, 40: 0.91, 45: 0.87}   # tabla B.52.14 (XLPE)
FT_GND = {20: 1.00, 25: 0.96}                                  # tabla B.52.15 (XLPE)
FG_BUNCH = [1.00, 0.80, 0.70, 0.65, 0.60, 0.57, 0.54, 0.52, 0.50]   # tabla B.52.17, fila 1 (agrupados en tubo/superficie)
FG_TRAY = [1.00, 0.88, 0.82, 0.77, 0.75, 0.73, 0.73, 0.72, 0.72]    # tabla B.52.17, fila 4 (bandeja perforada, capa única)
METODO_DESC = {
    "B1": "Conductores aislados / cable multiconductor en tubo en montaje superficial o en hueco de la construcción (B1)",
    "B2": "Cable multiconductor en tubo en montaje superficial (B2)",
    "A1": "Cable en tubo empotrado en pared térmicamente aislante (A1)",
    "C":  "Cable sobre pared (C)",
    "D1": "Cables en tubo enterrado (D1)",
    "E":  "Cable multiconductor en bandeja perforada horizontal (E)",
}

def fg(kind, n):
    tab = FG_TRAY if kind == "tray" else FG_BUNCH
    return tab[min(n, len(tab)) - 1]

# ---------------------------------------------------------------- recorridos (nodos sobre el modelo IFC; z en m)
N = {
    "CPM":     (39.20, 84.00, 0.90),   # hornacina en fachada de C/ Hernán Hesse, frente a la administración
    "CGMP":    (39.60, 84.00, 1.50),   # paramento interior de la fachada, en la administración
    "ADM_PL":  (39.80, 84.00, 2.80),   # plenum de la administración
    "ADM_E":   (42.00, 85.00, 2.80),
    "T1_S":    (42.00, 85.20, 3.60),   # bandeja suspendida sobre la zona de acceso (+3,60)
    "T1_N":    (42.00, 93.10, 3.60),
    "SRV_W":   (38.20, 95.20, 3.50),   # sobre el forjado del bloque de servicios (+3,50)
    "SRV_E":   (52.80, 95.20, 3.50),
    "MAS_PL":  (44.30, 78.00, 2.80),   # plenum del box de masaje
    "T2_W":    (45.00, 77.45, 3.20),   # bandeja sobre la fachada trasera (+3,20, bajo las ventanas V1 a +3,50)
    "T2_E":    (67.95, 77.45, 3.20),
    "T2_ZM":   (67.95, 84.60, 3.20),   # medianera, hasta la zona de máquinas
    "ZM_PL":   (67.50, 85.00, 2.80),   # plenum de la zona de máquinas
    "PAS_CL":  (59.40, 77.45, 3.20),   # pasamuros de la fachada trasera hacia el recinto
    "CSCL":    (59.40, 75.70, 1.40),   # CS-CLIMA (armario IP65 en el recinto exterior)
    "CSACS":   (39.10, 95.00, 1.50),
    "CPCI":    (39.80, 97.60, 1.50),
}

def plen(pts):
    L = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        L += math.dist(a, b)
    return L

def path(*names, extra=()):
    pts = [N[n] if isinstance(n, str) else n for n in names] + list(extra)
    return pts

# ---------------------------------------------------------------- datos de receptores
LUM = lighting.LUM
LRES = lighting.run(verbose=False)

def lum_points(room):
    r = LRES[room]
    return [(x, y, r["h_lum"]) for (x, y) in r["lums"]], LUM[r["tipo"]]["P"]

# Asignación de luminarias de los locales de pública concurrencia a 3 líneas (ITC-BT-28, apdo. 4:
# el corte de una línea no afecta a más de 1/3 de las lámparas de cada local)
sala_pts, Pcamp = lum_points("Sala de actividades")
A_SALA = {"A1": sala_pts[0:5], "A2": sala_pts[5:10], "A3": sala_pts[10:15]}
rr = {"A4": [], "A5": [], "A6": []}
for room in ["Zona de máquinas", "Zona de acceso y recepción", "Recibidor", "Vestuario masculino", "Vestuario femenino",
             "Aseo-ducha accesible VH", "Aseo-ducha accesible VM", "Box de masaje"]:
    pts, P = lum_points(room)
    for i, p in enumerate(pts):
        rr[["A4", "A5", "A6"][i % 3]].append((p, P, room))
a7 = []
for room in ["Administración", "Cuarto de ACS", "Sala de bombas PCI"]:
    pts, P = lum_points(room)
    a7 += [(p, P, room) for p in pts]
APL_EXT = [(38.70, 80.50, 3.00), (37.50, 86.50, 3.00), (38.20, 92.40, 3.00), (60.10, 99.30, 2.80), (37.00, 99.30, 2.80)]

# emergencias: reparto en 4 líneas (máx. 12 por línea y cada local con 2 líneas: ITC-BT-28, apdo. 3.4)
EM = {e[0]: e for e in emergency.EMER}
AE = {"AE1": ["E01", "E03", "E05", "E07", "E09", "E11", "E13", "E15"],
      "AE2": ["E02", "E04", "E06", "E08", "E10", "E12", "E14", "E16"],
      "AE3": ["E17", "E18", "E19", "E20", "E23", "E26", "E28", "E30", "E31"],
      "AE4": ["E21", "E22", "E24", "E25", "E27", "E29", "E32"]}
assert sorted(sum(AE.values(), [])) == sorted(EM)

# ---------------------------------------------------------------- definición de circuitos
# cada carga: (x, y, z, P_W).  campos: id, desc, fases(1/3), cosφ, tipo(L/F/M/T), loads, route (lista de nodos), metodo,
#   n_grupo (circuitos agrupados), tipo_grupo, temp, Ks (dentro del circuito), mot (factor 1,25), origen del dato
C = []
def add(**k):
    k.setdefault("Ks", 1.0); k.setdefault("mot", 1.0); k.setdefault("f18", 1.0)
    C.append(k)

# --- CGMP: alumbrado normal (LED: ITC-BT-44 apdo. 3.1 → se aplica 1,8 al dimensionado, del lado de la seguridad)
for cid, pts in A_SALA.items():
    add(id=cid, cuadro="CGMP", desc=f"Alumbrado sala de actividades ({len(pts)} campanas de 100 W) – línea {cid[-1]}/3",
        fases=1, cos=0.95, tipo="L", f18=1.8, loads=[(x, y, z, Pcamp) for (x, y, z) in pts],
        route=path("CGMP", "ADM_PL", "MAS_PL", "T2_W", extra=[(46.72, 77.45, 5.20)]),
        metodo="E", grupo=("tray", 6), temp=40, origen="Apdo. 11 (15 campanas); reparto ITC-BT-28 apdo. 4")
for cid in ["A4", "A5", "A6"]:
    add(id=cid, cuadro="CGMP", desc=f"Alumbrado locales de pública concurrencia (zona de máquinas, acceso, vestuarios, masaje) – línea {cid[-1]}/3",
        fases=1, cos=0.95, tipo="L", f18=1.8, loads=[(p[0], p[1], p[2], P) for (p, P, r) in rr[cid]],
        route=path("CGMP", "ADM_PL", "ADM_E", "T1_S", "T1_N"),
        metodo="E", grupo=("tray", 6), temp=40, origen="Apdo. 11; reparto alterno de luminarias (ITC-BT-28 apdo. 4)")
add(id="A7", cuadro="CGMP", desc="Alumbrado administración, cuarto de ACS y sala de bombas", fases=1, cos=0.95, tipo="L", f18=1.8,
    loads=[(p[0], p[1], p[2], P) for (p, P, r) in a7], route=path("CGMP", "ADM_PL", "ADM_E", "T1_S", "T1_N", "SRV_W"),
    metodo="E", grupo=("tray", 6), temp=40, origen="Apdo. 11")
add(id="A8", cuadro="CGMP", desc="Alumbrado exterior (fachadas y aparcamiento), reloj astronómico", fases=1, cos=0.95, tipo="L", f18=1.8,
    loads=[(x, y, z, 30) for (x, y, z) in APL_EXT], route=path("CGMP", (39.30, 84.0, 3.0)),
    metodo="B2", grupo=("bunch", 1), temp=40, origen="5 proyectores LED de 30 W (criterio de proyecto)")
for cid, ids in AE.items():
    add(id=cid, cuadro="CGMP", desc=f"Alumbrado de emergencia – línea {cid[-1]} ({len(ids)} aparatos autónomos)", fases=1, cos=0.90,
        tipo="E", loads=[(EM[i][2], EM[i][3], EM[i][4], emergency.ET[EM[i][1]]["P"]) for i in ids],
        route=path("CGMP", "ADM_PL", "ADM_E", "T1_S") if cid in ("AE1", "AE2") else path("CGMP", "ADM_PL", "ADM_E", "T1_S", "T1_N"),
        metodo="E", grupo=("tray", 6), temp=40, origen="Apdo. 12; ITC-BT-28 apdo. 3.4 (≤ 12 por línea)")

# --- CGMP: fuerza y tomas de corriente
def tomas(cid, desc, pts, P, route, cos=0.95, Ks=1.0, mot=1.0, met="B1", grupo=("bunch", 3), temp=35, origen="", Smin=2.5):
    add(Smin=Smin, id=cid, cuadro="CGMP", desc=desc, fases=1, cos=cos, tipo="M" if mot > 1 else "F", Ks=Ks, mot=mot,
        loads=[(x, y, z, P / len(pts)) for (x, y, z) in pts], route=route, metodo=met, grupo=grupo, temp=temp, origen=origen)

tomas("F1", "Tomas de uso general sala de actividades (8 × 2P+T 16 A, h = 1,20 m)",
      [(46.0, 77.5, 1.2), (52.0, 77.5, 1.2), (58.0, 77.5, 1.2), (64.0, 77.5, 1.2), (68.0, 80.5, 1.2), (66.0, 98.6, 1.2), (57.0, 98.6, 1.2), (53.5, 95.5, 1.2)],
      2000, path("CGMP", "ADM_PL", "MAS_PL", "T2_W", "T2_E"), met="E", grupo=("tray", 6), temp=40, Smin=4,
      origen="Supuesto S-BT1: limpieza (fregadora 1,5 kW) y equipos portátiles")
tomas("F2", "Equipo de sonido, megafonía y pantallas de la sala", [(44.0, 85.6, 1.2), (60.5, 91.0, 2.6)], 1500,
      path("CGMP", "ADM_PL", "ADM_E"), origen="Supuesto S-BT2: equipo de sonido 1,0 kW + 2 pantallas 0,25 kW")
for i, (x, y) in enumerate([(62.0, 91.2), (63.6, 91.2), (65.2, 91.2), (66.8, 91.2)], 1):
    tomas(f"F{2+i}", f"Cinta de correr {i} (zona de máquinas), toma dedicada 2P+T 16 A", [(x, y, 0.3)], 2200,
          path("CGMP", "ADM_PL", "MAS_PL", "T2_W", "T2_E", "T2_ZM", "ZM_PL"), cos=0.90, mot=1.25, Smin=4,
          met="E", grupo=("tray", 6), temp=40, origen="Supuesto S-BT3: cinta profesional 2,2 kW, 230 V, línea dedicada (fabricante)")
tomas("F7", "Tomas zona de máquinas (pantallas y consolas, 4 × 2P+T 16 A)", [(61.3, 85.0, 1.2), (61.3, 90.0, 1.2), (67.8, 85.0, 1.2), (67.8, 89.0, 1.2)], 1000,
      path("CGMP", "ADM_PL", "MAS_PL", "T2_W", "T2_E", "T2_ZM", "ZM_PL"), met="E", grupo=("tray", 6), temp=40,
      origen="Supuesto S-BT4")
tomas("F8", "Recepción: puesto de trabajo, TPV y control de accesos", [(41.5, 85.8, 0.4), (42.8, 88.6, 0.3)], 1200,
      path("CGMP", "ADM_PL", "ADM_E"), origen="Supuesto S-BT5")
tomas("F9", "Administración: 2 puestos de trabajo, impresora y armario de comunicaciones", [(41.0, 81.5, 0.4), (43.0, 82.6, 0.4), (42.4, 84.8, 0.4)], 2000,
      path("CGMP", "ADM_PL"), origen="Supuesto S-BT6")
tomas("F10", "Box de masaje: camilla eléctrica y tomas", [(42.0, 78.3, 0.4), (43.7, 80.0, 0.4)], 1000,
      path("CGMP", "ADM_PL", "MAS_PL"), origen="Supuesto S-BT7")
tomas("F11", "Vestuario masculino: 2 secadores de pared y tomas (fuera de los volúmenes 0-2, ITC-BT-27)", [(40.0, 94.5, 1.4), (42.6, 93.4, 1.4)], 2400,
      path("CGMP", "ADM_PL", "ADM_E", "T1_S", "T1_N"), met="E", grupo=("tray", 6), temp=40, cos=1.0, origen="Supuesto S-BT8: secador de pared 1,2 kW")
tomas("F12", "Vestuario femenino: 2 secadores de pared y tomas (fuera de los volúmenes 0-2, ITC-BT-27)", [(52.8, 94.5, 1.4), (50.4, 93.4, 1.4)], 2400,
      path("CGMP", "ADM_PL", "ADM_E", "T1_S", "T1_N", "SRV_E"), met="E", grupo=("tray", 6), temp=40, cos=1.0, origen="Supuesto S-BT8")
tomas("F13", "Tomas de servicio: cuarto de ACS, sala de bombas y recibidor (2P+T 16 A IP55)", [(37.0, 94.5, 1.2), (36.6, 97.8, 1.2), (39.0, 90.8, 1.2)], 1000,
      path("CGMP", "ADM_PL", "ADM_E", "T1_S", "T1_N", "SRV_W"), met="E", grupo=("tray", 6), temp=40, origen="Supuesto S-BT9: mantenimiento")

# --- Líneas a subcuadros (ver CS más abajo); se definen con sus cargas agregadas al final
# --- CS-CLIMA: Dictamen V8, Anejo IX tabla 85 (potencias máximas de los equipos, a confirmar por el fabricante)
EQ = geo.EQUIPOS_EXT; UI = geo.UNID_INT
def csc(cid, desc, fases, cos, P, dest, mot=1.25, tipo="M", met="B2", grupo=("bunch", 1), temp=40, route=None, origen="Anejo IX, tabla 85"):
    r = route or [N["CSCL"], (dest[0], N["CSCL"][1], 0.30), (dest[0], dest[1], 0.30), (dest[0], dest[1], 0.80)]
    add(id=cid, cuadro="CS-CLIMA", desc=desc, fases=fases, cos=cos, tipo=tipo, mot=mot, loads=[(dest[0], dest[1], 0.8, P)],
        route=r, metodo=met, grupo=grupo, temp=temp, origen=origen)
csc("C1", "Unidad exterior VRF-A (40 kW frío), compresor inverter", 3, 0.95, 14500, EQ["VRF-A"])
csc("C2", "Unidad exterior VRF-B (40 kW frío), compresor inverter", 3, 0.95, 14500, EQ["VRF-B"])
csc("C3", "Split de conductos SP-ZM (10,0 kW) – unidad exterior", 3, 0.95, 3600, EQ["SP-ZM"])
csc("C4", "Multi-split MS-1 (8,0 kW) – unidad exterior (alimenta sus 3 UI)", 1, 0.95, 2800, EQ["MS-1"])
csc("C5", "Multi-split MS-2 (6,8 kW) – unidad exterior (alimenta sus 2 UI)", 1, 0.95, 2400, EQ["MS-2"])
csc("C6", "UTA-01: 2 ventiladores EC de 2,2 kW", 3, 0.95, 4400, EQ["UTA-01"])
for cid, uis in (("C7", ("UI-1", "UI-3")), ("C8", ("UI-2", "UI-4"))):
    pts = [UI[u] for u in uis]
    add(id=cid, cuadro="CS-CLIMA", desc=f"Unidades interiores {uis[0]} y {uis[1]} de la sala (0,45 kW c/u)", fases=1, cos=0.95, tipo="M", mot=1.25,
        loads=[(x, y, z, 450) for (x, y, z) in pts], route=[N["CSCL"], N["PAS_CL"], (min(p[0] for p in pts), 77.45, 3.2), (min(p[0] for p in pts), 77.45, 4.5)],
        metodo="E", grupo=("tray", 6), temp=40, origen="Anejo IX, tabla 85")
add(id="C9", cuadro="CS-CLIMA", desc="Control centralizado, sondas de CO₂ y compuertas motorizadas", fases=1, cos=0.90, tipo="C",
    loads=[(59.40, 75.70, 1.4, 300)], route=[N["CSCL"], (59.40, 75.70, 1.6)], metodo="B2", grupo=("bunch", 1), temp=40, origen="Anejo IX, tabla 85")
add(id="C10", cuadro="CS-CLIMA", desc="Toma de servicio IP65 y proyector del recinto exterior", fases=1, cos=0.95, tipo="F",
    loads=[(52.0, 75.8, 1.2, 1000), (55.7, 76.0, 2.2, 30)], route=[N["CSCL"], (52.0, 75.80, 1.4)], metodo="B2", grupo=("bunch", 1), temp=40,
    origen="Supuesto S-BT10")

# --- CS-ACS: Dictamen V8, Anejo V (tabla 47) y Anejo VIII (tabla 62)
add(id="T1", cuadro="CS-ACS", desc="Termo eléctrico ACS-1 (500 l, 3 × 2 kW), contactor y programador", fases=3, cos=1.0, tipo="R",
    loads=[(37.2, 95.8, 1.5, 6000)], route=[N["CSACS"], (37.2, 95.0, 2.4), (37.2, 95.8, 1.5)], metodo="B2", grupo=("bunch", 3), temp=35,
    origen="Anejo V, tabla 47; Anejo VIII, tabla 62")
add(id="T2", cuadro="CS-ACS", desc="Termo eléctrico ACS-2 (500 l, 3 × 2 kW), contactor y programador", fases=3, cos=1.0, tipo="R",
    loads=[(37.2, 94.0, 1.5, 6000)], route=[N["CSACS"], (37.2, 95.0, 2.4), (37.2, 94.0, 1.5)], metodo="B2", grupo=("bunch", 3), temp=35,
    origen="Anejo V, tabla 47; Anejo VIII, tabla 62")
add(id="T3", cuadro="CS-ACS", desc="Circuladores de retorno de ACS (2 × 25 W) y reloj programador", fases=1, cos=0.85, tipo="M", mot=1.25,
    loads=[(38.0, 96.3, 1.2, 50)], route=[N["CSACS"], (38.0, 96.3, 2.4), (38.0, 96.3, 1.2)], metodo="B2", grupo=("bunch", 3), temp=35,
    origen="Anejo V, tabla 47")

# --- Cuadro del grupo de bombeo PCI (suministro del fabricante, UNE 23500): Anejo VII, tabla 60
ETA = {"PCI-P": (0.86, 0.84), "PCI-J": (0.78, 0.78)}   # rendimiento y cosφ de motores IE3 4 kW y 0,75 kW (UNE-EN 60034-30-1; valores de catálogo)
add(id="P1", cuadro="C-PCI", desc="Bomba principal contra incendios 4,0 kW (arranque estrella-triángulo)", fases=3, cos=0.84, tipo="M", mot=1.25,
    loads=[(37.5, 97.7, 0.5, 4000 / 0.86)], route=[N["CPCI"], (37.5, 97.7, 2.4), (37.5, 97.7, 0.5)], metodo="B2", grupo=("bunch", 2), temp=35,
    origen="Anejo VII, tabla 60 (potencia provisional)")
add(id="P2", cuadro="C-PCI", desc="Bomba jockey 0,75 kW (arranque directo)", fases=3, cos=0.78, tipo="M", mot=1.25,
    loads=[(36.6, 97.7, 0.5, 750 / 0.78)], route=[N["CPCI"], (36.6, 97.7, 2.4), (36.6, 97.7, 0.5)], metodo="B2", grupo=("bunch", 2), temp=35,
    origen="Anejo VII, tabla 60 (potencia provisional)")

# ---------------------------------------------------------------- cálculo de un circuito
def iz_of(c, S):
    met = c["metodo"]; nc = 3 if c["fases"] == 3 else 2
    base = IZ[(met, nc)][SECS.index(S)]
    ft = (FT_GND if met == "D1" else FT_AIR)[c["temp"]]
    f = fg(*c["grupo"])
    return base * ft * f, base, ft, f

def circuit_currents(c):
    P = sum(l[3] for l in c["loads"]) * c["Ks"]
    # motores (ITC-BT-47 apdo. 3): 1,25 × In del motor de mayor potencia del circuito + resto
    if c["mot"] > 1:
        Pmax = max(l[3] for l in c["loads"]) * c["Ks"]
        Pcalc = P + (c["mot"] - 1) * Pmax
    else:
        Pcalc = P * c["f18"]
    if c["fases"] == 3:
        Ib = Pcalc / (math.sqrt(3) * U * c["cos"])
    else:
        Ib = Pcalc / (U0 * c["cos"])
    return P, Pcalc, Ib

IN_STD = [6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250]
# calibre mínimo por tipo de circuito (criterio de proyecto): alumbrado 10 A; emergencias 6 A (ITC-BT-28 3.4: ≤ 10 A);
# tomas de corriente 16 A (bases de 16 A, UNE 20315); motores según su intensidad
IN_MIN = {"L": 10, "E": 6, "F": 16, "M": 6, "R": 6, "SUB": 6, "C": 10}

def length_and_moment(c):
    """Longitud del tronco (route) + derivación a cada receptor en ortogonal desde el final del tronco.
    Devuelve L al receptor más alejado y Σ(P_i·L_i)/ΣP (longitud equivalente por momentos)."""
    base = plen(c["route"]); end = c["route"][-1]
    Ls = []
    for (x, y, z, P) in c["loads"]:
        d = abs(x - end[0]) + abs(y - end[1]) + abs(z - end[2])
        Ls.append((base + d, P))
    Lmax = max(L for L, _ in Ls)
    Ptot = sum(P for _, P in Ls) or 1
    Leq = sum(L * P for L, P in Ls) / Ptot
    return base, Lmax, Leq

def dU(Ib, L, S, cos, fases, theta):
    rho = RHO20 * (1 + ALPHA * (theta - 20))
    R = rho * L / S; X = X_KM / 1000 * L
    sin = math.sqrt(1 - cos ** 2)
    if fases == 3:
        du = math.sqrt(3) * Ib * (R * cos + X * sin)
        return du, du / U * 100
    du = 2 * Ib * (R * cos + X * sin)
    return du, du / U0 * 100

def size_circuit(c, dU_up=0.0, lim=None, Smin=2.5):
    Smin = max(Smin, c.get("Smin", 2.5))
    P, Pcalc, Ib = circuit_currents(c)
    base, Lmax, Leq = length_and_moment(c)
    lim = lim if lim is not None else (3.0 if c["tipo"] in ("L", "E") else 5.0)
    for S in SECS:
        if S < Smin: continue
        Iz, Iz0, ft, f = iz_of(c, S)
        In = next(i for i in IN_STD if i >= max(Ib, IN_MIN.get(c["tipo"], 6)))
        if In > Iz: continue
        theta = 30 + (90 - 30) * (Ib / Iz) ** 2 if c["metodo"] != "D1" else 20 + 70 * (Ib / Iz) ** 2
        theta = c["temp"] + (90 - c["temp"]) * (Ib / Iz) ** 2
        du, dup = dU(Ib / c.get("f18", 1) if c["tipo"] == "L" else Ib, Leq, S, c["cos"], c["fases"], theta)
        if dup + dU_up > lim: continue
        break
    c.update(P=P, Pcalc=Pcalc, Ib=Ib, S=S, Iz=Iz, Iz0=Iz0, ft=ft, fgrp=f, In=In, theta=theta, Ltr=base, Lmax=Lmax, Leq=Leq,
             du=du, dup=dup, dup_acum=dup + dU_up, lim=lim)
    return c

# ---------------------------------------------------------------- previsión de cargas por cuadro
def phase_balance(circs):
    load = {"L1": 0.0, "L2": 0.0, "L3": 0.0}
    for c in sorted(circs, key=lambda c: -c["P"]):
        if c["fases"] == 3:
            c["fase"] = "L1-L2-L3"
            for k in load: load[k] += c["P"] / 3
        else:
            k = min(load, key=load.get); c["fase"] = k; load[k] += c["P"]
    return load

# Coeficientes de simultaneidad entre circuitos del CGMP (no los fija el REBT para uso terciario:
# criterio de proyecto justificado en el anejo, tabla de previsión de cargas)
KS_GRUPO = {"L": 1.0, "E": 1.0, "F": 0.5, "M": 0.75, "R": 1.0}

def run(verbose=True):
    for c in C:
        size_circuit(c)
    by = lambda q: [c for c in C if c["cuadro"] == q]
    # --- subcuadros
    sub = {}
    for q, Ksq in (("CS-CLIMA", 1.0), ("CS-ACS", 1.0), ("C-PCI", 1.0)):
        cs = by(q)
        P = sum(c["P"] for c in cs) * Ksq
        Q = sum(c["P"] * math.tan(math.acos(c["cos"])) for c in cs) * Ksq
        mots = [c for c in cs if c["tipo"] == "M"]
        Pmot = max([max(l[3] for l in c["loads"]) for c in mots], default=0)
        Pcalc = P + 0.25 * Pmot
        cos = P / math.hypot(P, Q)
        Ib = Pcalc / (math.sqrt(3) * U * cos)
        sub[q] = dict(P=P, Q=Q, cos=cos, Pmot=Pmot, Pcalc=Pcalc, Ib=Ib, load=phase_balance(cs))
    # --- líneas del CGMP a subcuadros
    feeders = [
        dict(id="L-CLIMA", cuadro="CGMP", desc="Línea al cuadro secundario de climatización CS-CLIMA (recinto exterior)", dest="CS-CLIMA",
             route=path("CGMP", "ADM_PL", "MAS_PL", "T2_W", "PAS_CL", (59.40, 76.85, 3.20), (59.40, 76.85, 0.40), (59.40, 76.10, 0.40), "CSCL"),
             metodo="E", grupo=("tray", 6), temp=40),
        dict(id="L-ACS", cuadro="CGMP", desc="Línea al cuadro secundario de ACS CS-ACS (cuarto de ACS)", dest="CS-ACS",
             route=path("CGMP", "ADM_PL", "ADM_E", "T1_S", "T1_N", "SRV_W", (39.10, 95.0, 2.8), "CSACS"),
             metodo="E", grupo=("tray", 6), temp=40),
        dict(id="L-PCI", cuadro="CGMP*", desc="Línea al cuadro del grupo de bombeo PCI (derivada antes del IGA, UNE 23500)", dest="C-PCI",
             route=path("CGMP", "ADM_PL", "ADM_E", "T1_S", "T1_N", "SRV_W", (38.2, 97.6, 3.5), (39.80, 97.6, 2.8), "CPCI"),
             metodo="E", grupo=("tray", 6), temp=40),
    ]
    for f in feeders:
        s = sub[f["dest"]]
        f.update(fases=3, cos=s["cos"], tipo="SUB", loads=[(*N[{"CS-CLIMA": "CSCL", "CS-ACS": "CSACS", "C-PCI": "CPCI"}[f["dest"]]], s["Pcalc"])],
                 Ks=1.0, mot=1.0, f18=1.0)
        size_circuit(f, lim=1.5 if f["dest"] != "C-PCI" else 1.5, Smin=6)
        # PCI: cable resistente al fuego, sección mínima 6 mm² por criterio (UNE 23500, protección solo contra cortocircuito)
    # subcircuitos: caída acumulada
    for f in feeders:
        for c in by(f["dest"]):
            size_circuit(c, dU_up=f["dup"] + 0.0)
    # --- CGMP
    cg = by("CGMP")
    loadg = phase_balance(cg)
    groups = {}
    for c in cg:
        groups.setdefault(c["tipo"], []).append(c)
    rows = []
    Ptot = Qtot = 0
    for t, cs in groups.items():
        P = sum(c["P"] for c in cs); Ks = KS_GRUPO[t]
        Q = sum(c["P"] * math.tan(math.acos(c["cos"])) for c in cs)
        rows.append(dict(tipo=t, Pinst=P, Ks=Ks, Psim=P * Ks, Qsim=Q * Ks))
        Ptot += P * Ks; Qtot += Q * Ks
    for q in ("CS-CLIMA", "CS-ACS"):
        Ptot += sub[q]["P"]; Qtot += sub[q]["Q"]
    Pmot = max(sub["CS-CLIMA"]["Pmot"], 2200)
    Psim_IGA = Ptot + 0.25 * Pmot
    cos_g = Ptot / math.hypot(Ptot, Qtot)
    Ib_IGA = Psim_IGA / (math.sqrt(3) * U * cos_g)
    Psim_DI = Psim_IGA + sub["C-PCI"]["Pcalc"]
    Ib_DI = Psim_DI / (math.sqrt(3) * U * cos_g)
    res = dict(C=C, feeders=feeders, sub=sub, groups=rows, loadg=loadg, Ptot_sim=Ptot, Qtot=Qtot, cos_g=cos_g,
               Pmot=Pmot, Psim_IGA=Psim_IGA, Ib_IGA=Ib_IGA, Psim_DI=Psim_DI, Ib_DI=Ib_DI)
    if verbose:
        for c in C + feeders:
            print(f"{c['cuadro']:8s} {c['id']:7s} f{c['fases']} P={c['P']:7.0f} Pc={c['Pcalc']:7.0f} Ib={c['Ib']:6.2f} In={c['In']:3d} "
                  f"S={c['S']:5} Iz={c['Iz']:6.1f} ({c['metodo']},{c['Iz0']},{c['ft']},{c['fgrp']}) L={c['Ltr']:5.1f}/{c['Lmax']:5.1f}/{c['Leq']:5.1f} "
                  f"θ={c['theta']:4.1f} dU={c['dup']:.2f}% acum={c['dup_acum']:.2f}% {c.get('fase','')}")
        for k, v in sub.items(): print(k, {a: (round(b, 2) if isinstance(b, float) else b) for a, b in v.items()})
        print(rows)
        print("Ptot_sim", round(Ptot), "cos", round(cos_g, 3), "P_IGA", round(Psim_IGA), "Ib_IGA", round(Ib_IGA, 1),
              "P_DI", round(Psim_DI), "Ib_DI", round(Ib_DI, 1), "fases CGMP", {k: round(v) for k, v in loadg.items()})
    return res

if __name__ == "__main__":
    run()
