# -*- coding: utf-8 -*-
"""
r1_params.py (REV3) - Parametros UNICOS del DK72-R1 (todas las piezas, el ensamble y el verificador lo importan).

Unidades: mm, grados, g.   Convencion de rotulos:  [RV] requisito verificado, [I] interpretacion,
[S] supuesto (con la medida a confirmar), [D] desconocido.

SISTEMA DE COORDENADAS GLOBAL DEL CARRO:
    origen : punto medio del EJE TRASERO, sobre el plano medio del carro, proyectado al PISO
    +X derecha | +Y frente | +Z arriba (z = 0 es el piso).   Eje trasero: y = 0, z = Z_EJE.   Eje delantero: y = L, z = Z_EJE.

REV3 (pedido de Santiago, 27-oct-2026):
  * Ruedas = RODAMIENTOS comerciales 6809-2RS (45x58x7) sujetos con bujes de aluminio / PLA (no hay ruedas solidas).
  * Eje trasero Ø8 (antes Ø6), rodamientos 608ZZ, piñon con eje D del motor + prisionero M3.
  * Chasis mas alto: 18 mm entre el piso y la bandeja (antes 12); el tren trasero queda anclado al eje (mas bajo) y el motor de traccion se inclina 30 grados hacia arriba.
  * Soportes de motor: cunas integradas en la bandeja + abrazaderas de acero; tornilleria real en cada union.
"""
import math
import os

# ---------------------------------------------------------------------------------------------
# 0. Datos medidos / de ficha
# ---------------------------------------------------------------------------------------------
# Rueda = rodamiento rigido de bolas 6809-2RS (serie 68, "delgada"): d x D x B = 45 x 58 x 7 [S: ISO 15; confirmar con calibrador]
ROD_RUEDA_D_INT, ROD_RUEDA_D_EXT, ROD_RUEDA_B = 45.0, 58.0, 7.0
D_RUEDA = ROD_RUEDA_D_EXT          # 58 (antes 64: -9 %)
R_RUEDA = D_RUEDA / 2.0            # 29
M_RUEDA_G = 36.0                   # [S] masa del 6809-2RS (catalogo ~ 30-40 g); pesar
W_RUEDA = ROD_RUEDA_B              # ancho de la huella
Z_EJE = R_RUEDA                    # eje de rueda a 29 mm del piso

# Motor JGA25 (plano del vendedor, imagen JGA25-130RPM-DIMENTIONS) [RV]
MOT_D = 25.0
MOT_EJE_D = 4.0         # eje Ø4 con plano D de 3.5 mm de lado a lado
MOT_EJE_PLANO = 3.5
MOT_EJE_SALE = 11.5     # del frente del reductor a la punta del eje (9.0 de eje + 2.5 de hombro Ø7)
MOT_HOMBRO_D = 7.0
MOT_HOMBRO_H = 2.5
MOT_EJE_LIBRE = MOT_EJE_SALE - MOT_HOMBRO_H     # 9.0 mm de eje D visible
MOT_M3_SEP = 17.0       # 2 x M3 separados 17 mm
MOT_CAJA_30_8 = 30.8
MOT_TRAS = 4.0
# "L" del reductor: 32.7 mm de DISEÑO [D], ver notas del R1 original (se puede cambiar con la variable de entorno R1_MOT_L).
MOT_L_REDUCTOR = float(os.environ.get("R1_MOT_L", "21.0"))   # datasheet JGA25-370 (Seeed): L = 21 mm [RV]; toda la familia JGA25 mide igual (dato del usuario)
M_MOTOR_G = 100.0       # [S] ficha tecnica 90-110 g por motor
MOT_LARGO = MOT_L_REDUCTOR + MOT_CAJA_30_8 + MOT_TRAS
MOT_R = MOT_D / 2.0

# ---------------------------------------------------------------------------------------------
# 1. DECISIONES DE GEOMETRIA
# ---------------------------------------------------------------------------------------------
L = 197.0               # batalla
DY = L - 160.0
VIA = 204.0             # via entre centros de rueda
X_RUEDA = VIA / 2.0     # 102
ANCHO_CUERPO = 160.0
ANG_NOMINAL = 35.0
ANG_MAX = 40.0

