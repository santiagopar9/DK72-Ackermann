# -*- coding: utf-8 -*-
"""
ensamble_r1.py - Ensamble del DK72-R1 POR POSICIONAMIENTO (sin mates): cada pieza se inserta como componente y se le
asigna su transformacion (rotacion + traslacion) calculada aqui en Python, en el sistema global del carro
(origen = centro del eje trasero al piso, +X derecha, +Y frente, +Z arriba).

Por que sin mates: los mates por pywin32 son fragiles y no se pueden probar sin SolidWorks abierto. Las posiciones
salen de r1_params.py (una sola fuente de verdad) y el verificador de Python (verificar_r1.py) ya revisa en seco
las pilas axiales, las cajas y el barrido de las ruedas con estas mismas transformaciones.

Uso:   python ensamble_r1.py                        (SolidWorks YA abierto; los .SLDPRT de piezas/ ya generados)
       python ensamble_r1.py --lista [--angulo 35]  (solo imprime las colocaciones; no necesita SolidWorks)
"""
import math
import os
import sys
import r1_params as P

# Rotaciones propias (det = +1). global = R * local + t
R_I = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
R_XP = ((0, 0, 1), (1, 0, 0), (0, 1, 0))          # local z -> +X ; x -> +Y ; y -> +Z   (lado derecho)
R_XN = ((0, 0, -1), (-1, 0, 0), (0, 1, 0))        # local z -> -X ; x -> -Y ; y -> +Z   (lado izquierdo)
R_MT = ((-1, 0, 0), (0, 1, 0), (0, 0, -1))        # local x -> -X (motor de traccion: punta del eje hacia +X)
R_MD = ((0, 0, -1), (0, 1, 0), (1, 0, 0))         # local x -> +Z (motor de direccion vertical: punta hacia abajo)


def det3(R):
    a, b, c = R
    return (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]))


def rz(deg_ccw):
    c, s_ = math.cos(math.radians(deg_ccw)), math.sin(math.radians(deg_ccw))
    return ((c, -s_, 0.0), (s_, c, 0.0), (0.0, 0.0, 1.0))


