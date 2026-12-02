# -*- coding: utf-8 -*-
"""
common.py - Utilidades del AGENTE A (fisica). SOLO LEE el CAD (r1_params, ensamble_r1, r1_piezas, cq_comun); no modifica nada.

Aporta:
  * colocaciones_signed(angulo, radar): igual que ensamble_r1.colocaciones pero acepta angulo NEGATIVO (giro a la izquierda).
    ensamble_r1._aplicar_giro_direccion solo soporta giro a la derecha (carrera_para_interior(angulo<0) ~ 0 -> no mueve nada).
    Para angulo > 0 reproduce EXACTAMENTE la logica de ensamble_r1 (se valida en s1_cinematica.py comparando transformaciones).
  * cuerpos(angulo, radar): dict nombre -> solido CadQuery ya colocado (con la misma excepcion del HC-06 que ensamble_r1_cq).
Convencion: angulo = giro de la rueda INTERIOR en grados; + = giro a la derecha, - = giro a la izquierda.
"""
import math
import os
import sys

CAD = os.environ.get("CAD_DIR", "/home/claude/cad_r3")
sys.path.insert(0, CAD)

import r1_params as P            # noqa: E402
import ensamble_r1 as E          # noqa: E402

R_RK_PIN_EJE_Z = P.Z_MOT_DIR     # el eje del piñon es paralelo a Y: x = 0, z = Z_MOT_DIR


def giro_signed(lista, angulo, s_rack=None):
    """Aplica a 'lista' (colocaciones SIN piso, a 0 grados) el giro de direccion 'angulo' con signo.
    Copia de ensamble_r1._aplicar_giro_direccion generalizada al signo (rack s_sig = -s para derecha, +s para izquierda).
    Si s_rack (mm con signo, +X) no es None: SOLO se mueven cremallera, piñon, eje y prisionero del piñon (sirve para barrer el engrane
    en cualquier carrera, incluso donde el lazo de bielas ya no cierra); angulo se ignora."""
    if s_rack is not None:
        return _solo_rack(lista, s_rack)
    if abs(angulo) < 1e-12:
        return lista
    mag = abs(angulo)
    s = P.carrera_para_interior(mag)
    s_sig = -s if angulo > 0 else +s
    # NOTA: P._resolver busca la raiz de cada rueda en el intervalo [-0.2, 1.2] rad; en un giro a la izquierda las guinadas son NEGATIVAS
    # y pasan de -0.2 rad (-11.5 grados), asi que _resolver(+s) NO converge para giros a la izquierda > 11.5 grados (hallazgo de rango, ver informe).
    # Aqui se usa la simetria especular (cremallera, bielas, manguetas y piñon son simetricos en x) y el assert de abajo comprueba el cierre del lazo.
    if angulo > 0:
        d_der, d_izq = P._resolver(s_sig)
    else:
        d_i_r, d_o_r = P._resolver(-s)        # giro a la derecha de igual magnitud: (interior=der, exterior=izq)
        d_der, d_izq = -d_o_r, -d_i_r         # espejo: la rueda derecha pasa a ser la exterior
    yc = P.Y_RACK_CENTRO
    piv_d, piv_i = (P.X_PIV, P.L), (-P.X_PIV, P.L)
    arm_d = (P.X_PIV - P.ARM_R * math.sin(P.ARM_ALFA + math.radians(d_der)), P.L - P.ARM_R * math.cos(P.ARM_ALFA + math.radians(d_der)))
    arm_i = (-P.X_PIV + P.ARM_R * math.sin(P.ARM_ALFA - math.radians(d_izq)), P.L - P.ARM_R * math.cos(P.ARM_ALFA - math.radians(d_izq)))
    rack_d = (P.E_RACK + s_sig, yc)
    rack_i = (-P.E_RACK + s_sig, yc)
    for pin_a, pin_b in ((rack_d, arm_d), (arm_i, rack_i)):
        l = math.hypot(pin_b[0] - pin_a[0], pin_b[1] - pin_a[1])
        assert abs(l - P.BIELA_L) < 0.05, "la biela no mantiene su largo (%.3f)" % l
    puntos = {"RACKD": rack_d, "ARMD": arm_d, "RACKI": rack_i, "ARMI": arm_i}
    pin_old = next(R for (pid, n, R, t, o) in lista if n == "pinon_dir")
    # rack se mueve s_sig: el piñon gira +deg(s_sig/R) alrededor de +Y (derecha: s_sig<0 -> rz(-deg(s/R)) como en ensamble_r1)
    pin_new = E.matmul(pin_old, E.rz(math.degrees(s_sig / P.R_PRIM_PINON)))
    Rg = E.matmul(pin_new, E.transpuesta(pin_old))
    eje_p = (0.0, P.Z_MOT_DIR)
    nuevo = []
    for pid, nombre, R, t, opc in lista:
        if nombre == "cremallera":
            t = (t[0] + s_sig, t[1], t[2])
        elif nombre in ("pinon_dir", "eje_motor_dir", "prisionero_pinon"):
            dx, dz = t[0] - eje_p[0], t[2] - eje_p[1]
            tn = (Rg[0][0] * dx + Rg[0][2] * dz, t[1] + Rg[1][0] * dx + Rg[1][2] * dz, Rg[2][0] * dx + Rg[2][2] * dz + eje_p[1])
            R, t = E.matmul(Rg, R), (tn[0] + eje_p[0], tn[1], tn[2])
        elif nombre == "biela_der":
            phi = math.degrees(math.atan2(arm_d[1] - rack_d[1], arm_d[0] - rack_d[0]))
            R, t = E.rz(phi), (rack_d[0], rack_d[1], t[2])
        elif nombre == "biela_izq":
            phi = math.degrees(math.atan2(rack_i[1] - arm_i[1], rack_i[0] - arm_i[0]))
            R, t = E.rz(phi), (arm_i[0], arm_i[1], t[2])
        elif nombre.startswith("dd_"):
            R, t = E.girar_en_z(R, t, piv_d, d_der)
        elif nombre.startswith("di_"):
            R, t = E.girar_en_z(R, t, piv_i, d_izq)
        else:
            for tag, (px, py) in puntos.items():
                if nombre.endswith("_" + tag):
                    t = (px, py, t[2])
        nuevo.append((pid, nombre, R, t, opc))
    return nuevo


