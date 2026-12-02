# -*- coding: utf-8 -*-
"""verificar_cq.py - Interferencias reales (booleanas) entre componentes del ensamble y caja total, a 0/35/40 grados."""
import sys, itertools
import cadquery as cq
import ensamble_r1_cq as A
import cq_comun as C

def verificar(ang):
    asm, cache, lista, _ = A.construir(ang, carpeta="/tmp/cqtmp")
    sol = []
    for pid, nombre, R, t in lista:
        s = cache[pid].val().moved(C.localizacion(R, t))
        sol.append((nombre, s, s.BoundingBox()))
    xs0 = min(b.xmin for _, _, b in sol); xs1 = max(b.xmax for _, _, b in sol)
    ys0 = min(b.ymin for _, _, b in sol); ys1 = max(b.ymax for _, _, b in sol)
    zs0 = min(b.zmin for _, _, b in sol); zs1 = max(b.zmax for _, _, b in sol)
    print("== angulo %d: caja total x %.1f..%.1f (%.1f) | y %.1f..%.1f (%.1f) | z %.1f..%.1f (%.1f)" %
          (ang, xs0, xs1, xs1-xs0, ys0, ys1, ys1-ys0, zs0, zs1, zs1-zs0))
    malos = []
    for (n1, s1, b1), (n2, s2, b2) in itertools.combinations(sol, 2):
        if b1.xmax < b2.xmin or b2.xmax < b1.xmin or b1.ymax < b2.ymin or b2.ymax < b1.ymin or b1.zmax < b2.zmin or b2.zmax < b1.zmin:
            continue
        try:
            v = s1.intersect(s2).Volume()
        except Exception as e:
            v = -1
        if v > 0.5 or v < 0:
            malos.append((n1, n2, v))
    for n1, n2, v in sorted(malos, key=lambda m: -m[2]):
        print("  INTERFERENCIA %-18s x %-18s %9.1f mm3" % (n1, n2, v))
    print("  total pares con interferencia > 0.5 mm3:", len(malos))

for a in ([int(x) for x in sys.argv[1:]] or (0, 35, 40)):
    verificar(a)
