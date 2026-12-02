# -*- coding: utf-8 -*-
"""s2b_cg_hc06.py - comprueba que la diferencia de 0.4 mm en x entre centro_de_masa_R1.txt y el CG recalculado se debe al HC-06 reubicado."""
import csv, sys
sys.path.insert(0, "/home/claude/cad_r3/informes/scripts_fisica")
import common as K
from common import P
import cq_comun as C
masas = {}
for row in csv.reader(open("/home/claude/cad_r3/tabla_piezas_R1.csv", encoding="utf-8-sig")):
    if row[0] != "ID":
        masas[row[0]] = float(row[5])
for fix in (False, True):
    M = sx = sy = sz = 0.0
    for pid, n, R, t, o in K.colocaciones_signed(0.0, 0.0, hc06_fix=fix):
        s = K.solido_local(pid).moved(C.localizacion(R, t))
        c = s.Center(); m = masas[pid]
        M += m; sx += m * c.x; sy += m * c.y; sz += m * c.z
    print("HC-06 %s: masa %.1f g, CG x=%.2f y=%.2f z=%.2f" % ("en su sitio actual (-47, 74.5)" if fix else "posicion antigua (34, 18) = la de tabla_piezas.py", M, sx / M, sy / M, sz / M))
