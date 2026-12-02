# -*- coding: utf-8 -*-
"""Genera fusion_spec.json: grupos de piezas moviles y uniones (en mm, coordenadas del carro: +X derecha, +Y frente, +Z arriba)
a partir de los MISMOS parametros (r1_params / ensamble_r1) que alimentan el STEP de SolidWorks -> una sola fuente de verdad."""
import json, math, sys
sys.path.insert(0, "/home/claude/cad_r3")
import r1_params as P, ensamble_r1 as E

c = E.colocaciones(0.0, 0.0)
nombres = [n for (pid, n, R, t, o) in c]
pos = {n: t for (pid, n, R, t, o) in c}
DZ = P.DZ_LLANTA
zA = P.Z_EJE + DZ
yc = P.Y_RACK_CENTRO


def con(pref):
    return [n for n in nombres if n.startswith(pref)]


def uno(*lista):
    for n in lista:
        assert n in nombres, n
    return list(lista)


grupos = {
    "pinon": uno("pinon_dir", "eje_motor_dir", "prisionero_pinon"),
    "cremallera": uno("cremallera", "perno_RACKD", "arandela_RACKD", "tuerca_RACKD", "perno_RACKI", "arandela_RACKI", "tuerca_RACKI"),
    "biela_der": uno("biela_der"),
    "biela_izq": uno("biela_izq"),
    "mang_der": [n for n in con("dd_") if n not in ("dd_rueda", "dd_llanta")] + uno("perno_ARMD", "arandela_ARMD", "tuerca_ARMD"),
    "mang_izq": [n for n in con("di_") if n not in ("di_rueda", "di_llanta")] + uno("perno_ARMI", "arandela_ARMI", "tuerca_ARMI"),
    "rueda_del_der": uno("dd_rueda", "dd_llanta"),
    "rueda_del_izq": uno("di_rueda", "di_llanta"),
    "eje_tras": uno("eje_trasero", "engrane_eje", "prisionero_engrane_eje") + [n for n in nombres if any(
        n.startswith(p) for p in ("buje_int_tras_", "rueda_tras_", "llanta_tras_", "buje_ext_tras_", "tornillo_buje_tras_", "prisionero_buje_tras_"))],
    "engrane_motor": uno("engrane_motor", "eje_motor_tr", "prisionero_engrane_motor"),
    "radar": con("rad_"),
}
usados = {n for g in grupos.values() for n in g}
grupos["chasis"] = [n for n in nombres if n not in usados]

arm_d = (P.X_PIV - P.ARM_R * math.sin(P.ARM_ALFA), P.L - P.ARM_R * math.cos(P.ARM_ALFA))
arm_i = (-arm_d[0], arm_d[1])
zb = 0.5 * (P.Z_BIELA0 + P.Z_BIELA1) + DZ
xe, ye, ze = pos["engrane_motor"]
xp, yp, zp = pos["pinon_dir"]
R_PRIM = P.R_PRIM_PINON
juntas = [
    {"nombre": "J_pinon_direccion", "a": "chasis", "b": "pinon", "tipo": "giro", "origen": [0.0, yp, zp], "eje": [0, 1, 0]},
    {"nombre": "J_cremallera", "a": "chasis", "b": "cremallera", "tipo": "desliza", "origen": [0.0, yc, pos["cremallera"][2]], "eje": [1, 0, 0],
     "limite_mm": [-P.CARRERA_MAX, P.CARRERA_MAX]},
    {"nombre": "J_biela_der_cremallera", "a": "cremallera", "b": "biela_der", "tipo": "giro", "origen": [P.E_RACK, yc, zb], "eje": [0, 0, 1]},
    {"nombre": "J_biela_izq_cremallera", "a": "cremallera", "b": "biela_izq", "tipo": "giro", "origen": [-P.E_RACK, yc, zb], "eje": [0, 0, 1]},
    {"nombre": "J_biela_der_mangueta", "a": "biela_der", "b": "mang_der", "tipo": "giro", "origen": [arm_d[0], arm_d[1], zb], "eje": [0, 0, 1]},
    {"nombre": "J_biela_izq_mangueta", "a": "biela_izq", "b": "mang_izq", "tipo": "giro", "origen": [arm_i[0], arm_i[1], zb], "eje": [0, 0, 1]},
    {"nombre": "J_pivote_der", "a": "chasis", "b": "mang_der", "tipo": "giro", "origen": [P.X_PIV, P.L, zb], "eje": [0, 0, 1], "limite_deg": [-45, 45]},
    {"nombre": "J_pivote_izq", "a": "chasis", "b": "mang_izq", "tipo": "giro", "origen": [-P.X_PIV, P.L, zb], "eje": [0, 0, 1], "limite_deg": [-45, 45]},
    {"nombre": "J_rueda_del_der", "a": "mang_der", "b": "rueda_del_der", "tipo": "giro", "origen": list(pos["dd_rueda"]), "eje": [1, 0, 0]},
    {"nombre": "J_rueda_del_izq", "a": "mang_izq", "b": "rueda_del_izq", "tipo": "giro", "origen": list(pos["di_rueda"]), "eje": [1, 0, 0]},
    {"nombre": "J_eje_trasero", "a": "chasis", "b": "eje_tras", "tipo": "giro", "origen": [0.0, 0.0, zA], "eje": [1, 0, 0]},
    {"nombre": "J_engrane_motor", "a": "chasis", "b": "engrane_motor", "tipo": "giro", "origen": [xe, ye, ze], "eje": [1, 0, 0]},
    {"nombre": "J_radar", "a": "chasis", "b": "radar", "tipo": "giro", "origen": [0.0, P.Y_RADAR, pos["rad_bocina"][2]], "eje": [0, 0, 1], "limite_deg": [-90, 90]},
]
enlaces = [
    {"nombre": "Enlace_piñon_cremallera", "tipo": "giro_desliza", "j1": "J_pinon_direccion", "j2": "J_cremallera",
     "mm_por_vuelta": 2 * math.pi * R_PRIM, "nota": "piñon 16T m1: radio primitivo %.1f mm" % R_PRIM},
    {"nombre": "Enlace_engranes_traccion", "tipo": "giro_giro", "j1": "J_engrane_motor", "j2": "J_eje_trasero", "relacion": 1.0, "invertir": True,
     "nota": "engranes 16T/16T m1.5: relacion 1:1, sentidos opuestos"},
]
spec = {"mm": True, "M_SW": [[-1, 0, 0], [0, 0, 1], [0, 1, 0]], "grupos": grupos, "juntas": juntas, "enlaces": enlaces,
        "carrera_max_mm": P.CARRERA_MAX, "ang_max_deg": P.ANG_MAX}
json.dump(spec, open("/home/claude/cad_r3/fusion/fusion_spec.json", "w"), indent=1)
print({k: len(v) for k, v in grupos.items()}, "total", sum(len(v) for v in grupos.values()), "de", len(nombres))
