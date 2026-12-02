# -*- coding: utf-8 -*-
"""
s1_cinematica.py - AGENTE A, tarea 1: cinematica de la direccion MEDIDA en las colocaciones reales de ensamble_r1.
Salida: s1_cinematica_salida.txt (esta misma salida impresa). Solo lectura del CAD.

Rotulos: RV = medido en el CAD / calculado con parametros del CAD; I = interpretacion; S = supuesto; D = desconocido.
"""
import math
import sys
sys.path.insert(0, "/home/claude/cad_r3/informes/scripts_fisica")
from common import *   # noqa
import common as K

L, VIA, KP = P.L, P.VIA, P.K_PIV


def por_nombre(lista):
    return {n: (pid, R, t) for (pid, n, R, t, o) in lista}


def cot(x):
    return 1.0 / math.tan(math.radians(x))


def interseccion(p1, d1, p2, d2):
    """Interseccion de dos rectas 2D (punto + direccion). None si paralelas."""
    det = d1[0] * (-d2[1]) - d1[1] * (-d2[0])
    if abs(det) < 1e-12:
        return None
    bx, by = p2[0] - p1[0], p2[1] - p1[1]
    a = (bx * (-d2[1]) - by * (-d2[0])) / det
    return (p1[0] + a * d1[0], p1[1] + a * d1[1])


print("=" * 100)
print("1. VALIDACION de common.giro_signed contra ensamble_r1._aplicar_giro_direccion (giro a la derecha)")
mx = 0.0
for a in (5, 10, 20, 30, 35, 40):
    c_e = por_nombre(E.colocaciones(a))
    c_m = por_nombre(K.colocaciones_signed(a))
    d = 0.0
    for n in c_e:
        _, R1, t1 = c_e[n]
        _, R2, t2 = c_m[n]
        # hc06 se reemplaza en c_m (misma excepcion que ensamble_r1_cq): excluirlo de la comparacion
        if n == "hc06":
            continue
        d = max(d, max(abs(R1[i][j] - R2[i][j]) for i in range(3) for j in range(3)), max(abs(t1[i] - t2[i]) for i in range(3)))
    mx = max(mx, d)
    print("   angulo %2d: max |dR|,|dt| = %.2e" % (a, d))
print("   -> giro_signed reproduce a ensamble_r1 con error maximo %.2e [RV]" % mx)

print("=" * 100)
print("2. PARAMETROS DE LA RELACION PINON-CREMALLERA [RV, de r1_params]")
Rp = P.R_PRIM_PINON
print("   radio primitivo piñon = %.3f mm (m=%.1f, z=%d)  ->  %.5f mm de cremallera por grado de piñon  (= %.3f mm/rad)" % (Rp, P.MOD_DIR, P.PINON_DIR_Z, Rp * math.pi / 180.0, Rp))
paso = math.pi * P.MOD_DIR
zona = P.RACK_N_DIENTES * paso / 2.0
r_a = Rp + P.MOD_DIR
h_tip = 1.0 * P.MOD_DIR      # el diente de la cremallera sube m sobre la linea primitiva
x_contacto = math.sqrt(r_a ** 2 - (Rp - h_tip) ** 2)
print("   zona dentada de la cremallera = %d dientes x %.4f mm = %.2f mm  (x = +-%.2f desde el centro de la cremallera)" % (P.RACK_N_DIENTES, paso, 2 * zona, zona))
print("   semi-ancho de contacto piñon/cremallera (circulo de cabeza r=%.1f vs punta de diente a +%.1f): +-%.2f mm" % (r_a, h_tip, x_contacto))
print("   -> carrera maxima por DENTADO (el piñon aun engrana el ultimo diente) = +-%.2f mm  [RV, formula]" % (zona - x_contacto))
print("   carrera parametro CARRERA_MAX = %.1f mm; largo cremallera = %.0f mm" % (P.CARRERA_MAX, P.RACK_LARGO))

