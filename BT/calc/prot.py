"""Derivación individual, cortocircuito, aparamenta de protección, conductores de protección,
canalizaciones y puesta a tierra. Se apoya en elec.run()."""
import math, json, cmath
import elec
from elec import U, U0, RHO20, ALPHA, X_KM, SECS, N

K_XLPE = 143   # A·s^0,5/mm², Cu/XLPE (UNE-HD 60364-4-43, 434.5.2, tabla 43A)

# ---------------------------------------------------------------- red de alimentación (SUPUESTO S-BT11)
# Datos a confirmar con la empresa distribuidora en el punto de conexión (RD 1955/2000, art. 47):
# CT de 630 kVA, ucc = 4 %, Pcu = 6,5 kW; Scc en MT = 350 MVA; línea subterránea de BT RV 0,6/1 kV
# 3 × 240 + 1 × 150 mm² Al de 150 m hasta la CGP.
SCC_MT = 350e6; ST = 630e3; UCC = 0.04; PCU = 6500
L_RED = 150; R_AL240 = 0.125e-3; R_AL150 = 0.206e-3; X_RED = 0.08e-3

def z_upstream():
    Zq = 1.1 * U ** 2 / SCC_MT
    Zq = complex(0.1 * Zq, 0.995 * Zq)
    Zt = UCC * U ** 2 / ST; Rt = PCU * U ** 2 / ST ** 2; Xt = math.sqrt(Zt ** 2 - Rt ** 2)
    Zt = complex(Rt, Xt)
    ZL = complex(R_AL240 * L_RED, X_RED * L_RED)
    ZN = complex(R_AL150 * L_RED, X_RED * L_RED)
    return Zq, Zt, ZL, ZN

def zline(L, S, theta, Sn=None):
    rho = RHO20 * (1 + ALPHA * (theta - 20))
    return complex(rho * L / S, X_KM / 1000 * L), complex(rho * L / (Sn or S), X_KM / 1000 * L)

def pe_section(S):  # ITC-BT-18, tabla 2 (= UNE-HD 60364-5-54, tabla 54.2)
    return S if S <= 16 else (16 if S <= 35 else S / 2)

# ---------------------------------------------------------------- canalizaciones (ITC-BT-21)
OD = {  # diámetro exterior aproximado de cables RZ1-K (AS) 0,6/1 kV (catálogos de fabricante), mm
    (3, 2.5): 10.5, (5, 2.5): 12.5, (3, 4): 11.5, (5, 4): 14.0, (5, 6): 15.5, (5, 10): 19.0, (5, 16): 22.5,
    (1, 25): 12.5, (1, 35): 13.5, (1, 50): 15.0, (1, 70): 17.0, (1, 95): 19.0, (1, 16): 10.5,
    (4, 25): 27.0, (4, 35): 30.0}
TUBO_DI = [(16, 10.7), (20, 14.1), (25, 18.3), (32, 24.3), (40, 31.2), (50, 39.6), (63, 52.6), (75, 63.6), (90, 77.2), (110, 94.4), (160, 137.0)]

def tubo_for(cables, k):
    """k = 2,5 (superficie) / 3 (empotrado) / 4 (enterrado): sección interior ≥ k × sección ocupada (ITC-BT-21)."""
    A = sum(math.pi * (d / 2) ** 2 for d in cables)
    for dn, di in TUBO_DI:
        if math.pi * (di / 2) ** 2 >= k * A:
            return dn
    return None

def ncores(c):
    return 5 if c["fases"] == 3 else 3

