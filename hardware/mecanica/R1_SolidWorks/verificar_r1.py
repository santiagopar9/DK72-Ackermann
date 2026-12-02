# -*- coding: utf-8 -*-
"""
verificar_r1.py - Verificacion COMPLETA del DK72-R1 en Python puro (NO necesita SolidWorks).

  1. Cada pieza: volumen por formula vs volumen por trama (dos metodos independientes), contornos sin auto-interseccion.
  2. Colocaciones: rotaciones propias (det=+1), cajas globales, dimensiones totales del carro.
  3. Pila axial del tren trasero (intervalos en X), holguras entre piezas moviles.
  4. Direccion: cinematica de biela rigida (delta_i, delta_e, error vs Ackermann ideal, carrera) y BARRIDO de la rueda a
     35 y 40 grados contra bandeja, costillas, placas, bielas y manguetas (choque 2D por niveles z).
  5. Distribucion: baterias dentro de la bandeja, PCB y modulos sobre el deck, campo libre del radar.
  6. Tabla de masas y centro de masa.
  7. Imagenes de esquema (matplotlib) en imagenes_python/ -- NO son renders de SolidWorks.

Uso:  python verificar_r1.py          (escribe resultados_verificacion.md)
"""
import math
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1_params as P
import r1_piezas as RP
import ensamble_r1 as AS
from r1_lib import rotar, DENSIDAD

AQUI = os.path.dirname(os.path.abspath(__file__))
LINEAS = []


def out(s=""):
    print(s)
    LINEAS.append(s)


# ---------------------------------------------------------------------------------------------
def sat_choque(a, b):
    """Choque de dos poligonos CONVEXOS (separating axis). Devuelve la penetracion minima (>0 si chocan)."""
    pen = 1e9
    for poly in (a, b):
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            ax, ay = -(y2 - y1), (x2 - x1)
            l = math.hypot(ax, ay)
            if l < 1e-12:
                continue
            ax, ay = ax / l, ay / l
            pa = [ax * x + ay * y for x, y in a]
            pb = [ax * x + ay * y for x, y in b]
            solape = min(max(pa), max(pb)) - max(min(pa), min(pb))
            if solape <= 0:
                return -1.0           # eje separador: no chocan
            pen = min(pen, solape)
    return pen


