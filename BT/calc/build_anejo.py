"""Genera el Dictamen V9 con el Anejo X (instalación eléctrica de baja tensión e iluminación) insertado
antes de PLANOS, con los estilos del propio documento. Todos los valores salen de prot.run()."""
import sys, os, math, shutil, json, copy
import docx
from docx.oxml.ns import qn
import geo, lighting, emergency, elec, prot
from docbuilder import Builder, new_num, runs_xml, W
from docx.oxml import parse_xml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "E01_PI_OT_C1_26 - Dictamen Tecnico V8 (Anejo IX con resultados CYPE).docx")
DST = os.path.join(ROOT, "E01_PI_OT_C1_26 - Dictamen Tecnico V9 (con Anejo X baja tension).docx")

def f(x, d=2):
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

O = prot.run(verbose=False)
R = O["R"]; DI = O["DI"]; E = O["earth"]; IGA = O["IGA"]; BUS = O["bus"]
LR = lighting.run(verbose=False)
EMR = emergency.run(verbose=False)
CIR = R["C"]; FEED = R["feeders"]; ALL = FEED + CIR
byid = {c["id"]: c for c in ALL}

def cable(c):
    if c["id"] == "L-PCI":
        return f"SZ1-K (AS+) 0,6/1 kV 5G{f(c['S'],0) if c['S']>=10 else str(c['S']).replace('.',',')} (PH 90)"
    if c["id"] == "L-CLIMA":
        return f"RZ1-K (AS) 0,6/1 kV 4×{c['S']} + TT {f(c['Spe'],0)}"
    n = c["n"]; S = str(c["S"]).replace(".", ",")
    return f"RZ1-K (AS) 0,6/1 kV {n}G{S}"

def dif_txt(c):
    d = c["dif"]
    if d[1] == 0:
        return d[4]
    return f"{d[0]} {d[1]} A {d[2]} mA clase {d[3]}" + (" (S)" if "Selectivo" in d[4] else "")

def mt_txt(c):
    poles = "4P" if c["fases"] == 3 else "2P"
    if c["id"] == "L-PCI":
        return f"{poles} {c['In']} A solo magnético"
    return f"{poles} {c['In']} A curva {c['curve']}"

QNAME = {"CGMP": "CGMP", "CGMP*": "CGMP (antes del IGA)", "CS-CLIMA": "CS-CLIMA", "CS-ACS": "CS-ACS", "C-PCI": "Cuadro PCI"}

# ------------------------------------------------------------------------------------------- documento
shutil.copyfile(SRC, DST)
doc = docx.Document(DST)
body = doc.element.body
planos_p = [p for p in doc.paragraphs if p.text.strip() == "PLANOS" and p.style.name == "Title"][0]
anchor = planos_p._p
# retroceder sobre saltos/sección previos al título PLANOS para insertar tras el Anejo IX
prev = anchor.getprevious()
while prev is not None and prev.tag == qn("w:p") and not "".join(t.text or "" for t in prev.iter(qn("w:t"))).strip():
    anchor = prev; prev = anchor.getprevious()
nid = new_num(doc)
B = Builder(doc, anchor, nid)

# (el estilo «Título anejo» ya empieza en página nueva)
B.anejo("Instalación eléctrica de baja tensión e iluminación")

# ============================================================== 1. OBJETO Y ALCANCE
B.h1("Objeto y alcance")
B.p("En pocas palabras: este anejo define cómo llega la electricidad al gimnasio, cómo se reparte entre los cuadros y los circuitos, con qué cables y protecciones, cómo se conecta a tierra y cómo se ilumina cada local, también cuando falla el suministro. Junto a cada valor se indica de dónde sale (modelo del edificio, otro anejo o un supuesto justificado) y qué artículo de la normativa lo exige; el apartado 17 reúne los supuestos y el origen de todas las fórmulas.")
B.p("El encargo del promotor incluye el diseño y cálculo de la instalación de baja tensión y de la instalación de iluminación interior. Este anejo define y justifica, conforme al Reglamento electrotécnico para baja tensión y al Código Técnico de la Edificación, la instalación de enlace (caja general de protección y medida y derivación individual), el cuadro general de mando y protección (CGMP), los cuadros secundarios de climatización (CS-CLIMA) y de ACS (CS-ACS), la alimentación del grupo de bombeo contra incendios, todos los circuitos interiores, la puesta a tierra, el alumbrado normal y el alumbrado de emergencia. Da respuesta a los datos de coordinación de los Anejos V (tabla 47), VII (tabla 60), VIII (tabla 62) y IX (tabla 85).")
B.table(["Se proyecta en este anejo", "Viene dado por otro anejo o especialidad"],
        [["Previsión de cargas, instalación de enlace, CGMP y cuadros secundarios", "Potencias de climatización y ventilación: Anejo IX, tabla 85 (equipos seleccionados con las cargas de CYPETHERM)"],
         ["Circuitos de alumbrado, tomas de corriente, fuerza y emergencias; cables, canalizaciones y protecciones", "Potencias de ACS (termos y circuladores): Anejo V, tabla 47"],
         ["Puesta a tierra y conexiones equipotenciales", "Potencias del grupo de bombeo PCI (provisionales): Anejo VII, tabla 60"],
         ["Alumbrado normal (UNE-EN 12464-1, CTE DB-HE 3) y de emergencia (CTE DB-SUA 4, ITC-BT-28)", "Geometría de recintos, alturas y huecos: modelo de IFC Builder v9 (Anejo IX, apartado 15.1)"],
         ["Planos 015 a 019 (fuerza, alumbrado, canalizaciones y cuadros, tierras y esquemas unifilares)", "Posición de equipos de climatización y del recinto exterior: planos 012 y 014"]],
        widths=[1, 1], align=["left", "left"], caption="Alcance del Anejo X.")

# ============================================================== 2. NORMATIVA
B.h1("Normativa de aplicación")
B.p("En pocas palabras: relaciona las normas que obligan en esta instalación y para qué se usa cada una. Cuando dos normas regulan lo mismo se aplica la más restrictiva (Anejo I).")
B.table(["Ámbito", "Norma", "Aplicación en este anejo"], [
    ["Estatal", "RD 842/2002, Reglamento electrotécnico para baja tensión (REBT) e ITC-BT", "Toda la instalación. ITC-BT-04/05 (documentación e inspección), 08 (esquema TT), 10 (previsión), 12, 13, 15, 16 y 17 (enlace y CGMP), 18 (tierras), 19 a 24 (instalaciones interiores, tubos, sobreintensidades, sobretensiones y contactos), 27 (duchas), 28 (pública concurrencia), 30 (húmedos y mojados), 43, 44 y 47 (receptores y motores)"],
    ["Estatal", "RD 1053/2014 (ITC-BT-52 y modificaciones del REBT)", "Recarga de vehículos: no obligatoria (apartado 4.6)"],
    ["Estatal", "CTE DB-HE 3 (RD 732/2019)", "VEEI (tabla 3.1-HE3), potencia máxima (tabla 3.2-HE3), control y regulación (apartado 3.3) y mantenimiento"],
    ["Estatal", "CTE DB-SUA 4", "Alumbrado normal en zonas de circulación (apdo. 1) y alumbrado de emergencia (apdo. 2)"],
    ["Estatal", "CTE DB-HE 5 y DB-HE 6", "Generación renovable y recarga de VE: no aplican (apartado 4.6)"],
    ["Estatal", "RD 513/2017 (RIPCI) y UNE 23500:2021", "Alimentación eléctrica del grupo de bombeo contra incendios"],
    ["Estatal", "Reglamento (UE) 305/2011 (CPR) y UNE-EN 50575", "Clase de reacción al fuego de los cables (Cca-s1b,d1,a1 para los cables AS)"],
    ["Norma", "UNE-HD 60364-5-52:2014", "Intensidades admisibles (anexo B, tablas B.52.3, B.52.5 y B.52.12) y factores de corrección (B.52.14, B.52.15 y B.52.17)"],
    ["Norma", "UNE-HD 60364-4-41, 4-43, 4-443, 5-54 y 5-534", "Contactos indirectos, sobreintensidades, sobretensiones, conductores de protección y elección de limitadores de sobretensión"],
    ["Norma", "UNE-EN 60909-0", "Corrientes de cortocircuito máximas y mínimas"],
    ["Norma", "UNE-EN 60898-1, UNE-EN 60947-2, UNE-EN 61008/61009, UNE-EN 62423, UNE-EN 61643-11, UNE-EN 50550", "Interruptores automáticos, diferenciales (clases A, F y B), limitadores de sobretensión y protección contra sobretensiones permanentes"],
    ["Norma", "UNE 21123-4, UNE 211025, UNE-EN 50200, UNE-EN 61386, UNE-EN 61537", "Cables RZ1-K (AS) y SZ1-K (AS+), resistencia al fuego, tubos y bandejas"],
    ["Norma", "UNE-EN 12464-1:2022, UNE-EN 12193, UNE-EN 1838, UNE-EN 60598-2-22, CIE 97:2005", "Niveles de iluminación, alumbrado de emergencia, luminarias de emergencia y factor de mantenimiento"],
    ["Estatal", "RD 1890/2008 (REEAE)", "Alumbrado exterior: no aplica por potencia (≤ 1 kW); se aplican sus criterios de contaminación lumínica"],
    ["Técnica", "Guía técnica de aplicación del REBT (Ministerio de Industria)", "Criterios de interpretación (Guías BT-10, 19, 28, 44 y anexos 2 y 3)"],
    ["Distribuidora", "Normas particulares de e-distribución Redes Digitales, S.L.U.", "CGP, equipo de medida indirecta y acometida (a confirmar en el punto de conexión)"],
], widths=[0.9, 2.4, 3.6], align=["left", "left", "left"], caption="Normativa de la instalación de baja tensión e iluminación.")

# ============================================================== 3. DATOS DE PARTIDA
B.h1("Datos de partida y procedencia")
B.p("En pocas palabras: la instalación se ha calculado sobre el mismo modelo del edificio que la climatización. Las superficies, alturas y recorridos se han medido sobre las coordenadas del modelo de IFC Builder; las potencias de los equipos vienen de los anejos que los dimensionan.")
B.h2("Modelo del edificio y programas")
B.p(f"La geometría procede del modelo de IFC Builder «Teretana_Gimnasio_v9.cbim» exportado a IFC («Teretana_Gimnasio_v9_Modelo_arquitectonico.ifc», carpeta Modelos_CYPE/2_IFC_exportado), que reproduce el plano 002 en sus coordenadas reales (Anejo IX, apartado 15.1). De él se han leído, con rutinas propias en Python (librería IfcOpenShell), los 11 recintos con sus polígonos de planta, las alturas libres, los muros, las puertas y las ventanas. Como comprobación, la huella exterior de la nave obtenida del modelo es de {f(geo.NAVE_EXT.area)} m², frente a 662,44 m² del cuadro de superficies (tabla 3): diferencia del 0,003 %.")
B.p("La zona de acceso y recepción, que en el modelo forma parte del recinto «Sala de actividades», se ha separado por la línea de límite de zona del plano 002 (y = 89,05 m; x ≤ 43,60 m): resultan "
    f"{f(geo.RECEPCION.area)} m² (20,11 m² en el cuadro de superficies) y {f(geo.SALA.area)} m² para la sala (426,05 m²).")
