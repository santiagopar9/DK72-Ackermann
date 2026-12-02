# -*- coding: utf-8 -*-
# Genera Tuerca_M3.stl (hexagono de 5.5 mm entre caras, 2.4 mm de alto, agujero D3.0) sin pasar por Fusion.
import math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orientar_stl import escribir_stl


def tuerca(af=5.5, h=2.4, d=3.0, n=48):
    r = af / math.sqrt(3.0)
    hexa = [(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k))) for k in range(6)]
    # puntos del contorno exterior sobre el hexagono, repartidos para emparejar con el circulo de n puntos
    tris = []
    circ = [((d / 2) * math.cos(2 * math.pi * i / n), (d / 2) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    per = n // 6
    ext = []
    for k in range(6):
        a, b = hexa[k], hexa[(k + 1) % 6]
        for j in range(per):
            t = j / per
            ext.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    for i in range(n):
        e0, e1 = ext[i], ext[(i + 1) % n]
        c0, c1 = circ[i], circ[(i + 1) % n]
        for z, up in ((h, True), (0.0, False)):
            p = lambda q: (q[0], q[1], z)
            if up:     # cara superior, normal +Z
                tris += [(p(e0), p(e1), p(c0)), (p(e1), p(c1), p(c0))]
            else:      # cara inferior, normal -Z
                tris += [(p(e0), p(c0), p(e1)), (p(e1), p(c0), p(c1))]
        # pared exterior (normal hacia afuera)
        tris += [((e0[0], e0[1], 0.0), (e1[0], e1[1], 0.0), (e1[0], e1[1], h)), ((e0[0], e0[1], 0.0), (e1[0], e1[1], h), (e0[0], e0[1], h))]
        # pared del agujero (normal hacia el centro)
        tris += [((c0[0], c0[1], 0.0), (c1[0], c1[1], h), (c1[0], c1[1], 0.0)), ((c0[0], c0[1], 0.0), (c0[0], c0[1], h), (c1[0], c1[1], h))]
    return tris


def volumen(tris):
    return abs(sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])
                   for a, b, c in tris)) / 6.0


if __name__ == "__main__":
    t = tuerca()
    v = volumen(t)
    esperado = (math.sqrt(3) / 2 * 5.5 ** 2 - math.pi * 1.5 ** 2) * 2.4
    print("volumen %.2f mm3 (esperado %.2f, el circulo de 48 lados da algo menos)" % (v, esperado))
    destino = os.path.join(os.path.dirname(os.path.abspath(__file__)), "final", "_stl_crudo", "3_tornilleria_y_topes", "Tuerca_M3.stl")
    escribir_stl(destino, t, "Tuerca_M3")
    print("escrito", destino, len(t), "triangulos")
