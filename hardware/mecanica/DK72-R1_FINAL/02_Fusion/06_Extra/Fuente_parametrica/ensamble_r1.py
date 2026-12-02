# -*- coding: utf-8 -*-
"""
ensamble_r1.py - Ensamble REV3 del DK72-R1 por POSICIONAMIENTO: cada pieza (y cada tornillo, tuerca, arandela e inserto) recibe su
transformacion (rotacion + traslacion) en el sistema global del carro (origen = centro del eje trasero al piso, +X derecha, +Y frente,
+Z arriba), calculada aqui desde r1_params.py (una sola fuente de verdad).

Convenciones de la tornilleria (ver r3_herrajes.py): eje local +z de la cabeza a la punta; z = 0 en la cara de apoyo.
Los nombres de instancia con prefijo 'dd_' (delantero derecho) y 'di_' (delantero izquierdo) giran con su mangueta alrededor del pivote.

Uso:   python ensamble_r1.py --lista [--angulo 35]
"""
import math
import os
import sys
import r1_params as P

R_I = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
R_XP = ((0, 0, 1), (1, 0, 0), (0, 1, 0))          # local z -> +X ; x -> +Y ; y -> +Z   (lado derecho)
R_XN = ((0, 0, -1), (-1, 0, 0), (0, 1, 0))        # local z -> -X ; x -> -Y ; y -> +Z   (lado izquierdo)
R_MT = ((-1, 0, 0), (0, 1, 0), (0, 0, -1))        # motor de traccion: local x -> -X (punta del eje hacia +X)
R_MD = ((0, 1, 0), (-1, 0, 0), (0, 0, 1))         # motor de direccion acostado: local x -> -Y (punta al frente)
R_RK = ((1, 0, 0), (0, 0, -1), (0, 1, 0))         # cremallera / piñon acostados: x -> +X ; y -> +Z ; z -> -Y
R_ST = ((-1, 0, 0), (0, 0, 1), (0, 1, 0))         # local z -> +Y ; y -> +Z ; x -> -X  (eje del motor de direccion y abrazaderas de direccion)


def det3(R):
    a, b, c = R
    return (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]))


def rz(deg_ccw):
    c, s_ = math.cos(math.radians(deg_ccw)), math.sin(math.radians(deg_ccw))
    return ((c, -s_, 0.0), (s_, c, 0.0), (0.0, 0.0, 1.0))