print("=" * 100)
print("3. CINEMATICA MEDIDA EN EL CAD (colocaciones reales), giro a la derecha (+) y a la izquierda (-)")
hdr = "%6s | %8s %8s | %8s %8s | %8s | %7s %7s | %9s %9s | %7s | %8s %8s"
print(hdr % ("cmd", "int_CAD", "ext_CAD", "int_form", "ext_form", "rack_mm", "pin_deg", "mm/deg", "ideal_K", "err_K", "err_VIA", "ICR_x", "ICR_y"))
filas = []
for a in (0, 5, 10, 15, 20, 25, 30, 35, 40, -5, -20, -40):
    col = por_nombre(K.colocaciones_signed(a))
    # --- angulos de cada rueda desde las transformaciones de las manguetas y de las ruedas
    yd = K.yaw_cw(col["dd_mangueta"][1])
    yi = K.yaw_cw(col["di_mangueta"][1])
    # guinada de la rueda desde la direccion de su eje (columna z local de R): derecha z->+X ; izquierda z->-X
    Rw = col["dd_rueda"][1]; yd_r = -math.degrees(math.atan2(Rw[1][2], Rw[0][2]))
    Rw = col["di_rueda"][1]; yi_r = -math.degrees(math.atan2(-Rw[1][2], -Rw[0][2]))
    assert abs(yd - yd_r) < 1e-6 and abs(yi - yi_r) < 1e-6
    # --- cremallera y piñon
    rack = col["cremallera"][2][0]
    Rpin0 = K.E._colocaciones_sin_piso(0.0)  # a 0 grados
    pin0 = next(R for (pid, n, R, t, o) in Rpin0 if n == "pinon_dir")
    pin1 = col["pinon_dir"][1]
    # giro del piñon alrededor de +Y: R1 = Rg R0, con Rg rotacion alrededor de Y. angulo = atan2 sobre el producto
    Rg = E.matmul(pin1, E.transpuesta(pin0))
    th = math.degrees(math.atan2(Rg[0][2], Rg[0][0]))      # rotacion alrededor de +Y: x' = x cos + z sin  -> Rg[0][2] = sin
    # --- interior / exterior
    if a >= 0:
        di, do = yd, yi     # giro a la derecha: interior = derecha
    else:
        di, do = -yi, -yd   # giro a la izquierda: interior = izquierda (angulos de signo contrario, mirados en magnitud)
    mag = abs(a)
    di_f, do_f = (P._resolver(-P.carrera_para_interior(mag)) if mag > 0 else (0.0, 0.0))
    if mag == 0:
        ideal, err, err2 = 0.0, 0.0, 0.0
        icr = (float('nan'), float('nan'))
    else:
        ideal = math.degrees(math.atan(1.0 / (cot(di) + KP / L)))
        err = do - ideal
        ideal2 = math.degrees(math.atan(1.0 / (cot(di) + VIA / L)))
        err2 = do - ideal2
        # eje de cada rueda: recta por el centro de la rueda con direccion = z local de la rueda (col 2 de R)
        pd, Rd, td = col["dd_rueda"][0], col["dd_rueda"][1], col["dd_rueda"][2]
        pi_, Ri, ti = col["di_rueda"][0], col["di_rueda"][1], col["di_rueda"][2]
        dirD = (Rd[0][2], Rd[1][2])
        dirI = (Ri[0][2], Ri[1][2])
        icr = interseccion((td[0], td[1]), dirD, (ti[0], ti[1]), dirI) or (float('nan'), float('nan'))
    filas.append((a, di, do, di_f, do_f, rack, th, ideal, err, err2, icr))
    print(hdr % ("%+d" % a, "%.3f" % di, "%.3f" % do, "%.3f" % abs(di_f), "%.3f" % abs(do_f), "%+.3f" % rack, "%+.2f" % th,
                 "%.4f" % (abs(rack) / abs(th) if abs(th) > 1e-9 else float('nan')), "%.3f" % ideal, "%+.3f" % err, "%+.3f" % err2, "%.1f" % icr[0], "%.2f" % icr[1]))
print("   int/ext_CAD = guinada medida de las manguetas (grados horarios; en giro a izquierda se reporta en magnitud y 'interior' = rueda izquierda).")
print("   ideal_K: cot(ext) - cot(int) = K_PIV/L  (K_PIV = distancia entre pivotes = %.0f mm).  err_K = ext_CAD - ideal.  err_VIA: usando VIA=%.0f (referencia)." % (KP, VIA))
print("   ICR_x/ICR_y: interseccion de los ejes de las dos ruedas delanteras (CAD). Ackermann perfecto => ICR_y = 0 (sobre el eje trasero).")

print("=" * 100)
print("4. SIGNOS / SENTIDO DE GIRO / CERO RECTO [RV]")
c0 = por_nombre(K.colocaciones_signed(0))
print("   0 grados: yaw manguetas der/izq = %.6f / %.6f ; yaw ruedas = %.6f / %.6f ; rack x = %.6f" % (
    K.yaw_cw(c0["dd_mangueta"][1]), K.yaw_cw(c0["di_mangueta"][1]), -math.degrees(math.atan2(c0["dd_rueda"][1][1][2], c0["dd_rueda"][1][0][2])), -math.degrees(math.atan2(-c0["di_rueda"][1][1][2], -c0["di_rueda"][1][0][2])), c0["cremallera"][2][0]))