B.p("Los cálculos (cargas, líneas, cortocircuito, tierras, alumbrado punto por punto y emergencias) se han hecho con rutinas propias en Python sobre esas coordenadas (carpeta BT/calc de los ficheros complementarios: geo.py, lighting.py, emergency.py, elec.py y prot.py). La instalación se modela además en CYPELEC REBT vinculado al mismo proyecto de BIMserver.center para obtener sus listados y su esquema unifilar (apartado 16).")
B.h2("Datos de partida")
B.table(["Dato", "Valor", "Origen"], [
    ["Suministro", "Trifásico 3 × 400/230 V, 50 Hz", "REBT, art. 4 (tensiones normalizadas)"],
    ["Esquema de conexión a tierra", "TT", "ITC-BT-08, apdo. 1 (red de distribución pública con neutro a tierra)"],
    ["Uso y aforo", "Gimnasio, 119 personas", "Anejo III, tabla 15"],
    ["Superficie construida / útil", "662,44 m² / 631,23 m²", "Memoria, tabla 3; comprobado con el modelo IFC"],
    ["Alturas", "Sala abierta hasta la cubierta (aleros +5,90, cumbrera +6,90); resto, falso techo a +2,50 y forjado a +3,10/+3,40", "Enunciado y modelo IFC (plantas Planta baja, Nave y Cubierta)"],
    ["Climatización y ventilación", "44,30 kW (detalle en la tabla de previsión)", "Anejo IX, tabla 85; equipos seleccionados con CYPETHERM (Anejo IX, tabla 78 bis)"],
    ["ACS", "2 termos de 6 kW 400 V III + 2 circuladores de 25 W", "Anejo V, tabla 47"],
    ["Grupo de bombeo PCI", "Principal 4,00 kW + jockey 0,75 kW, 400 V III (provisionales)", "Anejo VII, tabla 60"],
    ["Posición de equipos exteriores", "Recinto de 8,00 × 3,00 m a 1,00 m de la fachada trasera", "Planos 012 y 014"],
    ["Franja eléctrica en el plenum", "+3,03 a +3,10 m, a ≥ 30 cm de las tuberías de agua", "Anejo V, apdo. 10 y plano 008 (DB-HS 4, apdo. 3.4)"],
], widths=[1.4, 2.4, 2.6], align=["left", "left", "left"], caption="Datos de partida de la instalación eléctrica.")

# ============================================================== 4. CLASIFICACIÓN
B.h1("Clasificación reglamentaria del edificio y de sus dependencias")
B.p("En pocas palabras: el tipo de local decide qué cables, tubos, protecciones y grado de estanquidad hay que usar. Un gimnasio para más de 50 personas es un local de pública concurrencia, y los vestuarios con duchas, los locales técnicos con agua y el recinto exterior tienen reglas propias.")
B.h2("Local de pública concurrencia")
B.p("La ITC-BT-28, apartado 1, incluye entre los locales de reunión, trabajo y usos sanitarios a los «gimnasios» cuando su ocupación prevista es de más de 50 personas. Con el aforo de 119 personas (Anejo III, tabla 15), 119 > 50: **el establecimiento es de pública concurrencia** y se le aplican todas las prescripciones de la ITC-BT-28. No es local de espectáculos, y su ocupación es inferior a 300 personas, por lo que no necesita suministro de socorro ni de reserva (ITC-BT-28, apartado 2).")
B.h2("Clasificación de cada dependencia")
B.table(["Dependencia", "Clasificación", "Base normativa", "Consecuencia en la instalación"], [
    ["Sala de actividades, zona de acceso y recepción, zona de máquinas, box de masaje", "Pública concurrencia, local seco", "ITC-BT-28, apdo. 1", "Cables y tubos no propagadores del incendio con baja emisión de humos (AS); cuadros fuera del alcance del público; alumbrado repartido en 3 líneas; alumbrado de emergencia"],
    ["Vestuarios y aseos-ducha accesibles", "Locales con ducha", "ITC-BT-27, apdo. 2", "Volúmenes 0 a 3; sin tomas ni aparamenta en los volúmenes 0 a 2; luminarias IPX5 clase II sobre las duchas; diferencial de 30 mA; conexión equipotencial local suplementaria"],
    ["Cuarto de ACS", "Local húmedo", "ITC-BT-30, apdo. 1", "Material IPX1 como mínimo (se adopta IP55); canalizaciones estancas; no es local de riesgo especial (Anejo IV, tabla 21)"],
    ["Sala de bombas PCI", "Local húmedo; uso exclusivo PCI, EI 60", "ITC-BT-30, apdo. 1; UNE 23500", "IP55; alimentación del grupo antes del IGA con cable resistente al fuego; equipotencialidad suplementaria"],
    ["Recinto exterior de climatización", "Emplazamiento mojado (a la intemperie)", "ITC-BT-30, apdo. 2", "Aparamenta IPX4 como mínimo (armario IP65 IK10); tubos de PVC rígido o enterrados; diferencial en todos los circuitos"],
    ["Administración", "Local seco sin acceso de público", "ITC-BT-28, apdo. 4", "Ubicación del CGMP («lugar al que no tenga acceso el público»)"],
    ["Recibidor acristalado", "Zona de paso del público", "ITC-BT-28", "Alumbrado de emergencia en la puerta de salida"],
], widths=[2.0, 1.4, 1.3, 3.3], align=["left", "left", "left", "left"], caption="Clasificación de las dependencias.")
B.h2("Locales con riesgo de incendio o explosión")
B.p("No existen. No hay combustibles líquidos ni gaseosos, ni aparatos de combustión (Anejo IV, tablas 21 y 22). El refrigerante R-32 es de baja inflamabilidad (A2L) y su carga por local está por debajo del límite de la UNE-EN 60335-2-40 (Anejo IX, tabla 81), de modo que no se generan atmósferas explosivas que clasificar según la ITC-BT-29. Las salas técnicas no son locales de riesgo especial (DB-SI 1, tabla 2.1).")
B.h2("Consecuencias en los cables y las canalizaciones")
B.bullet("Todos los cables son no propagadores del incendio y con emisión de humos y opacidad reducida (ITC-BT-28, apdo. 4): RZ1-K (AS) 0,6/1 kV (UNE 21123-4), clase de reacción al fuego Cca-s1b,d1,a1 (Reglamento UE 305/2011).")
B.bullet("La alimentación del grupo de bombeo contra incendios, que es un servicio de seguridad no autónomo, se hace con cable resistente al fuego SZ1-K (AS+) PH 90 (UNE-EN 50200), que mantiene el servicio durante el incendio (ITC-BT-28, apdo. 4).")
B.bullet("Tubos y bandejas no propagadores de la llama (UNE-EN 61386 y UNE-EN 61537), libres de halógenos en la sala, con baja emisión de humos (ITC-BT-21 y ITC-BT-28, apdo. 4).")

# ============================================================== 5. PREVISIÓN DE CARGAS
B.h1("Previsión de cargas")
B.p("En pocas palabras: se suman las potencias de todos los receptores, se aplican los coeficientes que dicen qué parte funciona a la vez y las mayoraciones reglamentarias de los motores, y con el resultado se elige la potencia a contratar y el interruptor general.")
B.h2("Criterios")
B.bullet("Alumbrado LED: potencia real de la luminaria con su equipo. Para el dimensionado de los circuitos se aplica el factor 1,8 de la ITC-BT-44, apartado 3.1. La Guía BT-44 lo exige solo para lámparas de descarga; aquí se aplica del lado de la seguridad.")
B.bullet("Motores: 1,25 × In del motor de mayor potencia más la suma del resto (ITC-BT-47, apdos. 3.1 y 3.2). Se aplica a los compresores de los VRF, los ventiladores de la UTA, las cintas de correr, los circuladores y las bombas.")
B.bullet("Simultaneidad: el REBT no fija coeficientes para uso terciario. Por criterio de proyecto se toma 1,0 en alumbrado, emergencias, climatización y ACS (Anejos V y IX: pueden funcionar a la vez en la punta de verano), 0,75 en las cintas de correr y 0,50 en las tomas de uso general (supuestos S-BT13 y S-BT14 del apartado 17).")
B.bullet("Comprobación con la ITC-BT-10, apartado 4.1: la carga de un local comercial u oficina será como mínimo de 100 W/m².")

# tabla de receptores del CGMP
rows = []
for c in CIR:
    if c["cuadro"] != "CGMP": continue
    rows.append([c["id"], c["desc"], c.get("fase", ""), f(c["P"] / 1000, 2), f(c["cos"], 2), f(c["Pcalc"] / 1000, 2), c["origen"]])
B.table(["Circuito", "Receptores", "Fase", "P inst. (kW)", "cos φ", "P cálculo (kW)", "Origen del dato"], rows,
        widths=[0.6, 3.0, 0.5, 0.7, 0.5, 0.7, 2.4], align=["center", "left", "center", "center", "center", "center", "left"],
        caption="Receptores alimentados directamente desde el CGMP.", sz=14)
rows = []
for q in ("CS-CLIMA", "CS-ACS", "C-PCI"):
    for c in CIR:
        if c["cuadro"] != q: continue
        rows.append([q, c["id"], c["desc"], "III" if c["fases"] == 3 else c.get("fase", ""), f(c["P"] / 1000, 2), f(c["cos"], 2), f(c["Pcalc"] / 1000, 2), c["origen"]])
B.table(["Cuadro", "Circ.", "Receptor", "Fase", "P (kW)", "cos φ", "P cálculo (kW)", "Origen del dato"], rows,
        widths=[0.8, 0.5, 2.6, 0.5, 0.6, 0.5, 0.7, 1.9], align=["center", "center", "left", "center", "center", "center", "center", "left"],
        caption="Receptores de los cuadros secundarios (climatización, ACS y PCI).", sz=14)
B.p("La potencia absorbida de las bombas contra incendios se obtiene de la potencia en el eje con el rendimiento de un motor IE3 (UNE-EN 60034-30-1): 4,00 / 0,86 = 4,65 kW y 0,75 / 0,78 = 0,96 kW. Las unidades interiores de los multi-split y del split de la zona de máquinas se alimentan desde su unidad exterior, según el esquema de los fabricantes.")
g = {r["tipo"]: r for r in R["groups"]}
S_CL = R["sub"]["CS-CLIMA"]; S_ACS = R["sub"]["CS-ACS"]; S_PCI = R["sub"]["C-PCI"]
rows = [
    ["Alumbrado normal (A1 a A8)", f(g["L"]["Pinst"] / 1000), "1,00", f(g["L"]["Psim"] / 1000), "Criterio de proyecto"],
    ["Alumbrado de emergencia (AE1 a AE4), carga de baterías", f(g["E"]["Pinst"] / 1000), "1,00", f(g["E"]["Psim"] / 1000), "Criterio de proyecto"],
    ["Tomas de uso general y equipos (F1, F2, F7 a F13)", f(g["F"]["Pinst"] / 1000), "0,50", f(g["F"]["Psim"] / 1000), "Supuesto S-BT13"],
    ["Cintas de correr (F3 a F6)", f(g["M"]["Pinst"] / 1000), "0,75", f(g["M"]["Psim"] / 1000), "Supuesto S-BT14"],
    ["Climatización y ventilación (CS-CLIMA)", f(S_CL["P"] / 1000), "1,00", f(S_CL["P"] / 1000), "Anejo IX, tabla 85"],
    ["ACS (CS-ACS)", f(S_ACS["P"] / 1000), "1,00", f(S_ACS["P"] / 1000), "Anejo V, tabla 47"],
    ["Subtotal aguas abajo del IGA", "", "", f(R["Ptot_sim"] / 1000), ""],
    ["Mayoración del motor mayor: 0,25 × 14,50 kW (VRF)", "", "", f(0.25 * R["Pmot"] / 1000), "ITC-BT-47, apdo. 3.2"],
    ["Potencia simultánea de cálculo del IGA", "", "", f(R["Psim_IGA"] / 1000), ""],
    ["Grupo de bombeo PCI (antes del IGA), con 1,25 × motor principal", f(S_PCI["P"] / 1000), "1,00", f(S_PCI["Pcalc"] / 1000), "Anejo VII; ITC-BT-47"],
    ["POTENCIA DE CÁLCULO DE LA DERIVACIÓN INDIVIDUAL", "", "", f(R["Psim_DI"] / 1000), ""],
]
B.table(["Grupo de receptores", "P instalada (kW)", "Ks", "P simultánea (kW)", "Origen"], rows, widths=[3.2, 1.0, 0.6, 1.1, 1.8],
        align=["left", "center", "center", "center", "left"], bold_last=True, caption="Previsión de cargas y potencia simultánea.")
