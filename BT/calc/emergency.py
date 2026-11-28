"""Alumbrado de emergencia (seguridad): evacuación y ambiente/antipánico.
CTE DB-SUA 4, apartados 2.1 a 2.4; REBT ITC-BT-28, apartado 3; UNE-EN 1838 (solo luz directa,
sin reflexiones; factor de mantenimiento no aplicable al flujo asignado de emergencia)."""
import math, numpy as np
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
import geo, lighting

# Tipos de luminaria de emergencia autónoma (UNE-EN 60598-2-22), 1 h de autonomía, flujo asignado en emergencia
ET = {
    "E-K":   dict(phi=500, m=1.5, P=3, desc="Kit de emergencia integrado en campana LED: 500 lm durante 1 h"),
    "E300":  dict(phi=300,  m=1.0, P=4, desc="Autónoma LED 300 lm, 1 h, no permanente, IP42, test automático"),
    "E160":  dict(phi=160,  m=1.0, P=3, desc="Autónoma LED 160 lm, 1 h, no permanente, IP65 en locales húmedos, test automático"),
    "E300X": dict(phi=300,  m=1.0, P=4, desc="Autónoma LED 300 lm, 1 h, IP65 IK07, exterior sobre puerta"),
}
# (id, tipo, x, y, altura de montaje, recinto)  — posiciones sobre el modelo IFC
EMER = [
    # sala: kits en 6 de las 15 campanas (repartidos en los 3 circuitos A1-A3) + puertas de salida y BIE
    ("E01", "E-K", 46.72, 80.74, 5.20, "Sala de actividades"), ("E02", "E-K", 56.72, 80.74, 5.20, "Sala de actividades"),
    ("E03", "E-K", 66.72, 80.74, 5.20, "Sala de actividades"), ("E04", "E-K", 46.72, 90.74, 5.20, "Sala de actividades"),
    ("E05", "E-K", 56.72, 90.74, 5.20, "Sala de actividades"), ("E06", "E-K", 66.72, 95.74, 5.20, "Sala de actividades"),
    ("E07", "E300", 60.10, 98.55, 2.50, "Sala de actividades"),   # sobre la salida de emergencia (C/ E. Salazar Chapela)
    ("E08", "E300", 55.80, 98.55, 2.50, "Sala de actividades"),   # BIE-2
    ("E09", "E300", 42.60, 92.80, 2.50, "Sala de actividades"),   # BIE-1, junto a la salida por el recibidor
    ("E10", "E300", 41.30, 90.20, 2.50, "Sala de actividades"),   # puerta P7 del recibidor (lado interior)
    ("E11", "E300", 50.00, 92.80, 2.50, "Sala de actividades"),   # frente a los accesos de los vestuarios
    ("E12", "E300", 60.70, 86.20, 2.50, "Sala de actividades"),   # salida del frente acristalado de la zona de máquinas
    ("E13", "E300", 40.80, 86.60, 2.50, "Zona de acceso y recepción"),
    ("E14", "E160", 39.10, 91.20, 3.30, "Recibidor"),
    ("E15", "E300", 64.50, 90.20, 2.50, "Zona de máquinas"), ("E16", "E300", 64.50, 86.40, 2.50, "Zona de máquinas"),
    ("E17", "E160", 41.80, 84.70, 2.40, "Administración"),     # junto a la puerta y sobre el CGMP
    ("E18", "E160", 40.40, 83.80, 2.40, "Administración"),     # CGMP (5 lx)
    ("E19", "E160", 43.30, 80.60, 2.40, "Box de masaje"),
    ("E20", "E160", 44.20, 93.70, 2.40, "Vestuario masculino"), ("E21", "E160", 41.40, 96.30, 2.40, "Vestuario masculino"),
    ("E22", "E160", 44.30, 97.80, 2.40, "Vestuario masculino"),
    ("E23", "E160", 47.80, 93.70, 2.40, "Vestuario femenino"), ("E24", "E160", 51.80, 96.30, 2.40, "Vestuario femenino"),
    ("E25", "E160", 48.80, 97.80, 2.40, "Vestuario femenino"),
    ("E26", "E160", 44.70, 95.50, 2.40, "Aseo-ducha accesible VH"), ("E27", "E160", 48.00, 95.50, 2.40, "Aseo-ducha accesible VM"),
    ("E28", "E160", 38.70, 94.00, 2.40, "Cuarto de ACS"),      # CS-ACS (5 lx)
    ("E29", "E160", 38.60, 97.70, 2.40, "Sala de bombas PCI"),  # cuadro del grupo PCI (5 lx)
    ("E30", "E300X", 60.10, 99.20, 2.50, "Exterior"),           # exterior salida de emergencia
    ("E31", "E300X", 38.20, 89.00, 2.50, "Exterior"),           # exterior acceso principal (recibidor)
    ("E32", "E300X", 37.00, 99.20, 2.50, "Exterior"),           # exterior puerta de la sala de bombas
]

