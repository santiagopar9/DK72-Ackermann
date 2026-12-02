# -*- coding: utf-8 -*-
"""
ensamble_r1_cq.py - Ensamble del DK72-R1 en CadQuery -> STEP (con nombres y colores por componente).

Usa las MISMAS colocaciones de ensamble_r1.py (Renata) y las piezas de r1_piezas.py. Cambio respecto a Renata:
  * HC-06 vertical (largo en Y) a la izquierda de la PCB: x -55..-39, y 56..93 [S], como pide el encargo.
Uso:  python ensamble_r1_cq.py [--angulo 35]      (0 = recto; angulo = giro de la rueda interior)
Salida: step/DK72-R1_ensamble_<angulo>.step
"""
import os
import sys

import cadquery as cq

import r1_params as P
import r1_piezas as RP
import ensamble_r1 as E
import cq_comun as C
import r3_herrajes as HR

# colores (r, g, b) 0..1. Impresion 3D: solo rojo, verde, blanco, negro.
ROJO, BLANCO, NEGRO, VERDE = (0.80, 0.10, 0.10), (0.95, 0.95, 0.95), (0.10, 0.10, 0.10), (0.10, 0.60, 0.20)
ACERO, ALUMINIO = (0.55, 0.58, 0.62), (0.75, 0.80, 0.86)
COLOR_PIEZA = {"R1-08A_bandeja_base_PLA": ROJO, "R1-08B_deck_computo_PLA": BLANCO, "R1-10E_guia_cremallera_PLA": VERDE, "R1-10G_puente_baterias_PLA": VERDE,
               "R1-10H_clip_cable_PLA": NEGRO, "R1-10M_soporte_servo_PLA": NEGRO, "R1-10Q_soporte_VL53_PLA": NEGRO, "R1-10N_soporte_HC-SR04_PLA": NEGRO, "R1-10P_bocina_servo": BLANCO, "R1-10C_buje_interior_delantero_PLA": NEGRO, "R1-10D_buje_exterior_delantero_PLA": NEGRO}
COLOR_NOMBRE = {"bateria_samsung": (0.90, 0.70, 0.30), "caja_azul": (0.20, 0.35, 0.80), "pcb": (0.10, 0.50, 0.20),
                "l298n": (0.75, 0.12, 0.12), "tang": (0.10, 0.35, 0.75), "hc06": (0.05, 0.55, 0.50),
                "vl53": (0.50, 0.15, 0.60), "rad_hc_sr04": (0.20, 0.35, 0.75), "servo_radar": (0.15, 0.30, 0.75),
                "rueda": (0.62, 0.64, 0.68), "dd_rueda": (0.62, 0.64, 0.68), "di_rueda": (0.62, 0.64, 0.68), "motor": (0.45, 0.45, 0.45),
                "buzzer": (0.1, 0.1, 0.1), "led_rojo": (0.9, 0.1, 0.1), "led_verde": (0.1, 0.8, 0.2)}


LATON = (0.85, 0.65, 0.13)      # inserto termico de laton (dorado)
CAUCHO = (0.07, 0.07, 0.07)     # llanta de caucho (no se imprime: el usuario la compra/monta)


def color_de(pieza, nombre):
    if "inserto" in pieza.id:
        return LATON
    if "llanta" in pieza.id:
        return CAUCHO
    if pieza.id in COLOR_PIEZA:
        return COLOR_PIEZA[pieza.id]
    for k, v in COLOR_NOMBRE.items():
        if nombre.startswith(k):
            return v
    return {"acero": ACERO, "aluminio": ALUMINIO}.get(pieza.material, (0.6, 0.6, 0.6))


# Orientacion SolidWorks (Y hacia arriba): (x, y, z)_carro -> (-x, z, y)_SW. Asi el carro queda apoyado en el plano Planta (XZ),
# con el frente hacia +Z (vista Alzado de frente) y su derecha hacia -X. det = +1 (rotacion propia).
M_SW = ((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0))
SW = False


def colocaciones(angulo):
    out = []
    for pid, nombre, R, t, opc in _colocaciones_base(angulo):
        if SW:
            R = E.matmul(M_SW, R)
            t = tuple(sum(M_SW[i][k] * t[k] for k in range(3)) for i in range(3))
        out.append((pid, nombre, R, t))
    return out


def _colocaciones_base(angulo):
    out = []
    for pid, nombre, R, t, opc in E.colocaciones(angulo):
        if nombre == "hc06":                       # HC-06 vertical a la izquierda de la PCB (centro x=-47, y=74.5)
            R, t = E.rz(90.0), (-47.0, 74.5, P.Z_PCB1 + P.DZ_LLANTA)
        out.append((pid, nombre, R, t, opc))
    return out


def construir(angulo=0.0, carpeta=None):
    piezas = {p.id: p for p in RP.todas()}
    for pid, _n, _R, _t, _o in E.colocaciones(0.0):
        if pid.startswith("R1-H-") and pid not in piezas:
            piezas[pid] = HR.pieza_herraje(pid)
    cache = {}
    asm = cq.Assembly(name="DK72-R1")
    lista = []
    for pid, nombre, R, t in colocaciones(angulo):
        if pid not in cache:
            cache[pid] = C.pieza_a_cq(piezas[pid])
        p = piezas[pid]
        r, g, b = color_de(p, nombre)
        asm.add(cache[pid], name=nombre, loc=C.localizacion(R, t), color=cq.Color(r, g, b))
        lista.append((pid, nombre, R, t))
    carpeta = carpeta or C.CARPETA_STEP
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, "DK72-R1_ensamble_%s%d.step" % ("SW_" if SW else "", int(angulo)))
    asm.save(ruta, "STEP")
    return asm, cache, lista, ruta


if __name__ == "__main__":
    SW = "--sw" in sys.argv          # orientacion SolidWorks (Y arriba)
    ang = float(sys.argv[sys.argv.index("--angulo") + 1]) if "--angulo" in sys.argv else 0.0
    _a, _c, lista, ruta = construir(ang)
    print("Ensamble con %d componentes -> %s" % (len(lista), ruta))