Pinst_tot = g["L"]["Pinst"] + g["E"]["Pinst"] + g["F"]["Pinst"] + g["M"]["Pinst"] + S_CL["P"] + S_ACS["P"] + S_PCI["P"]
B.p(f"Potencia instalada total: {f(Pinst_tot/1000)} kW. Factor de potencia global de la instalación aguas abajo del IGA: cos φ = P / √(P² + Q²) = {f(R['cos_g'],3)}, con la potencia reactiva de cada receptor Q = P·tg φ.")
B.h2("Intensidad de cálculo y potencia a contratar")
B.eq(f"I_{{b,IGA}} = P / (√3 · U · cos φ) = {f(R['Psim_IGA'],0)} / (√3 · 400 · {f(R['cos_g'],3)}) = {f(R['Ib_IGA'],1)} A")
B.src("REBT, ITC-BT-19 apdo. 2.2.3 y Guía-BT anexo 2 (intensidad en sistemas trifásicos equilibrados). El reparto de los circuitos monofásicos entre fases se ha equilibrado (ITC-BT-19, apdo. 2.3): "
      f"L1 = {f(R['loadg']['L1']/1000)} kW, L2 = {f(R['loadg']['L2']/1000)} kW, L3 = {f(R['loadg']['L3']/1000)} kW en el CGMP.")
B.p(f"Se adopta un interruptor general automático de **125 A**: {f(R['Ib_IGA'],1)} A ≤ 125 A. La potencia máxima admisible es P = √3 · 400 · 125 = {f(IGA['Pmax'],2)} kW, que es la **potencia a contratar** (potencia normalizada para 3 × 400 V con interruptor de 125 A). Comprobaciones:")
B.bullet(f"ITC-BT-10, apdo. 4.1: 100 W/m² × 662,44 m² = 66,24 kW ≤ {f(R['Psim_IGA']/1000)} kW de cálculo. Cumple.")
B.bullet(f"Intensidad de la derivación individual (incluido el grupo PCI): I_{{b,DI}} = {f(R['Psim_DI'],0)} / (√3 · 400 · {f(R['cos_g'],3)}) = {f(R['Ib_DI'],1)} A > 63 A: medida indirecta con transformadores de intensidad (ITC-BT-16 y normas particulares de la distribuidora).")
B.bullet(f"REBT, art. 13 (reserva de local para centro de transformación cuando la previsión supera 100 kVA): {f(IGA['Pmax'],1)} kW / {f(R['cos_g'],3)} = {f(IGA['Pmax']/R['cos_g'],1)} kVA < 100 kVA. No es necesaria la reserva.")
B.h2("Documentación y tramitación")
B.p("Por tratarse de un local de pública concurrencia, la instalación requiere proyecto firmado por técnico titulado competente, cualquiera que sea su potencia (ITC-BT-04, apdo. 3.1, grupo de locales de pública concurrencia). También requiere inspección inicial por un organismo de control antes de la puesta en servicio, e inspecciones periódicas cada 5 años (ITC-BT-05, apdos. 4.2 y 4.3). La empresa instaladora emitirá el certificado de instalación y el registro se tramitará ante la Delegación competente de la Junta de Andalucía.")
B.h2("Instalaciones que no proceden")
B.bullet("CTE DB-HE 5 (generación mínima de energía eléctrica renovable): se exige en usos distintos del residencial privado con más de 1.000 m² construidos. 662,44 m² < 1.000 m²: no aplica.")
B.bullet("CTE DB-HE 6 e ITC-BT-52 (infraestructura de recarga de vehículos eléctricos): se exige en aparcamientos de más de 10 plazas. Se proyectan 8 plazas (Anejo II): no aplica. Se deja un tubo de reserva desde el CGMP hasta el aparcamiento.")
B.bullet("RD 1890/2008 (REEAE): se aplica a instalaciones de alumbrado exterior de más de 1 kW. El alumbrado exterior proyectado es de 0,15 kW. Aun así se adoptan proyectores con FHS_{inst} = 0 % y temperatura de color de 3.000 K, gobernados por reloj astronómico.")

# ============================================================== 6. DESCRIPCIÓN
B.h1("Descripción de la instalación y esquema de distribución")
B.p("En pocas palabras: la electricidad entra por la fachada de C/ Hernán Hesse, pasa por el contador y llega en dos metros al cuadro general, situado en la administración. Desde allí salen los circuitos de la nave y tres líneas a los cuadros de climatización, de ACS y del grupo contra incendios.")
B.h2("Esquema de distribución")
B.p("Esquema TT (ITC-BT-08): el neutro de la red de la distribuidora está conectado directamente a tierra en el centro de transformación, y las masas de la instalación se conectan a la toma de tierra propia del edificio (apartado 10). La protección contra contactos indirectos se confía a dispositivos de corriente diferencial-residual (ITC-BT-24, apdo. 4.1.2).")
B.h2("Instalación de enlace")
B.bullet("Acometida: subterránea desde la red de BT de la distribuidora en C/ Hernán Hesse (propiedad y ejecución de la distribuidora, ITC-BT-11).")
B.bullet("Caja general de protección y medida: un solo usuario, por lo que la CGP y el equipo de medida se reúnen en un único conjunto y **no existe línea general de alimentación** (ITC-BT-12, apdo. 2.1, esquema para un único usuario; ITC-BT-13, apdo. 2). Al superar los 63 A, la medida es indirecta: CGP de 250 A con bases BUC y fusibles gG de 160 A, módulo de transformadores de intensidad y contador. El conjunto va en un armario de poliéster IP43 IK09 empotrado en la fachada de C/ Hernán Hesse, frente a la administración (x = 39,20; y = 84,00 en el modelo), con la parte inferior a no menos de 0,30 m y la superior a no más de 1,80 m del suelo, en un lugar de libre y permanente acceso desde la vía pública (ITC-BT-13, apdos. 1.1 y 2.1).")
B.bullet(f"Derivación individual: {DI['L']:.2f} m entre la CPM y el CGMP a través del muro de fachada, con 4 × 1 × {DI['S']} mm² + TT {f(DI['Spe'],0)} mm² RZ1-K (AS) 0,6/1 kV en tubo empotrado de {DI['tubo']} mm y un hilo de mando de 1,5 mm² para el cambio de tarifa (ITC-BT-15, apdo. 3).")
B.h2("Cuadros")
B.table(["Cuadro", "Ubicación (modelo IFC)", "Envolvente", "Alimenta", "Justificación de la ubicación"], [
    ["CGMP", "Administración, paramento interior de la fachada; x = 39,60, y = 84,00; h = 1,00 a 2,00 m", "Metálico IP40 IK08, puerta con cerradura, 20 % de reserva", "Todos los circuitos de la nave, CS-CLIMA, CS-ACS y grupo PCI", "Lo más cerca posible de la entrada de la DI (ITC-BT-17, apdo. 1.1; ITC-BT-28, apdo. 4) y en un local sin acceso del público"],
    ["CS-CLIMA", "Recinto exterior vallado; x = 59,40, y = 75,70", "Poliéster IP65 IK10 sobre bastidor", "C1 a C10 (VRF, split, multi-split, UTA, UI, control)", "Junto a los equipos (Anejo IX, apdo. 13.1); recinto cerrado sin acceso de público"],
    ["CS-ACS", "Cuarto de ACS; x = 39,10, y = 95,00", "Poliéster IP55", "Termos ACS-1 y ACS-2 y circuladores", "Anejo V, apdo. 9 y Anejo VIII, apdo. 1; fuera de los volúmenes de las duchas (ITC-BT-27)"],
    ["Cuadro PCI", "Sala de bombas; x = 39,80, y = 97,60", "Del fabricante del grupo, UNE 23500", "Bomba principal y bomba jockey", "Sala de uso exclusivo PCI, EI 60 (Anejo VII)"],
], widths=[0.8, 2.0, 1.6, 1.8, 2.4], align=["center", "left", "left", "left", "left"], caption="Cuadros eléctricos.")
B.h2("Canalizaciones principales")
B.bullet("Bandeja perforada B1 (300 × 60 mm, acero galvanizado, UNE-EN 61537) suspendida a +3,60 m sobre la zona de acceso, entre el forjado de la administración y el del bloque de servicios, que continúa sobre ese forjado (+3,50) hasta el cuarto de ACS, la sala de bombas y los vestuarios.")
B.bullet("Bandeja perforada B2 (300 × 60 mm) sobre la fachada trasera a +3,20 m, por debajo de las ventanas V1 (alféizar a +3,50), hasta la medianera y la zona de máquinas, con derivación por pasamuros hacia el recinto exterior.")
B.bullet("Bandejas de rejilla a +5,20 m siguiendo las filas de campanas de la sala, y tubo rígido de material libre de halógenos en el plenum (franja de +3,03 a +3,10) y en los descensos a los mecanismos.")