Y_ATRAS = -16.0
Y_ADELANTE = L + 20.0
HW_TRAS = 70.0
HW_MEDIO = 80.0
HW_DEL = 67.0
Y_MEDIO_0 = 40.0
Y_MEDIO_1 = 118.0 + DY

# ---- ALTURA AL PISO (pedido: mas distancia libre). La bandeja sube 6 mm; todo el nivel de chasis sube igual (DZ) ----
Z_PISO0_VIEJO = 12.0
Z_PISO0, Z_PISO1 = 18.0, 21.0            # bandeja base PLA, 3 mm. DISTANCIA LIBRE DEL CHASIS = 18 mm
DZ = Z_PISO0 - Z_PISO0_VIEJO             # 6 mm
Z_COSTILLA1 = 23.0 + DZ                  # 29
Z_DECK0, Z_DECK1 = 58.0 + DZ, 60.4 + DZ  # 64 / 66.4
Z_PCB0, Z_PCB1 = Z_DECK1, Z_DECK1 + 1.6

# ---------------------------------------------------------------------------------------------
# 2. Tren trasero (acero) - lado DERECHO (x > 0); el izquierdo es espejo
# ---------------------------------------------------------------------------------------------
EJE_D = 8.0             # eje de acero Ø8 (antes Ø6: la rigidez a flexion sube (8/6)^4 = 3.2 veces)
EJE_PLANO_ACROSS = 7.2  # [S] plano D: 7.2 mm de lado a lado (plano a 3.2 mm del centro)
EJE_PLANO_DIST = EJE_PLANO_ACROSS - EJE_D / 2.0     # 3.2
ROD_D_INT, ROD_D_EXT, ROD_ANCHO = 8.0, 22.0, 7.0    # [S] rodamiento 608ZZ (ISO)
ROD_LABIO_D = 19.0      # el asiento termina en un labio de 1 mm (Ø19) que retiene el rodamiento

MOD_TR = 1.5
Z_DIENTES = 16
DC_TR = MOD_TR * Z_DIENTES            # 24
ANG_MOT_TR = 30.0                     # el motor de traccion queda 30 grados POR ENCIMA de la linea eje-frente (libera la bandeja)
Y_MOTOR_TR = DC_TR * math.cos(math.radians(ANG_MOT_TR))       # 20.78
Z_MOTOR_TR = Z_EJE + DC_TR * math.sin(math.radians(ANG_MOT_TR))   # 41.0

FASE_ENG_MOTOR = 15.0   # giro (grados) de los dientes del engrane de motor respecto a su agujero D para que engrane con el del eje (linea de centros a 30 grados)
X_PLACA_MOTOR0, X_PLACA_MOTOR1 = 70.0, 73.0       # placa de aluminio 3 mm
X_ENG0 = 73.5
ENG_CARA_EJE, ENG_CARA_MOTOR = 8.0, 5.0
CUELLO_EJE, CUELLO_MOTOR = 5.0, 3.0               # cuellos HACIA AFUERA (para no chocar con la bandeja)
X_CHUM0, X_CHUM1 = 87.0, 95.0                     # chumacera: placa de 3 mm + disco de 8 mm (7 del rodamiento + 1 de labio)
X_CHUM_PLACA1 = X_CHUM0 + 3.0
SEP_HEX_LARGO = X_CHUM0 - X_PLACA_MOTOR1          # 14
# 3 orejas de la chumacera (y, z) relativas al eje trasero: rodean el motor y la linea de engranes, a >= 16.5 mm de ambos centros
SEP_PATRON = [(-4.0, 20.0), (32.0, 32.0), (38.0, -3.0)]
R_CHUM_DISCO = 13.0
# --- Topes axiales de la traccion (rev3b): collar con prisionero + arandelas de empuje ---
COLLAR_OD, COLLAR_L = 12.4, 6.0              # collar de acero Ø12.4 x 6 con agujero D Ø8 y prisionero M3x3 (mismo cuello que el engrane)
COLLAR_X0 = X_CHUM0 - 0.2 - COLLAR_L          # 80.8: a 0.2 mm de la cara interior de la chumacera (se usa con signo - en el lado izquierdo)
ARAN_EJE_OD, ARAN_EJE_ID, ARAN_EJE_T = 12.0, 8.4, 0.2     # entre el cuello del engrane de eje y la chumacera derecha (hueco 0.5 -> 0.15+0.15 libres)
ARAN_MOT_OD, ARAN_MOT_ID, ARAN_MOT_T = 8.0, 4.3, 0.4      # entre la placa del motor (x = 73) y la cara del engrane del motor (x = 73.5)
PRIS_L = 3.0            # largo del tramo roscado del prisionero M3 que apoya en el plano D
CUELLO_R_EJE = EJE_PLANO_DIST + PRIS_L                      # 6.2
CUELLO_R_MOTOR = MOT_EJE_PLANO - MOT_EJE_D / 2.0 + PRIS_L   # 1.5 + 3 = 4.5 (plano del eje del motor a 1.5 mm del centro)
MOT_EJE_PLANO_DIST = MOT_EJE_PLANO - MOT_EJE_D / 2.0        # 1.5

