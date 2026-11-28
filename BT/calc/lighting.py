"""Alumbrado normal: cálculo punto por punto (componente directa) + componente reflejada por el
método del flujo dividido, comprobación de UNE-EN 12464-1:2022 y CTE DB-HE 3 (VEEI y PTOT).

Modelo fotométrico de cada luminaria: distribución de revolución I(g) = I0·cos^m(g) (g < 90°),
I0 = Phi·(m+1)/(2·pi). Iluminancia horizontal directa en un punto: E = I0·cos^(m+1)(g)/d².
Componente reflejada (flujo dividido, uniforme): Er = Phi_tot·rho_m / (A_sup·(1 − rho_m)).
Iluminancia mantenida: Em = MF·(Ed + Er), MF = factor de mantenimiento (CIE 97:2005).
"""
import math, numpy as np
from shapely.geometry import Point, Polygon
from shapely import prepared
import geo

# ---------------------------------------------------------------- catálogo de luminarias tipo
# (P en W con equipo, flujo en lm, exponente m, descripción). Prestaciones mínimas exigidas en el
# pliego; el modelo comercial se elegirá con prestaciones iguales o superiores.
LUM = {
    "CAMP": dict(P=100, phi=15000, m=1.5, desc="Campana LED 100 W, 15.000 lm, haz 110°, IP65, IK08 con rejilla, Ra ≥ 80, UGR ≤ 22"),
    "PAN":  dict(P=34,  phi=4250,  m=1.0, desc="Panel LED 600×600 34 W, 4.250 lm, difusor microprismático UGR < 19, Ra ≥ 80, regulable DALI"),
    "LIN":  dict(P=38,  phi=4800,  m=1.2, desc="Lineal LED suspendida 38 W, 4.800 lm, UGR < 19, Ra ≥ 80"),
    "DWE":  dict(P=18,  phi=1900,  m=1.5, desc="Downlight LED estanco 18 W, 1.900 lm, IP65, clase II, Ra ≥ 80"),
    "DW":   dict(P=15,  phi=1600,  m=1.5, desc="Downlight LED 15 W, 1.600 lm, Ra ≥ 80"),
    "EST":  dict(P=36,  phi=4600,  m=1.0, desc="Estanca LED 1,5 m 36 W, 4.600 lm, IP65, IK08"),
    "APL":  dict(P=30,  phi=3300,  m=1.0, desc="Proyector/aplique LED exterior 30 W, 3.300 lm, IP66, FHS = 0 %, 3.000 K"),
}
MF = 0.80   # CIE 97:2005: LLMF 0,90 (L90 a 25.000 h) × LSF 1,00 × LMF 0,93 × RSMF 0,95 ≈ 0,80