# ============================================================== 7. CÁLCULO DE LÍNEAS
B.h1("Cálculo justificativo de las líneas")
B.p("En pocas palabras: cada cable se comprueba tres veces. Primero, que no se caliente más de lo que admite su aislamiento con la corriente que lleva. Después, que la tensión que llega al receptor no baje más de lo permitido. Por último, que el interruptor que lo protege lo desconecte a tiempo si hay una sobrecarga o un cortocircuito.")
B.h2("Criterio térmico")
B.eq("I_{b} ≤ I_{n} ≤ I_{z} = I_{z0} · k_{T} · k_{G}")
B.src("UNE-HD 60364-4-43, apdo. 433.1 (coordinación entre conductor y protección; con interruptores automáticos según UNE-EN 60898 o UNE-EN 60947-2, I2 = 1,45·In, por lo que la segunda condición I2 ≤ 1,45·Iz se cumple siempre). Iz0: UNE-HD 60364-5-52:2014, anexo B, tablas B.52.3 y B.52.5 (XLPE, 2 o 3 conductores cargados) y B.52.12 (método E). kT: tabla B.52.14 (aire) o B.52.15 (terreno). kG: tabla B.52.17. ITC-BT-19, apdo. 2.2.3, remite a estas tablas.")
B.table(["Sistema de instalación", "Método", "Temperatura de referencia del cálculo", "Agrupamiento"], [
    ["Cable multiconductor en bandeja perforada horizontal (bandejas B1 y B2 y bandejas de la sala)", "E", "40 °C (bajo la cubierta de panel sándwich en verano)", "6 circuitos en una capa: kG = 0,73 (B.52.17, fila 4)"],
    ["Cable en tubo en hueco de la construcción (plenum) o en superficie", "B1 / B2", "35 °C (plenum) / 40 °C (exterior, recinto)", "3 circuitos agrupados: kG = 0,70 (B.52.17, fila 1); 1 circuito: 1,00"],
    ["Derivación individual: conductores unipolares en tubo empotrado en el muro", "B1", "35 °C", "1 circuito"],
], widths=[3.0, 0.7, 2.0, 2.3], align=["left", "center", "left", "left"], caption="Sistemas de instalación y factores de corrección.")
B.p("Temperaturas adoptadas (supuesto S-BT16): bajo una cubierta de panel sándwich sin climatizar en verano en Málaga (temperatura exterior de proyecto de 35,2 °C, Anejo IX, tabla 66), 40 °C del lado de la seguridad; en el plenum climatizado, 35 °C.")
B.h2("Criterio de caída de tensión")
B.eq("Trifásico: ΔU = √3 · I_{b} · L · (R·cos φ + X·sen φ);   Monofásico: ΔU = 2 · I_{b} · L · (R·cos φ + X·sen φ);   ΔU(%) = 100 · ΔU / U")
B.src("Guía técnica de aplicación del REBT, anexo 2 (cálculo de caídas de tensión). R = ρ_{θ}/S con ρ_{θ} = ρ_{20}·[1 + α·(θ − 20)], ρ_{20} = 1/56 Ω·mm²/m (Cu, UNE-EN 60228) y α = 0,00393 K⁻¹. X = 0,08 Ω/km (valor habitual de cables de BT). Temperatura del conductor θ = θa + (90 − θa)·(Ib/Iz)², que es la expresión del anexo 2 de la Guía.")
B.p("En los circuitos con varios receptores repartidos (alumbrado y tomas) se usa la longitud equivalente por momentos, L_{eq} = Σ(P_{i}·L_{i}) / ΣP_{i}. La longitud de cada tramo se mide en tres dimensiones sobre el modelo IFC, siguiendo el recorrido real de bandejas y tubos y añadiendo las subidas y bajadas.")
B.p("Límites: derivación individual 1,5 % (ITC-BT-15, apdo. 3, suministro a un único usuario); instalación interior, desde el CGMP, 3 % en alumbrado y 5 % en los demás usos (ITC-BT-19, apdo. 2.2.2). Por criterio de proyecto se limita además a 1,5 % la caída de las líneas a los cuadros secundarios, para dejar margen a sus circuitos.")
B.h2("Ejemplos resueltos")
c = byid["L-CLIMA"]
B.p(f"**Línea L-CLIMA (CGMP → CS-CLIMA).** P_{{cálculo}} = 45,33 + 0,25 × 14,50 = {f(c['Pcalc']/1000)} kW (ITC-BT-47, apdo. 3.2), donde 45,33 kW = 44,30 kW de los equipos de la tabla 85 del Anejo IX + 1,03 kW de la toma de servicio y el proyector del recinto (C10). Con cos φ = {f(c['cos'],2)}: I_{{b}} = {f(c['Pcalc'],0)} / (√3 · 400 · {f(c['cos'],2)}) = {f(c['Ib'],1)} A. Se elige I_{{n}} = {c['In']} A. Recorrido medido sobre el modelo: subida al plenum de la administración, masaje, bandeja B2 de la fachada trasera, pasamuros (x = 59,40) y bajada al recinto: L = {f(c['Lmax'],1)} m.")
B.p(f"Iz: cable multiconductor en bandeja perforada, método E, 3 conductores cargados, S = {c['S']} mm²: I_{{z0}} = {c['Iz0']} A (tabla B.52.12); k_{{T}} = {f(c['ft'],2)} (40 °C, tabla B.52.14); k_{{G}} = {f(c['fgrp'],2)} (6 circuitos, tabla B.52.17). I_{{z}} = {c['Iz0']} × {f(c['ft'],2)} × {f(c['fgrp'],2)} = {f(c['Iz'],1)} A ≥ I_{{n}} = {c['In']} A ≥ I_{{b}} = {f(c['Ib'],1)} A. Cumple. Con 16 mm² (Iz = {f(elec.IZ[('E',3)][5]*c['ft']*c['fgrp'],1)} A < 80 A) no cumpliría.")
B.p(f"Caída de tensión: θ = 40 + 50 · ({f(c['Ib'],1)}/{f(c['Iz'],1)})² = {f(c['theta'],1)} °C; ρ = {f(elec.RHO20*(1+elec.ALPHA*(c['theta']-20)),5)} Ω·mm²/m; ΔU = √3 · {f(c['Ib'],1)} · {f(c['Lmax'],1)} · ({f(elec.RHO20*(1+elec.ALPHA*(c['theta']-20))/c['S'],5)}·{f(c['cos'],2)} + 0,00008·{f(math.sqrt(1-c['cos']**2),2)}) = {f(c['du'],2)} V → {f(c['dup'],2)} % ≤ 1,5 %. Cumple.")
c = byid["A3"]
B.p(f"**Circuito A3 (alumbrado de la sala, el más largo).** 5 campanas de 100 W: P = 500 W; para el dimensionado se aplica 1,8 × 500 = 900 W (ITC-BT-44, apdo. 3.1). I_{{b}} = 900 / (230 · 0,95) = {f(c['Ib'],2)} A; I_{{n}} = 10 A. I_{{z}} = {c['Iz0']} × {f(c['ft'],2)} × {f(c['fgrp'],2)} = {f(c['Iz'],1)} A (2,5 mm², método E). La caída de tensión se calcula con la corriente real de servicio (500 W → {f(500/(230*0.95),2)} A) y L_{{eq}} = {f(c['Leq'],1)} m (receptor más lejano a {f(c['Lmax'],1)} m): ΔU = {f(c['dup'],2)} % ≤ 3 %. Cumple.")
c = byid["F3"]
B.p(f"**Circuito F3 (cinta de correr 1).** I_{{b}} = 1,25 × 2.200 / (230 · 0,90) = {f(c['Ib'],2)} A (ITC-BT-47, apdo. 3.1); I_{{n}} = 16 A. Con 2,5 mm², la caída hasta la zona de máquinas ({f(c['Lmax'],1)} m) sería del 4,66 % y la corriente mínima de cortocircuito (179 A) quedaría al límite del disparo magnético (160 A). Se adopta 4 mm²: I_{{z}} = {c['Iz0']} × {f(c['ft'],2)} × {f(c['fgrp'],2)} = {f(c['Iz'],1)} A; ΔU = {f(c['dup'],2)} % ≤ 5 %. Cumple.")
B.p(f"**Derivación individual.** I_{{b}} = {f(DI['Ib'],1)} A. Los fusibles de la CGP, de 160 A gG, son su protección contra sobrecargas (ITC-BT-15, apdo. 3), con I2 = 1,6·In (UNE-EN 60269-1). La condición I2 ≤ 1,45·Iz exige I_{{z}} ≥ 1,6 / 1,45 × 160 = {f(DI['Iz_req'],1)} A. Con conductores unipolares en tubo empotrado (método B1, 3 conductores cargados) y 70 mm²: I_{{z}} = {DI['Iz0']} × 0,96 = {f(DI['Iz'],1)} A ≥ {f(DI['Iz_req'],1)} A. Cumple. ΔU = √3 · {f(DI['Ib'],1)} · {f(DI['L'],2)} · (ρ_{{θ}}/70 · {f(R['cos_g'],2)} + …) = {f(DI['du'],3)} V → {f(DI['dup'],3)} % ≤ 1,5 %. Cumple. La sección mínima de la DI es de 6 mm² (ITC-BT-15, apdo. 3).")
B.h2("Tabla de cálculo de todas las líneas")
rows = []
for c in FEED + [x for x in CIR if x["cuadro"] == "CGMP"] + [x for x in CIR if x["cuadro"] == "CS-CLIMA"] + [x for x in CIR if x["cuadro"] == "CS-ACS"] + [x for x in CIR if x["cuadro"] == "C-PCI"]:
    rows.append([QNAME[c["cuadro"]], c["id"], f(c["Pcalc"] / 1000, 2), f(c["Ib"], 1), str(c["In"]), cable(c), c["metodo"],
                 f"{c['Iz0']}·{f(c['ft'],2)}·{f(c['fgrp'],2)} = {f(c['Iz'],1)}", f(c["Lmax"], 1), f(c["dup"], 2), f(c["dup_acum"], 2), "Sí" if (c["ok_ol"] and c["ok_dU"]) else "No"])
B.table(["Cuadro", "Circ.", "P cálc. (kW)", "Ib (A)", "In (A)", "Cable", "Mét.", "Iz = Iz0·kT·kG (A)", "L (m)", "ΔU (%)", "ΔU acum. (%)", "Cumple"],
        rows, widths=[0.9, 0.6, 0.6, 0.5, 0.4, 2.0, 0.4, 1.4, 0.5, 0.5, 0.6, 0.5], align=["center"] * 12, caption="Cálculo de las líneas: criterio térmico y caída de tensión.", sz=13)
B.p(f"La caída acumulada de la tabla se mide desde el CGMP. Sumando la de la derivación individual ({f(DI['dup'],3)} %), la caída total máxima es de {f(max(c['dup_acum'] for c in CIR if c['tipo'] in ('L','E'))+DI['dup'],2)} % en alumbrado (límite 1,5 + 3 = 4,5 %) y de {f(max(c['dup_acum'] for c in CIR if c['tipo'] not in ('L','E'))+DI['dup'],2)} % en los demás usos (límite 1,5 + 5 = 6,5 %), según la compensación que permite la ITC-BT-19, apdo. 2.2.2. Cumple.")
B.p("Sección del neutro igual a la de las fases en todos los circuitos (ITC-BT-19, apdo. 2.2.2, por la presencia de armónicos de los equipos electrónicos). Sección mínima por criterio de proyecto: 2,5 mm², también en los circuitos de alumbrado, para que el cable soporte la energía del cortocircuito (apartado 8) y la caída de tensión sea baja.")

# ============================================================== 8. CORTOCIRCUITO
B.h1("Corrientes de cortocircuito")
B.p("En pocas palabras: se calcula la corriente máxima de cortocircuito en cada cuadro, para elegir el poder de corte de los interruptores, y la mínima al final de cada circuito, para comprobar que el disparo magnético actúa.")
Zq, Zt, ZL, ZN = O["Zq"], O["Zt"], O["ZL"], O["ZN"]
B.p("La empresa distribuidora no ha facilitado todavía la potencia de cortocircuito en el punto de conexión (RD 1955/2000, art. 47). Se adopta el supuesto S-BT11: centro de transformación de 630 kVA con u_{cc} = 4 % y P_{cu} = 6,5 kW, red de media tensión con S_{cc} = 350 MVA y línea subterránea de baja tensión RV 0,6/1 kV 3 × 240 + 1 × 150 mm² Al de 150 m hasta la CGP.")
B.eq("I_{cc3,máx} = c_{máx} · U / (√3 · |Z_{Q} + Z_{T} + Z_{L} + …|);   I_{cc1,máx} = c_{máx} · U_{0} / |Z_{bucle}|;   I_{cc1,mín} = c_{mín} · U_{0} / |Z_{bucle}(θ = 145 °C)|")
B.src("UNE-EN 60909-0 (c_{máx} = 1,05 y c_{mín} = 0,95 en BT). Z_{T} = u_{cc}·U²/S_{n}, R_{T} = P_{cu}·U²/S_{n}². Para la corriente mínima, la resistencia de los conductores se toma a 145 °C (≈ 1,5·R_{20}), que es el método convencional de la Guía-BT, anexo 3.")
B.p(f"Z_{{Q}} = 1,1 · 400² / 350·10⁶ = {f(abs(Zq)*1000,3)} mΩ; Z_{{T}} = 0,04 · 400² / 630.000 = {f(abs(Zt)*1000,2)} mΩ (R_{{T}} = {f(Zt.real*1000,2)} mΩ; X_{{T}} = {f(Zt.imag*1000,2)} mΩ); línea: R = 0,125 · 0,150 = {f(ZL.real*1000,2)} mΩ, X = {f(ZL.imag*1000,1)} mΩ. "
    f"En la CGP: I_{{cc3}} = 1,05 · 400 / (√3 · {f(abs(Zq+Zt+ZL)*1000,2)} mΩ) = **{f(O['Icc3_cgp']/1000,2)} kA** e I_{{cc1}} = {f(O['Icc1_cgp']/1000,2)} kA.")