# --- ruedas (rodamiento + 2 placas de apriete + buje con prisionero) ---
HUB_E = 2.5                                         # espesor de cada placa de apriete
X_ROD0 = X_RUEDA - ROD_RUEDA_B / 2.0                # 98.5
X_ROD1 = X_RUEDA + ROD_RUEDA_B / 2.0                # 105.5
X_HUB_A0 = X_ROD0 - HUB_E                           # 96.0  (placa interior)
X_HUB_B1 = X_ROD1 + HUB_E                           # 108.0 (placa exterior)
BOSS_L = 8.0
X_BOSS1 = X_HUB_B1 + BOSS_L                         # 116
EJE_X_FIN = X_BOSS1 + 1.0                           # 117 -> eje de 234 mm
HUB_R_TRAS = 28.0       # las placas de la rueda motriz aprietan aro interior Y exterior del rodamiento (el rodamiento gira como un solido)
HUB_R_DEL = 25.0        # las de la rueda libre solo aprietan el aro interior; el exterior gira
HUB_ANILLO_RE, HUB_ANILLO_RI = ROD_RUEDA_D_INT / 2.0 - 0.05, 17.0
HUB_ANILLO_L = ROD_RUEDA_B - 0.1
HUB_TORN_R = 19.7
HUB_TORN_ANG = (30.0, 150.0, 270.0)
BOSS_R_TRAS = EJE_PLANO_DIST + 5.0     # 8.2: prisionero M3x5
BOSS_R_DEL = 2.5 + PRIS_L              # 5.5: prisionero M3x3 sobre el espigon redondo Ø5

# Soportes a la bandeja de las placas laterales del tren trasero (tacos de PLA con inserto M3 horizontal)
PAD_Y = (9.0, 29.5)
PAD_Z = 23.75
PAD_H = 8.0
PAD_X0 = 62.0
PAD_Z0, PAD_Z1 = Z_PISO1, Z_PISO1 + 8.0     # rev3b: taco hasta z=29 (pared del inserto 2.95 mm, agente B C5)

# ---------------------------------------------------------------------------------------------
# 3. Direccion
# ---------------------------------------------------------------------------------------------
SCRUB = 16.0
X_PIV = X_RUEDA - SCRUB                         # 86
K_PIV = 2.0 * X_PIV
ARM_R = 18.0       # rev3b: era 20.0 (agente A, C1: punto muerto y tope a 40 grados)
ARM_ALFA = math.radians(25.0)   # rev3b: era 30
E_RACK = 30.0
Y_ARM_DY = ARM_R * math.cos(ARM_ALFA)
BIELA_L = X_PIV - ARM_R * math.sin(ARM_ALFA) - E_RACK   # 46.0
MOD_DIR = 1.0
PINON_DIR_Z = 16
R_PRIM_PINON = MOD_DIR * PINON_DIR_Z / 2.0      # 8
CARRERA_MAX = 8.1   # rev3b: era 8.0