# ---------------------------------------------------------------- recintos y criterios
# E_req, UGR_L, U0, Ra: UNE-EN 12464-1:2022 (tablas del apartado 7). VEEI_lim: CTE DB-HE 3, tabla 3.1-HE3.
ROOMS = {
 "Sala de actividades":        dict(tipo="CAMP", h_lum=5.20, h_wp=0.00, E=300, UGR=22, U0=0.50, VEEI=4.0, ref="12464-1 'Salas de deporte y gimnasios' (300 lx; U0 0,40) y UNE-EN 12193 clase III (U0 0,50)", rho=(0.5, 0.5, 0.2), grid=(6, 4)),
 "Zona de acceso y recepción": dict(tipo="LIN",  h_lum=3.00, h_wp=0.85, E=300, UGR=22, U0=0.60, VEEI=4.0, ref="12464-1 'Mostrador de recepción'", rho=(0.5, 0.5, 0.2), grid=(2, 2)),
 "Recibidor":                  dict(tipo="DW",   h_lum=3.35, h_wp=0.00, E=100, UGR=22, U0=0.40, VEEI=4.0, ref="12464-1 'Vestíbulos de entrada'", rho=(0.5, 0.3, 0.2), grid=(1, 3)),
 "Zona de máquinas":           dict(tipo="PAN",  h_lum=2.50, h_wp=0.00, E=300, UGR=22, U0=0.50, VEEI=4.0, ref="12464-1 'Salas de deporte y gimnasios' (300 lx; U0 0,40) y UNE-EN 12193 clase III (U0 0,50)", rho=(0.7, 0.5, 0.2), grid=(4, 2)),
 "Administración":             dict(tipo="PAN",  h_lum=2.50, h_wp=0.85, E=500, UGR=19, U0=0.60, VEEI=3.0, ref="12464-1 'Oficinas: escritura, lectura, proceso de datos'", rho=(0.7, 0.5, 0.2), grid=(2, 2)),
 "Box de masaje":              dict(tipo="PAN",  h_lum=2.50, h_wp=0.85, E=300, UGR=19, U0=0.60, VEEI=4.0, ref="12464-1 'Salas de masaje y radioterapia'", rho=(0.7, 0.5, 0.2), grid=(2, 1)),
 "Vestuario masculino":        dict(tipo="DWE",  h_lum=2.50, h_wp=0.00, E=200, UGR=25, U0=0.40, VEEI=4.0, ref="12464-1 'Vestuarios, lavabos, baños y aseos'", rho=(0.7, 0.6, 0.3), grid=(4, 3)),
 "Vestuario femenino":         dict(tipo="DWE",  h_lum=2.50, h_wp=0.00, E=200, UGR=25, U0=0.40, VEEI=4.0, ref="12464-1 'Vestuarios, lavabos, baños y aseos'", rho=(0.7, 0.6, 0.3), grid=(4, 3)),
 "Aseo-ducha accesible VH":    dict(tipo="DWE",  h_lum=2.50, h_wp=0.00, E=200, UGR=25, U0=0.40, VEEI=4.0, ref="12464-1 'Vestuarios, lavabos, baños y aseos'", rho=(0.7, 0.6, 0.3), grid=(2, 1)),
 "Aseo-ducha accesible VM":    dict(tipo="DWE",  h_lum=2.50, h_wp=0.00, E=200, UGR=25, U0=0.40, VEEI=4.0, ref="12464-1 'Vestuarios, lavabos, baños y aseos'", rho=(0.7, 0.6, 0.3), grid=(2, 1)),
 "Cuarto de ACS":              dict(tipo="EST",  h_lum=2.50, h_wp=0.00, E=200, UGR=25, U0=0.40, VEEI=4.0, ref="12464-1 'Salas de máquinas e instalaciones'", rho=(0.5, 0.5, 0.2), grid=(1, 1)),
 "Sala de bombas PCI":         dict(tipo="EST",  h_lum=2.50, h_wp=0.00, E=200, UGR=25, U0=0.40, VEEI=4.0, ref="12464-1 'Salas de máquinas e instalaciones'", rho=(0.5, 0.5, 0.2), grid=(1, 1)),
}


def place_grid(poly, nx, ny, margin_frac=0.5):
    """Retícula regular de nx × ny luminarias sobre el rectángulo envolvente del recinto, con la
    separación al borde igual a la mitad de la separación entre luminarias (criterio habitual),
    conservando solo las que quedan dentro del recinto (a más de 0,30 m de los paramentos)."""
    x0, y0, x1, y1 = poly.bounds
    dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    inner = poly.buffer(-0.30)
    pts = []
    for i in range(nx):
        for j in range(ny):
            p = (x0 + dx * (i + margin_frac), y0 + dy * (j + margin_frac))
            if inner.contains(Point(p)):
                pts.append(p)
    return pts


def calc_points(poly, step=0.5, border=0.5):
    """Malla de cálculo (UNE-EN 12464-1, 5.4: zona de tarea; se excluye una banda de 0,50 m)."""
    inner = poly.buffer(-border)
    if inner.is_empty:
        inner = poly.buffer(-0.2)
    x0, y0, x1, y1 = inner.bounds
    P = prepared.prep(inner)
    xs = np.arange(x0 + step / 2, x1, step); ys = np.arange(y0 + step / 2, y1, step)
    pts = [(x, y) for x in xs for y in ys if P.contains(Point(x, y))]
    return np.array(pts)


def direct_E(pts, lums, h, phi, m):
    E = np.zeros(len(pts))
    I0 = phi * (m + 1) / (2 * math.pi)
    for (lx, ly) in lums:
        dx = pts[:, 0] - lx; dy = pts[:, 1] - ly
        d2 = dx * dx + dy * dy + h * h
        cosg = h / np.sqrt(d2)
        E += I0 * cosg ** (m + 1) / d2
    return E