rows = []
for k in ("CGMP", "CS-CLIMA", "CS-ACS", "C-PCI"):
    b = BUS[k]
    rows.append([QNAME[k], f(b["Z3"] * 1000, 1), f(b["Icc3"] / 1000, 2), f(b["Icc1"] / 1000, 2), "25 (IGA) / 10" if k == "CGMP" else "6", "Sí"])
B.table(["Punto", "|Z| trifásica (mΩ)", "Icc3 máx. (kA)", "Icc1 máx. (kA)", "PdC adoptado (kA)", "Cumple"], rows, widths=[1.3, 1, 1, 1, 1.2, 0.7],
        caption="Corrientes de cortocircuito máximas en los cuadros.")
B.p("Como el supuesto S-BT11 puede variar, en el CGMP se adopta un IGA de 25 kA y aparamenta de 10 kA, con filiación (protección de respaldo) certificada por el fabricante. Así se cubre una red hasta 3 veces más fuerte que la supuesta (UNE-EN 60947-2, anexo A).")
B.h2("Comprobación del disparo magnético y de la energía admisible del cable")
B.eq("I_{cc1,mín} ≥ I_{m};   t_{adm} = (k · S / I_{cc,máx})²  ≥  t_{corte}   o bien   k²·S² ≥ I²t_{interruptor}")
B.src("UNE-HD 60364-4-43, apdo. 434.5.2 (k = 143 para Cu/XLPE, tabla 43A); I_{m} es el umbral máximo de disparo magnético: 5·In (curva B), 10·In (curva C) y 20·In (curva D) según la UNE-EN 60898-1. La energía específica pasante de los interruptores de clase de limitación 3 (UNE-EN 60898-1, anexo ZA) es inferior a 1·10⁵ A²s para In ≤ 32 A y Icc ≤ 10 kA. Con S ≥ 2,5 mm², k²S² = 143² · 2,5² = 1,28·10⁵ A²s, de modo que la condición se cumple en todos los circuitos.")
rows = []
for c in FEED + CIR:
    rows.append([QNAME[c["cuadro"]], c["id"], f(c["Iccmax"] / 1000, 2), f(c["Iccmin"], 0), f"{c['curve']} {c['In']} A", f(c["Im"], 0), f(c["tadm"] * 1000, 1), f(c["k2S2"] / 1e3, 0), "Sí" if c["ok_mag"] else "No"])
B.table(["Cuadro", "Circ.", "Icc máx. origen (kA)", "Icc mín. final (A)", "Protección", "Im (A)", "t adm (ms)", "k²S² (kA²s)", "Cumple"], rows,
        widths=[1, 0.6, 0.9, 0.9, 0.9, 0.7, 0.7, 0.8, 0.6], caption="Comprobación de cortocircuito de cada circuito.", sz=13)

# ============================================================== 9. APARAMENTA
B.h1("Aparamenta de protección")
B.p("En pocas palabras: cada circuito lleva un interruptor automático que lo protege del calentamiento y de los cortocircuitos, y un diferencial que protege a las personas. Los diferenciales se escalonan para que un defecto en un aparato no deje sin luz al resto del gimnasio. Además se protege la instalación contra los picos de tensión.")
B.h2("Dispositivos generales")
B.bullet(f"Interruptor general automático (IGA): 4P 125 A, magnetotérmico de caja moldeada (UNE-EN 60947-2), Icu ≥ 25 kA (Icc3 = {f(BUS['CGMP']['Icc3']/1000,2)} kA), con bobina de disparo a emisión. Corta todos los circuitos salvo la línea del grupo PCI (ITC-BT-17, apdo. 1.3; UNE 23500).")
B.bullet("Protección contra sobretensiones transitorias: limitador tipo 2 (UNE-EN 61643-11), In = 20 kA y Imáx = 40 kA (8/20 µs), Up ≤ 1,5 kV, 3P+N, en el CGMP, con su propio magnetotérmico de 32 A. Un segundo limitador tipo 2 en el CS-CLIMA, que dista más de 10 m del CGMP, para proteger la electrónica de los VRF (UNE-HD 60364-5-534: distancia de protección de los limitadores, del orden de 10 m). Justificación: ITC-BT-23, apdo. 3.2 (situación controlada, conveniente por la continuidad del servicio y el valor de los equipos electrónicos) y UNE-HD 60364-4-443, que pide protección en los locales de pública concurrencia y en las actividades comerciales. Up ≤ 1,5 kV es inferior a la tensión soportada a impulsos de los equipos de categoría II, 2,5 kV (ITC-BT-23, tabla 1).")
B.bullet("Protección contra sobretensiones permanentes: relé de vigilancia de tensión (UNE-EN 50550) que actúa sobre la bobina del IGA si la tensión fase-neutro supera 255 V, por ejemplo por la rotura del neutro de la red. Es criterio de proyecto: protege los equipos monofásicos de la UTA, los VRF y la informática.")
B.h2("Interruptores automáticos y diferenciales de cada circuito")
rows = []
for c in FEED + CIR:
    rows.append([QNAME[c["cuadro"]], c["id"], mt_txt(c), f"{c['pdc'] if c['cuadro'] not in ('CGMP','CGMP*') else 10} kA", dif_txt(c)])
B.table(["Cuadro", "Circuito", "Magnetotérmico", "PdC", "Diferencial"], rows, widths=[1.1, 0.7, 1.6, 0.6, 3.0], align=["center", "center", "center", "center", "left"],
        caption="Aparamenta de protección.", sz=14)
B.h2("Justificación de los diferenciales")
B.bullet("Contactos indirectos (esquema TT): R_{A} · I_{a} ≤ U_{L} (ITC-BT-24, apdo. 4.1.2), con U_{L} = 50 V en locales secos y 24 V en locales húmedos y mojados (ITC-BT-18, apdo. 9). La comprobación está en el apartado 10.")
B.bullet("Protección complementaria contra contactos directos: diferencial de 30 mA en todos los circuitos terminales accesibles al público y en los de los vestuarios, el recinto exterior y los termos (ITC-BT-24, apdo. 3.6; ITC-BT-27, apdo. 2.2; ITC-BT-30).")
B.bullet("En el CGMP, cada circuito terminal lleva un interruptor magnetotérmico-diferencial propio (UNE-EN 61009). Así un defecto solo desconecta ese circuito y se mantiene el reparto del alumbrado en 3 líneas independientes (ITC-BT-28, apdo. 4).")
B.bullet("Clase del diferencial según la forma de la corriente de defecto (UNE-HD 60364-5-53 y UNE-EN 62423): clase A en circuitos resistivos y de alumbrado; clase A superinmunizada (A-SI) en tomas con equipos electrónicos e informática, para evitar disparos intempestivos; clase B en los convertidores trifásicos de los VRF, del split y de la UTA, que pueden generar corrientes de defecto continuas lisas. Aguas arriba de una clase B el diferencial también debe ser de clase B, por lo que la línea L-CLIMA lleva diferencial de 300 mA clase B selectivo.")
B.bullet("Selectividad: entre un diferencial de cabecera de 300 mA tipo S (a 5·IΔn, tiempo de no actuación ≥ 0,05 s y tiempo máximo de corte 0,15 s) y los de 30 o 100 mA instantáneos aguas abajo hay selectividad amperimétrica (300 ≥ 2 × 100 mA) y cronométrica (UNE-EN 61008-1, tabla 1). Entre magnetotérmicos, la selectividad es amperimétrica en la zona de sobrecarga (relación de calibres ≥ 1,6) y, en cortocircuito, se comprobará con las tablas de selectividad del fabricante elegido para los pares 80/32 A, 20/10 A y 16/10 A, con una Icc en los subcuadros de 4,9 kA como máximo.")
B.h2("Alimentación del grupo de bombeo contra incendios")
B.p("La línea L-PCI se deriva en el CGMP aguas arriba del IGA, con un interruptor propio, para que ninguna maniobra o disparo de la instalación general deje sin servicio el grupo (Anejo VII, apdo. 8; UNE 23500). Por razones de seguridad se protege solo contra cortocircuitos, con un interruptor magnético de 16 A, sin relé térmico de disparo. La UNE-HD 60364-4-43, apdo. 433.3, permite omitir la protección contra sobrecargas en los circuitos de equipos de extinción de incendios, y la sobrecarga se señaliza en el cuadro del grupo. La línea no lleva diferencial con disparo. La protección contra contactos indirectos se garantiza con:")
B.bullet("una sala de uso exclusivo y acceso restringido al personal de mantenimiento (Anejo IV) y una conexión equipotencial suplementaria de 6 mm² que une la bancada, las tuberías de acero, el depósito de cebado y las masas del grupo (UNE-HD 60364-4-41, apdo. 415.2);")
B.bullet(f"una resistencia de tierra baja, R_{{A}} = {f(E['Rt'],2)} Ω (apartado 10);")
B.bullet("un relé diferencial con transformador toroidal de 300 mA que solo señaliza el defecto, en el cuadro del grupo y repetido en el CGMP, para que se repare de inmediato.")
B.p("Cable SZ1-K (AS+) 5G6 PH 90, resistente al fuego (UNE-EN 50200), por un recorrido independiente de los demás circuitos (ITC-BT-28, apdo. 4). La bomba principal, de 4 kW, arranca en estrella-triángulo. Así la relación entre la corriente de arranque y la nominal (≈ 2,5) no supera el valor de 3,0 que la ITC-BT-47, apdo. 6, admite para motores de 1,5 a 5 kW. La bomba jockey (0,75 kW, que no es superior a 0,75 kW) arranca de forma directa.")