Z_PLACA_INF0, Z_PLACA_INF1 = 20.0 + DZ, 23.0 + DZ        # 26 / 29
Z_MANG0, Z_MANG1 = 26.0 + DZ, 44.0 + DZ                  # 32 / 50
Z_RACK0, Z_RACK1 = 36.0 + DZ, 44.0 + DZ
Z_BIELA0, Z_BIELA1 = 44.0 + DZ, 47.0 + DZ                # 50 / 53
Z_PLACA_SUP0, Z_PLACA_SUP1 = 48.0 + DZ, 51.0 + DZ        # 54 / 57
Z_PIVOTE0, Z_PIVOTE1 = Z_PLACA_INF0, Z_PLACA_SUP1        # el pivote es un tornillo M4: cabeza bajo la placa inferior, tuerca sobre la superior
Y_RACK_CENTRO = L - Y_ARM_DY
# pierna de la mangueta (baja el soporte del espigon Ø5 por FUERA del brazo de la placa inferior, que llega a X_PIV + 4.5)
LEG_X0, LEG_X1 = X_PIV + 5.5, X_PIV + 9.5               # 91.5 .. 95.5
LEG_HY = 5.5
LEG_Z0 = Z_EJE - 5.0                                     # 24
STUB_D = 5.0
CASQ_ABAJO = Z_MANG0 - Z_PLACA_INF1                      # 3 mm: casquillo del pivote bajo la mangueta
CASQ_ARRIBA = Z_PLACA_SUP0 - Z_MANG1                     # 4 mm: casquillo del pivote sobre la mangueta

RACK_BARRA_H = 7.0
RACK_LARGO = 76.0
RACK_N_DIENTES = 11
Y_PRIM_RACK = Y_RACK_CENTRO - (1.25 * MOD_DIR + RACK_BARRA_H / 2.0)
Y_PIN_PINON = Y_PRIM_RACK - R_PRIM_PINON

Z_MOT_DIR_CARA = Z_PLACA_SUP1
PINON_CARA_Z0 = Z_MOT_DIR_CARA - MOT_EJE_SALE
PINON_CARA_H, PINON_CUELLO_H = 5.0, 3.5

Z_MOT_DIR = 44.0 + DZ                            # 50: eje del motor de direccion y del piñon
Z_PRIM_RACK = Z_MOT_DIR - R_PRIM_PINON
Y_CARA_MD = Y_RACK_CENTRO - 7.5
Y_PUNTA_MD = Y_CARA_MD + MOT_EJE_SALE
PLACA_MD_ESP = 3.0
Z_RACK_FONDO = Z_PRIM_RACK - 1.25 * MOD_DIR - RACK_BARRA_H     # 33.75: fondo REAL de la barra de la cremallera
Z_RACK_EXT = 44.0 + DZ
Y_TAB_INF0 = 158.0
Y_PIE_SOPORTE = 166.0
Y_AZUL_C = 75.0

# cunas integradas (PLA) para las abrazaderas de los motores
CUNA_ESP = 10.0                                  # espesor de la cuna a lo largo del eje del motor
STRAP_ANCHO = 8.0
STRAP_T = 1.5
STRAP_RI = MOT_R + 0.1                           # 12.6
STRAP_TORN = STRAP_RI + STRAP_T + 3.3            # distancia eje-tornillo del pie = 17.4
CUNA_TR_X = (44.0, 18.0)                         # centros (x) de las cunas del motor de traccion
CUNA_DIR_Y = (124.0, 148.0)                      # centros (y) de las cunas del motor de direccion

# Guia de la cremallera (apoyo bajo los dientes + tope delantero), atornillada a la lengueta de la placa inferior
GUIA_X = 18.0
GUIA_Y0, GUIA_Y1 = Y_RACK_CENTRO - 4.0 - 0.4, Y_RACK_CENTRO + 4.0 + 0.4 + 1.5    # a ambos lados de la cremallera (8 mm de ancho)