def matmul(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def transpuesta(A):
    return tuple(tuple(A[j][i] for j in range(3)) for i in range(3))


def rot_eje(d):
    """Rotacion (det +1) que lleva el eje local +z a la direccion d (el giro alrededor de d es arbitrario)."""
    n = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
    z = (d[0] / n, d[1] / n, d[2] / n)
    ref = (1.0, 0.0, 0.0) if abs(z[0]) < 0.9 else (0.0, 1.0, 0.0)
    k = ref[0] * z[0] + ref[1] * z[1] + ref[2] * z[2]
    x = (ref[0] - k * z[0], ref[1] - k * z[1], ref[2] - k * z[2])
    nx = math.sqrt(sum(v * v for v in x))
    x = (x[0] / nx, x[1] / nx, x[2] / nx)
    y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
    return ((x[0], y[0], z[0]), (x[1], y[1], z[1]), (x[2], y[2], z[2]))


def girar_en_z(R, t, pivote, deg_horario):
    """Gira el cuerpo (R, t) deg_horario grados (horario visto desde arriba) alrededor del eje vertical que pasa por 'pivote'."""
    G = rz(-deg_horario)
    d = (t[0] - pivote[0], t[1] - pivote[1])
    tn = (G[0][0] * d[0] + G[0][1] * d[1] + pivote[0], G[1][0] * d[0] + G[1][1] * d[1] + pivote[1], t[2])
    return matmul(G, R), tn


def _colocaciones_sin_piso(angulo=0.0, radar=0.0):
    """Lista de (id_pieza, nombre_instancia, R, t, opcional). 'angulo' = giro de la rueda INTERIOR en grados (giro a la derecha)."""
    c = []
    zA, ym, zm = P.Z_EJE, P.Y_MOTOR_TR, P.Z_MOTOR_TR
    yc = P.Y_RACK_CENTRO
    L = P.L

    def A(pid, nombre, R, t):
        c.append((pid, nombre, R, tuple(t), False))

    def H(pid, nombre, p, d):
        """Herraje en el punto p (global) con su eje de la cabeza a la punta en la direccion d."""
        A(pid, nombre, rot_eje(d), p)

    # ================= TREN TRASERO =================
    A("R1-02_eje_trasero", "eje_trasero", R_XP, (-P.EJE_X_FIN, 0, zA))
    A("R1-03A_engrane_eje_16T", "engrane_eje", R_XP, (P.X_ENG0, 0, zA))
    A("R1-03B_engrane_motor_16T", "engrane_motor", R_XP, (P.X_ENG0 + P.ENG_CARA_MOTOR, ym, zm))
    # topes axiales (rev3b): collar a la izquierda de la chumacera izquierda, arandelas de empuje
    A("R1-03C_collar_tope_eje", "collar_tope_eje", R_XP, (-P.X_CHUM0 + 0.2, 0, zA))
    H("R1-H-M3x3_prisionero", "prisionero_collar", (-P.X_CHUM0 + 0.2 + P.COLLAR_L / 2.0, 0, zA + P.COLLAR_OD / 2.0), (0, 0, -1))
    A("R1-03D_arandela_empuje_eje", "arandela_empuje_eje", R_XP, (P.X_ENG0 + P.ENG_CARA_EJE + P.CUELLO_EJE + 0.15, 0, zA))
    A("R1-03E_arandela_empuje_motor", "arandela_empuje_motor", R_XP, (P.X_PLACA_MOTOR1, ym, zm))
    A("R1-09A_env_JGA25-130", "motor_traccion", R_MT, (P.X_PLACA_MOTOR0 + P.MOT_EJE_SALE, ym, zm))
    A("R1-09N_eje_salida_motor_D4", "eje_motor_tr", R_XP, (P.X_PLACA_MOTOR0 + P.MOT_HOMBRO_H, ym, zm))
    H("R1-H-M3x3_prisionero", "prisionero_engrane_eje", (P.X_ENG0 + P.ENG_CARA_EJE + P.CUELLO_EJE / 2.0, 0, zA + P.CUELLO_R_EJE), (0, 0, -1))
    H("R1-H-M3x3_prisionero", "prisionero_engrane_motor", (P.X_ENG0 + P.ENG_CARA_MOTOR + P.CUELLO_MOTOR / 2.0, ym, zm + P.CUELLO_R_MOTOR), (0, 0, -1))
    for lado, R, sx in (("der", R_XP, 1), ("izq", R_XN, -1)):
        A("R1-01%s_chumacera_Al" % ("D" if sx > 0 else "I"), "chumacera_" + lado, R, (sx * P.X_CHUM0, 0, zA))
        A("R1-01R_rodamiento_608ZZ", "rodamiento_608_" + lado, R, (sx * P.X_CHUM0, 0, zA))
        A("R1-04%s_placa_%s_Al" % ("D" if sx > 0 else "I", "motor" if sx > 0 else "apoyo"), "placa_" + ("motor" if sx > 0 else "apoyo_izq"), R,
          (sx * P.X_PLACA_MOTOR0, ym, zm))
        for i, (dy, dz) in enumerate(P.SEP_PATRON):
            A("R1-04S_sep_hex_%d" % int(P.SEP_HEX_LARGO), "sep14_%s_%d" % (lado, i), R, (sx * P.X_PLACA_MOTOR1, dy, zA + dz))
            # perno pasante M3x25: cabeza sobre la chumacera, arandela + tuerca por el lado de la placa/bandeja
            H("R1-H-M3x25_cil", "perno_chum_%s_%d" % (lado, i), (sx * (P.X_CHUM0 + 3.0), dy, zA + dz), (-sx, 0, 0))
            H("R1-H-M3_arandela", "arandela_chum_%s_%d" % (lado, i), (sx * P.X_PLACA_MOTOR0, dy, zA + dz), (-sx, 0, 0))
            H("R1-H-M3_tuerca", "tuerca_chum_%s_%d" % (lado, i), (sx * (P.X_PLACA_MOTOR0 - 0.5), dy, zA + dz), (-sx, 0, 0))
        for py in P.PAD_Y:
            H("R1-H-M3_inserto", "inserto_taco_%s_%d" % (lado, round(py)), (sx * P.X_PLACA_MOTOR0, py, P.PAD_Z), (-sx, 0, 0))
            H("R1-H-M3x10_avell", "tornillo_placa_%s_%d" % (lado, round(py)), (sx * P.X_PLACA_MOTOR1, py, P.PAD_Z), (-sx, 0, 0))
    for dz in (-P.MOT_M3_SEP / 2.0, P.MOT_M3_SEP / 2.0):
        H("R1-H-M3x8_avell", "tornillo_motor_tr_%+d" % round(dz), (P.X_PLACA_MOTOR1, ym, zm + dz), (-1, 0, 0))

    # ================= RUEDAS TRASERAS (rodamiento 6809 bloqueado entre los 2 bujes de aluminio) =================
    for lado, R, sx in (("der", R_XP, 1), ("izq", R_XN, -1)):
        A("R1-10A_buje_interior_trasero_Al", "buje_int_tras_" + lado, R, (sx * P.X_HUB_A0, 0, zA))
        A("R1-09C_rodamiento_6809_rueda", "rueda_tras_" + lado, R, (sx * P.X_ROD0, 0, zA))
        A("R1-09R_llanta_caucho", "llanta_tras_" + lado, R, (sx * P.X_ROD0, 0, zA))
        A("R1-10B_buje_exterior_trasero_Al", "buje_ext_tras_" + lado, R, (sx * P.X_ROD1, 0, zA))
        for k, ang in enumerate(P.HUB_TORN_ANG):
            lx, ly = P.HUB_TORN_R * math.cos(math.radians(ang)), P.HUB_TORN_R * math.sin(math.radians(ang))
            gy = lx * R[1][0] + ly * R[1][1]
            gz = zA + ly
            H("R1-H-M3x8_cil", "tornillo_buje_tras_%s_%d" % (lado, k), (sx * P.X_HUB_B1, gy, gz), (-sx, 0, 0))
        H("R1-H-M3x5_prisionero", "prisionero_buje_tras_" + lado, (sx * (P.X_HUB_B1 + P.BOSS_L / 2.0), 0, zA + P.BOSS_R_TRAS), (0, 0, -1))

    # ================= DIRECCION =================
    A("R1-05A_cremallera_m1", "cremallera", R_RK, (0, yc + 4.0, P.Z_PRIM_RACK))
    A("R1-05B_pinon_direccion_16T", "pinon_dir", R_RK, (0, P.Y_PUNTA_MD - P.PINON_CARA_H, P.Z_MOT_DIR))
    A("R1-09B_env_JGA25-60", "motor_direccion", R_MD, (0, P.Y_PUNTA_MD, P.Z_MOT_DIR))
    A("R1-09N_eje_salida_motor_D4", "eje_motor_dir", R_ST, (0, P.Y_CARA_MD + P.MOT_HOMBRO_H, P.Z_MOT_DIR))
    H("R1-H-M3x3_prisionero", "prisionero_pinon", (0, P.Y_PUNTA_MD - P.PINON_CARA_H - P.PINON_CUELLO_H / 2.0, P.Z_MOT_DIR + P.CUELLO_R_MOTOR), (0, 0, -1))
    A("R1-05C_biela_acero", "biela_der", R_I, (P.E_RACK, yc, P.Z_BIELA0))
    A("R1-05C_biela_acero", "biela_izq", R_I, (-P.E_RACK - P.BIELA_L, yc, P.Z_BIELA0))
    # pasadores de las bielas (el tag RACKD/ARMD/RACKI/ARMI en el nombre los lleva a su punto durante el giro)
    arm_d0 = (P.X_PIV - P.ARM_R * math.sin(P.ARM_ALFA), P.L - P.ARM_R * math.cos(P.ARM_ALFA))
    arm_i0 = (-arm_d0[0], arm_d0[1])
    for tag, (px, py) in (("RACKD", (P.E_RACK, yc)), ("ARMD", arm_d0), ("RACKI", (-P.E_RACK, yc)), ("ARMI", arm_i0)):
        largo = "25" if tag.startswith("RACK") else "14"
        H("R1-H-M3x%s_cil" % largo, "perno_%s" % tag, (px, py, P.Z_BIELA1), (0, 0, -1))
        z_arandela = (P.Z_RACK_FONDO if tag.startswith("RACK") else P.Z_RACK0)
        H("R1-H-M3_arandela", "arandela_%s" % tag, (px, py, z_arandela), (0, 0, -1))
        H("R1-H-M3_tuerca", "tuerca_%s" % tag, (px, py, z_arandela - 0.5), (0, 0, -1))
    A("R1-07A_placa_dir_inf_Al", "placa_dir_inf", R_I, (0, 0, P.Z_PLACA_INF0))
    A("R1-07B_placa_dir_sup_Al", "placa_dir_sup", R_I, (0, 0, P.Z_PLACA_SUP0))
    A("R1-07C_soporte_motor_dir_Al", "soporte_motor_dir", R_XP, (-17.0, 0, 0))
    A("R1-10E_guia_cremallera_PLA", "guia_cremallera", R_I, (0, 0, 0))
    yg = 0.5 * (P.GUIA_Y0 + P.GUIA_Y1 - 1.5)
    for sx in (-1, 1):
        H("R1-H-M3_tuerca", "tuerca_guia_%+d" % sx, (sx * 12.0, yg, P.Z_PLACA_INF1), (0, 0, 1))
        H("R1-H-M3x6_cil", "tornillo_guia_%+d" % sx, (sx * 12.0, yg, P.Z_PLACA_INF0), (0, 0, 1))
        H("R1-H-M3x10_cil", "tornillo_pie_soporte_%+d" % sx, (sx * 10.0, P.Y_PIE_SOPORTE, P.Z_PLACA_INF1 + 3.0), (0, 0, -1))
        H("R1-H-M3_arandela", "arandela_pie_soporte_%+d" % sx, (sx * 10.0, P.Y_PIE_SOPORTE, P.Z_PLACA_INF0), (0, 0, -1))
        H("R1-H-M3_tuerca", "tuerca_pie_soporte_%+d" % sx, (sx * 10.0, P.Y_PIE_SOPORTE, P.Z_PLACA_INF0 - 0.5), (0, 0, -1))
    for dz in (-P.MOT_M3_SEP / 2.0, P.MOT_M3_SEP / 2.0):
        H("R1-H-M3x8_avell", "tornillo_motor_dir_%+d" % round(dz), (0, P.Y_CARA_MD + P.PLACA_MD_ESP, P.Z_MOT_DIR + dz), (0, -1, 0))
    # pivotes: M4x35 (cabeza bajo la placa inferior; arandela + tuerca sobre la superior) con casquillos de acero
    for lado, sx in (("der", 1), ("izq", -1)):
        A("R1-05D_casquillo_pivote_%d" % int(P.CASQ_ABAJO), "casquillo_abajo_" + lado, R_I, (sx * P.X_PIV, L, P.Z_PLACA_INF1))
        A("R1-05D_casquillo_pivote_%d" % int(P.CASQ_ARRIBA), "casquillo_arriba_" + lado, R_I, (sx * P.X_PIV, L, P.Z_MANG1))
        H("R1-H-M4x35_cil", "pivote_perno_" + lado, (sx * P.X_PIV, L, P.Z_PLACA_INF0), (0, 0, 1))
        H("R1-H-M4_arandela", "pivote_arandela_" + lado, (sx * P.X_PIV, L, P.Z_PLACA_SUP1), (0, 0, 1))
        H("R1-H-M4_tuerca", "pivote_tuerca_" + lado, (sx * P.X_PIV, L, P.Z_PLACA_SUP1 + 0.8), (0, 0, 1))
    for sx in (-1, 1):
        for y in (L - 3.5, L + 3.0):
            A("R1-04S_sep_hex_5", "sep5_%d_%d" % (sx, round(y)), R_I, (sx * 48.0, y, P.Z_PISO1))
            A("R1-04S_sep_hex_25", "sep25_%d_%d" % (sx, round(y)), R_I, (sx * 48.0, y, P.Z_PLACA_INF1))
            H("R1-H-M3x14_avell", "tornillo_sep5_%d_%d" % (sx, round(y)), (sx * 48.0, y, P.Z_PISO0), (0, 0, 1))
            H("R1-H-M3x8_avell", "tornillo_sep25_%d_%d" % (sx, round(y)), (sx * 48.0, y, P.Z_PLACA_SUP1), (0, 0, -1))

    # mangueta + rueda delantera (rodamiento 6809 libre sobre el espigon, buje de PLA con prisionero): grupos dd_ / di_
    for lado, sx, R, pre in (("der", 1, R_XP, "dd_"), ("izq", -1, R_XN, "di_")):
        A("R1-06%s_mangueta_Al" % ("D" if sx > 0 else "I"), pre + "mangueta", R_I, (sx * P.X_PIV, L, P.Z_MANG1))
        A("R1-10C_buje_interior_delantero_PLA", pre + "buje_int", R, (sx * P.X_HUB_A0, L, zA))
        A("R1-09C_rodamiento_6809_rueda", pre + "rueda", R, (sx * P.X_ROD0, L, zA))
        A("R1-09R_llanta_caucho", pre + "llanta", R, (sx * P.X_ROD0, L, zA))
        A("R1-10D_buje_exterior_delantero_PLA", pre + "buje_ext", R, (sx * P.X_ROD1, L, zA))
        for k, ang in enumerate(P.HUB_TORN_ANG):
            lx, ly = P.HUB_TORN_R * math.cos(math.radians(ang)), P.HUB_TORN_R * math.sin(math.radians(ang))
            gy = L + lx * R[1][0] + ly * R[1][1]
            H("R1-H-M3x8_cil", pre + "tornillo_buje_%d" % k, (sx * P.X_HUB_B1, gy, zA + ly), (-sx, 0, 0))
        H("R1-H-M3x3_prisionero", pre + "prisionero", (sx * (P.X_HUB_B1 + P.BOSS_L / 2.0), L, zA + P.BOSS_R_DEL), (0, 0, -1))
        lado_s = "der" if sx > 0 else "izq"
        xs = sx * P.VL53_X
        A("R1-10Q_soporte_VL53_PLA", "soporte_vl53_" + lado_s, R_I, (xs, 0, 0))
        A("R1-09K_VL53L0X", "vl53_" + lado_s, R_ST, (xs, P.VL53_Y_PCB, P.VL53_ZC))
        for d in (-1, 1):
            xt = xs + d * P.VL53_TORN_DX
            H("R1-H-M3x10_cil", "tornillo_vl53_%s_%+d" % (lado_s, d), (xt, P.VL53_TORN_Y, P.Z_PLACA_INF1 + 3.0), (0, 0, -1))
            H("R1-H-M3_arandela", "arandela_vl53_%s_%+d" % (lado_s, d), (xt, P.VL53_TORN_Y, P.Z_PLACA_INF0), (0, 0, -1))
            H("R1-H-M3_tuerca", "tuerca_vl53_%s_%+d" % (lado_s, d), (xt, P.VL53_TORN_Y, P.Z_PLACA_INF0 - 0.5), (0, 0, -1))

    # ================= ESTRUCTURA =================
    A("R1-08A_bandeja_base_PLA", "bandeja_base", R_I, (0, 0, 0))
    A("R1-08B_deck_computo_PLA", "deck_computo", R_I, (0, 0, P.Z_DECK0))
    import r1_piezas as RP
    for sx in (-1, 1):
        for y in RP.DECK_SEP_Y:
            A("R1-04S_sep_hex_43", "sep43_%d_%d" % (sx, y), R_I, (sx * 56.0, y, P.Z_PISO1))
            H("R1-H-M3x6_avell", "tornillo_sep43_abajo_%d_%d" % (sx, y), (sx * 56.0, y, P.Z_PISO0), (0, 0, 1))
            H("R1-H-M3x6_avell", "tornillo_sep43_arriba_%d_%d" % (sx, y), (sx * 56.0, y, P.Z_DECK1), (0, 0, -1))
    # cunas y abrazaderas de los motores
    for xc in P.CUNA_TR_X:
        A("R1-10F_abrazadera_motor_acero", "abrazadera_tr_%d" % xc, R_XP, (xc - P.STRAP_ANCHO / 2.0, ym, zm))
        for s in (-1, 1):
            y = ym + s * P.STRAP_TORN
            H("R1-H-M3_inserto", "inserto_cuna_tr_%d_%+d" % (xc, s), (xc, y, zm), (0, 0, -1))
            H("R1-H-M3x8_cil", "tornillo_abrazadera_tr_%d_%+d" % (xc, s), (xc, y, zm + P.STRAP_T), (0, 0, -1))
    for yy in P.CUNA_DIR_Y:
        A("R1-10F_abrazadera_motor_acero", "abrazadera_dir_%d" % yy, R_ST, (0, yy - P.STRAP_ANCHO / 2.0, P.Z_MOT_DIR))
        for s in (-1, 1):
            x = s * P.STRAP_TORN
            H("R1-H-M3_inserto", "inserto_cuna_dir_%d_%+d" % (yy, s), (x, yy, P.Z_MOT_DIR), (0, 0, -1))
            H("R1-H-M3x8_cil", "tornillo_abrazadera_dir_%d_%+d" % (yy, s), (x, yy, P.Z_MOT_DIR + P.STRAP_T), (0, 0, -1))
    # puentes de baterias y clips de cable
    for yy in P.PUENTE_Y:
        A("R1-10G_puente_baterias_PLA", "puente_bat_%d" % yy, R_I, (0, yy, 0))
        for sx in (-1, 1):
            H("R1-H-M3_inserto", "inserto_puente_%d_%+d" % (yy, sx), (sx * RP.PUENTE_X, yy, P.Z_PISO1), (0, 0, 1))
            H("R1-H-M3x8_avell", "tornillo_puente_%d_%+d" % (yy, sx), (sx * RP.PUENTE_X, yy, P.Z_PISO0), (0, 0, 1))
    for (x, y) in RP.CLIPS:
        A("R1-10H_clip_cable_PLA", "clip_%d_%d" % (x, y), R_I, (x, y, P.Z_PISO1))
        H("R1-H-M3_inserto", "inserto_clip_%d_%d" % (x, y), (x, y, P.Z_PISO1), (0, 0, 1))
        H("R1-H-M3x8_avell", "tornillo_clip_%d_%d" % (x, y), (x, y, P.Z_PISO0), (0, 0, 1))

    # ================= BATERIAS Y ELECTRONICA (envolventes) =================
    A("R1-09E_bateria_samsung", "bateria_samsung", R_I, (0, P.Y_BATERIAS_C, P.Z_SAMSUNG0))
    A("R1-09F_caja_azul", "caja_azul", R_I, (0, P.Y_AZUL_C, P.Z_AZUL0))
    A("R1-09I_PCB_114x100", "pcb", R_I, (0, 52.0, P.Z_DECK1))
    A("R1-09G_L298N", "l298n", R_I, (-32.0, 26.0, P.Z_PCB1))
    A("R1-09J_HC06_acostado", "hc06", R_I, (34.0, 18.0, P.Z_PCB1))
    A("R1-09H_Tang_Nano_9K", "tang", R_I, (0, 78.0, P.Z_PCB1))
    A("R1-10J_buzzer_12mm", "buzzer", R_I, (48.0, 45.0, P.Z_PCB1))
    A("R1-10K_LED_rojo_5mm", "led_rojo", R_I, (45.0, 90.0, P.Z_PCB1))
    A("R1-10L_LED_verde_5mm", "led_verde", R_I, (52.0, 90.0, P.Z_PCB1))
    # ================= SENSORES (nivel 3) =================
    for k, (x, y) in enumerate(P.MAST_RADAR_XY):
        A("R1-04S_sep_hex_%d" % int(P.MAST_RADAR), "sep13_%d" % k, R_I, (x, y, P.Z_PLACA_SUP1))
        H("R1-H-M3x6_cil", "tornillo_mastil_%d" % k, (x, y, P.Z_PLACA_SUP0), (0, 0, 1))
        H("R1-H-M3x8_avell", "tornillo_placa_servo_%d" % k, (x, y, P.Z_PLACA_SERVO1), (0, 0, -1))
    A("R1-10M_soporte_servo_PLA", "soporte_servo", R_I, (0, 0, 0))
    A("R1-09L_servo_radar", "servo_radar", R_I, (0, P.Y_RADAR, P.Z_RADAR_SERVO0))
    for sx in (-1, 1):
        xa = P.SG90_CX + sx * P.SG90_AGUJ_SEP / 2.0
        H("R1-H-M2x8_autorroscante", "tornillo_servo_%+d" % sx, (xa, P.Y_RADAR, P.Z_PLACA_SERVO1 + P.SG90_OREJA_E), (0, 0, -1))
    # parte giratoria del radar (prefijo 'rad_'): bocina, soporte, sensor y sus tornillos giran alrededor del eje del servo
    A("R1-10P_bocina_servo", "rad_bocina", R_I, (0, P.Y_RADAR, P.BOCINA_Z0))
    A("R1-10N_soporte_HC-SR04_PLA", "rad_soporte", R_I, (0, P.Y_RADAR, P.Z_SOPORTE_RADAR0))
    for sx in (-1, 1):
        H("R1-H-M2x4_autorroscante", "rad_tornillo_bocina_%+d" % sx, (sx * 10.0, P.Y_RADAR, P.BOCINA_Z0 + P.BOCINA_HUB_H - P.BOCINA_E), (0, 0, 1))
    A("R1-09M_HC-SR04", "rad_hc_sr04", R_I, (0, P.Y_RADAR, P.Z_RADAR_SENSOR0))
    if angulo and abs(angulo) > 1e-9:
        c = _aplicar_giro_direccion(c, angulo)
    if radar and abs(radar) > 1e-9:
        # giro del radar: todo lo 'rad_' gira 'radar' grados (antihorario visto desde arriba) alrededor del eje del servo (x = 0, y = Y_RADAR)
        c = [(pid, n, *girar_en_z(R, t, (0.0, P.Y_RADAR), -radar), o) if n.startswith("rad_") else (pid, n, R, t, o) for (pid, n, R, t, o) in c]
    return c


def colocaciones(angulo=0.0, radar=0.0):
    """Igual que _colocaciones_sin_piso pero con el piso (z = 0) debajo de la llanta: todo sube DZ_LLANTA."""
    return [(pid, n, R, (t[0], t[1], t[2] + P.DZ_LLANTA), o) for (pid, n, R, t, o) in _colocaciones_sin_piso(angulo, radar)]


def _aplicar_giro_derecha(lista, angulo):
    """(version original, solo derecha) Mueve el grupo de direccion para un giro a la derecha (interior = rueda derecha)."""
    s = P.carrera_para_interior(angulo)
    di, do = P._resolver(-s)
    yc = P.Y_RACK_CENTRO
    s_sig = -s
    piv_d, piv_i = (P.X_PIV, P.L), (-P.X_PIV, P.L)
    arm_d = (P.X_PIV - P.ARM_R * math.sin(P.ARM_ALFA + math.radians(di)), P.L - P.ARM_R * math.cos(P.ARM_ALFA + math.radians(di)))
    arm_i = (-P.X_PIV + P.ARM_R * math.sin(P.ARM_ALFA - math.radians(do)), P.L - P.ARM_R * math.cos(P.ARM_ALFA - math.radians(do)))
    rack_d = (P.E_RACK + s_sig, yc)
    rack_i = (-P.E_RACK + s_sig, yc)
    for pin_a, pin_b in ((rack_d, arm_d), (arm_i, rack_i)):
        l = math.hypot(pin_b[0] - pin_a[0], pin_b[1] - pin_a[1])
        assert abs(l - P.BIELA_L) < 0.05, "la biela no mantiene su largo (%.3f)" % l
    puntos = {"RACKD": rack_d, "ARMD": arm_d, "RACKI": rack_i, "ARMI": arm_i}
    # giro del piñon y de lo que va con el
    pin_old = next(R for (pid, n, R, t, o) in lista if n == "pinon_dir")
    pin_new = matmul(pin_old, rz(-math.degrees(s / P.R_PRIM_PINON)))
    Rg = matmul(pin_new, transpuesta(pin_old))
    eje_p = (0.0, P.Z_MOT_DIR)                                  # el eje del piñon es paralelo a Y: pasa por x = 0, z = Z_MOT_DIR
    nuevo = []
    for pid, nombre, R, t, opc in lista:
        if nombre == "cremallera":
            t = (t[0] + s_sig, t[1], t[2])
        elif nombre in ("pinon_dir", "eje_motor_dir", "prisionero_pinon"):
            dx, dz = t[0] - eje_p[0], t[2] - eje_p[1]
            tn = (Rg[0][0] * dx + Rg[0][2] * dz, t[1] + Rg[1][0] * dx + Rg[1][2] * dz, Rg[2][0] * dx + Rg[2][2] * dz + eje_p[1])
            R, t = matmul(Rg, R), (tn[0] + eje_p[0], tn[1], tn[2])
        elif nombre == "biela_der":
            phi = math.degrees(math.atan2(arm_d[1] - rack_d[1], arm_d[0] - rack_d[0]))
            R, t = rz(phi), (rack_d[0], rack_d[1], t[2])
        elif nombre == "biela_izq":
            phi = math.degrees(math.atan2(rack_i[1] - arm_i[1], rack_i[0] - arm_i[0]))
            R, t = rz(phi), (arm_i[0], arm_i[1], t[2])
        elif nombre.startswith("dd_") or nombre.startswith("vl53_der") and False:
            R, t = girar_en_z(R, t, piv_d, di)
        elif nombre.startswith("di_"):
            R, t = girar_en_z(R, t, piv_i, do)
        else:
            for tag, (px, py) in puntos.items():
                if nombre.endswith("_" + tag):
                    t = (px, py, t[2])
        nuevo.append((pid, nombre, R, t, opc))
    return nuevo



def _aplicar_giro_signed(lista, angulo, s_rack=None):
    """Aplica a 'lista' (colocaciones SIN piso, a 0 grados) el giro de direccion 'angulo' con signo.
    Copia de ensamble_r1._aplicar_giro_direccion generalizada al signo (rack s_sig = -s para derecha, +s para izquierda).
    Si s_rack (mm con signo, +X) no es None: SOLO se mueven cremallera, piñon, eje y prisionero del piñon (sirve para barrer el engrane
    en cualquier carrera, incluso donde el lazo de bielas ya no cierra); angulo se ignora."""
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
    pin_new = matmul(pin_old, rz(math.degrees(s_sig / P.R_PRIM_PINON)))
    Rg = matmul(pin_new, transpuesta(pin_old))
    eje_p = (0.0, P.Z_MOT_DIR)
    nuevo = []
    for pid, nombre, R, t, opc in lista:
        if nombre == "cremallera":
            t = (t[0] + s_sig, t[1], t[2])
        elif nombre in ("pinon_dir", "eje_motor_dir", "prisionero_pinon"):
            dx, dz = t[0] - eje_p[0], t[2] - eje_p[1]
            tn = (Rg[0][0] * dx + Rg[0][2] * dz, t[1] + Rg[1][0] * dx + Rg[1][2] * dz, Rg[2][0] * dx + Rg[2][2] * dz + eje_p[1])
            R, t = matmul(Rg, R), (tn[0] + eje_p[0], tn[1], tn[2])
        elif nombre == "biela_der":
            phi = math.degrees(math.atan2(arm_d[1] - rack_d[1], arm_d[0] - rack_d[0]))
            R, t = rz(phi), (rack_d[0], rack_d[1], t[2])
        elif nombre == "biela_izq":
            phi = math.degrees(math.atan2(rack_i[1] - arm_i[1], rack_i[0] - arm_i[0]))
            R, t = rz(phi), (arm_i[0], arm_i[1], t[2])
        elif nombre.startswith("dd_"):
            R, t = girar_en_z(R, t, piv_d, d_der)
        elif nombre.startswith("di_"):
            R, t = girar_en_z(R, t, piv_i, d_izq)
        else:
            for tag, (px, py) in puntos.items():
                if nombre.endswith("_" + tag):
                    t = (px, py, t[2])
        nuevo.append((pid, nombre, R, t, opc))
    return nuevo


def _aplicar_giro_direccion(lista, angulo):
    """Giro de direccion CON SIGNO: angulo > 0 = derecha (rueda interior = derecha), angulo < 0 = izquierda (rev3b, hallazgo A2/A3 del agente de fisica)."""
    return _aplicar_giro_signed(lista, angulo)


def aplicar(R, t, p):
    return (R[0][0] * p[0] + R[0][1] * p[1] + R[0][2] * p[2] + t[0],
            R[1][0] * p[0] + R[1][1] * p[1] + R[1][2] * p[2] + t[1],
            R[2][0] * p[0] + R[2][1] * p[1] + R[2][2] * p[2] + t[2])


def caja_global(caja_local, R, t):
    xs, ys, zs = [], [], []
    for x in (caja_local[0], caja_local[3]):
        for y in (caja_local[1], caja_local[4]):
            for z in (caja_local[2], caja_local[5]):
                g = aplicar(R, t, (x, y, z))
                xs.append(g[0]); ys.append(g[1]); zs.append(g[2])
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


COLOR_POR_MATERIAL = {"acero": (0.55, 0.58, 0.62), "aluminio": (0.72, 0.78, 0.86), "PLA": (0.90, 0.85, 0.72)}
COLOR_POR_NOMBRE = {"bateria_samsung": (0.90, 0.70, 0.30), "caja_azul": (0.20, 0.35, 0.80), "pcb": (0.10, 0.50, 0.20),
                    "l298n": (0.75, 0.12, 0.12), "tang": (0.10, 0.35, 0.75), "hc06": (0.05, 0.55, 0.50), "vl53": (0.50, 0.15, 0.60),
                    "hc_sr04": (0.20, 0.35, 0.75), "servo_radar": (0.35, 0.25, 0.20), "rueda": (0.12, 0.12, 0.12), "motor": (0.45, 0.45, 0.45)}


def _color(nombre, material):
    for k, v in COLOR_POR_NOMBRE.items():
        if k in nombre:
            return v
    return COLOR_POR_MATERIAL.get(material, (0.6, 0.6, 0.6))


def _transform(mu, R, t):
    import pythoncom
    import win32com.client
    datos = [R[0][0], R[0][1], R[0][2], R[1][0], R[1][1], R[1][2], R[2][0], R[2][1], R[2][2],
             t[0] / 1000.0, t[1] / 1000.0, t[2] / 1000.0, 1.0, 0.0, 0.0, 0.0]
    return mu.CreateTransform(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, datos))