def _solo_rack(lista, s_sig):
    pin_old = next(R for (pid, n, R, t, o) in lista if n == "pinon_dir")
    pin_new = E.matmul(pin_old, E.rz(math.degrees(s_sig / P.R_PRIM_PINON)))
    Rg = E.matmul(pin_new, E.transpuesta(pin_old))
    eje_p = (0.0, P.Z_MOT_DIR)
    nuevo = []
    for pid, nombre, R, t, opc in lista:
        if nombre == "cremallera":
            t = (t[0] + s_sig, t[1], t[2])
        elif nombre in ("pinon_dir", "eje_motor_dir", "prisionero_pinon"):
            dx, dz = t[0] - eje_p[0], t[2] - eje_p[1]
            tn = (Rg[0][0] * dx + Rg[0][2] * dz, t[1] + Rg[1][0] * dx + Rg[1][2] * dz, Rg[2][0] * dx + Rg[2][2] * dz + eje_p[1])
            R, t = E.matmul(Rg, R), (tn[0] + eje_p[0], tn[1], tn[2])
        nuevo.append((pid, nombre, R, t, opc))
    return nuevo


def colocaciones_signed(angulo=0.0, radar=0.0, hc06_fix=True, s_rack=None):
    """Colocaciones globales (con DZ_LLANTA) con giro de direccion con signo y giro de radar."""
    c = E._colocaciones_sin_piso(0.0, 0.0)
    c = giro_signed(c, angulo, s_rack)
    if radar and abs(radar) > 1e-9:
        c = [(pid, n, *E.girar_en_z(R, t, (0.0, P.Y_RADAR), -radar), o) if n.startswith("rad_") else (pid, n, R, t, o) for (pid, n, R, t, o) in c]
    out = []
    for pid, n, R, t, o in c:
        t = (t[0], t[1], t[2] + P.DZ_LLANTA)
        if hc06_fix and n == "hc06":      # misma excepcion que ensamble_r1_cq._colocaciones_base
            R, t = E.rz(90.0), (-47.0, 74.5, P.Z_PCB1 + P.DZ_LLANTA)
        out.append((pid, n, R, t, o))
    return out


def yaw_cw(R):
    """Guinada (grados, horario visto desde arriba) de una rotacion que viene de R_I girada alrededor de Z."""
    return -math.degrees(math.atan2(R[1][0], R[0][0]))


def apl(R, t, p):
    return E.aplicar(R, t, p)


# ---------------- solidos CadQuery (importacion perezosa: tarda) ----------------
_cache = {}


def _piezas():
    import r1_piezas as RP
    import r3_herrajes as HR
    piezas = {p.id: p for p in RP.todas()}
    for pid, _n, _R, _t, _o in E.colocaciones(0.0):
        if pid.startswith("R1-H-") and pid not in piezas:
            piezas[pid] = HR.pieza_herraje(pid)
    return piezas


def solido_local(pid):
    import cq_comun as C
    if "_piezas" not in _cache:
        _cache["_piezas"] = _piezas()
    if pid not in _cache:
        _cache[pid] = C.pieza_a_cq(_cache["_piezas"][pid]).val()
    return _cache[pid]


def cuerpos(angulo=0.0, radar=0.0, s_rack=None):
    """dict nombre -> (pid, R, t, solido colocado)."""
    import cq_comun as C
    out = {}
    for pid, n, R, t, o in colocaciones_signed(angulo, radar, s_rack=s_rack):
        out[n] = (pid, R, t, solido_local(pid).moved(C.localizacion(R, t)))
    return out
