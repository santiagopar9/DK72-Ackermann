# -*- coding: utf-8 -*-
"""generar_planos_piezas.py - Un plano acotado A3 (PDF) por pieza y herraje del DK72-R1 + PDF combinado.  Uso: python3 generar_planos_piezas.py [carpeta] [id ...]"""
import os, sys, time, traceback
from matplotlib.backends.backend_pdf import PdfPages
import cq_comun as C
import tabla_piezas as T
import planos_pieza as PP
from planos_hoja import Hoja, etiqueta_escala

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/cad_r3/planos"
SOLO = sys.argv[2:]
os.makedirs(os.path.join(OUT, "piezas"), exist_ok=True)

filas, total, masa_id, base = T.generar(verbose=False)
datos = {f[0]: f for f in filas}


def ficha_de(pid, p, solido):
    f = datos[pid]
    bb = solido.BoundingBox()
    notas = (p.rol or "")
    if getattr(p, "notas", ""):
        notas += "\n" + p.notas
    notas += "\nMedidas: %s | masa: %s (%s). Pieza en su sistema LOCAL (origen y ejes del CAD)." % (f[7], f[8], f[9])
    return dict(nombre=p.nombre, id=pid, material=f[2], cant=f[3], masa="%.2f g" % f[5],
                medidas="%.2f x %.2f x %.2f" % (bb.xlen, bb.ylen, bb.zlen), notas=notas)


def hacer(pid, pdf_comb=None, n=None, N=None):
    p = base[pid]
    solido = C.pieza_a_cq(p).val()
    ficha = ficha_de(pid, p, solido)
    ruta = os.path.join(OUT, "piezas", pid + ".pdf")
    with PdfPages(ruta) as pdf:
        h = Hoja(); h.marco()
        tabla, esc, dims = PP.plano_pieza(h, p, solido)
        hojas = 2 if len(tabla) >= 3 else 1
        d = dict(ficha); d["escala"] = etiqueta_escala(esc); d["hoja"] = "1/%d  (pieza %s)" % (hojas, "%d de %d" % (n, N) if n else "")
        h.cajetin(d)
        h.guardar_pagina(pdf)
        if pdf_comb is not None:
            pass
        if hojas == 2:
            PP.hoja_tabla_agujeros(pdf, ficha, tabla, "2/2", etiqueta_escala(esc))
    return ruta


if __name__ == "__main__":
    ids = SOLO or sorted(datos, key=lambda k: (k.startswith("R1-H-"), k))
    t0 = time.time()
    fallos = []
    for i, pid in enumerate(ids, 1):
        try:
            hacer(pid, n=i, N=len(ids))
            print("[%2d/%d] %s (%.0f s)" % (i, len(ids), pid, time.time() - t0))
        except Exception as e:
            traceback.print_exc()
            fallos.append(pid)
    print("FALLOS:", fallos)