def matmul(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def girar_en_z(R, t, pivote, deg_horario):
    """Gira el cuerpo (R, t) deg_horario grados en sentido HORARIO (visto desde arriba) alrededor del eje vertical que pasa por 'pivote'."""
    G = rz(-deg_horario)
    d = (t[0] - pivote[0], t[1] - pivote[1])
    tn = (G[0][0] * d[0] + G[0][1] * d[1] + pivote[0], G[1][0] * d[0] + G[1][1] * d[1] + pivote[1], t[2])
    return matmul(G, R), tn


def colocaciones(angulo=0.0):
    """Lista de (id_pieza, nombre_instancia, R, t, opcional). 'angulo' = giro de la rueda INTERIOR en grados (giro a la derecha);
    0 = recto. Con angulo > 0 se mueven la cremallera, el piñon, las bielas, las manguetas, los semiejes y las ruedas delanteras."""
    c = []
    A = c.append
    zA = P.Z_EJE
    # ---------------- tren trasero (prioridad 1) ----------------
    A(("R1-01D_chumacera_Al", "chumacera_der", R_XP, (P.X_CHUM0, 0, zA), False))
    A(("R1-01I_chumacera_Al", "chumacera_izq", R_XN, (-P.X_CHUM0, 0, zA), False))
    A(("R1-01R_rodamiento_626ZZ", "rodamiento_der", R_XP, (P.X_CHUM0, 0, zA), False))
    A(("R1-01R_rodamiento_626ZZ", "rodamiento_izq", R_XN, (-P.X_CHUM0, 0, zA), False))
    A(("R1-02_eje_trasero", "eje_trasero", R_XP, (-P.EJE_X_FIN, 0, zA), False))
    A(("R1-03A_engrane_eje_16T", "engrane_eje", R_XP, (P.X_ENG0, 0, zA), False))
    A(("R1-03B_engrane_motor_16T", "engrane_motor", R_XP, (P.X_ENG0 + P.ENG_CARA_MOTOR, P.Y_MOTOR_TR, zA), False))
    A(("R1-04D_placa_motor_Al", "placa_motor", R_XP, (P.X_PLACA_MOTOR0, P.Y_MOTOR_TR, zA), False))
    A(("R1-04I_placa_apoyo_Al", "placa_apoyo_izq", R_XN, (-P.X_PLACA_MOTOR0, P.Y_MOTOR_TR, zA), False))
    A(("R1-09A_env_JGA25-130", "motor_traccion", R_MT, (P.X_PLACA_MOTOR0 + P.MOT_EJE_SALE, P.Y_MOTOR_TR, zA), False))
    for i, (dy, dz) in enumerate(P.SEP_PATRON):
        A(("R1-04S_sep_hex_10", "sep10_der_%d" % i, R_XP, (P.X_PLACA_MOTOR1, dy, zA + dz), False))
        A(("R1-04S_sep_hex_10", "sep10_izq_%d" % i, R_XN, (-P.X_PLACA_MOTOR1, dy, zA + dz), False))
    for lado, R, sx in (("der", R_XP, 1), ("izq", R_XN, -1)):
        A(("R1-09C_rueda_trasera_64x22", "rueda_tras_" + lado, R, (sx * P.X_RUEDA_INT, 0, zA), False))
    # ---------------- direccion ----------------
    yc = P.Y_RACK_CENTRO
    A(("R1-05A_cremallera_m1", "cremallera", R_I, (0, P.Y_PRIM_RACK, P.Z_RACK0), False))
    A(("R1-05B_pinon_direccion_16T", "pinon_dir", R_I, (0, P.Y_PIN_PINON, P.PINON_CARA_Z0 + P.PINON_CARA_H), False))
    A(("R1-05C_biela_acero", "biela_der", R_I, (P.E_RACK, yc, P.Z_BIELA0), False))
    A(("R1-05C_biela_acero", "biela_izq", R_I, (-P.E_RACK - P.BIELA_L, yc, P.Z_BIELA0), False))
    for lado, sx, R in (("der", 1, R_XP), ("izq", -1, R_XN)):
        A(("R1-05D_pivote_acero_D4", "pivote_" + lado, R_I, (sx * P.X_PIV, P.L, P.Z_PIVOTE0), False))
        A(("R1-06%s_mangueta_Al" % ("D" if sx > 0 else "I"), "mangueta_" + lado, R_I, (sx * P.X_PIV, P.L, P.Z_MANG1), False))
        A(("R1-05E_eje_rueda_del_D5", "semieje_del_" + lado, R, (sx * (P.X_PIV + 2.5), P.L, zA), False))
        A(("R1-09D_rueda_delantera_64x22", "rueda_del_" + lado, R, (sx * P.X_RUEDA_INT, P.L, zA), False))
    A(("R1-07A_placa_dir_inf_Al", "placa_dir_inf", R_I, (0, 0, P.Z_PLACA_INF0), False))
    A(("R1-07B_placa_dir_sup_Al", "placa_dir_sup", R_I, (0, 0, P.Z_PLACA_SUP0), False))
    A(("R1-09B_env_JGA25-60", "motor_direccion", R_MD, (0, P.Y_PIN_PINON, P.PINON_CARA_Z0), False))
    for sx in (-1, 1):
        for y in (153.0, 163.0):
            A(("R1-04S_sep_hex_5", "sep5_%d_%d" % (sx, y), R_I, (sx * 48.0, y, P.Z_PISO1), False))
            A(("R1-04S_sep_hex_25", "sep25_%d_%d" % (sx, y), R_I, (sx * 48.0, y, P.Z_PLACA_INF1), False))
    # ---------------- estructura ----------------
    A(("R1-08A_bandeja_base_PLA", "bandeja_base", R_I, (0, 0, P.Z_PISO0), False))
    A(("R1-08B_deck_computo_PLA", "deck_computo", R_I, (0, 0, P.Z_DECK0), False))
    for sx in (-1, 1):
        for y in (6.0, 42.0):
            A(("R1-04S_sep_hex_38", "sep38_%d_%d" % (sx, y), R_I, (sx * 56.0, y, P.Z_PISO1), False))
    # ---------------- baterias y electronica (envolventes) ----------------
    A(("R1-09E_bateria_samsung", "bateria_samsung", R_I, (0, P.Y_BATERIAS_C, P.Z_SAMSUNG0), False))
    A(("R1-09F_caja_azul", "caja_azul", R_I, (0, P.Y_BATERIAS_C, P.Z_AZUL0), False))
    A(("R1-09I_PCB_114x100", "pcb", R_I, (0, 52.0, P.Z_DECK1), False))
    A(("R1-09G_L298N", "l298n", R_I, (-32.0, 26.0, P.Z_PCB1), False))
    A(("R1-09J_HC06_acostado", "hc06", R_I, (34.0, 18.0, P.Z_PCB1), False))
    A(("R1-09H_Tang_Nano_9K", "tang", R_I, (0, 78.0, P.Z_PCB1), False))
    # ---------------- sensores (nivel 3): VL53L0X con inclinacion hacia afuera VL53_TILT; radar = parte base ----------------
    A(("R1-09K_VL53L0X", "vl53_izq", rz(P.VL53_TILT), (-P.VL53_X, P.VL53_Y, 26.0), False))
    A(("R1-09K_VL53L0X", "vl53_der", rz(-P.VL53_TILT), (P.VL53_X, P.VL53_Y, 26.0), False))
    A(("R1-04S_sep_hex_%d" % int(P.MAST_RADAR), "sep13_izq", R_I, (-8.0, 174.0, P.Z_PLACA_SUP1), False))
    A(("R1-04S_sep_hex_%d" % int(P.MAST_RADAR), "sep13_der", R_I, (8.0, 174.0, P.Z_PLACA_SUP1), False))
    A(("R1-09L_servo_radar", "servo_radar", R_I, (0, P.Y_RADAR, P.Z_RADAR_SERVO0), False))
    A(("R1-09M_HC-SR04", "hc_sr04", R_I, (0, P.Y_RADAR, P.Z_RADAR_SENSOR0), False))
    if angulo and abs(angulo) > 1e-9:
        c = _aplicar_giro_direccion(c, angulo)
    return c


def _aplicar_giro_direccion(lista, angulo):
    """Reemplaza las transformaciones del grupo de direccion para un giro a la derecha (interior = rueda derecha)."""
    s = P.carrera_para_interior(angulo)                 # carrera positiva
    di, do = P._resolver(-s)                            # grados de la rueda derecha (interior) e izquierda (exterior)
    yc = P.Y_RACK_CENTRO
    s_sig = -s                                          # la cremallera se mueve hacia -X en un giro a la derecha
    piv_d, piv_i = (P.X_PIV, P.L), (-P.X_PIV, P.L)
    arm_d = (P.X_PIV - P.ARM_R * math.sin(P.ARM_ALFA + math.radians(di)), P.L - P.ARM_R * math.cos(P.ARM_ALFA + math.radians(di)))
    arm_i = (-P.X_PIV + P.ARM_R * math.sin(P.ARM_ALFA - math.radians(do)), P.L - P.ARM_R * math.cos(P.ARM_ALFA - math.radians(do)))
    rack_d = (P.E_RACK + s_sig, yc)
    rack_i = (-P.E_RACK + s_sig, yc)
    for pin_a, pin_b in ((rack_d, arm_d), (arm_i, rack_i)):
        l = math.hypot(pin_b[0] - pin_a[0], pin_b[1] - pin_a[1])
        assert abs(l - P.BIELA_L) < 0.05, "la biela no mantiene su largo (%.3f)" % l
    nuevo = []
    for pid, nombre, R, t, opc in lista:
        if nombre == "cremallera":
            t = (t[0] + s_sig, t[1], t[2])
        elif nombre == "pinon_dir":
            R = matmul(rz(math.degrees(s / P.R_PRIM_PINON)), R)           # giro antihorario del piñon
        elif nombre == "biela_der":
            phi = math.degrees(math.atan2(arm_d[1] - rack_d[1], arm_d[0] - rack_d[0]))
            R, t = rz(phi), (rack_d[0], rack_d[1], t[2])
        elif nombre == "biela_izq":
            phi = math.degrees(math.atan2(rack_i[1] - arm_i[1], rack_i[0] - arm_i[0]))
            R, t = rz(phi), (arm_i[0], arm_i[1], t[2])
        elif nombre in ("mangueta_der", "semieje_del_der", "rueda_del_der"):
            R, t = girar_en_z(R, t, piv_d, di)
        elif nombre in ("mangueta_izq", "semieje_del_izq", "rueda_del_izq"):
            R, t = girar_en_z(R, t, piv_i, do)
        nuevo.append((pid, nombre, R, t, opc))
    return nuevo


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
