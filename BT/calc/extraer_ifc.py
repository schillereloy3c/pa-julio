import sys, ifcopenshell, ifcopenshell.geom as G, numpy as np, json
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
f=ifcopenshell.open("../../Modelos_CYPE/2_IFC_exportado/Teretana_Gimnasio_v9_Modelo_arquitectonico.ifc")
st=G.settings(); st.set(st.USE_WORLD_COORDS,True)
out={}
def foot(e, zcut=None):
    sh=G.create_shape(st,e)
    v=np.array(sh.geometry.verts).reshape(-1,3); fa=np.array(sh.geometry.faces).reshape(-1,3)
    polys=[]
    for t in fa:
        p=v[t]
        if zcut is not None and (p[:,2].max()<zcut[0] or p[:,2].min()>zcut[1]): continue
        P=Polygon(p[:,:2])
        if P.area>1e-6: polys.append(P.buffer(1e-4))
    if not polys: return None, (v[:,2].min(), v[:,2].max())
    return unary_union(polys).buffer(-1e-4), (round(v[:,2].min(),2), round(v[:,2].max(),2))
def tolist(g):
    if g is None: return []
    gs = g.geoms if hasattr(g,'geoms') else [g]
    return [[list(map(lambda c:(round(c[0],3),round(c[1],3)), x.exterior.coords))] + [list(map(lambda c:(round(c[0],3),round(c[1],3)), i.coords)) for i in x.interiors] for x in gs if x.geom_type=='Polygon']
for typ in ["IfcWall","IfcDoor","IfcWindow","IfcSpace","IfcSlab","IfcShadingDevice"]:
    out[typ]=[]
    for e in f.by_type(typ):
        try:
            g,z=foot(e)
        except Exception as ex:
            print("fail",typ,e.Name,ex); continue
        out[typ].append({"name":e.Name,"long":getattr(e,'LongName',None),"z":z,"poly":tolist(g)})
        if typ!="IfcWall": print(typ,e.Name,z, None if g is None else [round(b,2) for b in g.bounds])
json.dump(out,open(sys.argv[1] if False else "ifc2d.json","w"))
allw=unary_union([Polygon(p[0]) for w in out["IfcWall"] for p in w["poly"]])
print("walls bounds",allw.bounds)