def room_calc(name, cfg, lums=None):
    poly = geo.ROOMS[name]
    L = LUM[cfg["tipo"]]
    if lums is None:
        lums = place_grid(poly, *cfg["grid"])
    h = cfg["h_lum"] - cfg["h_wp"]
    pts = calc_points(poly)
    Ed = direct_E(pts, lums, h, L["phi"], L["m"])
    # flujo dividido: superficie total del recinto (suelo + techo + paredes hasta h_lum)
    A = poly.area; Pm = poly.length
    Asup = 2 * A + Pm * cfg["h_lum"]
    rc, rw, rf = cfg["rho"]
    rho_m = (rc * A + rw * Pm * cfg["h_lum"] + rf * A) / Asup
    Er = len(lums) * L["phi"] * rho_m / (Asup * (1 - rho_m))
    E = MF * (Ed + Er)
    Em, Emin = float(E.mean()), float(E.min())
    P = len(lums) * L["P"]
    K = 2 * A / (h * Pm)  # índice del local generalizado K = 2·S/(h·perímetro)
    VEEI = P * 100 / (A * Em)
    return dict(name=name, tipo=cfg["tipo"], N=len(lums), lums=lums, A=A, Pm=Pm, h=h, K=K, rho_m=rho_m,
                Ed_mean=float(Ed.mean()), Er=Er, Em=Em, Emin=Emin, U0=Emin / Em, P=P, W_m2=P / A,
                VEEI=VEEI, VEEI_lim=cfg["VEEI"], E_req=cfg["E"], U0_req=cfg["U0"], UGR=cfg["UGR"],
                ok=(Em >= cfg["E"] and Emin / Em >= cfg["U0"] and VEEI <= cfg["VEEI"]), ref=cfg["ref"],
                phi=L["phi"], Plum=L["P"], m=L["m"], h_lum=cfg["h_lum"], h_wp=cfg["h_wp"], npts=len(pts))


# Disposición manual donde la retícula automática no se ajusta a la forma del recinto
MANUAL = {
    # Sala: 4 filas × 6 columnas sobre la planta en L de la sala, evitando la zona de máquinas
    # (x > 60,9; 84,3 < y < 92,4) y el bloque de servicios (y > 93,0 para x < 53,3).
    # Sala: retícula de 5,00 × 5,00 m optimizada (15 campanas: 3 circuitos de 5, ITC-BT-28 apdo. 4)
    "Sala de actividades": [(41.72, 90.74), (46.72, 80.74), (46.72, 85.74), (46.72, 90.74), (51.72, 80.74),
                            (51.72, 85.74), (51.72, 90.74), (56.72, 80.74), (56.72, 85.74), (56.72, 90.74),
                            (56.72, 95.74), (61.72, 80.74), (61.72, 95.74), (66.72, 80.74), (66.72, 95.74)],
    "Zona de acceso y recepción": [(40.55, 86.40), (42.35, 86.40), (40.70, 88.10), (42.40, 88.10)][:3],
    "Vestuario masculino": [(40.60, 97.70), (42.20, 97.70), (43.80, 97.70), (45.40, 97.70), (40.90, 94.80), (42.30, 95.80), (42.30, 93.90), (44.80, 93.75)],
    "Vestuario femenino":  [(47.40, 97.70), (49.00, 97.70), (50.60, 97.70), (52.20, 97.70), (52.20, 95.20), (50.70, 95.40), (50.70, 93.80), (48.20, 93.75)],
}

def run(verbose=True):
    res = {}
    for name, cfg in ROOMS.items():
        r = room_calc(name, cfg, MANUAL.get(name))
        res[name] = r
        if verbose:
            print(f"{name:28s} {r['tipo']:4s} N={r['N']:2d} A={r['A']:6.1f} K={r['K']:4.2f} Ed={r['Ed_mean']:6.0f} Er={r['Er']:5.0f} "
                  f"Em={r['Em']:6.0f}/{r['E_req']} U0={r['U0']:.2f}/{r['U0_req']} P={r['P']:5.0f}W {r['W_m2']:4.1f}W/m2 VEEI={r['VEEI']:.2f}/{r['VEEI_lim']} {'OK' if r['ok'] else 'NO'}")
    return res

if __name__ == "__main__":
    res = run()
    P = sum(r["P"] for r in res.values()); A = sum(r["A"] for r in res.values())
    print("P total", P, "A", round(A, 1), "W/m2", round(P / A, 2))
