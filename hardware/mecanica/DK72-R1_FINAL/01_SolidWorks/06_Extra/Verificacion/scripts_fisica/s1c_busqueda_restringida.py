# -*- coding: utf-8 -*-
"""s1c_busqueda_restringida.py - busca (ARM_R, ARM_ALFA, E_RACK) que den margen al punto muerto Y respeten las restricciones del CAD medidas arriba.
Restricciones (todas del CAD actual, medidas en s4/s5):
 c1 cabeza del perno del brazo (radio 2.75) debe quedar >= 0.3 mm por debajo del borde y = L-4 = 193 de la placa superior a 40 grados
 c2 pasador de cremallera mas cercano al centro a 40 grados: x = E_RACK - s40 >= 21.9 (arandela r=3.5 vs borde de guia x=18 con 0.4 mm; lengueta de placa inferior en x=20)
 c3 y del centro de la cremallera: Y_RACK_CENTRO = L - ARM_R cos(alfa) >= 179.3 (el motor de direccion termina 75 mm detras: caja azul llega a y = 104.0)
 c4 margen angular al punto muerto >= 8 grados y palanca interior a 40 >= 4.5 mm
 c5 |error Ackermann| a 40 <= 1.5 grados y maximo en 0..40 <= 1.7 ; s40 <= 9.0 mm
"""
import math, sys
sys.path.insert(0, "/home/claude/cad_r3/informes/scripts_fisica")
import common as K
import s1b_toggle as T
from common import P
L = P.L
rows = []
for R in [x * 0.5 for x in range(34, 49)]:
    for alfa in [x * 1.0 for x in range(18, 31)]:
        for ER in [x * 1.0 for x in range(24, 35)]:
            G = T.lazo(ARM_R=R, ALFA=math.radians(alfa), E_RACK=ER)
            if G["BIELA"] < 30:
                continue
            r = T.evalua(G)
            s40 = r["s40"]
            d40, i40 = G["resolver"](-s40)
            pin_y_rel = R * math.cos(math.radians(alfa + d40))
            c1 = pin_y_rel >= 7.05
            c2 = ER - s40 >= 21.9
            c3 = L - R * math.cos(math.radians(alfa)) >= 179.3
            c4 = (r["di_tog"] - 40.0) >= 8.0 and r["lever40"] >= 4.5
            c5 = abs(r["err40"]) <= 1.5 and r["err_max"] <= 1.7 and s40 <= 9.0
            rows.append((R, alfa, ER, r, c1, c2, c3, c4, c5, pin_y_rel))
ok = [x for x in rows if all(x[4:9])]
print("evaluados %d ; cumplen las 5 restricciones: %d" % (len(rows), len(ok)))
print("conteo por restriccion falla: c1 %d c2 %d c3 %d c4 %d c5 %d" % tuple(sum(1 for x in rows if not x[4 + k]) for k in range(5)))
ok.sort(key=lambda x: (-(x[3]["di_tog"] - 40.0) - 0.5 * x[3]["lever40"] + 2.0 * abs(x[3]["err40"])))
print("%5s %5s %5s %6s | %6s %6s %6s | %6s | %6s %6s | %6s" % ("R", "alfa", "ER", "biela", "s40", "s_tog", "tog_d", "lev40", "err40", "errmx", "Ycent"))
for R, alfa, ER, r, *_ in ok[:15]:
    print("%5.1f %5.1f %5.1f %6.2f | %6.3f %6.3f %6.1f | %6.2f | %+6.2f %6.2f | %6.2f" % (R, alfa, ER, r["BIELA"], r["s40"], r["s_tog"], r["di_tog"], r["lever40"], r["err40"], r["err_max"], L - R * math.cos(math.radians(alfa))))
# si no hay ninguna, relajar c4 a 6 grados
if not ok:
    ok2 = [x for x in rows if x[4] and x[5] and x[6] and x[8] and (x[3]["di_tog"] - 40.0) >= 6.0 and x[3]["lever40"] >= 3.5]
    print("relajado (margen >= 6 grados, palanca >= 3.5): %d" % len(ok2))
    ok2.sort(key=lambda x: (-(x[3]["di_tog"] - 40.0) - 0.5 * x[3]["lever40"] + 2.0 * abs(x[3]["err40"])))
    for R, alfa, ER, r, *_ in ok2[:15]:
        print("%5.1f %5.1f %5.1f %6.2f | %6.3f %6.3f %6.1f | %6.2f | %+6.2f %6.2f | %6.2f" % (R, alfa, ER, r["BIELA"], r["s40"], r["s_tog"], r["di_tog"], r["lever40"], r["err40"], r["err_max"], L - R * math.cos(math.radians(alfa))))
