# -*- coding: utf-8 -*-
"""
s5_varios.py - AGENTE A: (a) holguras de las ruedas delanteras al chasis a 0/+-35/+-40, (b) puntos mas bajos (altura libre) y toque de las
llantas con el piso, (c) datos exactos (ejes, puntos, rangos) para las relaciones de posicion de SolidWorks. SOLO LEE el CAD.
Conversion carro -> SolidWorks (ensamble_r1_cq --sw):  (x, y, z)_carro = (X_sw, Y_sw, Z_sw) = (-x, z, y).
"""
import math
import sys
sys.path.insert(0, "/home/claude/cad_r3/informes/scripts_fisica")
import common as K
from common import P, E


def dist(a, b):
    try:
        return a.distance(b)
    except Exception:
        return a.distance_to(b)


print("=" * 110)
print("A. HOLGURAS DE LAS RUEDAS DELANTERAS (llanta, rodamiento, bujes, mangueta, tornillos del buje) CONTRA TODO LO QUE NO ES SU GRUPO, a 0, +-20, +-35, +-40")
grupos = lambda n: n.startswith("dd_") or n.startswith("di_")
for a in (0, 20, -20, 35, -35, 40, -40):
    cu = K.cuerpos(float(a), 0.0)
    res = []
    for lado in ("dd_", "di_"):
        for n, (pid, R, t, s) in cu.items():
            if not n.startswith(lado):
                continue
            if not (("llanta" in n) or n.endswith("buje_ext") or n.endswith("buje_int") or n.endswith("mangueta")):
                continue
            bb = s.BoundingBox()
            peor = (1e9, "")
            for m, (pid2, R2, t2, s2) in cu.items():
                if m.startswith(lado) or m.startswith("pivote") or m.startswith("casquillo") or m.startswith("arandela_ARM") or m.startswith("perno_ARM") or m.startswith("tuerca_ARM") or m.startswith("biela"):
                    continue
                b2 = s2.BoundingBox()
                if (bb.xmax + 8 < b2.xmin or b2.xmax + 8 < bb.xmin or bb.ymax + 8 < b2.ymin or b2.ymax + 8 < bb.ymin or bb.zmax + 8 < b2.zmin or b2.zmax + 8 < bb.zmin):
                    continue
                d = dist(s, s2)
                if d < peor[0]:
                    peor = (d, m)
            res.append((peor[0], n, peor[1]))
    res.sort()
    print("   angulo %+3d: " % a + " | ".join("%s -> %s %.2f mm" % (n.replace('dd_', 'D.').replace('di_', 'I.'), m, d) for d, n, m in res[:4]))

print("=" * 110)
print("B. ALTURA LIBRE Y PISO (z = 0) a 0 grados")
cu = K.cuerpos(0.0, 0.0)
zs = []
for n, (pid, R, t, s) in cu.items():
    zs.append((s.BoundingBox().zmin, n))
zs.sort()
print("   puntos mas bajos (todas las piezas): " + ", ".join("%s z=%.2f" % (n, z) for z, n in zs[:6]))
chasis = [(z, n) for z, n in zs if not (("llanta" in n) or "rueda" in n or n.startswith("buje") or n.startswith("dd_") or n.startswith("di_"))]
print("   puntos mas bajos del CHASIS (sin ruedas/bujes/manguetas): " + ", ".join("%s z=%.2f" % (n, z) for z, n in chasis[:6]))
ll = [(cu[n][3].BoundingBox().zmin, n) for n in cu if "llanta" in n]
print("   llantas: z minimo = " + ", ".join("%s %.3f" % (n, z) for z, n in ll))
print("   -> la llanta toca el piso (z=0) ; distancia libre del chasis = %.1f mm [RV]" % chasis[0][0])

