# -*- coding: utf-8 -*-
"""s1d_radio_giro.py - radio de giro real: el centro de giro del carro esta SOBRE la recta del eje trasero (ruedas traseras fijas). Se toma x0 que
minimiza el peor angulo de deriva de las 2 ruedas delanteras (ver s1b seccion 2) y se mide el circulo barrido con todos los vertices del CAD."""
import math, sys
sys.path.insert(0, "/home/claude/cad_r3/informes/scripts_fisica")
import common as K
from common import P
for a in (35, 40):
    di_do = P._resolver(-P.carrera_para_interior(a))
    di, do = di_do
    best = None
    for x0 in [i * 0.25 for i in range(int(P.X_PIV * 4), 4000)]:
        ti = math.degrees(math.atan2(P.L, x0 - P.X_PIV)); te = math.degrees(math.atan2(P.L, x0 + P.X_PIV))
        w = max(abs(di - ti), abs(do - te))
        if best is None or w < best[0]:
            best = (w, x0)
    x0 = best[1]
    cu = K.cuerpos(float(a), 0.0)
    rmax = rmin = None
    for n, (pid, R, t, s) in cu.items():
        for v in s.Vertices():
            r = math.hypot(v.X - x0, v.Y)
            if rmax is None or r > rmax[0]: rmax = (r, n)
            if rmin is None or r < rmin[0]: rmin = (r, n)
    print("interior %d: centro de giro (%.1f, 0) [peor deriva %.2f grados] ; radio del centro del eje trasero = %.1f ; radio exterior barrido = %.1f (%s) ; interior = %.1f (%s) ; pasillo = %.1f mm ; diametro de giro (calle a calle) = %.0f mm"
          % (a, x0, best[0], x0, rmax[0], rmax[1], rmin[0], rmin[1], rmax[0] - rmin[0], 2 * rmax[0]))