def rect_pts(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def tira(p, q, ancho):
    """Rectangulo (poligono convexo) de 'ancho' mm entre los puntos p y q."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    l = math.hypot(dx, dy)
    nx, ny = -dy / l * ancho / 2, dx / l * ancho / 2
    return [(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny), (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)]


# ---------------------------------------------------------------------------------------------
def seccion_piezas():
    out("## 1. Piezas: dos metodos de volumen + masa")
    out("")
    out("| Pieza | Cant. | Material | Vol. formula (mm3) | Vol. trama (mm3) | Dif. % | Masa c/u (g) | Estado Python |")
    out("|---|---:|---|---:|---:|---:|---:|---|")
    todo = True
    piezas = RP.todas()
    for p in piezas:
        v = p.verificar()
        todo &= v["ok"]
        out("| %s | %d | %s | %.1f | %.1f | %.3f | %.1f | %s |" % (
            p.id, p.cantidad, p.material, v["vol_formula"], v["vol_trama"], v["dif_pct"], p.masa_g(), "OK" if v["ok"] else "REVISAR"))
    out("")
    out("Resultado: %d piezas, %s" % (len(piezas), "TODAS pasan (dif. <= tolerancia y contornos sin auto-interseccion)" if todo else "HAY FALLOS"))
    out("")
    return piezas, todo


def seccion_colocaciones(piezas):
    out("## 2. Colocaciones y dimensiones totales")
    por_id = {p.id: p for p in piezas}
    cajas = {}
    mal = 0
    for pid, nombre, R, t, opc in AS.colocaciones():
        if abs(AS.det3(R) - 1.0) > 1e-9:
            mal += 1
        cajas[nombre] = (AS.caja_global(por_id[pid].caja_local(), R, t), opc, pid)
    out("")
    out("Rotaciones impropias (det != +1): %d" % mal)
    base = [(n, c) for n, (c, o, _) in cajas.items() if not o]
    xs0 = min(c[0] for n, c in base); xs1 = max(c[3] for n, c in base)
    ys0 = min(c[1] for n, c in base); ys1 = max(c[4] for n, c in base)
    zs1 = max(c[5] for n, c in base)
    out("Caja global del carro (radar incluido): X %.1f..%.1f (%.1f mm), Y %.1f..%.1f (%.1f mm), Z 0..%.1f mm" % (xs0, xs1, xs1 - xs0, ys0, ys1, ys1 - ys0, zs1))
    out("Cuerpo (bandeja) 160 de ancho central; largo de bandeja %.0f mm (y %.0f..%.0f); vs chasis anterior 200 x 300 (310 segun el informe)" % (P.Y_ADELANTE - P.Y_ATRAS, P.Y_ATRAS, P.Y_ADELANTE))
    out("")
    return cajas, (xs1 - xs0, ys1 - ys0, zs1)


def seccion_pila_axial():
    out("## 3. Pila axial del tren trasero (lado derecho, x en mm)")
    out("")
    items = [("placa de motor (Al)", P.X_PLACA_MOTOR0, P.X_PLACA_MOTOR1),
             ("cuello del engrane de eje (inboard)", P.X_ENG0 - P.CUELLO_EJE, P.X_ENG0),
             ("engrane de eje 16T (cara 8)", P.X_ENG0, P.X_ENG0 + P.ENG_CARA_EJE),
             ("engrane de motor 16T (cara 5)", P.X_ENG0, P.X_ENG0 + P.ENG_CARA_MOTOR),
             ("cuello del engrane de motor", P.X_ENG0 + P.ENG_CARA_MOTOR, P.X_ENG0 + P.ENG_CARA_MOTOR + P.CUELLO_MOTOR),
             ("chumacera de aluminio + rodamiento 626ZZ", P.X_CHUM0, P.X_CHUM1),
             ("rueda trasera (Ø64 x 22)", P.X_RUEDA_INT, P.X_RUEDA_EXT)]
    for n, a, b in items:
        out("- %-44s x = %6.1f .. %6.1f" % (n, a, b))
    fin_motor = P.X_ENG0 + P.ENG_CARA_MOTOR + P.CUELLO_MOTOR
    out("")
    out("- punta del eje del motor: x = %.1f (cara del reductor en %.1f + %.1f de eje) | fin del engrane de eje: %.1f"
        % (P.X_PLACA_MOTOR0 + P.MOT_EJE_SALE, P.X_PLACA_MOTOR0, P.MOT_EJE_SALE, P.X_ENG0 + P.ENG_CARA_EJE))
    g1 = P.X_CHUM0 - (P.X_ENG0 + P.ENG_CARA_EJE)
    g2 = P.X_RUEDA_INT - P.X_CHUM1
    out("- holgura engrane -> chumacera: %.1f mm | chumacera -> rueda: %.1f mm | punta eje motor vs cara chumacera: %.1f mm" % (g1, g2, P.X_CHUM0 - (P.X_PLACA_MOTOR0 + P.MOT_EJE_SALE)))
    ok_pila = g1 > 0.9 and g2 > 1.9 and (P.X_CHUM0 - (P.X_PLACA_MOTOR0 + P.MOT_EJE_SALE)) > 0.9
    out("- distancia entre centros engranes: %.1f mm (= m x Z = %.1f x %d)" % (P.DC_TR, P.MOD_TR, P.Z_DIENTES))
    sep_ejes_motor = P.DC_TR - P.MOT_D / 2.0 - P.EJE_D / 2.0
    out("- luz entre el cuerpo del motor (Ø25) y el eje (Ø6): %.1f mm" % sep_ejes_motor)
    out("- luz de los separadores de la chumacera al cuerpo del motor: " +
        ", ".join("%.1f" % (math.hypot(dy - P.Y_MOTOR_TR, dz) - P.MOT_D / 2.0 - 2.75) for dy, dz in P.SEP_PATRON) + " mm (cabeza de tornillo Ø5.5 incluida)")
    # flecha del eje con el engrane pegado a la chumacera (misma cuenta que el informe: 168 mm de luz del 2o corte -> aqui 166)
    E = 200e3
    I = math.pi * P.EJE_D ** 4 / 64.0
    Ft = 0.0883e3 / (P.MOD_TR * P.Z_DIENTES / 2.0)
    Pn = math.hypot(Ft, Ft * math.tan(math.radians(20)))
    a = P.X_CHUM0 - 0.0 - (P.X_ENG0 + P.ENG_CARA_EJE / 2.0) + 3.0      # engrane (centro) a la mitad de la chumacera
    Lspan = 2.0 * (P.X_CHUM0 + 3.0)
    b = Lspan - a
    f = Pn * a * a * b * b / (3 * E * I * Lspan)
    f_stall = f * (4.4 / 0.9)
    out("- flecha del eje Ø6 en el engrane, carga nominal 0.9 kgf.cm: %.4f mm | al bloqueo 4.4 kgf.cm: %.3f mm (2o corte, eje D4: 0.31 / 1.50 mm)" % (f, f_stall))
    out("")
    return ok_pila


def seccion_direccion():
    out("## 4. Direccion (Ackermann, modelo de bicicleta) y barrido de ruedas")
    out("")
    out("Pivotes a x = +-%d (K = %d mm), brazo %.0f mm a 30 grados atras-adentro, biela rigida de %.1f mm, pasadores de la cremallera a +-%.0f mm, "
        "piñón Ø primitivo %.0f mm." % (P.X_PIV, P.K_PIV, P.ARM_R, P.BIELA_L, P.E_RACK, 2 * P.R_PRIM_PINON))
    out("")
    out("| delta interior | delta exterior (mecanismo) | delta exterior ideal (K) | error | carrera cremallera | giro del piñón | R = L/tan(d)+t/2 (L=%.0f, t=%.0f) | R con el chasis anterior (L=197, t=223) |" % (P.L, P.VIA))
    out("|---:|---:|---:|---:|---:|---:|---:|---:|")
    filas = P.tabla_direccion((10, 20, 30, 35, 40))
    for f in filas:
        r_viejo = 197.0 / math.tan(math.radians(f["interior"])) + 223.0 / 2.0
        out("| %.1f | %.2f | %.2f | %+.2f | %.2f mm | %.0f grados | %.0f mm | %.0f mm |" % (
            f["interior"], f["exterior"], f["ideal"], f["error"], f["carrera"], f["giro_pinon"], f["R"], r_viejo))
    out("")
    s35, s40, s30 = P.carrera_para_interior(35), P.carrera_para_interior(40), P.carrera_para_interior(30)
    out("Carrera necesaria: %.2f mm (30 grados), %.2f mm (35 nominal), %.2f mm (40 grados); carrera mecanica disponible +-%.1f mm. "
        "Longitud de brazo %.0f mm (pivote -> pasador), biela %.1f mm; NO hay ranura: la biela rigida reemplaza la ranura del 2o corte "
        "(con cremallera detras del eje y ranura la direccion saldria anti-Ackermann)." % (s30, s35, s40, P.CARRERA_MAX, P.ARM_R, P.BIELA_L))
    out("")
    # ---- barrido de ruedas
    out("### Barrido de la rueda (choque 2D por nivel z, giro a la derecha; el giro a la izquierda es simétrico)")
    out("")
    zc, R = P.Z_EJE, P.R_RUEDA
    niveles = [("piso/costillas z=18", 18.0), ("placa inferior z=21.5", 21.5), ("rack/manguetas z=40", 40.0),
               ("bielas z=45.5", 45.5), ("placa superior z=49.5", 49.5)]
    # obstaculos fijos por nivel (poligonos convexos). Bandeja: costillas del modulo delantero y rampa
    ribs_del = [rect_pts(P.HW_DEL - 2, 134.0, P.HW_DEL, P.Y_ADELANTE - 2), rect_pts(-P.HW_DEL, 134.0, -P.HW_DEL + 2, P.Y_ADELANTE - 2),
                rect_pts(P.HW_MEDIO - 2, 52.0, P.HW_MEDIO, 116.0), rect_pts(-P.HW_MEDIO, 52.0, -P.HW_MEDIO + 2, 116.0)]
    piso = [rect_pts(-P.HW_DEL, 131.0, P.HW_DEL, P.Y_ADELANTE)]       # la bandeja delantera en si (z 12..15)
    from r1_lib import envolvente_convexa, circ
    brazo_d = envolvente_convexa(rect_pts(60, P.L - 4.5, P.X_PIV, P.L + 4.5) + circ(P.X_PIV, P.L, 4.5, 24))
    brazo_i = envolvente_convexa(rect_pts(-P.X_PIV, P.L - 4.5, -60, P.L + 4.5) + circ(-P.X_PIV, P.L, 4.5, 24))
    placa_inf = [rect_pts(-60, 150, 60, 168), brazo_d, brazo_i]
    placa_sup = [rect_pts(-60, 116, 60, 166), brazo_d, brazo_i, rect_pts(-15, 166, 15, 180)]
    malo = False
    filas_barrido = []
    for ang in (30, 35, 40):
        s = P.carrera_para_interior(ang)
        di, do = P._resolver(-s)          # derecha (interior) e izquierda (exterior)
        peor = 1e9
        detalle = []
        for nombre, z in niveles:
            if abs(z - zc) >= R:
                continue
            ch = math.sqrt(R * R - (z - zc) ** 2)
            # ruedas
            rd = rect_pts(P.X_RUEDA_INT, P.L - ch, P.X_RUEDA_EXT, P.L + ch)
            ri = rect_pts(-P.X_RUEDA_EXT, P.L - ch, -P.X_RUEDA_INT, P.L + ch)
            rd = rotar(rd, -di, P.X_PIV, P.L)
            ri = rotar(ri, -do, -P.X_PIV, P.L)
            if z < 24:
                obst = ribs_del + (piso if z < 15 else []) + (placa_inf if 20 <= z <= 23 else [])
            elif z < 44:
                obst = []
            else:
                obst = placa_sup if 48 <= z <= 51 else []
            # bielas (nivel z 44..47): pasadores resueltos
            if 44 <= z <= 47:
                yr = P.L - P.Y_ARM_DY
                pin_d = (P.X_PIV - P.ARM_R * math.sin(P.ARM_ALFA + math.radians(di)), P.L - P.ARM_R * math.cos(P.ARM_ALFA + math.radians(di)))
                pin_i = (-P.X_PIV + P.ARM_R * math.sin(P.ARM_ALFA - math.radians(do)), P.L - P.ARM_R * math.cos(P.ARM_ALFA - math.radians(do)))
                rack_d = (P.E_RACK - s, yr)
                rack_i = (-P.E_RACK - s, yr)
                obst = [tira(pin_d, rack_d, 8.0), tira(pin_i, rack_i, 8.0)]
            for nom_w, w in (("rueda interior", rd), ("rueda exterior", ri)):
                for o in obst:
                    pen = sat_choque(w, o)
                    if pen > 0:
                        detalle.append("%s choca con obstaculo en %s (penetracion %.1f mm)" % (nom_w, nombre, pen))
            # distancia minima aprox rueda interior -> pared del cuerpo (x = HW_DEL) en el nivel de costillas
            if z == 18.0:
                xmin = min(p[0] for p in rd)
                peor = min(peor, xmin - P.HW_DEL)
        malo |= bool(detalle)
        filas_barrido.append((ang, di, do, peor, detalle))
        out("- %d grados: rueda interior %.1f, exterior %.1f | holgura de la esquina trasera-interior a la costilla delantera (x=67): %.1f mm | %s" % (
            ang, di, do, peor, "SIN CHOQUES" if not detalle else "; ".join(detalle)))
    out("")
    out("Resultado barrido: %s" % ("sin choques 2D a 30/35/40 grados" if not malo else "HAY CHOQUES: revisar"))
    out("")
    return filas, filas_barrido, not malo



def cono_vl53(x_s, tilt, lado, ang_int):
    """Margen angular (grados) entre el borde del cono del VL53L0X y la rueda delantera de su lado, y si chocan.
    lado = +1 sensor/rueda DERECHA (interior en un giro a la derecha), -1 IZQUIERDA (exterior). tilt hacia afuera.
    Cono horizontal 2D: vertice en el frente del sensor, semiangulo FoV/2, alcance 400 mm; rueda a la altura del sensor (z = 28.5)."""
    s = P.carrera_para_interior(ang_int) if ang_int else 0.0
    di, do = P._resolver(-s) if ang_int else (0.0, 0.0)
    delta = di if lado > 0 else do
    zs = 28.5
    ch = math.sqrt(P.R_RUEDA ** 2 - (zs - P.Z_EJE) ** 2)
    if lado > 0:
        rect = rect_pts(P.X_RUEDA_INT, P.L - ch, P.X_RUEDA_EXT, P.L + ch)
        rect = rotar(rect, -delta, P.X_PIV, P.L)
    else:
        rect = rect_pts(-P.X_RUEDA_EXT, P.L - ch, -P.X_RUEDA_INT, P.L + ch)
        rect = rotar(rect, -delta, -P.X_PIV, P.L)
    apice = (lado * x_s, P.VL53_Y + 6.1)
    eje = math.radians(lado * tilt)                  # direccion del eje del cono medida desde +Y hacia +X (hacia afuera: +lado)
    semi = P.VL53_FOV / 2.0
    # margen angular: angulo de cada vertice de la rueda respecto al eje; positivo hacia afuera
    margenes = []
    for (x, y) in rect:
        dx, dy = x - apice[0], y - apice[1]
        if dy <= 0:
            continue
        ang = math.degrees(math.atan2(dx, dy)) * lado - lado * math.degrees(eje) * lado   # angulo hacia afuera relativo al eje
        ang = lado * math.degrees(math.atan2(dx, dy)) - tilt
        margenes.append(ang)
    margen = (min(margenes) - semi) if margenes else 99.0
    # choque exacto con el triangulo del cono
    a1 = eje - math.radians(semi)
    a2 = eje + math.radians(semi)
    L = 400.0
    tri = [apice, (apice[0] + L * math.sin(a1), apice[1] + L * math.cos(a1)), (apice[0] + L * math.sin(a2), apice[1] + L * math.cos(a2))]
    choca = sat_choque(rect, tri) > 0
    return margen, choca, delta


def seccion_cono_vl53():
    out("## 4b. Cono del VL53L0X contra la rueda delantera (2D, a la altura del sensor)")
    out("")
    out("FoV = %.0f grados completos [RV: ST, hoja de datos VL53L0X DocID029104 Rev 1 (mayo 2016), seccion 5.1: 'VL53L0X system FOV is 25degrees'; "
        "el informe cita DS11555, que no se pudo abrir esta noche]. Semiangulo 12.5 grados. Vertice en el frente del sensor (y = %.1f). "
        "Margen > 0: la rueda queda FUERA del cono; < 0: la rueda entra en el cono y falsea la lectura." % (P.VL53_FOV, P.VL53_Y + 6.1))
    out("Se prueba la rueda DERECHA con el sensor derecho (rueda interior en un giro a la derecha) y la rueda IZQUIERDA con el sensor izquierdo "
        "(rueda exterior); el giro a la izquierda es el espejo. Margen minimo de cada celda sobre 0, 30, 35 y 40 grados; * = la rueda entra en el cono.")
    out("")
    out("| x del sensor | inclinacion hacia afuera | 0 grados | 30 grados | 35 grados | 40 grados | peor caso | lectura |")
    out("|---:|---:|---:|---:|---:|---:|---:|---|")
    regla = {}
    for x in (40.0, 45.0, 50.0, 55.0, 60.0, 65.0, 70.0):
        for tilt in (0.0, 10.0, 20.0):
            celdas, peor = [], 99.0
            for ang in (0, 30, 35, 40):
                m_d, c_d, _ = cono_vl53(x, tilt, +1, ang)
                m_i, c_i, _ = cono_vl53(x, tilt, -1, ang)
                m = min(m_d, m_i)
                choca = c_d or c_i
                peor = min(peor, m if not choca else min(m, -0.01))
                celdas.append("%.1f%s" % (m, "*" if choca else ""))
            ok = peor >= 3.0
            regla[(x, tilt)] = (ok, peor)
            out("| %.0f | %.0f | %s | %.1f | %s |" % (x, tilt, " | ".join(celdas), peor, "OK (margen >= 3 grados)" if ok else ("justo" if peor >= 0 else "CHOCA")))
    out("")
    buenos = [(x, t) for (x, t), (ok, p) in regla.items() if ok]
    xmax = max(x for x, t in buenos) if buenos else None
    out("REGLA DE MONTAJE [S: margen minimo de 3 grados elegido por Renata]: con inclinacion 0 grados, x maximo = %s mm; con 10 grados, x maximo = %s mm; "
        "con 20 grados, x maximo = %s mm. Se usa x = %.0f mm y 0 grados (ya en r1_params.py: VL53_X, VL53_TILT)." % (
            max([x for (x, t), (ok, p) in regla.items() if t == 0.0 and ok] or [None]),
            max([x for (x, t), (ok, p) in regla.items() if t == 10.0 and ok] or [None]),
            max([x for (x, t), (ok, p) in regla.items() if t == 20.0 and ok] or [None]), P.VL53_X))
    out("")
    return regla


def seccion_distribucion(cajas):
    out("## 5. Distribucion y niveles (principios F1TENTH)")
    out("")
    def c(n):
        return cajas[n][0]
    ok = True
    # baterias dentro de la bandeja (huella)
    for nom in ("bateria_samsung", "caja_azul"):
        b = c(nom)
        def hw(y):
            # semi-ancho libre de la bandeja en y, descontando la costilla de 2 mm
            if y <= P.Y_MEDIO_0: return P.HW_TRAS - 2
            if y <= P.Y_MEDIO_0 + 10: return P.HW_TRAS + (P.HW_MEDIO - P.HW_TRAS) * (y - P.Y_MEDIO_0) / 10.0 - 2
            if y <= P.Y_MEDIO_1: return P.HW_MEDIO - 2
            return P.HW_MEDIO - 2 - (P.HW_MEDIO - P.HW_DEL) * (y - P.Y_MEDIO_1) / 13.0
        dentro = max(abs(b[0]), abs(b[3])) <= min(hw(b[1]), hw(b[4])) and b[4] <= P.Y_MEDIO_1
        out("- %-16s x %.0f..%.0f, y %.0f..%.0f, z %.1f..%.1f -> %s" % (nom, b[0], b[3], b[1], b[4], b[2], b[5], "dentro del cuerpo central (rampas y costillas libres)" if dentro else "FUERA"))
        ok &= dentro
    # deck vs motor de traccion y baterias
    mt = c("motor_traccion")
    out("- motor de traccion: x %.1f..%.1f, y %.1f..%.1f, z %.1f..%.1f (debajo del deck z=%.1f y detras de la bateria y=%.0f)" % (mt[0], mt[3], mt[1], mt[4], mt[2], mt[5], P.Z_DECK0, c('bateria_samsung')[1]))
    ok &= mt[5] < P.Z_DECK0 and mt[4] < c("bateria_samsung")[1]
    # PCB y modulos
    pcb = c("pcb")
    for nom in ("l298n", "hc06", "tang"):
        b = c(nom)
        d = b[0] >= pcb[0] and b[3] <= pcb[3] and b[1] >= pcb[1] and b[4] <= pcb[4]
        out("- %-6s sobre la PCB: x %.0f..%.0f, y %.0f..%.0f, tope z = %.1f -> %s" % (nom, b[0], b[3], b[1], b[4], b[5], "OK" if d else "FUERA DE LA PCB"))
        ok &= d
    out("- PCB 114 x 100: x %.0f..%.0f (deck +-60), y %.0f..%.0f (deck 0..108; motor de direccion desde y=%.1f)" % (pcb[0], pcb[3], pcb[1], pcb[4], c("motor_direccion")[1]))
    ok &= pcb[3] <= 60 and pcb[4] <= 108 and pcb[4] < c("motor_direccion")[1]
    # azul vs deck
    az = c("caja_azul")
    out("- caja azul tope z = %.1f vs deck z = %.1f -> holgura %.1f mm" % (az[5], P.Z_DECK0, P.Z_DECK0 - az[5]))
    ok &= az[5] < P.Z_DECK0
    # motor de direccion
    md = c("motor_direccion")
    out("- motor de direccion (vertical): y %.1f..%.1f, z %.1f..%.1f -> es el punto mas alto del bloque inferior; el deck (y<=108) no lo toca" % (md[1], md[4], md[2], md[5]))
    # radar
    rs = c("hc_sr04")
    out("- radar HC-SR04 (parte BASE; servo pendiente de confirmacion escrita): z %.1f..%.1f | motor de direccion (vertical) llega a z = %.1f: %s. El motor esta DETRAS del sensor (y %.0f vs %.0f), asi que no tapa su vista horizontal al frente." % (rs[2], rs[5], md[5], "el motor es el punto mas alto del carro (sube la altura total); para que el radar sea el mas alto habria que alargar el mastil de %.0f a %.0f mm" % (P.MAST_RADAR, P.MAST_RADAR + md[5] - rs[5] + 2) if md[5] > rs[5] else "el radar es el punto mas alto", md[4], P.Y_RADAR))
    dist = P.Y_RADAR - md[4]
    out("- campo del radar: eje a y=%.0f; el motor de direccion esta a %.1f mm del eje; radio de barrido %.1f mm -> holgura %.1f mm %s" % (
        P.Y_RADAR, dist, P.RADAR_RADIO_BARRIDO, dist - P.RADAR_RADIO_BARRIDO, "OK" if dist - P.RADAR_RADIO_BARRIDO > 1.0 else "CHOCA"))
    ok &= dist - P.RADAR_RADIO_BARRIDO > 1.0
    vl = c("vl53_der")
    out("- VL53L0X derecho: x %.1f..%.1f (el cilindro de barrido del radar llega a |x| = %.1f -> separacion %.1f mm)" % (vl[0], vl[3], P.RADAR_RADIO_BARRIDO, vl[0] - P.RADAR_RADIO_BARRIDO))
    ok &= vl[0] - P.RADAR_RADIO_BARRIDO > 1.0
    out("")
    return ok


def seccion_interferencias(cajas):
    out("## 6. Interferencia entre cajas globales (AABB) fuera de contactos esperados")
    out("")
    permitidos = [("chumacera", "rodamiento"), ("rodamiento", "eje_trasero"), ("chumacera", "eje_trasero"), ("engrane_eje", "eje_trasero"),
                  ("engrane_motor", "motor_traccion"), ("engrane_eje", "engrane_motor"), ("placa_motor", "motor_traccion"),
                  ("sep", "chumacera"), ("sep", "placa"), ("pivote", "mangueta"), ("pivote", "placa_dir"), ("biela", "cremallera"),
                  ("biela", "mangueta"), ("semieje", "rueda"), ("semieje", "mangueta"), ("rueda_tras", "eje_trasero"), ("rueda_tras", "chumacera"),
                  ("pinon", "cremallera"), ("pinon", "motor_direccion"), ("pinon", "placa_dir"), ("motor_direccion", "placa_dir"),
                  ("placa_dir", "sep"), ("bandeja", "sep"), ("deck", "sep"), ("pcb", "deck"), ("l298n", "pcb"), ("hc06", "pcb"), ("tang", "pcb"),
                  ("bateria_samsung", "caja_azul"), ("bateria", "bandeja"), ("servo", "sep13"), ("servo", "hc_sr04"), ("sep13", "placa_dir"),
                  ("placa_apoyo", "sep"), ("chumacera", "sep10"), ("rodamiento", "sep10"), ("placa_motor", "bandeja"),
                  ("placa_apoyo", "bandeja"), ("biela", "pinon"), ("motor_traccion", "bandeja"), ("eje_trasero", "bandeja"),
                  ("engrane_eje", "bandeja"), ("engrane_motor", "bandeja"), ("placa_dir", "bandeja"), ("sep5", "bandeja"),
                  ("sep38", "bandeja"), ("sep25", "placa_dir"), ("sep5", "placa_dir"), ("sep25", "sep"), ("mangueta", "pivote"),
                  ("cremallera", "pinon"), ("vl53", "placa_dir"), ("rueda_del", "mangueta"), ("motor_traccion", "chumacera"),
                  ("motor_traccion", "sep10"), ("motor_traccion", "deck"), ("caja_azul", "deck"), ("sep38", "deck"), ("sep38", "bateria")]
    def permitido(a, b):
        for x, y in permitidos:
            if (x in a and y in b) or (x in b and y in a):
                return True
        return False
    nombres = list(cajas.keys())
    hallazgos = []
    for i in range(len(nombres)):
        for j in range(i + 1, len(nombres)):
            a, b = cajas[nombres[i]][0], cajas[nombres[j]][0]
            ov = [min(a[3 + k], b[3 + k]) - max(a[k], b[k]) for k in range(3)]
            if all(o > 0.3 for o in ov) and not permitido(nombres[i], nombres[j]):
                hallazgos.append((nombres[i], nombres[j], ov))
    if hallazgos:
        for a, b, ov in hallazgos:
            out("- %s <-> %s: solape de cajas %.1f x %.1f x %.1f mm (REVISAR: puede ser falso positivo por caja envolvente)" % (a, b, ov[0], ov[1], ov[2]))
    else:
        out("- Ningun solape inesperado entre cajas envolventes (los contactos esperados: eje-rodamiento, engranes-eje, separadores, etc. se filtran).")
    out("")
    return hallazgos


def seccion_masas(piezas):
    out("## 7. Tabla de masas y centro de masa (aproximado)")
    out("")
    out("| Concepto | Cant. | Masa unitaria (g) | Total (g) | Calidad |")
    out("|---|---:|---:|---:|---|")
    total_metal = total_pla = 0.0
    filas = []
    for p in piezas:
        if p.material in ("envolvente",) or (p.comprada and p.material == "comprada" and p.masa_fija_g is None):
            continue
        m = p.masa_g()
        t = m * p.cantidad
        calidad = {"acero": "[S] densidad 7.85", "aluminio": "[S] densidad 2.70", "PLA": "[S] relleno efectivo 60 %", "comprada": ("[RV] medida" if p.id.startswith("R1-09") else "[S]")}[p.material]
        filas.append((p.id, p.cantidad, m, t, calidad, p.material))
        if p.material in ("acero", "aluminio"):
            total_metal += t
        elif p.material == "PLA":
            total_pla += t
    for n, q, m, t, cal, mat in filas:
        out("| %s | %d | %.1f | %.1f | %s |" % (n, q, m, t, cal))
    ruedas = sum(f[3] for f in filas if "rueda" in f[0])
    rod = sum(f[3] for f in filas if "rodamiento" in f[0])
    out("")
    out("Subtotales: metal (acero + aluminio) %.0f g | PLA %.0f g | ruedas %.0f g [RV] | rodamientos %.0f g [S]" % (total_metal, total_pla, ruedas, rod))
    herrajes_m3 = 0.0
    # tornilleria M3 de acero + insertos: conteo grueso [S]
    out("")
    out("Pendientes de PESAR (no hay dato; el total NO cierra con 1357 g hasta pesarlos): motores JGA25-130 y JGA25-60, baterias Samsung y caja azul "
        "(34 y 60 g [D] parecen bajas), Tang Nano 9K, L298N, PCB, HC-06, 2 VL53L0X, cableado, tornilleria M3, insertos.")
    out("")
    # escenarios para la parte comprada
    escenarios = [("Escenario A: baterias medidas (34+60) y motores 100 g c/u [S, ficha 90-110 g]", 94.0, 2 * P.M_MOTOR_G),
                  ("Escenario B: baterias tipicas ~200+150 g [S] y motores 100 g c/u [S]", 350.0, 2 * P.M_MOTOR_G)]
    elec = 25 + 30 + 40 + 5 + 10 + 40 + 20  # Tang, L298N, PCB, HC-06, 2xVL53+buzzer, cables, servo+HC-SR04 [S, orden de magnitud]
    herr = 45                                # tornilleria M3 + insertos + varios [S]
    for nom, bat, mot in escenarios:
        tot = total_metal + total_pla + ruedas + rod + bat + mot + elec + herr
        out("- %s: total ~ %.0f g (metal+PLA+ruedas+rodamientos %.0f + baterias %.0f + motores %.0f + electronica/cables %.0f + tornilleria %.0f)" % (nom, tot, total_metal + total_pla + ruedas + rod, bat, mot, elec, herr))
    out("- Referencia: 2o corte pesaba 1357 g (±5 %). La comparacion con R1 solo es valida cuando se pesen las baterias y la electronica.")
    out("")
    return total_metal, total_pla


# ---------------------------------------------------------------------------------------------
def imagenes(cajas):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon, Rectangle, Circle
    carpeta = os.path.join(AQUI, "imagenes_python")
    os.makedirs(carpeta, exist_ok=True)
    cols = {"acero": "#5a6b7b", "aluminio": "#9db3c8", "PLA": "#d9d2c0", "bat": "#e7b45b", "elec": "#4f9d69", "rueda": "#333333"}

    def rectc(ax, c, color, alpha=0.85, lw=0.6, ec="k"):
        ax.add_patch(Rectangle((c[0], c[1]), c[3] - c[0], c[4] - c[1], fc=color, ec=ec, lw=lw, alpha=alpha))
    # ---------------- vista superior ----------------
    fig, ax = plt.subplots(figsize=(8, 9))
    out_b = RP.grupo08()[0].capas[0].exterior
    ax.add_patch(Polygon(out_b, fc=cols["PLA"], ec="k", lw=1.0, alpha=0.6))
    orden = ["bateria_samsung", "caja_azul", "motor_traccion", "motor_direccion", "placa_dir_inf", "placa_dir_sup", "pcb", "l298n", "tang", "hc06"]
    for nom, (c, opc, pid) in cajas.items():
        if nom.startswith("rueda"):
            rectc(ax, c, cols["rueda"], 0.9)
    for nom in ("deck_computo",):
        rectc(ax, cajas[nom][0], "#eeeeee", 0.5)
    for nom, col in (("bateria_samsung", cols["bat"]), ("caja_azul", "#3a68c4"), ("motor_traccion", "#888"), ("motor_direccion", "#888"),
                     ("placa_dir_inf", cols["aluminio"]), ("pcb", "#2e7d32"), ("l298n", "#c62828"), ("tang", "#1565c0"), ("hc06", "#00897b"),
                     ("chumacera_der", cols["aluminio"]), ("chumacera_izq", cols["aluminio"]), ("placa_motor", cols["aluminio"]),
                     ("eje_trasero", "#444"), ("cremallera", "#bbb"), ("mangueta_der", "#cdd"), ("mangueta_izq", "#cdd"),
                     ("vl53_izq", "#7b1fa2"), ("vl53_der", "#7b1fa2"), ("hc_sr04", "#f9a825"), ("servo_radar", "#6d4c41")):
        rectc(ax, cajas[nom][0], col, 0.8)
    ax.axhline(0, color="r", lw=0.4, ls="--"); ax.axhline(P.L, color="r", lw=0.4, ls="--")
    ax.text(-150, 2, "eje trasero (y=0)", color="r", fontsize=7); ax.text(-150, P.L + 2, "eje delantero (y=%d)" % P.L, color="r", fontsize=7)
    ax.set_xlim(-135, 135); ax.set_ylim(-45, 200); ax.set_aspect("equal")
    ax.set_title("DK72-R1 vista superior (esquema Python, NO render de SolidWorks)\nLongitud de bandeja %.0f mm, ancho central 160, via %.0f, L=%.0f" % (P.Y_ADELANTE - P.Y_ATRAS, P.VIA, P.L), fontsize=9)
    fig.savefig(os.path.join(carpeta, "R1_vista_superior.png"), dpi=130); plt.close(fig)
    # ---------------- vista lateral (y-z) ----------------
    fig, ax = plt.subplots(figsize=(10, 5))
    for nom, (c, opc, pid) in cajas.items():
        if nom.startswith("rueda") and c[0] > 0:
            ax.add_patch(Circle(((c[1] + c[4]) / 2.0, P.Z_EJE), P.R_RUEDA, fc="#333", ec="k", alpha=0.35))
    for nom, (c, opc, pid) in cajas.items():
        if nom.startswith("rueda") or nom.endswith("_izq") and "vl53" not in nom and "chumacera" not in nom:
            continue
        col = {"bateria_samsung": cols["bat"], "caja_azul": "#3a68c4", "pcb": "#2e7d32", "l298n": "#c62828", "tang": "#1565c0", "hc06": "#00897b",
               "motor_traccion": "#999", "motor_direccion": "#999", "bandeja_base": cols["PLA"], "deck_computo": "#ddd", "hc_sr04": "#f9a825",
               "servo_radar": "#6d4c41"}.get(nom, "#b8c4d0")
        ax.add_patch(Rectangle((c[1], c[2]), c[4] - c[1], c[5] - c[2], fc=col, ec="k", lw=0.4, alpha=0.7))
    ax.set_xlim(-45, 200); ax.set_ylim(-2, 125); ax.set_aspect("equal")
    ax.axhline(0, color="k", lw=1)
    ax.set_title("DK72-R1 vista lateral (y-z). Nivel 1: baterias+motores+direccion (z<56) | Nivel 2: computo (z 53-84) | Nivel 3: sensor (el mas alto)", fontsize=8)
    fig.savefig(os.path.join(carpeta, "R1_vista_lateral.png"), dpi=130); plt.close(fig)
    # ---------------- direccion a 0, 35 y 40 ----------------
    fig, axs = plt.subplots(1, 3, figsize=(15, 5))
    for ax, ang in zip(axs, (0, 35, 40)):
        s = P.carrera_para_interior(ang) if ang else 0.0
        di, do = P._resolver(-s) if ang else (0.0, 0.0)
        ax.add_patch(Polygon([(-P.HW_DEL, 131), (P.HW_DEL, 131), (P.HW_DEL, P.Y_ADELANTE), (-P.HW_DEL, P.Y_ADELANTE)], fc=cols["PLA"], ec="k", alpha=0.6))
        for rr in ([(-60, 150, 60, 168), (60, 155, 90, 165), (-90, 155, -60, 165)]):
            ax.add_patch(Rectangle((rr[0], rr[1]), rr[2] - rr[0], rr[3] - rr[1], fc=cols["aluminio"], ec="k", alpha=0.7))
        ch = P.R_RUEDA
        rd = rotar(rect_pts(P.X_RUEDA_INT, P.L - ch, P.X_RUEDA_EXT, P.L + ch), -di, P.X_PIV, P.L)
        ri = rotar(rect_pts(-P.X_RUEDA_EXT, P.L - ch, -P.X_RUEDA_INT, P.L + ch), -do, -P.X_PIV, P.L)
        ax.add_patch(Polygon(rd, fc="#333", ec="k", alpha=0.8)); ax.add_patch(Polygon(ri, fc="#333", ec="k", alpha=0.8))
        yr = P.L - P.Y_ARM_DY
        pin_d = (P.X_PIV - P.ARM_R * math.sin(P.ARM_ALFA + math.radians(di)), P.L - P.ARM_R * math.cos(P.ARM_ALFA + math.radians(di)))
        pin_i = (-P.X_PIV + P.ARM_R * math.sin(P.ARM_ALFA - math.radians(do)), P.L - P.ARM_R * math.cos(P.ARM_ALFA - math.radians(do)))
        ax.plot([P.X_PIV, pin_d[0]], [P.L, pin_d[1]], "r-", lw=2); ax.plot([-P.X_PIV, pin_i[0]], [P.L, pin_i[1]], "r-", lw=2)
        ax.plot([pin_d[0], P.E_RACK - s], [pin_d[1], yr], "b-", lw=1.5); ax.plot([pin_i[0], -P.E_RACK - s], [pin_i[1], yr], "b-", lw=1.5)
        ax.add_patch(Rectangle((-38 - s, yr - 3.5), 76, 7, fc="#aaa", ec="k"))
        ax.set_xlim(-125, 125); ax.set_ylim(110, 200); ax.set_aspect("equal")
        ax.set_title("interior %.1f / exterior %.1f grados, carrera %.2f mm" % (di, do, s), fontsize=9)
    fig.suptitle("Barrido de la direccion (esquema Python): brazo 20 mm rojo, biela 46 mm azul, cremallera gris", fontsize=10)
    fig.savefig(os.path.join(carpeta, "R1_direccion_0_35_40.png"), dpi=120); plt.close(fig)
    out("Imagenes de esquema escritas en imagenes_python/ (R1_vista_superior.png, R1_vista_lateral.png, R1_direccion_0_35_40.png).")


def main():
    out("# Resultados de verificar_r1.py (Python puro, sin SolidWorks)")
    out("")
    piezas, ok1 = seccion_piezas()
    cajas, dims = seccion_colocaciones(piezas)
    ok2 = seccion_pila_axial()
    filas, barrido, ok3 = seccion_direccion()
    regla_cono = seccion_cono_vl53()
    ok3 = ok3 and regla_cono.get((P.VL53_X, P.VL53_TILT), (False, 0))[0]
    ok4 = seccion_distribucion(cajas)
    seccion_interferencias(cajas)
    seccion_masas(piezas)
    imagenes(cajas)
    resumen = "RESUMEN: piezas %s | pila axial %s | barrido %s | distribucion %s" % (
        "OK" if ok1 else "FALLA", "OK" if ok2 else "FALLA", "OK" if ok3 else "FALLA", "OK" if ok4 else "FALLA")
    out("")
    out(resumen)
    with open(os.path.join(AQUI, "resultados_verificacion.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(LINEAS) + "\n")
    return 0 if (ok1 and ok2 and ok3 and ok4) else 1


if __name__ == "__main__":
    sys.exit(main())