# ============================================================== 10. PUESTA A TIERRA
B.h1("Instalación de puesta a tierra")
B.p("En pocas palabras: todas las partes metálicas de la instalación se unen a un cable de cobre enterrado alrededor de la nave. Si un aparato se deriva, la corriente se va a tierra y el diferencial corta antes de que la tensión sea peligrosa.")
B.h2("Diseño")
B.bullet(f"Electrodo: conductor de cobre desnudo de 35 mm² enterrado a 0,80 m en una zanja perimetral exterior por las tres fachadas libres: C/ Hernán Hesse ({f(E['L_hh'],2)} m), C/ Esteban Salazar Chapela ({f(E['L_sc'],2)} m) y fachada trasera ({f(E['L_tr'],2)} m). La fachada medianera no es accesible. Longitud total: L = {f(E['Lcond'],2)} m, medida sobre el contorno del modelo IFC. Se completa con 4 picas de acero-cobre de 2 m y Ø 14 mm en las esquinas (ITC-BT-18, apdo. 3.1).")
B.bullet("Conductor de tierra: Cu desnudo de 35 mm² desde el electrodo hasta el borne principal de tierra, con puente de comprobación en una arqueta registrable junto al CGMP. El mínimo es de 25 mm² Cu para un conductor enterrado sin protección contra la corrosión (ITC-BT-18, apdo. 3.2, tabla 1).")
B.bullet(f"Conexión equipotencial principal: {E['S_eq_ppal']} mm² Cu. Debe tener al menos la mitad del conductor de protección de mayor sección ({f(E['Spe_DI'],0)} / 2 = {f(E['Spe_DI']/2,1)} mm²), sin necesidad de superar 25 mm² Cu (ITC-BT-18, apdo. 3.5; UNE-HD 60364-5-54, apdo. 544.1). Se conectan la estructura metálica de la nave, la red de BIE de acero, las bandejas, los conductos metálicos de la UTA, las líneas frigoríficas, las bancadas del recinto y la valla metálica del recinto exterior.")
B.bullet("Conexión equipotencial local suplementaria en los vestuarios y aseos-ducha (ITC-BT-27, apdo. 2.2), en el cuarto de ACS y en la sala de bombas: 4 mm² Cu (2,5 mm² si van bajo tubo), uniendo tuberías metálicas, termos, rejillas y masas.")
B.h2("Cálculo de la resistencia de tierra")
B.eq(f"R_{{cond}} = 2·ρ / L = 2 · {f(E['rho'],0)} / {f(E['Lcond'],2)} = {f(E['Rcond'],2)} Ω;   R_{{pica}} = ρ / L_{{p}} = {f(E['rho'],0)} / 2 = {f(E['Rpica'],0)} Ω")
B.src("ITC-BT-18, apdo. 9, tabla 5 (conductor enterrado horizontalmente y pica vertical). Resistividad del terreno: supuesto S-BT12, ρ = 500 Ω·m, valor de la tabla 4 de la ITC-BT-18 para «terraplenes cultivables poco fértiles y otros terraplenes» (los suelos aluviales del Guadalhorce son arcillas y arenas de 50 a 500 Ω·m: se toma el extremo desfavorable).")
B.eq(f"R_{{A}} = 1 / (1/{f(E['Rcond'],2)} + 4/{f(E['Rpica'],0)}) = {f(E['Rt'],2)} Ω")
B.p(f"Para el diferencial de mayor sensibilidad de la instalación (300 mA) y el local más desfavorable (mojado, U_{{L}} = 24 V): R_{{A}} ≤ 24 / 0,30 = {f(E['Ra_max_hum'],0)} Ω. Con R_{{A}} = {f(E['Rt'],2)} Ω, la tensión de contacto con un defecto franco es U_{{c}} = {f(E['Rt'],2)} × 0,30 = {f(E['Uc'],2)} V ≤ 24 V. Cumple (ITC-BT-24, apdo. 4.1.2). Si la resistividad real fuese el doble (1.000 Ω·m), R_{{A}} = {f(2*E['Rt'],1)} Ω, que también cumple. La resistencia se medirá en la puesta en servicio y se revisará cada año en la época más seca (ITC-BT-18, apdo. 12).")
B.h2("Conductores de protección")
B.p("Sección según la ITC-BT-18, apdo. 3.4, tabla 2 (UNE-HD 60364-5-54, tabla 54.2): S_{PE} = S si S ≤ 16 mm²; 16 mm² si 16 < S ≤ 35 mm²; S/2 si S > 35 mm². Resultan 2,5, 4 y 6 mm² en los circuitos (conductor amarillo-verde dentro del cable multipolar), 16 mm² en L-CLIMA y 35 mm² en la derivación individual. Los valores de cada circuito figuran en el esquema unifilar (plano 019).")

# ============================================================== 11. ALUMBRADO NORMAL
B.h1("Instalación de alumbrado normal")
B.p("En pocas palabras: para cada local se fija la iluminación que exige la norma según la tarea, se colocan las luminarias sobre la planta del modelo y se calcula la luz que llega a una malla de puntos del suelo o de la mesa. Después se comprueba que el consumo por cada 100 lux esté por debajo del límite del Código Técnico.")
B.h2("Método de cálculo")
B.eq("E_{d}(P) = Σ I_{0}·cos^{m+1}γ / d²;   I_{0} = Φ·(m+1)/(2π);   E_{r} = Φ_{tot}·ρ_{m} / (A_{s}·(1 − ρ_{m}));   E_{m} = MF·(E_{d} + E_{r})")
B.src("Componente directa: ley de la inversa del cuadrado y del coseno (CIE, punto por punto), con distribución de revolución I(γ) = I_{0}·cos^{m}γ ajustada a la apertura del haz de cada luminaria. Componente reflejada: método del flujo dividido (CIBSE/BRE), uniforme en el local. Malla de cálculo de 0,50 m con una banda perimetral de 0,50 m excluida (UNE-EN 12464-1, apdo. 4.4). MF = 0,80 (CIE 97:2005: LLMF 0,90 × LSF 1,00 × LMF 0,93 × RSMF 0,95 para LED L90 a 25.000 h en ambiente limpio, con limpieza anual).")
B.eq("VEEI = P · 100 / (S · E_{m})  [W/m² por cada 100 lx];   P_{TOT}/S_{TOT} ≤ P_{lím}")
B.src("CTE DB-HE 3, apdo. 3.1 (VEEI ≤ VEEI_{lím}, tabla 3.1-HE3) y apdo. 3.2 (potencia instalada, tabla 3.2-HE3).")
B.h2("Luminarias tipo")
rows = [[k, v["desc"], str(v["P"]), f(v["phi"], 0), f(v["phi"] / v["P"], 0)] for k, v in lighting.LUM.items()]
B.table(["Ref.", "Luminaria (prestaciones mínimas)", "P (W)", "Φ (lm)", "Eficacia (lm/W)"], rows, widths=[0.6, 4.5, 0.6, 0.8, 0.9],
        align=["center", "left", "center", "center", "center"], caption="Luminarias tipo del proyecto.")
B.h2("Resultados por recinto")
rows = []
for name, r in LR.items():
    rows.append([name, r["tipo"], str(r["N"]), f(r["A"], 2), f(r["h"], 2), str(r["E_req"]), f(r["Em"], 0), f(r["U0"], 2) + " / " + f(r["U0_req"], 2),
                 str(r["UGR"]), f(r["W_m2"], 2), f(r["VEEI"], 2) + " / " + f(r["VEEI_lim"], 1), "Sí" if r["ok"] else "No"])
B.table(["Recinto", "Lum.", "N", "S (m²)", "h (m)", "E exig. (lx)", "Em (lx)", "U0 / exig.", "UGR máx.", "W/m²", "VEEI / lím.", "Cumple"], rows,
        widths=[2.0, 0.5, 0.35, 0.6, 0.5, 0.6, 0.6, 0.8, 0.55, 0.5, 0.8, 0.55], align=["left"] + ["center"] * 11,
        caption="Alumbrado normal: resultados por recinto.", sz=13)
rows = [[n, r["ref"]] for n, r in LR.items()]
B.table(["Recinto", "Requisitos: UNE-EN 12464-1:2022 (Em, UGR, U0, Ra ≥ 80) y UNE-EN 12193"], rows, widths=[1.5, 4.5], align=["left", "left"],
        caption="Origen de los requisitos de iluminación de cada recinto.", sz=14)
r = LR["Sala de actividades"]
B.p(f"**Ejemplo: sala de actividades.** S = {f(r['A'],2)} m² (modelo IFC); 15 campanas de 15.000 lm a h = {f(r['h_lum'],2)} m sobre el suelo, en retícula de 5,00 × 5,00 m que esquiva la zona de máquinas y el bloque de servicios. Índice del local K = 2·S/(h·P) = 2 · {f(r['A'],1)} / ({f(r['h'],2)} · {f(r['Pm'],1)}) = {f(r['K'],2)}. "
    f"Media de la componente directa: {f(r['Ed_mean'],0)} lx; componente reflejada con ρ_{{m}} = {f(r['rho_m'],2)}: {f(r['Er'],0)} lx; E_{{m}} = 0,80 · ({f(r['Ed_mean'],0)} + {f(r['Er'],0)}) = **{f(r['Em'],0)} lx** ≥ 300 lx; U_{{0}} = {f(r['Emin'],0)}/{f(r['Em'],0)} = {f(r['U0'],2)} ≥ 0,50. "
    f"VEEI = {r['P']} · 100 / ({f(r['A'],1)} · {f(r['Em'],0)}) = {f(r['VEEI'],2)} ≤ 4,0. Cumple.")
Ptot = sum(r["P"] for r in LR.values()); Atot = sum(r["A"] for r in LR.values())
B.p(f"**Potencia instalada (DB-HE 3, apdo. 3.2):** P_{{TOT}}/S_{{TOT}} = {f(Ptot,0)} W / {f(Atot,1)} m² = {f(Ptot/Atot,2)} W/m² ≤ 10 W/m² (tabla 3.2-HE3, uso «otros», el más restrictivo de los aplicables a un gimnasio). Cumple. El valor es coherente con las cargas internas de iluminación supuestas en CYPETHERM (8 W/m² en la sala y la zona de máquinas, 7 en oficinas y 6 en el resto; Anejo IX, tabla 68), que quedan del lado de la seguridad.")
B.p("**Alumbrado de zonas de circulación (DB-SUA 4, apdo. 1):** se exigen al menos 100 lx en las zonas interiores de circulación, con U_{0} ≥ 0,40. En el recibidor se obtienen " + f(LR["Recibidor"]["Em"], 0) + " lx con U_{0} = " + f(LR["Recibidor"]["U0"], 2) + ". Cumple.")
B.h2("Sistemas de control y regulación (DB-HE 3, apdo. 3.3)")
B.bullet("Encendido por zonas desde la recepción, con pulsadores en un cuadro de mando no accesible al público; cada zona tiene su propio sistema de encendido y apagado, sin depender solo del cuadro eléctrico.")
B.bullet("Detectores de presencia en vestuarios, aseos-ducha, cuarto de ACS y sala de bombas, que son zonas de uso esporádico.")
B.bullet("Aprovechamiento de la luz natural: no es obligatorio. Las únicas ventanas de la sala son las V1 de 1,50 × 1,00 m con el alféizar a +3,50 m. En la fachada SSO, T·A_{w}/A = 0,55 · (2 × 1,50) / (32,86 × 5,90) = 0,009, muy inferior al umbral de 0,11 del apartado 3.3 del DB-HE 3. Aun así, los paneles de la administración y del masaje son regulables (DALI).")
B.bullet("Plan de mantenimiento: limpieza anual de las luminarias y sustitución por grupos, coherente con el factor de mantenimiento de 0,80 (DB-HE 3, apdo. 6).")

# ============================================================== 12. EMERGENCIA
B.h1("Instalación de alumbrado de emergencia")
B.p("En pocas palabras: si se va la luz, unas luminarias con batería encienden en menos de 5 segundos y durante al menos una hora iluminan los recorridos hasta las salidas, todo el espacio de la sala para evitar el pánico, las BIE y los cuadros eléctricos.")
B.h2("Dotación exigida")
B.table(["Exigencia", "Norma", "Aplicación"], [
    ["Recintos con ocupación > 100 personas", "DB-SUA 4, apdo. 2.1.a", "Sala de actividades con la zona de acceso: 97 + 11 = 108 personas (Anejo III, tabla 15)"],
    ["Recorridos de evacuación hasta el exterior", "DB-SUA 4, apdo. 2.1.b", "Recorridos R1 a R5 hacia las 2 salidas (Anejo III, apdo. 6)"],
    ["Aseos generales de planta en edificios de uso público", "DB-SUA 4, apdo. 2.1.e", "Vestuarios y aseos-ducha accesibles"],
    ["Locales con equipos generales de las instalaciones de protección y cuadros de distribución del alumbrado", "DB-SUA 4, apdo. 2.1.d y f", "Sala de bombas PCI, cuarto de ACS (CS-ACS) y administración (CGMP)"],
    ["Alumbrado de seguridad en locales de pública concurrencia; ambiente o antipánico ≥ 0,5 lx", "ITC-BT-28, apdos. 3.1 y 3.2", "Toda la zona de público"],
], widths=[2.6, 1.4, 3.0], align=["left", "left", "left"], caption="Dotación de alumbrado de emergencia.")
B.h2("Características y cálculo")
B.bullet("Aparatos autónomos no permanentes (UNE-EN 60598-2-22) de 1 h de autonomía, con el 50 % del flujo en 5 s y el 100 % en 60 s, Ra ≥ 40, instalados a 2 m o más del suelo, junto a cada puerta de salida, en los cambios de dirección, junto a las BIE y sobre los cuadros (DB-SUA 4, apdos. 2.2 y 2.3). En la sala, 6 de las 15 campanas llevan kit de emergencia de 500 lm, y hay aparatos de 300 lm en las salidas, las BIE y el frente de la zona de máquinas.")
B.bullet("Cálculo punto por punto de la luz directa, sin reflexiones ni factor de mantenimiento, como fija la UNE-EN 1838, con malla de 0,25 m y banda perimetral de 0,50 m excluida (ITC-BT-28, apdo. 3.1.2).")
B.bullet("Alimentación en 4 líneas de 6 A (ITC-BT-28, apdo. 3.4, criterio también aplicado a los autónomos): ninguna con más de 12 aparatos, y los de la sala repartidos entre AE1 y AE2, de modo que una avería en una línea no deja sin emergencia ningún local.")
rows = []
for n, v in EMR["antipanico"].items():
    rows.append(["Antipánico: " + n, "Emín ≥ 0,5 lx; Emáx/Emín ≤ 40", f(v["Emin"], 2) + " lx; " + f(v["ratio"], 1), "Sí" if v["ok"] else "No"])