def run(verbose=True):
    R = elec.run(verbose=False)
    Zq, Zt, ZL, ZN = z_upstream()
    Z3_cgp = Zq + Zt + ZL
    Zloop_cgp = Zq + Zt + ZL + ZN   # bucle fase-neutro (Dyn11: Z0 trafo ≈ Z1)
    Icc3_cgp = 1.05 * U / (math.sqrt(3) * abs(Z3_cgp))
    Icc1_cgp = 1.05 * U0 / abs(Zloop_cgp)
    # ---------------------------------------------------- Derivación individual (ITC-BT-15)
    fus = 160   # fusibles gG de la CGP (ITC-BT-13): In ≥ Ib_DI = 126,6 A; selectividad con el IGA de 125 A
    DI = dict(id="DI", desc="Derivación individual CPM → CGMP", L=round(math.dist(N["CPM"], N["CGMP"]) + 2.0, 2),
              metodo="B1", temp=35, Ib=R["Ib_DI"], fus=fus)
    Iz_req = 1.6 / 1.45 * fus   # condición I2 ≤ 1,45·Iz con I2 = 1,6·In (fusible gG, UNE-EN 60269-1)
    for S in SECS:
        Iz0 = elec.IZ[("B1", 3)][SECS.index(S)]; Iz = Iz0 * elec.FT_AIR[35]
        if Iz >= Iz_req:
            break
    th = 35 + 55 * (DI["Ib"] / Iz) ** 2
    du, dup = elec.dU(DI["Ib"], DI["L"], S, R["cos_g"], 3, th)
    DI.update(S=S, Iz0=Iz0, Iz=Iz, Iz_req=Iz_req, theta=th, du=du, dup=dup, Spe=pe_section(S), Sn=S,
              tubo=tubo_for([elec_od(1, S)] * 4 + [elec_od(1, pe_section(S))], 3))
    zf, zn = zline(DI["L"], S, 20)
    Z3_cg = Z3_cgp + zf; Zloop_cg = Zloop_cgp + zf + zn
    Icc3_cg = 1.05 * U / (math.sqrt(3) * abs(Z3_cg)); Icc1_cg = 1.05 * U0 / abs(Zloop_cg)
    DI.update(Icc3_ini=Icc3_cgp, Icc3_fin=Icc3_cg, Icc1_fin=Icc1_cg)
    bus = {"CGMP": dict(Z3=Z3_cg, Zl=Zloop_cg, Icc3=Icc3_cg, Icc1=Icc1_cg, dU=dup),
           "CGMP*": dict(Z3=Z3_cg, Zl=Zloop_cg, Icc3=Icc3_cg, Icc1=Icc1_cg, dU=dup)}
    # Icc mínima: c = 0,95 y conductores a 145 °C (≈ 1,5·R20, método convencional, Guía-BT Anexo 3)
    def zmin(L, S, Sn=None):
        return zline(L, S, 145, Sn)
    Zmin_loop_cg = Zloop_cgp + sum(zmin(DI["L"], S))
    bus["CGMP"]["Zlmin"] = bus["CGMP*"]["Zlmin"] = Zmin_loop_cg
    # ---------------------------------------------------- líneas a subcuadros y circuitos
    allc = R["feeders"] + R["C"]
    for f in R["feeders"]:
        b = bus[f["cuadro"]]
        zf, zn = zline(f["Lmax"], f["S"], 20)
        Z3 = b["Z3"] + zf; Zl = b["Zl"] + zf + zn
        zfm, znm = zmin(f["Lmax"], f["S"])
        bus[f["dest"]] = dict(Z3=Z3, Zl=Zl, Icc3=1.05 * U / (math.sqrt(3) * abs(Z3)), Icc1=1.05 * U0 / abs(Zl),
                              Zlmin=b["Zlmin"] + zfm + znm, dU=f["dup"])
    PDC = [6, 10, 15, 25, 36]
    for c in allc:
        b = bus[c["cuadro"]]
        Iccmax = b["Icc3"] if c["fases"] == 3 else b["Icc1"]
        zfm, znm = zmin(c["Lmax"], c["S"])
        Iccmin = 0.95 * U0 / abs(b["Zlmin"] + zfm + znm)
        curve = "D" if c["id"] in ("P1",) else ("C")
        Im = {"B": 5, "C": 10, "D": 20}[curve] * c["In"]
        if c["id"] == "L-PCI":
            curve = "MA"; Im = 12 * c["In"]     # interruptor solo magnético (UNE 23500; UNE-HD 60364-4-43, 433.3.3)
        pdc = next(p for p in PDC if p * 1000 >= Iccmax)
        tadm = (K_XLPE * c["S"] / Iccmax) ** 2
        c.update(Iccmax=Iccmax, Iccmin=Iccmin, curve=curve, Im=Im, pdc=max(pdc, 6), tadm=tadm, k2S2=(K_XLPE * c["S"]) ** 2,
                 ok_mag=Iccmin >= Im, ok_sc=True, Spe=pe_section(c["S"]), n=ncores(c))
        # condición de sobrecarga UNE-HD 60364-4-43, 433.1: Ib ≤ In ≤ Iz ; I2 = 1,45·In ≤ 1,45·Iz (automáticos UNE-EN 60898/60947-2)
        c["ok_ol"] = c["Ib"] <= c["In"] <= c["Iz"] + 1e-6
        c["ok_dU"] = c["dup_acum"] <= c["lim"] + 1e-9
        c["tubo"] = tubo_for([elec_od(c["n"], c["S"])], 2.5)
    # ---------------------------------------------------- diferenciales
    for c in allc:
        if c["id"] in ("C1", "C2"):
            c["dif"] = ("4P", 40, 100, "B", "Inmediato")           # convertidor trifásico → clase B (UNE-EN 62423)
        elif c["id"] in ("C3", "C6"):
            c["dif"] = ("4P", 25, 100, "B", "Inmediato")
        elif c["id"] == "L-CLIMA":
            c["dif"] = ("4P", 100, 300, "B", "Selectivo S")
        elif c["id"] == "L-ACS":
            c["dif"] = ("4P", 40, 300, "A", "Selectivo S")
        elif c["id"] == "L-PCI":
            c["dif"] = ("—", 0, 0, "—", "Sin disparo (relé de señalización 300 mA, UNE 23500)")
        elif c["cuadro"] == "C-PCI":
            c["dif"] = ("—", 0, 0, "—", "Cuadro del fabricante del grupo (UNE 23500)")
        elif c["id"] in ("T1", "T2"):
            c["dif"] = ("4P", 25, 30, "A", "Inmediato")
        elif c["tipo"] in ("M",) and c["cuadro"] == "CGMP":
            c["dif"] = ("2P", max(c["In"], 25), 30, "A-SI", "Inmediato")   # cintas: electrónica de potencia monofásica
        elif c["fases"] == 1:
            c["dif"] = ("2P", max(c["In"], 25) if c["In"] > 16 else c["In"], 30, "A" if c["tipo"] in ("L", "E", "C") else "A-SI", "Inmediato (magnetotérmico-diferencial)")
        else:
            c["dif"] = ("4P", 25, 30, "A", "Inmediato")
    # ---------------------------------------------------- IGA y sobretensiones
    IGA = dict(In=125, Ib=R["Ib_IGA"], P=R["Psim_IGA"], Pmax=math.sqrt(3) * U * 125 / 1000, pdc=next(p for p in PDC if p * 1000 >= Icc3_cg),
               Icc3=Icc3_cg)
    # ---------------------------------------------------- puesta a tierra (ITC-BT-18 y ITC-BT-24)
    rho = 500.0                 # SUPUESTO S-BT12: ITC-BT-18 tabla 4, "terraplenes cultivables poco fértiles y otros terraplenes"
    L_hh = math.dist((41.00, 77.03), (35.53, 99.03)); L_sc = 68.39 - 35.53; L_tr = 68.39 - 41.00
    Lcond = L_hh + L_sc + L_tr
    Rcond = 2 * rho / Lcond                           # tabla 5: conductor enterrado horizontalmente
    Lpica = 2.0; npica = 4; Rpica = rho / Lpica       # tabla 5: pica vertical
    Rt = 1 / (1 / Rcond + npica / Rpica)
    Ia_max = max(c["dif"][2] for c in allc if isinstance(c["dif"][2], (int, float))) / 1000
    earth = dict(rho=rho, L_hh=L_hh, L_sc=L_sc, L_tr=L_tr, Lcond=Lcond, Rcond=Rcond, Lpica=Lpica, npica=npica, Rpica=Rpica, Rt=Rt,
                 Ia=Ia_max, UL_seco=50, UL_hum=24, Ra_max_hum=24 / Ia_max, Uc=Rt * Ia_max,
                 S_tierra=35, S_eq_ppal=25, Spe_DI=DI["Spe"])
    out = dict(R=R, DI=DI, bus={k: {a: (abs(b) if isinstance(b, complex) else b) for a, b in v.items()} for k, v in bus.items()},
               Icc3_cgp=Icc3_cgp, Icc1_cgp=Icc1_cgp, Zq=Zq, Zt=Zt, ZL=ZL, ZN=ZN, IGA=IGA, earth=earth)
    if verbose:
        print(f"Icc3 CGP {Icc3_cgp/1000:.2f} kA, Icc1 CGP {Icc1_cgp/1000:.2f} kA; Zq={Zq:.5f} Zt={Zt:.5f} ZL={ZL:.5f}")
        print("DI", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in DI.items()})
        for k, v in out["bus"].items(): print(k, {a: round(b, 4) if isinstance(b, float) else b for a, b in v.items()})
        for c in allc:
            print(f"{c['cuadro']:8s} {c['id']:7s} In={c['In']:3d}{c['curve']} PdC={c['pdc']}kA Iccmax={c['Iccmax']/1000:5.2f}kA Iccmin={c['Iccmin']:7.0f}A "
                  f"Im={c['Im']:5.0f} mag={'OK' if c['ok_mag'] else 'NO'} ol={'OK' if c['ok_ol'] else 'NO'} dU={'OK' if c['ok_dU'] else 'NO'} "
                  f"tadm={c['tadm']*1000:7.1f}ms PE={c['Spe']} tubo={c['tubo']} dif={c['dif']}")
        print("IGA", IGA); print("earth", {k: round(v, 2) if isinstance(v, float) else v for k, v in earth.items()})
    return out

def elec_od(n, S):
    return OD.get((n, S)) or OD.get((5 if n > 3 else n, S)) or 10 + S ** 0.5 * 2

if __name__ == "__main__":
    run()
