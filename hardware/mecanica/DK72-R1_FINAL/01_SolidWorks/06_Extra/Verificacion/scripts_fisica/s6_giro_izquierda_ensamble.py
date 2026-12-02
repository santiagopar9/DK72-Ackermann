# -*- coding: utf-8 -*-
"""s6_giro_izquierda_ensamble.py - demuestra que ensamble_r1.colocaciones(angulo<0) NO mueve la direccion y que P._resolver no converge a la izquierda > 11.5 grados."""
import sys
sys.path.insert(0, "/home/claude/cad_r3/informes/scripts_fisica")
import common as K
from common import P, E
c0 = {n: (R, t) for (pid, n, R, t, o) in E.colocaciones(0.0)}
for a in (-5, -20, -40, 20):
    c = {n: (R, t) for (pid, n, R, t, o) in E.colocaciones(float(a))}
    movidas = [n for n in c if max(abs(c[n][1][i] - c0[n][1][i]) for i in range(3)) > 1e-9 or max(abs(c[n][0][i][j] - c0[n][0][i][j]) for i in range(3) for j in range(3)) > 1e-9]
    print("ensamble_r1.colocaciones(%+d): piezas que cambian respecto a 0 grados = %d  (cremallera dx = %.3f)" % (a, len(movidas), c["cremallera"][1][0] - c0["cremallera"][1][0]))
print("P.carrera_para_interior(-20) = %.4f mm (esperado 5.10 en magnitud)" % P.carrera_para_interior(-20.0))
for s in (2.0, 5.0, 7.0):
    dd, di = P._resolver(+s)
    print("P._resolver(+%.1f) = (%.3f, %.3f) grados  | espejo de _resolver(-%.1f) = (%.3f, %.3f)" % (s, dd, di, s, -P._resolver(-s)[1], -P._resolver(-s)[0]))

# --- ensamble_r1.aplicar_angulo (macro de SolidWorks): que instancias mueve realmente frente a las que SI cambian de posicion ---
c35 = {n: (R, t) for (pid, n, R, t, o) in E.colocaciones(35.0)}
c0 = {n: (R, t) for (pid, n, R, t, o) in E.colocaciones(0.0)}
cambian = sorted(n for n in c35 if max(abs(c35[n][1][i] - c0[n][1][i]) for i in range(3)) > 1e-9 or max(abs(c35[n][0][i][j] - c0[n][0][i][j]) for i in range(3) for j in range(3)) > 1e-9)
filtro = ("cremallera", "pinon_dir", "biela", "mangueta", "semieje", "rueda_del")
mueve_macro = sorted(n for n in cambian if any(k in n for k in filtro))
faltan = sorted(set(cambian) - set(mueve_macro))
print("aplicar_angulo(35): instancias que cambian en el ensamble = %d ; las que el filtro de la macro mueve = %d ; NO movidas por la macro = %d:" % (len(cambian), len(mueve_macro), len(faltan)))
print("   " + ", ".join(faltan))