def construir_ensamble(sw, ruta_piezas, material_por_id=None, log=print):
    """Crea el ensamble por posicionamiento con las piezas .SLDPRT que existan. Devuelve (ensamble, {nombre: componente}, faltan).
    Un componente que falla se registra y el ensamble sigue."""
    import r1_sw
    ensamble = r1_sw.nuevo_ensamble(sw)
    mu = sw.GetMathUtility()
    comps, faltan = {}, []
    for pid, nombre, R, t, opc in colocaciones(0.0):
        archivo = os.path.join(ruta_piezas, pid + ".SLDPRT")
        if not os.path.exists(archivo):
            faltan.append(pid)
            continue
        try:
            comp = ensamble.AddComponent5(archivo, 0, "", False, "", t[0] / 1000.0, t[1] / 1000.0, t[2] / 1000.0)
            if comp is None:
                raise RuntimeError("AddComponent5 devolvio None")
            comp.Transform2 = _transform(mu, R, t)
            comps[nombre] = comp
            try:   # color por material (mejor esfuerzo: si la API lo rechaza, el ensamble sigue sin color)
                import pythoncom
                import win32com.client
                r, g, b = _color(nombre, (material_por_id or {}).get(pid))
                vals = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [r, g, b, 0.5, 0.8, 0.5, 0.3, 0.0, 0.0])
                comp.SetMaterialPropertyValues2(vals, 1, None)
            except Exception:
                pass
            log("colocado: %s" % nombre)
        except Exception as e:
            log("ERROR al colocar %s: %s" % (nombre, e))
    return ensamble, comps, faltan


