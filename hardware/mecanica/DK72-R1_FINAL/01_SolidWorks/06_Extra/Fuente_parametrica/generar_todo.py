# -*- coding: utf-8 -*-
"""generar_todo.py - Genera TODAS las piezas y la tornilleria (STEP), el ensamble a 0/35/40 grados (orientacion del carro y de SolidWorks)
y la tabla de piezas con el centro de masa.   Requisitos: pip install cadquery openpyxl      Uso: python generar_todo.py"""
import r1_piezas as RP
import cq_comun as C
import ensamble_r1_cq as A
import tabla_piezas as T

if __name__ == "__main__":
    ok = True
    for n, g in RP.GRUPOS:
        print("--- grupo", n)
        ok &= C.generar_grupo(g())
    base, cont = T.piezas_usadas()
    print("--- tornilleria")
    ok &= C.generar_grupo([p for pid, p in sorted(base.items()) if pid.startswith("R1-H-")])
    for sw in (False, True):
        A.SW = sw
        for ang in (0, 35, 40):
            _a, _c, lista, ruta = A.construir(ang)
            print("Ensamble %s %d grados: %d componentes -> %s" % ("SolidWorks" if sw else "carro", ang, len(lista), ruta))
    A.SW = False
    T.generar()
    T.centro_de_masa()
    print("TODO OK" if ok else "REVISAR piezas marcadas")