cr = por_nombre(K.colocaciones_signed(+20))
cl = por_nombre(K.colocaciones_signed(-20))
print("   +20 (derecha): yaw der=%+.2f izq=%+.2f (ambas horarias, positivas), rack dx=%+.2f -> la cremallera va hacia -X" % (K.yaw_cw(cr["dd_mangueta"][1]), K.yaw_cw(cr["di_mangueta"][1]), cr["cremallera"][2][0]))
print("   -20 (izquierda): yaw der=%+.2f izq=%+.2f (ambas antihorarias, negativas), rack dx=%+.2f -> la cremallera va hacia +X" % (K.yaw_cw(cl["dd_mangueta"][1]), K.yaw_cw(cl["di_mangueta"][1]), cl["cremallera"][2][0]))
# direccion de avance de la rueda delantera derecha: eje y local de rueda?  (frente del carro = +Y). Vector avance = rotar (0,1) horario delta
for nombre, c in (("+20", cr), ("-20", cl)):
    d = K.yaw_cw(c["dd_mangueta"][1])
    print("   %s: vector de avance de la rueda derecha = (%.3f, %.3f)  (x>0 = gira a la derecha)" % (nombre, math.sin(math.radians(d)), math.cos(math.radians(d))))

print("=" * 100)
print("5. COINCIDENCIA DE LOS PASADORES DE LAS BIELAS (CAD) a cada angulo: distancia entre el extremo de la biela y su agujero [RV]")
print("   (rack: agujero en x = +-E_RACK de la cremallera; mangueta: agujero (px,py) = (-+ARM_R sin30, -ARM_R cos30) en su sistema local)")
yc = P.Y_RACK_CENTRO
px, py = -P.ARM_R * math.sin(P.ARM_ALFA), -P.ARM_R * math.cos(P.ARM_ALFA)
peor = 0.0
for a in (0, 10, 20, 30, 35, 40, -10, -20, -30, -40):
    col = por_nombre(K.colocaciones_signed(a))
    rk = col["cremallera"][2][0]
    # extremos de la biela derecha: local (0,0) -> rack ; local (BIELA_L,0) -> brazo
    _, Rb, tb = col["biela_der"]
    e_rack = K.apl(Rb, tb, (0, 0, 0))
    e_arm = K.apl(Rb, tb, (P.BIELA_L, 0, 0))
    _, Rm, tm = col["dd_mangueta"]
    agu_arm = K.apl(Rm, tm, (px, py, 0))
    agu_rack = (P.E_RACK + rk, yc)
    e1 = math.hypot(e_rack[0] - agu_rack[0], e_rack[1] - agu_rack[1])
    e2 = math.hypot(e_arm[0] - agu_arm[0], e_arm[1] - agu_arm[1])
    # biela izquierda: local (0,0) -> brazo ; local (BIELA_L,0) -> rack
    _, Rb, tb = col["biela_izq"]
    f_arm = K.apl(Rb, tb, (0, 0, 0))
    f_rack = K.apl(Rb, tb, (P.BIELA_L, 0, 0))
    _, Rm, tm = col["di_mangueta"]
    agu_arm_i = K.apl(Rm, tm, (-px, py, 0))
    agu_rack_i = (-P.E_RACK + rk, yc)
    e3 = math.hypot(f_rack[0] - agu_rack_i[0], f_rack[1] - agu_rack_i[1])
    e4 = math.hypot(f_arm[0] - agu_arm_i[0], f_arm[1] - agu_arm_i[1])
    peor = max(peor, e1, e2, e3, e4)
    print("   %+3d: der(rack %.3f, brazo %.3f)  izq(rack %.3f, brazo %.3f) mm ; largos biela der/izq = %.3f / %.3f" % (
        a, e1, e2, e3, e4, math.hypot(e_arm[0] - e_rack[0], e_arm[1] - e_rack[1]), math.hypot(f_rack[0] - f_arm[0], f_rack[1] - f_arm[1])))
print("   -> peor desajuste de pasadores = %.4f mm [RV]" % peor)