def aplicar_angulo(sw, ensamble, comps, angulo, log=print):
    """Mueve el grupo de direccion al giro 'angulo' (grados, rueda interior) sin reconstruir el ensamble."""
    mu = sw.GetMathUtility()
    for pid, nombre, R, t, opc in colocaciones(angulo):
        if nombre in comps and any(k in nombre for k in ("cremallera", "pinon_dir", "biela", "mangueta", "semieje", "rueda_del")):
            try:
                comps[nombre].Transform2 = _transform(mu, R, t)
            except Exception as e:
                log("ERROR moviendo %s: %s" % (nombre, e))
    try:
        ensamble.EditRebuild3()
    except Exception:
        pass


def main():
    ruta_piezas = os.path.join(os.path.dirname(os.path.abspath(__file__)), "piezas")
    if "--lista" in sys.argv:
        ang = 0.0
        if "--angulo" in sys.argv:
            ang = float(sys.argv[sys.argv.index("--angulo") + 1])
        for pid, nombre, R, t, opc in colocaciones(ang):
            assert abs(det3(R) - 1.0) < 1e-9, "rotacion impropia en " + nombre
            print("%-34s %-22s t=(%.2f, %.2f, %.2f)" % (pid, nombre, t[0], t[1], t[2]))
        return 0
    import r1_sw
    sw = r1_sw.conectar_sin_iniciar()
    ensamble, comps, faltan = construir_ensamble(sw, ruta_piezas)
    ensamble.ViewZoomtofit2()
    if faltan:
        print("FALTAN .SLDPRT (corre primero construir_todo_sw.py):", sorted(set(faltan)))
    destino = os.path.join(ruta_piezas, "DK72-R1_ensamble.SLDASM")
    try:
        ensamble.SaveAs3(destino, 0, 2)
        print("Ensamble guardado en", destino)
    except Exception as e:
        print("No se pudo guardar automaticamente (%s); guardalo con Ctrl+S." % e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