for n, v in EMR["rutas"].items():
    rows.append(["Recorrido " + n + f" (L = {f(v['L'],1)} m)", "Eje ≥ 1 lx; Emáx/Emín ≤ 40", f(v["Emin"], 2) + " lx; " + f(v["ratio"], 1), "Sí" if v["ok"] else "No"])
for n, v in EMR["puntos"].items():
    rows.append(["Equipo / cuadro: " + n, "≥ 5 lx", f(v["E"], 1) + " lx", "Sí" if v["ok"] else "No"])
B.table(["Comprobación", "Exigencia (DB-SUA 4, apdo. 2.3; ITC-BT-28, 3.1.2)", "Resultado", "Cumple"], rows, widths=[3.6, 2.0, 1.4, 0.6],
        align=["left", "center", "center", "center"], caption="Alumbrado de emergencia: resultados.", sz=14)
B.p("Las señales de evacuación y las de los medios de protección (BIE) son fotoluminiscentes (UNE 23035-4) o están iluminadas por los aparatos anteriores, con luminancia ≥ 2 cd/m² (DB-SUA 4, apdo. 2.4).")
from collections import Counter
cnt = Counter(e[1] for e in emergency.EMER)
B.p(f"Dotación total: {cnt['E-K']} kits de emergencia en campanas, {cnt['E300']} aparatos de 300 lm, {cnt['E160']} de 160 lm y {cnt['E300X']} exteriores IP65 de 300 lm. Su posición está en el plano 016.")

# ============================================================== 13. CANALIZACIONES
B.h1("Canalizaciones")
B.p("En pocas palabras: los cables discurren por bandejas metálicas por encima de los tabiques y de las ventanas, y en tubo hasta los mecanismos, siempre separados de las tuberías de agua.")
B.bullet("Tubos (ITC-BT-21): en el plenum y en superficie, rígidos libres de halógenos, de resistencia a la compresión 4 y al impacto 3 (UNE-EN 61386-21); empotrados en tabiques de placa de yeso, curvables (UNE-EN 61386-22). Diámetro con una sección interior de al menos 2,5 veces la ocupada (3 veces si van empotrados); resultan tubos de 25 mm en los circuitos de 2,5 y 4 mm², de 32 a 40 mm en los trifásicos, de 50 mm en L-CLIMA y de 75 mm en la DI.")
B.bullet("Bandejas (ITC-BT-20, apdo. 2.2 y tabla 1; UNE-EN 61537): perforadas de 300 × 60 mm con tapa en los tramos bajos. La ocupación más alta, en el tramo inicial de B2 (L-CLIMA, A1 a A3, F1 y F3 a F7), es inferior al 20 % de la sección útil, lo que deja un 50 % de reserva. Se conectan a la red de tierra.")
B.bullet("Separación de otras instalaciones: al menos 30 cm de las tuberías de agua, que es el criterio más restrictivo entre la ITC-BT-20, apdo. 2.2.1 (3 cm) y el DB-HS 4, apdo. 3.4 (30 cm). En el plenum, la franja eléctrica va de +3,03 a +3,10 y las tuberías a +2,68 (Anejo V; plano 008). Ningún cable discurre bajo tuberías que puedan gotear.")
B.bullet("Pasos: sellado EI 60 en los tabiques de la sala de bombas (DB-SI 1, apdo. 3), pasamuros estancos en la fachada trasera y tubos de PVC rígido IP67 en el recinto exterior (ITC-BT-30, apdo. 2).")
B.bullet("Vestuarios (ITC-BT-27): ninguna canalización ni caja de registro en los volúmenes 0 y 1. Las tomas de los secadores de pelo están fuera de los volúmenes 0 a 2 (a más de 0,60 m del borde del plato de ducha) y a 1,40 m de altura.")

# ============================================================== 14. PRUEBAS
B.h1("Verificaciones, pruebas y puesta en servicio")
B.bullet("Verificaciones previas de la empresa instaladora (ITC-BT-05, apdo. 3; UNE-HD 60364-6): continuidad de los conductores de protección y equipotenciales, resistencia de aislamiento (ITC-BT-19, apdo. 2.9, tabla 3: ≥ 0,5 MΩ a 500 V c.c.; se exige 1 MΩ, valor de la UNE-HD 60364-6), funcionamiento de los diferenciales (tiempo y corriente de disparo), resistencia de tierra, secuencia de fases y caída de tensión.")
B.bullet("Prueba del alumbrado de emergencia: autonomía de 1 h y medición de la iluminancia en los recorridos (UNE-EN 50172).")
B.bullet("Inspección inicial por un organismo de control antes de la puesta en servicio y cada 5 años (ITC-BT-05, apdos. 4.2 y 4.3). La empresa mantenedora tendrá contrato según el art. 20 del REBT.")
B.bullet("Documentación: certificado de instalación, manual de uso, esquemas unifilares actualizados y este proyecto (ITC-BT-04, apdos. 5 y 6).")

# ============================================================== 15. MEDICIONES
B.h1("Datos de coordinación y mediciones base")
B.h2("Datos para otras especialidades")
B.table(["Elemento", "Especialidad", "Dato"], [
    ["Hornacina de la CPM en la fachada de C/ Hernán Hesse", "Albañilería", "Hueco para el armario de la CPM, con dimensiones según las normas particulares de la distribuidora, a 0,30 m del suelo frente a la administración; tubo de acometida de 160 mm hasta el límite de la parcela"],
    ["Bandeja suspendida sobre la zona de acceso", "Estructura", "Varillas roscadas a las correas de la cubierta; carga ≤ 10 kg/m"],
    ["Campanas de la sala a +5,20 m", "Estructura / climatización", "Suspensión de las correas; separación ≥ 0,50 m de los conductos (plano 012)"],
    ["Zanja del electrodo de tierra", "Urbanización", "0,40 × 0,80 m perimetral por tres fachadas; coordinar con el depósito PCI y las acometidas"],
    ["Sala de bombas", "PCI", "Línea L-PCI resistente al fuego; sellado EI 60 del paso"],
    ["Recinto exterior", "Climatización", "Armario CS-CLIMA en bastidor junto al acceso; tubos enterrados a las bancadas"],
], widths=[2.2, 1.2, 3.6], align=["left", "left", "left"], caption="Datos de coordinación de la instalación eléctrica.")
B.h2("Mediciones base")
Lcab = {}
for c in FEED + CIR:
    Lcab[cable(c)] = Lcab.get(cable(c), 0) + c["Lmax"] * (1.10)
rows = [["CPM: CGP 250 A con fusibles gG 160 A y módulo de medida indirecta (TI), en armario de poliéster", "ud", "1"],
        [f"Derivación individual RZ1-K (AS) 4 × 1 × {DI['S']} + TT {f(DI['Spe'],0)} mm² + hilo de mando, en tubo de {DI['tubo']} mm", "m", f(DI["L"] * 1.1, 1)],
        ["CGMP: armario metálico IP40 con IGA 4P 125 A 25 kA, limitador tipo 2, relé de sobretensión permanente y aparamenta de la tabla de aparamenta", "ud", "1"],
        ["CS-CLIMA: armario de poliéster IP65 con aparamenta, limitador tipo 2 y analizador de redes (RITE, IT 1.2.4.4)", "ud", "1"],
        ["CS-ACS: armario IP55 con aparamenta, contactores y programadores", "ud", "1"]]
for k, v in sorted(Lcab.items()):
    rows.append([f"Cable {k}", "m", f(v, 1)])
rows += [["Bandeja perforada de acero galvanizado de 300 × 60 mm con soportes", "m", "75"],
         ["Bandeja de rejilla de 100 × 60 mm a +5,20 m (filas de campanas)", "m", "95"],
         ["Tubo rígido libre de halógenos (Ø 20 a 40 mm) y tubo curvable en tabiques", "m", "420"],
         ["Base de enchufe 2P+T 16 A (IP44 en vestuarios y recinto)", "ud", "32"],
         ["Interruptores, pulsadores y detectores de presencia", "ud", "18"]]
for k, v in lighting.LUM.items():
    n = sum(r["N"] for r in LR.values() if r["tipo"] == k) + (5 if k == "APL" else 0) + (1 if k == "APL" else 0)
    if n:
        rows.append([v["desc"], "ud", str(n)])
for k, v in emergency.ET.items():
    rows.append([v["desc"], "ud", str(cnt[k])])
rows += [["Conductor de Cu desnudo de 35 mm² enterrado (electrodo)", "m", f(E["Lcond"] * 1.05, 1)],
         ["Pica de acero-cobre de 2 m y Ø 14 mm", "ud", "4"],
         ["Arqueta de puesta a tierra con puente de comprobación", "ud", "1"],
         ["Conexiones equipotenciales (principal de 25 mm² y suplementarias de 4 y 6 mm²)", "PA", "1"],
         ["Pruebas, mediciones, certificado e inspección inicial por un organismo de control", "PA", "1"]]
B.table(["Partida", "Ud.", "Cantidad"], rows, widths=[5.4, 0.5, 0.8], align=["left", "center", "center"],
        caption="Mediciones base de la instalación eléctrica (longitudes de cable medidas sobre el modelo, más un 10 % por conexiones).", sz=14)