# Recorridos de evacuación (eje) – Anejo III: dos salidas, recorrido máximo 25 m (plano 001)
RUTAS = {
    "R1 Zona de máquinas → salida de emergencia": [(64.5, 88.4), (60.4, 88.4), (60.1, 96.0), (60.1, 98.7)],
    "R2 Fondo de la sala (NNE) → salida de emergencia": [(66.5, 78.3), (58.0, 83.5), (58.0, 96.0), (60.1, 98.7)],
    "R3 Box de masaje → recibidor (salida principal)": [(43.0, 80.4), (44.6, 81.3), (44.3, 86.6), (42.6, 89.7), (40.9, 90.6)],
    "R4 Vestuario masculino → recibidor": [(41.5, 97.5), (44.5, 93.6), (44.0, 92.4), (41.2, 90.6)],
    "R5 Vestuario femenino → salida de emergencia": [(51.5, 97.5), (49.5, 93.7), (54.0, 92.6), (58.5, 93.5), (60.1, 98.7)],
}
# Puntos con equipos de protección contra incendios y cuadros (E >= 5 lx, DB-SUA 4, 2.3.c)
PUNTOS_5LX = {"BIE-1": (42.6, 92.6), "BIE-2": (55.8, 98.4), "CGMP (Administración)": (39.95, 84.0),
              "CS-ACS (Cuarto de ACS)": (39.10, 95.0), "Cuadro grupo PCI (Sala de bombas)": (39.80, 97.6)}


def E_at(pts, lums):
    pts = np.atleast_2d(pts)
    E = np.zeros(len(pts))
    for (_, t, x, y, h, _r) in lums:
        T = ET[t]; I0 = T["phi"] * (T["m"] + 1) / (2 * math.pi)
        d2 = (pts[:, 0] - x) ** 2 + (pts[:, 1] - y) ** 2 + h * h
        E += I0 * (h / np.sqrt(d2)) ** (T["m"] + 1) / d2
    return E


def run(verbose=True):
    out = {"antipanico": {}, "rutas": {}, "puntos": {}}
    interior = [l for l in EMER if l[5] != "Exterior"]
    for name in ["Sala de actividades", "Zona de acceso y recepción", "Zona de máquinas", "Vestuario masculino", "Vestuario femenino"]:
        poly = geo.ROOMS[name]
        pts = lighting.calc_points(poly, step=0.25, border=0.5)   # ITC-BT-28 3.1.2: se excluye 0,5 m del perímetro
        E = E_at(pts, interior)
        out["antipanico"][name] = dict(Emin=float(E.min()), Emax=float(E.max()), Emed=float(E.mean()), ratio=float(E.max() / E.min()),
                                       ok=bool(E.min() >= 0.5 and E.max() / E.min() <= 40))
    for rn, pl in RUTAS.items():
        ls = LineString(pl); n = int(ls.length / 0.1)
        pts = np.array([ls.interpolate(i * ls.length / n).coords[0] for i in range(n + 1)])
        E = E_at(pts, interior)
        out["rutas"][rn] = dict(L=ls.length, Emin=float(E.min()), Emax=float(E.max()), ratio=float(E.max() / E.min()),
                                ok=bool(E.min() >= 1.0 and E.max() / E.min() <= 40))
    for pn, p in PUNTOS_5LX.items():
        E = float(E_at(np.array([p]), interior)[0])
        out["puntos"][pn] = dict(E=E, ok=E >= 5.0)
    if verbose:
        for k, v in out.items():
            for n, r in v.items():
                print(k, n, {a: round(b, 2) if isinstance(b, float) else b for a, b in r.items()})
    return out


if __name__ == "__main__":
    run()
    from collections import Counter
    print(Counter(l[1] for l in EMER))