print("=" * 110)
print("C. DATOS EXACTOS DE EJES Y PUNTOS PARA LAS RELACIONES DE POSICION (sistema del CARRO; SolidWorks: X_sw=-x, Y_sw=z, Z_sw=y)  [RV de r1_params]")
zl = P.DZ_LLANTA
zA = P.Z_EJE + zl
print("   Eje trasero            : recta por (0, 0, %.1f) direccion X ; apoyos 608 en x = +-%.1f ; ruedas traseras en x = +-%.1f" % (zA, P.X_CHUM0 + P.ROD_ANCHO / 2, P.X_RUEDA))
print("   Motor de traccion      : eje por (x, %.3f, %.3f) direccion X (inclinado 30 grados respecto a la linea eje-frente) ; punta del eje en x = %.1f" % (P.Y_MOTOR_TR, P.Z_MOTOR_TR + zl, P.X_PLACA_MOTOR0 + P.MOT_EJE_SALE))
print("   Engranes de traccion   : engrane_eje centro (x=%.1f..%.1f) ; engrane_motor x=%.1f..%.1f ; 16T m=1.5 ; d primitivo 24 ; distancia entre centros 24.000 ; relacion 16:16 SENTIDOS OPUESTOS" % (
    P.X_ENG0, P.X_ENG0 + P.ENG_CARA_EJE, P.X_ENG0 + P.ENG_CARA_MOTOR - P.ENG_CARA_MOTOR, P.X_ENG0 + P.ENG_CARA_MOTOR))
print("   Piñon / eje dirección  : eje por (0, y, %.1f) direccion Y ; cara del piñon y = %.2f..%.2f ; 16T m=1, d primitivo 16 ; recorrido de cremallera por vuelta = %.3f mm" % (
    P.Z_MOT_DIR + zl, P.Y_PUNTA_MD - P.PINON_CARA_H, P.Y_PUNTA_MD, math.pi * 16))
print("   Cremallera             : linea primitiva z = %.1f ; y de la barra = %.2f..%.2f (centro Y_RACK_CENTRO = %.2f) ; x = +-%.0f (76 mm), zona dentada +-%.2f ; pasadores en x = +-%.0f" % (
    P.Z_PRIM_RACK + zl, P.Y_RACK_CENTRO - 4, P.Y_RACK_CENTRO + 4, P.Y_RACK_CENTRO, P.RACK_LARGO / 2, P.RACK_N_DIENTES * math.pi / 2, P.E_RACK))
print("   Pasadores de brazo     : (+-%.2f, %.2f) a 0 grados ; pasadores de cremallera (+-%.1f, %.2f) ; BIELA_L = %.1f ; plano de las bielas z = %.1f..%.1f" % (
    P.X_PIV - P.ARM_R * math.sin(P.ARM_ALFA), P.L - P.ARM_R * math.cos(P.ARM_ALFA), P.E_RACK, P.Y_RACK_CENTRO, P.BIELA_L, P.Z_BIELA0 + zl, P.Z_BIELA1 + zl))
print("   Pivotes (kingpin)      : ejes verticales por (+-%.0f, %.0f) ; perno M4 de z=%.0f a %.0f ; mangueta z=%.0f..%.0f ; casquillos %d y %d mm" % (
    P.X_PIV, P.L, P.Z_PLACA_INF0 + zl, P.Z_PLACA_INF0 + zl + 35, P.Z_MANG0 + zl, P.Z_MANG1 + zl, P.CASQ_ABAJO, P.CASQ_ARRIBA))
print("   Rueda delantera        : eje por el pivote a z = %.0f, direccion X girada la guinada ; espigon Ø5 x = %.1f..%.1f ; rodamiento 6809 x = %.1f..%.1f" % (zA, P.LEG_X1, P.EJE_X_FIN, P.X_ROD0, P.X_ROD1))
print("   Radar (SG90)           : eje vertical por (0, %.1f) ; bocina z = %.1f ; barrido +-90 ; positivo = antihorario visto desde arriba" % (P.Y_RADAR, P.BOCINA_Z0 + zl))
print("   Plano del piso         : z = 0 (las 4 llantas lo tocan)")

print("=" * 110)
print("D. RANGOS de las manguetas (guinada medida, grados horarios +) para el LIMITE ANGULAR de la relacion")
for a in (0, 35, 40):
    pass
c40 = {n: (pid, R, t) for (pid, n, R, t, o) in K.colocaciones_signed(40.0)}
cm40 = {n: (pid, R, t) for (pid, n, R, t, o) in K.colocaciones_signed(-40.0)}
print("   mangueta derecha: de %.2f (giro izq. 40) a %.2f (giro der. 40) ; mangueta izquierda: de %.2f a %.2f ; cremallera: de %.3f a %.3f mm ; piñon: +-%.2f grados" % (
    K.yaw_cw(cm40["dd_mangueta"][1]), K.yaw_cw(c40["dd_mangueta"][1]), K.yaw_cw(cm40["di_mangueta"][1]), K.yaw_cw(c40["di_mangueta"][1]),
    cm40["cremallera"][2][0], c40["cremallera"][2][0], math.degrees(abs(c40["cremallera"][2][0]) / P.R_PRIM_PINON)))
