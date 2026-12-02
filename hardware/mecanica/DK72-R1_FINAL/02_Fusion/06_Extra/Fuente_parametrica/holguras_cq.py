# -*- coding: utf-8 -*-
"""holguras_cq.py - Distancias minimas (mm) entre las piezas que GIRAN y su entorno, a 0 y 35 grados, y altura libre al piso."""
import sys
import cadquery as cq
import ensamble_r1_cq as A
import cq_comun as C

def cuerpos(ang):
    asm, cache, lista, _ = A.construir(ang, carpeta="/tmp/cqtmp")
    sol = {}
    for pid, nombre, R, t in lista:
        sol[nombre] = cache[pid].val().moved(C.localizacion(R, t))
    return sol

def dmin(a, b):
    return a.distance(b) if hasattr(a, "distance") else a.distance_to(b)

for ang in (0, 35):
    S = cuerpos(ang)
    print("== angulo", ang)
    # 1) piezas que giran con el eje o con la rueda trasera -> distancia a todo lo demas
    giran_tras = ["rueda_tras_der", "rueda_tras_izq", "buje_ext_tras_der", "buje_ext_tras_izq", "buje_int_tras_der", "buje_int_tras_izq"]
    ejes = ["eje_trasero", "engrane_eje", "prisionero_engrane_eje", "buje_int_tras_der", "buje_int_tras_izq", "buje_ext_tras_der", "buje_ext_tras_izq",
            "rueda_tras_der", "rueda_tras_izq"] + [n for n in S if n.startswith("tornillo_buje_tras") or n.startswith("prisionero_buje_tras")]
    resto = [n for n in S if n not in ejes and not n.startswith("rodamiento_608")]
    peor = []
    for g in ejes:
        bg = S[g].BoundingBox()
        for r in resto:
            br = S[r].BoundingBox()
            # prefiltro por caja inflada 6 mm
            if (bg.xmax + 6 < br.xmin or br.xmax + 6 < bg.xmin or bg.ymax + 6 < br.ymin or br.ymax + 6 < bg.ymin or bg.zmax + 6 < br.zmin or br.zmax + 6 < bg.zmin):
                continue
            peor.append((dmin(S[g], S[r]), g, r))
    peor.sort()
    print(" tren trasero giratorio vs resto (las 12 distancias mas chicas):")
    for d, g, r in peor[:12]:
        print("   %6.2f  %-26s %s" % (d, g, r))
    # 2) rueda delantera: aro exterior gira libre
    for lado in ("dd", "di"):
        w = S[lado + "_rueda"]
        bw = w.BoundingBox()
        lst = []
        for r, s in S.items():
            if r == lado + "_rueda":
                continue
            br = s.BoundingBox()
            if (bw.xmax + 6 < br.xmin or br.xmax + 6 < bw.xmin or bw.ymax + 6 < br.ymin or br.ymax + 6 < bw.ymin or bw.zmax + 6 < br.zmin or br.zmax + 6 < bw.zmin):
                continue
            lst.append((dmin(w, s), r))
        lst.sort()
        print(" %s_rueda (aro exterior libre) vs vecinos:" % lado, ", ".join("%s %.2f" % (r, d) for d, r in lst[:8]))
    # 3) altura libre
    zmin = {}
    for n, s in S.items():
        if "rueda" in n or n.startswith("buje") or n.startswith("dd_") or n.startswith("di_"):
            continue
        zmin[n] = s.BoundingBox().zmin
    pe = sorted(zmin.items(), key=lambda kv: kv[1])[:6]
    print(" punto mas bajo del chasis (sin ruedas):", ", ".join("%s z=%.2f" % kv for kv in pe))