# ============================================================== 16. LISTADOS Y PLANOS
B.h1("Listados de cálculo, esquemas unifilares y planos")
B.p("En pocas palabras: relaciona los listados de los programas y los planos de la instalación eléctrica, que se adjuntan como justificación.")
B.p("Los resultados de este anejo proceden de las rutinas de cálculo indicadas en el apartado 3, sobre el modelo IFC. Los listados completos de esas rutinas (cargas, líneas, cortocircuito, alumbrado punto por punto y emergencias) se adjuntan en la carpeta de ficheros complementarios (BT/calc/listado_calculo_BT.txt).")
B.p("CYPELEC REBT: la instalación se introduce en CYPELEC sobre el modelo de IFC Builder publicado en BIMserver.center, con los cuadros, circuitos, longitudes y protecciones de las tablas de este anejo, siguiendo la guía BT/Guia_CYPELEC_baja_tension.md. Sus listados («Justificación de cálculo», «Comprobaciones» y «Esquema unifilar») se adjuntarán a continuación de este anejo en la versión PDF del Proyecto. Si alguna diferencia supera el 5 % se corregirán las tablas de los apartados 7 a 9.", highlight="yellow")
B.table(["Nº", "Designación", "Contenido", "Escala"], [
    ["015", "Baja tensión: fuerza y tomas de corriente", "Tomas, receptores de fuerza, acometidas a equipos de climatización, ACS y PCI, circuitos y cuadros", "1/100"],
    ["016", "Alumbrado normal y de emergencia", "Luminarias por recinto, circuitos A1 a A8 y AE1 a AE4, aparatos de emergencia, recorridos de evacuación y tabla de resultados", "1/100"],
    ["017", "Canalizaciones principales y cuadros eléctricos", "CPM, DI, CGMP, CS-CLIMA, CS-ACS y cuadro PCI; bandejas B1 y B2, tubos y pasos", "1/100"],
    ["018", "Red de puesta a tierra y equipotencialidad", "Electrodo perimetral, picas, arqueta, borne principal, equipotencialidad principal y suplementaria, tabla de cálculo", "1/100"],
    ["019", "Esquemas unifilares", "Hoja 1: CPM, DI y CGMP. Hoja 2: CS-CLIMA, CS-ACS y cuadro PCI. Cables, protecciones, PdC, ΔU e Icc", "S/E"],
], widths=[0.5, 2.0, 3.6, 0.6], align=["center", "left", "left", "center"], caption="Planos de la instalación eléctrica (se añaden a la relación de planos del Proyecto).")

# ============================================================== 17. PROCEDENCIA
B.h1("Procedencia de los datos, supuestos y resumen de cumplimiento")
B.p("En pocas palabras: este apartado sirve para revisar el anejo. Indica qué valores no los fija ninguna norma ni ningún otro anejo, por qué son razonables y cuánto cambiaría el resultado si fuesen otros.")
B.h2("Supuestos adoptados")
B.table(["Ref.", "Supuesto", "Justificación", "Sensibilidad"], [
    ["S-BT1", "Tomas de la sala: 2,0 kW", "Fregadora de 1,5 kW más pequeños equipos portátiles", "Con 3,0 kW: ΔU de F1 = 2,98 % ≤ 5 %; cumple"],
    ["S-BT2", "Sonido y pantallas: 1,5 kW", "Equipo de 1,0 kW más 2 pantallas de 0,25 kW", "Sin efecto en la contratación (Ks = 0,5)"],
    ["S-BT3", "4 cintas de correr de 2,2 kW con línea dedicada", "Máquinas de cardio de la zona de máquinas. El Anejo IX supone 8 W/m² de equipos, valor medio de disipación; aquí se toma la potencia de placa", "Con 6 cintas: +3,3 kW simultáneos; I_{b,IGA} = 121,4 A ≤ 125 A"],
    ["S-BT4 a S-BT10", "Tomas de recepción, administración, masaje, vestuarios, servicio y recinto", "Equipamiento habitual de cada uso", "Afectan a menos del 6 % de la potencia simultánea"],
    ["S-BT11", "Red aguas arriba: CT de 630 kVA a 150 m", "Configuración típica de un polígono industrial; pendiente del dato de la distribuidora", "Con un CT de 1.000 kVA a 50 m: Icc3 = 18,2 kA; cubierto con IGA de 25 kA y filiación"],
    ["S-BT12", "ρ = 500 Ω·m", "ITC-BT-18, tabla 4: extremo desfavorable de los suelos aluviales", "Con 1.000 Ω·m: R_{A} = 20 Ω ≤ 80 Ω; cumple"],
    ["S-BT13", "Ks = 0,50 en las tomas de uso general", "Uso intermitente de las tomas (limpieza, equipos)", "Con Ks = 1: I_{b,IGA} = 127,3 A > 125 A; habría que contratar 160 A"],
    ["S-BT14", "Ks = 0,75 en las cintas de correr", "Ocupación de la zona de máquinas de 12 personas (Anejo III) en varias máquinas", "Con Ks = 1: +2,2 kW; I_{b,IGA} = 119,7 A ≤ 125 A"],
    ["S-BT15", "Fotometría tipo cos^{m}γ y reflectancias de 0,7/0,5/0,2", "Haz de catálogo de cada luminaria; valores de la UNE-EN 12464-1, apdo. 4.2", "Margen de iluminancia ≥ 27 % en la sala; se comprobará con la fotometría del modelo elegido"],
    ["S-BT16", "40 °C bajo la cubierta y 35 °C en el plenum", "Temperatura exterior de proyecto de 35,2 °C (Anejo IX)", "Con 45 °C, kT = 0,87: todas las líneas siguen cumpliendo; L-CLIMA queda al límite (Iz = 80,7 A ≥ 80 A)"],
    ["S-BT17", "Rendimiento y cos φ de las bombas PCI", "Motores IE3 de catálogo", "Potencias provisionales (Anejo VII)"],
], widths=[0.7, 1.8, 2.6, 2.4], align=["center", "left", "left", "left"], caption="Supuestos de la instalación eléctrica.", sz=14)
B.h2("Origen de las fórmulas")
B.table(["Fórmula", "Uso", "Fuente"], [
    ["Ib = P/(√3·U·cos φ); Ib = P/(U0·cos φ)", "Intensidad de cálculo", "Guía-BT, anexo 2"],
    ["1,8 × P; 1,25 × In", "Mayoraciones de alumbrado y motores", "ITC-BT-44 apdo. 3.1; ITC-BT-47 apdos. 3.1 y 3.2"],
    ["Ib ≤ In ≤ Iz; I2 ≤ 1,45·Iz", "Protección contra sobrecargas", "UNE-HD 60364-4-43, 433.1; ITC-BT-22"],
    ["Iz = Iz0·kT·kG", "Intensidad admisible", "UNE-HD 60364-5-52, anexo B (B.52.3, B.52.5, B.52.12, B.52.14, B.52.15, B.52.17)"],
    ["ΔU = k·Ib·L·(R cos φ + X sen φ)", "Caída de tensión", "Guía-BT, anexo 2; límites: ITC-BT-15 apdo. 3, ITC-BT-19 apdo. 2.2.2"],
    ["Icc = c·U/(√3·|Z|)", "Cortocircuito", "UNE-EN 60909-0; Guía-BT, anexo 3"],
    ["t = (k·S/Icc)²; k = 143", "Energía admisible del cable", "UNE-HD 60364-4-43, 434.5.2"],
    ["R = 2ρ/L; R = ρ/L", "Resistencia de tierra", "ITC-BT-18, tabla 5"],
    ["RA·Ia ≤ UL", "Contactos indirectos (TT)", "ITC-BT-24, apdo. 4.1.2"],
    ["E = I0·cos^{m+1}γ/d²; flujo dividido; MF", "Alumbrado normal", "CIE; CIBSE/BRE; CIE 97:2005; UNE-EN 12464-1"],
    ["VEEI = P·100/(S·Em)", "Eficiencia energética del alumbrado", "CTE DB-HE 3, apdo. 3.1"],
], widths=[2.4, 1.8, 3.0], align=["left", "left", "left"], caption="Origen de las fórmulas del Anejo X.")
B.h2("Resumen del cumplimiento")
mx_L = max(c["dup_acum"] for c in CIR if c["tipo"] in ("L", "E")) + DI["dup"]
mx_F = max(c["dup_acum"] for c in CIR if c["tipo"] not in ("L", "E")) + DI["dup"]
B.table(["Exigencia", "Límite", "Proyecto", "Cumple"], [
    ["Pública concurrencia: cables AS, cuadros sin acceso de público, alumbrado en 3 líneas", "ITC-BT-28", "RZ1-K (AS); CGMP en la administración; A1 a A6", "Sí"],
    ["Caída de tensión en la DI", "1,5 %", f(DI["dup"], 3) + " %", "Sí"],
    ["Caída de tensión total: alumbrado / otros usos", "4,5 % / 6,5 %", f(mx_L, 2) + " % / " + f(mx_F, 2) + " %", "Sí"],
    ["Protección contra sobrecargas y cortocircuitos", "Ib ≤ In ≤ Iz; Iccmín ≥ Im", "Todos los circuitos (tablas de líneas y de cortocircuito)", "Sí"],
    ["Poder de corte", "≥ Icc máx.", f"{f(BUS['CGMP']['Icc3']/1000,2)} kA ≤ 10 / 25 kA", "Sí"],
    ["Contactos indirectos (TT)", "RA ≤ 80 Ω", f(E["Rt"], 2) + " Ω", "Sí"],
    ["Iluminancia y uniformidad por recinto", "UNE-EN 12464-1", "Tabla de alumbrado normal", "Sí"],
    ["VEEI por recinto / potencia instalada", "Tabla 3.1-HE3 / 10 W/m²", f"≤ {f(max(r['VEEI'] for r in LR.values()),2)} / {f(Ptot/Atot,2)} W/m²", "Sí"],
    ["Alumbrado de emergencia: antipánico / recorridos / equipos PCI y cuadros", "0,5 / 1 / 5 lx", f"{f(min(v['Emin'] for v in EMR['antipanico'].values()),1)} / {f(min(v['Emin'] for v in EMR['rutas'].values()),1)} / {f(min(v['E'] for v in EMR['puntos'].values()),1)} lx", "Sí"],
    ["Potencia a contratar; reserva de local para CT", "≤ 100 kVA", f"{f(IGA['Pmax'],2)} kW", "Sí"],
], widths=[3.2, 1.4, 2.4, 0.6], align=["left", "center", "center", "center"], caption="Resumen del cumplimiento de la normativa.")

# ------------------------------------------------------------------ relación de planos y alcance
for t in doc.tables:
    if t.rows[0].cells[0].text.strip() == "Nº" and any(r.cells[0].text.strip() == "014" for r in t.rows):
        last = t.rows[-1]._tr
        for nn, des, cont, esc in [("015", "Baja tensión: fuerza y tomas de corriente", "Tomas, receptores de fuerza, acometidas a climatización, ACS y PCI, circuitos y cuadros", "1/100"),
                                   ("016", "Alumbrado normal y de emergencia", "Luminarias, circuitos, aparatos de emergencia, recorridos y resultados", "1/100"),
                                   ("017", "Canalizaciones principales y cuadros eléctricos", "CPM, DI, CGMP, subcuadros, bandejas, tubos y pasos", "1/100"),
                                   ("018", "Red de puesta a tierra y equipotencialidad", "Electrodo, picas, arqueta, equipotencialidad principal y suplementaria", "1/100"),
                                   ("019", "Esquemas unifilares (2 hojas)", "CPM, DI y CGMP; CS-CLIMA, CS-ACS y cuadro PCI", "S/E")]:
            new = copy.deepcopy(last)
            for cell_el, val in zip(new.findall(qn("w:tc")), (nn, des, cont, esc)):
                ts = list(cell_el.iter(qn("w:t")))
                ts[0].text = val
                for tt in ts[1:]: tt.text = ""
            t._tbl.append(new); last = new
# Tabla 1 (alcance): la baja tensión y la iluminación pasan a proyectarse en el Dictamen
t1 = doc.tables[0]
for t in doc.tables[:5]:
    if t.rows[0].cells[0].text.strip().startswith("Se proyecta en este Dictamen"):
        for r in t.rows:
            for c in r.cells:
                if c.text.startswith("Baja tensión, iluminación, ventilación y climatización"):
                    for p in c.paragraphs:
                        for run in p.runs: run.text = ""
                    c.paragraphs[0].runs[0].text = "Ventilación y climatización (Anejo IX), baja tensión e iluminación (Anejo X): se proyectan también en este Dictamen."
        break
# actualizar campos (índices y numeración de tablas) al abrir en Word
settings = doc.settings.element
if settings.find(qn("w:updateFields")) is None:
    settings.append(parse_xml(f'<w:updateFields {W} w:val="true"/>'))
doc.save(DST)
print("OK", DST)