print("=" * 100)
print("6. PALANCA EFECTIVA DE LA BIELA (punto muerto) y alcance cinematico mas alla de 40 grados [RV, formula]")
print("   brazo = vector pivote->pasador; palanca = |brazo x u_biela| (torque en la mangueta por newton de biela); 'mu' = angulo de transmision.")
print("%5s %8s %8s %9s %9s %9s %9s" % ("int", "ext", "rack", "palanca_d", "palanca_i", "mu_d", "mu_i"))
dead = None
for ang in range(0, 41, 5):      # mas alla de 40 grados el solver P._resolver satura en 68.75 (cota del biseccion): usar s1b_toggle.py
    try:
        s = P.carrera_para_interior(ang)
        dd, di2 = P._resolver(-s)
    except Exception as ex:
        print("%5d  sin solucion (%s)" % (ang, ex))
        continue
    yc = P.Y_RACK_CENTRO
    # derecha (interior): brazo
    ad = (-P.ARM_R * math.sin(P.ARM_ALFA + math.radians(dd)), -P.ARM_R * math.cos(P.ARM_ALFA + math.radians(dd)))
    pin_d = (P.X_PIV + ad[0], ad[1])            # (y relativo a L, igual que yc - L ... se trabaja en coordenadas relativas con yr)
    rd = (P.E_RACK - s, -P.ARM_R * math.cos(P.ARM_ALFA))       # extremo en la cremallera (y relativo a L)
    u = (pin_d[0] - rd[0], pin_d[1] - rd[1]); n = math.hypot(*u); u = (u[0] / n, u[1] / n)
    pal_d = abs(ad[0] * u[1] - ad[1] * u[0])
    mu_d = math.degrees(math.asin(min(1.0, pal_d / P.ARM_R)))
    ai = (P.ARM_R * math.sin(P.ARM_ALFA - math.radians(di2)), -P.ARM_R * math.cos(P.ARM_ALFA - math.radians(di2)))
    pin_i = (-P.X_PIV + ai[0], ai[1])
    ri = (-P.E_RACK - s, -P.ARM_R * math.cos(P.ARM_ALFA))
    u = (pin_i[0] - ri[0], pin_i[1] - ri[1]); n = math.hypot(*u); u = (u[0] / n, u[1] / n)
    pal_i = abs(ai[0] * u[1] - ai[1] * u[0])
    mu_i = math.degrees(math.asin(min(1.0, pal_i / P.ARM_R)))
    print("%5d %8.2f %8.2f %9.2f %9.2f %9.1f %9.1f" % (ang, dd, di2, pal_d, pal_i, mu_d, mu_i))
print("   (a 0 grados la palanca es ARM_R*cos(30) = %.2f mm por brazo; se pierde palanca al acercarse a 90 grados de brazo: toggle)" % (P.ARM_R * math.cos(P.ARM_ALFA)))

print("=" * 100)
print("7. CIRCULO DE GIRO desde la interseccion de los ejes delanteros (OJO: ese punto NO esta sobre el eje trasero por el error de Ackermann; el centro de giro real es s1d_radio_giro.py) [RV]")
for a in (35, 40):
    col = por_nombre(K.colocaciones_signed(a))
    pd, Rd, td = col["dd_rueda"]
    pi_, Ri, ti = col["di_rueda"]
    icr = interseccion((td[0], td[1]), (Rd[0][2], Rd[1][2]), (ti[0], ti[1]), (Ri[0][2], Ri[1][2]))
    R_tras = math.hypot(icr[0], icr[1])
    print("   angulo %d: ICR = (%.1f, %.1f) mm ; radio del centro del eje trasero = %.1f mm ; rueda trasera interior = %.1f ; exterior = %.1f ; modelo bicicleta (params.radio_giro) = %.1f"
          % (a, icr[0], icr[1], R_tras, abs(icr[0]) - P.X_RUEDA, abs(icr[0]) + P.X_RUEDA, P.radio_giro(a)))
    # radio exterior barrido y radio interior barrido: vertices de todos los solidos
    cu = K.cuerpos(a)
    rmax, rmin, quien_max, quien_min = 0.0, 1e9, "", ""
    for n, (pid, R, t, s) in cu.items():
        for v in s.Vertices():
            r = math.hypot(v.X - icr[0], v.Y - icr[1])
            if r > rmax:
                rmax, quien_max = r, n
            if r < rmin:
                rmin, quien_min = r, n
    print("      circulo de giro del carro (todos los vertices del ensamble): radio exterior %.1f mm (%s) ; radio interior %.1f mm (%s) -> pasillo %.1f mm" % (rmax, quien_max, rmin, quien_min, rmax - rmin))