# ---------------------------------------------------------------------------------------------
# 4. Envolventes de componentes
# ---------------------------------------------------------------------------------------------
BAT_SAMSUNG = (140.0, 70.0, 15.0)
BAT_AZUL = (92.0, 58.0, 20.0)
L298N = (43.0, 43.0, 27.0)
TANG = (70.0, 26.0, 10.0)
PCB = (114.0, 100.0, 1.6)
HC06 = (37.0, 16.0, 6.0)
VL53 = (25.0, 12.2, 5.0)
SR04 = (45.0, 13.5, 20.0)
SERVO = (23.0, 12.5, 23.0)
BUZZER = (12.0, 9.5)                # [S] buzzer activo Ø12 x 9.5 (diametro, alto)
LED_5MM = (5.0, 8.6)                # [S] LED 5 mm (diametro, alto)
Y_RADAR = L + 12.0
MAST_RADAR = 13.0
# --- servo SG90 del radar [S]: cuerpo 22.2 x 11.8 x 22.7, orejas de 32.2 a 15.9 mm de la base (2.5 de espesor), agujeros Ø2 a 27.8,
#     eje a 5.9 mm del extremo del cuerpo, alto total ~31 con el estriado. Fuente: fichas SG90 (alto total 31 y cuerpo 22.2 x 11.8). MEDIR.
SG90_L, SG90_W, SG90_H = 22.2, 11.8, 22.7
SG90_OREJA_L, SG90_OREJA_Z, SG90_OREJA_E = 32.2, 15.9, 2.5
SG90_AGUJ_SEP, SG90_AGUJ_D = 27.8, 2.0
SG90_EJE_DESDE_EXTREMO = 5.9
SG90_TAPA_H, SG90_EJE_H = 4.0, 3.3        # tapa de engranes (Ø11.8) y estriado Ø4.8 sobre el cuerpo -> 22.7 + 4 + 3.3 = 30
SG90_CX = -(SG90_L / 2.0 - SG90_EJE_DESDE_EXTREMO)   # centro del cuerpo respecto al eje de salida (x): -5.2
# placa de PLA que sostiene el servo, sobre 2 mastiles de 13 mm atornillados a la placa superior de direccion
MAST_RADAR_XY = [(-14.0, L + 2.0), (14.0, L + 2.0)]
PLACA_SERVO_E = 4.0
Z_PLACA_SERVO0 = Z_PLACA_SUP1 + MAST_RADAR                    # 70
Z_PLACA_SERVO1 = Z_PLACA_SERVO0 + PLACA_SERVO_E               # 74: las orejas del servo apoyan aqui
Z_RADAR_SERVO0 = Z_PLACA_SERVO1 - SG90_OREJA_Z                # 58.1: base del cuerpo del servo (1.1 mm sobre la placa superior)
# bocina (horn) doble y soporte del HC-SR04
BOCINA_Z0 = Z_RADAR_SERVO0 + SG90_H + SG90_TAPA_H + 0.3       # 85.3: la bocina entra en el estriado
BOCINA_HUB_H, BOCINA_E, BOCINA_L = 4.0, 1.5, 32.0
Z_SOPORTE_RADAR0 = BOCINA_Z0 + BOCINA_HUB_H                   # 89.3: base del soporte del radar sobre la bocina
SOPORTE_RADAR_E = 3.0
Z_RADAR_SENSOR0 = Z_SOPORTE_RADAR0 + SOPORTE_RADAR_E          # 91.3: base del HC-SR04
RADAR_RADIO_BARRIDO = 26.2

VL53_FOV = 25.0
VL53_X = 28.0            # centro de cada VL53L0X (x = +-28): libre de los separadores de 25 (x = +-48) y del servo del radar
VL53_TILT = 0.0
VL53_Y = L + 12.5
# soporte vertical de los VL53L0X: la cara del PCB (lado trasero) queda en y = VL53_Y_PCB y el centro del sensor a z = VL53_ZC
VL53_Y_PCB = L + 10.0                 # 207: cara trasera del PCB
VL53_PCB_E = 1.6
VL53_ZC = Z_PLACA_INF1 + 3.0 + 3.0 + VL53[1] / 2.0     # 41.1: pie de 3 mm + repisa de 3 mm + medio sensor
VL53_TORN_DX, VL53_TORN_Y = 19.2, L + 11.0              # 2 tornillos M3x10 del pie (x = xs +- 19.2, y = 208): cabeza fuera de los rieles
Y_BATERIAS_C = 81.0
Z_SAMSUNG0 = Z_PISO1
Z_AZUL0 = Z_SAMSUNG0 + BAT_SAMSUNG[2] + 1.6
PUENTE_Y = (55.0, 95.0)             # puentes de PLA que retienen las baterias
PUENTE_ANCHO = 10.0

