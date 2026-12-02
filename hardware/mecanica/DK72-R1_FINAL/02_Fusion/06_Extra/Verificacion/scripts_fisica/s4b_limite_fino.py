# -*- coding: utf-8 -*-
"""s4b_limite_fino.py - angulo interior exacto en que el CAD empieza a chocar (cabeza del perno del brazo vs placa_dir_sup, biela vs separador)."""
import sys
sys.path.insert(0, "/home/claude/cad_r3/informes/scripts_fisica")
import common as K
import s1b_toggle as T
from common import P

G = T.lazo()


def pares_a(a, pares):
    s_lo, s_hi = 0.0, 30.0
    for _ in range(60):
        mid = 0.5 * (s_lo + s_hi)
        d, _i = G["resolver"](-mid)
        if d is None or d > a:
            s_hi = mid
        else:
            s_lo = mid
    s = 0.5 * (s_lo + s_hi)
    orig = (P._resolver, P.carrera_para_interior)
    P._resolver = lambda ss: G["resolver"](ss)
    P.carrera_para_interior = lambda ang: s
    try:
        cu = K.cuerpos(float(a), 0.0)
    finally:
        P._resolver, P.carrera_para_interior = orig
    out = []
    for n1, n2 in pares:
        try:
            v = cu[n1][3].intersect(cu[n2][3]).Volume()
        except Exception:
            v = -1
        out.append(v)
    return s, out


LIM_SUP = G["resolver"] and None
# angulo interior maximo alcanzable (punto muerto) para acotar la busqueda
st = T.s_toggle(G)
TOP = st[1] - 0.05
print("punto muerto del lazo: s = %.4f mm, interior = %.3f grados (se busca el primer contacto del CAD en 40 .. %.2f)" % (st[0], st[1], TOP))
for pares, etq in ((([("perno_ARMD", "placa_dir_sup")]), "cabeza perno brazo der vs placa superior"), ([("biela_der", "sep25_1_194")], "biela der vs separador 25")):
    lo, hi = 40.0, TOP
    s_, (v,) = pares_a(hi, pares)
    if v <= 0.0005:
        print("sin contacto (%s) hasta el punto muerto (%.2f grados)" % (etq, hi))
        continue
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        s_, (v,) = pares_a(mid, pares)
        if v > 0.0005:
            hi = mid
        else:
            lo = mid
    s_, (v,) = pares_a(hi, pares)
    print("primer contacto (%s): interior = %.3f grados, carrera = %.4f mm (piñon %.2f grados), vol = %.4f mm3" % (etq, hi, s_, s_ / 8.0 * 57.29578, v))
