"""Geometría del edificio tomada del modelo IFC exportado de IFC Builder
(Modelos_CYPE/2_IFC_exportado/Teretana_Gimnasio_v9_Modelo_arquitectonico.ifc).
Coordenadas en metros, las mismas del plano 002 y de la plantilla DXF del modelo."""
import json, os
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
IFC = json.load(open(os.path.join(HERE, "ifc2d.json")))


def _poly(e):
    return Polygon(e["poly"][0][0], e["poly"][0][1:]).buffer(0)


SPACES = {e["name"]: _poly(e) for e in IFC["IfcSpace"] if e["z"][0] < 1}
WALLS = [Polygon(p[0], p[1:]).buffer(0) for w in IFC["IfcWall"] for p in w["poly"]]
DOORS = [(e["name"], _poly(e)) for e in IFC["IfcDoor"]]
WINDOWS = [(e["name"], _poly(e), e["z"]) for e in IFC["IfcWindow"]]

# Zona de acceso y recepción: parte de la sala abierta (recinto 'Sala de actividades' del IFC)
# delimitada por la "línea de límite de zona" del plano 002 (y = 89,05; x <= 43,60).
_sala_ifc = SPACES["Sala de actividades"]
RECEPCION = _sala_ifc.intersection(box(30, 84, 43.60, 89.05))
SALA = _sala_ifc.difference(RECEPCION)
# Recibidor acristalado: exterior en el modelo (sin recinto); su envolvente es la mampara R1
# y el techo de panel (IfcSlab 'Techo recibidor R2' en x 37,13-41,22; y 88,65-93,82).
RECIBIDOR = Polygon([(37.13, 88.65), (41.22, 89.36), (40.32, 93.03), (37.13, 93.82)]).buffer(0)
_rec_slab = [e for e in IFC["IfcSlab"] if "recibidor" in (e["name"] or "").lower()][0]
RECIBIDOR = _poly(_rec_slab).difference(_sala_ifc).buffer(0)

ROOMS = {
    # nombre: (polígono, altura del plano de luminarias h_lum sobre el suelo, plano de trabajo, uso)
    "Sala de actividades": SALA,
    "Zona de acceso y recepción": RECEPCION,
    "Recibidor": RECIBIDOR,
    "Zona de máquinas": SPACES["Zona de maquinas"],
    "Administración": SPACES["Administracion"],
    "Box de masaje": SPACES["Box de masaje"],
    "Vestuario masculino": SPACES["Vestuario masculino"],
    "Vestuario femenino": SPACES["Vestuario femenino"],
    "Aseo-ducha accesible VH": SPACES["Aseo-ducha accesible VH"],
    "Aseo-ducha accesible VM": SPACES["Aseo-ducha accesible VM"],
    "Cuarto de ACS": SPACES["Cuarto de ACS"],
    "Sala de bombas PCI": SPACES["Sala de bombas PCI"],
}

# Contorno exterior de la nave (unión de muros + recintos)
NAVE = unary_union(WALLS + list(SPACES.values()) + [RECIBIDOR]).buffer(0.05).buffer(-0.05)
NAVE_EXT = Polygon(NAVE.exterior) if NAVE.geom_type == "Polygon" else Polygon(max(NAVE.geoms, key=lambda g: g.area).exterior)

# Fachada de C/ Hernán Hesse: recta entre (41,00; 77,03) y (35,53; 99,03) (borde exterior de los muros)
def x_fachada_hh(y):
    return 41.00 - (y - 77.03) * (41.00 - 35.53) / (99.03 - 77.03)

# Recinto exterior de climatización (planos 012 y 014): 8,00 x 3,00 m, a 1,00 m de la fachada trasera
RECINTO = box(51.75, 73.03, 59.75, 76.03)
EQUIPOS_EXT = {  # centro (x, y) medido en el plano 014 (1/50) y situado según el plano 012
    "UTA-01": (53.65, 75.24), "VRF-A": (56.35, 74.24), "VRF-B": (57.53, 74.24),
    "SP-ZM": (58.74, 74.27), "MS-1": (53.64, 73.64), "MS-2": (54.94, 73.64),
}
# Unidades interiores (plano 012): sala a +4,50 m; UI-ZM y multi-split en falso techo
UNID_INT = {
    "UI-1": (44.90, 87.97, 4.50), "UI-2": (54.60, 89.30, 4.50),
    "UI-3": (46.00, 81.00, 4.50), "UI-4": (59.80, 81.00, 4.50),
    "UI-ZM": (63.30, 88.40, 2.80),
}

if __name__ == "__main__":
    for k, p in ROOMS.items():
        print(f"{k:30s} {p.area:7.2f} m2  {[round(c,2) for c in p.bounds]}")
    print("Nave", round(NAVE_EXT.area, 2), [round(c, 2) for c in NAVE_EXT.bounds])