# ---------------------------------------------------------------------------------------------
# 5. Funciones de verificacion geometrica (Python puro)
# ---------------------------------------------------------------------------------------------
def ideal_exterior(di_deg, k, batalla=None):
    """Angulo exterior de Ackermann ideal (deg) para interior di_deg, distancia entre pivotes k."""
    b = L if batalla is None else batalla
    return math.degrees(math.atan(1.0 / (1.0 / math.tan(math.radians(di_deg)) + k / b)))


def radio_giro(di_deg, batalla=None, via=None):
    """Modelo de bicicleta: R = L / tan(delta_i) + t/2 (desde el centro del eje trasero)."""
    b = L if batalla is None else batalla
    t = VIA if via is None else via
    return b / math.tan(math.radians(di_deg)) + t / 2.0


def _resolver(s):
    """Para un desplazamiento s de la cremallera (s < 0: giro a la derecha) devuelve
    (delta_derecha, delta_izquierda) en grados, con biela rigida de largo BIELA_L."""
    yr = -ARM_R * math.cos(ARM_ALFA)
    def f_der(dl):
        bx = X_PIV - ARM_R * math.sin(ARM_ALFA + dl)
        by = -ARM_R * math.cos(ARM_ALFA + dl)
        return math.hypot(bx - (E_RACK + s), by - yr) - BIELA_L
    def f_izq(dl):
        bx = -X_PIV + ARM_R * math.sin(ARM_ALFA - dl)
        by = -ARM_R * math.cos(ARM_ALFA - dl)
        return math.hypot(bx - (-E_RACK + s), by - yr) - BIELA_L
    def biseccion(f, lo, hi):
        flo = f(lo)
        for _ in range(80):
            mid = (lo + hi) / 2.0
            if (f(mid) > 0) == (flo > 0):
                lo, flo = mid, f(mid)
            else:
                hi = mid
        return (lo + hi) / 2.0
    return math.degrees(biseccion(f_der, -0.2, 1.2)), math.degrees(biseccion(f_izq, -0.2, 1.2))


def carrera_para_interior(di_deg):
    """Carrera de cremallera |s| (mm) que produce di_deg en la rueda interior."""
    lo, hi = -40.0, 0.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        di, _do = _resolver(mid)
        if di > di_deg:
            lo = mid
        else:
            hi = mid
    return -mid


def tabla_direccion(angulos=(10, 20, 30, 35, 40)):
    filas = []
    for a in angulos:
        s = carrera_para_interior(a)
        di, do = _resolver(-s)
        ideal = ideal_exterior(di, K_PIV)
        filas.append(dict(interior=di, exterior=do, ideal=ideal, error=do - ideal, carrera=s,
                          giro_pinon=math.degrees(s / R_PRIM_PINON), R=radio_giro(di)))
    return filas


if __name__ == "__main__":
    print("BIELA_L = %.2f mm  | Y_RACK_CENTRO = %.2f | Y_PIN_PINON = %.2f | X_PIV = %d" % (BIELA_L, Y_RACK_CENTRO, Y_PIN_PINON, X_PIV))
    for f in tabla_direccion():
        print("interior %.1f  exterior %.2f  ideal %.2f  err %.2f  carrera %.2f mm  piñon %.0f deg  R=%.0f mm" %
              (f['interior'], f['exterior'], f['ideal'], f['error'], f['carrera'], f['giro_pinon'], f['R']))


# --- LLANTA DE CAUCHO (rev3b): banda que el usuario pone sobre el aro exterior del 6809 para agarrar el piso ---
LLANTA_E = 1.5   # termoencogible con adhesivo (3:1) sobre el rodamiento: ~1.5 mm de pared final [S] (el usuario aun no define el caucho)
LLANTA_D_INT = ROD_RUEDA_D_EXT       # 58 (queda a ras del aro exterior del rodamiento)
LLANTA_D_EXT = ROD_RUEDA_D_EXT + 2 * LLANTA_E
LLANTA_ANCHO = ROD_RUEDA_B           # 7 mm, igual al rodamiento
DZ_LLANTA = LLANTA_E                 # todo el carro sube 3 mm: el piso (z=0) queda bajo la llanta; el eje queda a 32 mm del piso
