# -*- coding: utf-8 -*-
"""
r1_params.py - Parametros UNICOS del DK72-R1 (todas las piezas, el ensamble y el verificador lo importan).

Unidades: mm, grados, g.   Convencion de rotulos:  [RV] requisito verificado, [I] interpretacion,
[S] supuesto (con la medida a confirmar), [D] desconocido.

SISTEMA DE COORDENADAS GLOBAL DEL CARRO (documentado para el ensamble):
    origen : punto medio del EJE TRASERO, sobre el plano medio del carro, proyectado al PISO
    +X     : hacia la derecha del carro
    +Y     : hacia el FRENTE
    +Z     : hacia arriba (z = 0 es el piso)
Eje trasero: y = 0, z = 32.   Eje delantero: y = L, z = 32.

Cada pieza se modela en su sistema LOCAL (boceto en el plano Alzado XY, extrusion en +Z, como en sw_base.py)
y el ensamble la coloca con una rotacion + traslacion (ver PLACEMENTS en ensamble_r1.py).
"""
import math
import os

# ---------------------------------------------------------------------------------------------
# 0. Datos medidos / de ficha
# ---------------------------------------------------------------------------------------------
D_RUEDA = 64.0          # [RV] medida de Santiago
R_RUEDA = D_RUEDA / 2.0
M_RUEDA_G = 21.0        # [RV]
W_RUEDA = 22.0          # [I] deducido de 245 (ancho total) - 223 (via) = 22; confirmar con calibrador
Z_EJE = R_RUEDA         # eje de rueda a 32 mm del piso (la rueda toca el piso)

# Motor JGA25 (plano del vendedor, imagen JGA25-130RPM-DIMENTIONS) [RV]
MOT_D = 25.0            # cuerpo Ø25
MOT_EJE_D = 4.0         # eje Ø4 con plano de 3.5 mm de lado a lado
MOT_EJE_PLANO = 3.5
MOT_EJE_SALE = 11.5     # del frente del reductor a la punta del eje
MOT_HOMBRO_D = 7.0      # resalte Ø7 junto a la cara
MOT_HOMBRO_H = 2.5
MOT_M3_SEP = 17.0       # 2 x M3 separados 17 mm
MOT_CAJA_30_8 = 30.8    # tramo del motor (plano)
MOT_TRAS = 4.0          # terminales traseros (plano)
# "L" (largo del reductor) DEPENDE de la relacion de reduccion: el plano de Seeed (JGA25_datasheet.PDF pag. 2) da L = 21 mm SOLO para la variante de
# 350 rpm; los motores 130 y 60 rpm llevan mas etapas y son mas largos [RV: plano]. El modelo del Corte 2 (STL Motor_Traccion_JGA25, medido:
# Ø25 x 63.5 mm desde la cara de montaje) sugiere L = 28.7 (63.5 = L + 30.8 + 4) o 32.7 (63.5 = L + 30.8) [I]; la ficha tecnica da 70-85 mm de
# largo total con encoder (11.5 de eje + L + 34.8 => L entre 24 y 38.7) [RV: Fichatecnica_JGA25.pdf]. NO medido con calibrador [D].
# Valor de DISEÑO = 32.7 (el mas largo y por tanto el mas conservador); se puede cambiar con la variable de entorno R1_MOT_L.
MOT_L_REDUCTOR = float(os.environ.get("R1_MOT_L", "32.7"))
M_MOTOR_G = 100.0       # [S] ficha tecnica: 90-110 g por motor (Fichatecnica_JGA25.pdf); pesar
MOT_LARGO = MOT_L_REDUCTOR + MOT_CAJA_30_8 + MOT_TRAS   # cara del reductor -> cola (sin el eje)

# ---------------------------------------------------------------------------------------------
# 1. DECISIONES DE GEOMETRIA (decision de Santiago/Patricia: Renata elige batalla y largo)
# ---------------------------------------------------------------------------------------------
L = 160.0               # batalla (centro eje trasero -> centro eje delantero)  [decision R1]
VIA = 204.0             # via entre centros de rueda  [decision R1]
X_RUEDA = VIA / 2.0     # 102
ANCHO_CUERPO = 160.0    # [RV] meta del equipo
ANG_NOMINAL = 35.0      # grados interiores nominales
ANG_MAX = 40.0          # tope ajustable maximo

# Cuerpo (planta). Tres tramos: modulo trasero, cuerpo central, modulo delantero.
Y_ATRAS = -16.0
Y_ADELANTE = L + 20.0   # 180
HW_TRAS = 70.0          # semi-ancho del modulo trasero
HW_MEDIO = 80.0         # semi-ancho del cuerpo central (160 mm)
HW_DEL = 67.0           # semi-ancho del modulo delantero (pasos de rueda para 35-40 grados)
Y_MEDIO_0 = 40.0        # el cuerpo central empieza a y = 40 (rampa de 10 mm hasta 50)
Y_MEDIO_1 = 118.0       # y termina a 118 (rampa hasta 131)

# Niveles (z desde el piso)
Z_PISO0, Z_PISO1 = 12.0, 15.0            # bandeja base PLA, 3 mm
Z_COSTILLA1 = 23.0                       # costillas hasta z = 23
Z_DECK0, Z_DECK1 = 53.0, 55.4            # cubierta intermedia (computo), PLA 2.4 mm
Z_PCB0, Z_PCB1 = Z_DECK1, Z_DECK1 + 1.6

# ---------------------------------------------------------------------------------------------
# 2. Tren trasero (acero) - de adentro hacia afuera sobre el lado DERECHO (x > 0)
# ---------------------------------------------------------------------------------------------
EJE_D = 6.0             # eje de acero Ø6 (SUPUESTO elegido por Renata; ver README)
EJE_PLANO_ACROSS = 5.5  # [S] D-cut: 5.5 mm de lado a lado (plano a 2.5 mm del centro); medir con el eje comprado
EJE_X_FIN = 112.0       # el eje va de x = -112 a x = +112 (224 mm)
ROD_D_INT, ROD_D_EXT, ROD_ANCHO = 6.0, 19.0, 6.0   # [S] serie 626ZZ (ISO); confirmar con calibrador

MOD_TR = 1.5            # [S] modulo de los piñones de acero 16T (m = Ø exterior / 18; MEDIR)
Z_DIENTES = 16
DC_TR = MOD_TR * Z_DIENTES            # distancia entre centros 1:1 = 24 mm
Y_MOTOR_TR = DC_TR                    # motor de traccion a y = 24 (eje del motor paralelo al eje trasero)

X_PLACA_MOTOR0, X_PLACA_MOTOR1 = 70.0, 73.0       # placa de aluminio 3 mm (cara del reductor en x = 70)
X_ENG0 = 73.5                                       # inicio de los engranes (hacia +x)
ENG_CARA_EJE, ENG_CARA_MOTOR = 8.0, 5.0             # ancho de cara
CUELLO_EJE, CUELLO_MOTOR = 6.0, 3.0                 # cuello para prisionero M3 (eje: hacia adentro; motor: hacia afuera)
X_CHUM0, X_CHUM1 = 83.0, 89.0                       # chumacera de aluminio 6 mm
X_RUEDA_INT = X_RUEDA - W_RUEDA / 2.0               # 91 : cara interior de la rueda
X_RUEDA_EXT = X_RUEDA + W_RUEDA / 2.0               # 113
SEP_HEX_LARGO = X_CHUM0 - X_PLACA_MOTOR1            # 10 mm entre placa y chumacera
# patron de 3 separadores (y, z relativos al eje trasero y=0, z=32), ver 'patas' de la chumacera
SEP_PATRON = [(12.0, 14.0), (36.0, 14.0), (24.0, -18.0)]
D_M3_PASA = 3.2         # [RV] skill tolerancias
D_M3_INSERTO_PILOTO = 4.1   # centro del rango 4.0-4.2 de la guia de clase [fuente: guia F1TENTH de Santiago]
D_M4_PASA = 4.2
HOL_ROD_METAL = 0.0     # asiento en aluminio rectificado/escariado: Ø19.00 H7 [S]; en PLA seria +0.175

# ---------------------------------------------------------------------------------------------
# 3. Direccion: cremallera corta DETRAS del eje delantero + bielas rigidas (cinematica de varilla)
# ---------------------------------------------------------------------------------------------
SCRUB = 16.0                                    # pivote 16 mm hacia adentro del centro de rueda
X_PIV = X_RUEDA - SCRUB                         # 86
K_PIV = 2.0 * X_PIV                             # 172 distancia entre pivotes
ARM_R = 20.0                                    # longitud del brazo (pivote -> pasador de la biela)
ARM_ALFA = math.radians(30.0)                   # angulo del brazo (adentro-atras) respecto a -Y
E_RACK = 30.0                                   # pasadores de la cremallera a +-30 mm
Y_ARM_DY = ARM_R * math.cos(ARM_ALFA)           # 17.32 mm detras del eje delantero
BIELA_L = X_PIV - ARM_R * math.sin(ARM_ALFA) - E_RACK   # 46.0 mm centro a centro
MOD_DIR = 1.0                                   # [S] modulo piñon/cremallera de direccion
PINON_DIR_Z = 16                                # piñon 16T (acero)
R_PRIM_PINON = MOD_DIR * PINON_DIR_Z / 2.0      # 8 mm
CARRERA_MAX = 8.0                               # carrera mecanica disponible +-8 mm (tope duro ajustable)

# Alturas de la capa de direccion
Z_PLACA_INF0, Z_PLACA_INF1 = 20.0, 23.0
Z_MANG0, Z_MANG1 = 26.0, 44.0                   # cuerpo de la mangueta (18 mm de apoyo del pivote)
Z_RACK0, Z_RACK1 = 36.0, 44.0                   # cremallera y lengueta del brazo (8 mm)
Z_BIELA0, Z_BIELA1 = 44.0, 47.0                 # bielas planas sobre cremallera y lengueta
Z_PLACA_SUP0, Z_PLACA_SUP1 = 48.0, 51.0
Z_PIVOTE0, Z_PIVOTE1 = 20.0, 51.0               # perno de pivote Ø4
Y_RACK_CENTRO = L - Y_ARM_DY                    # 142.68 (eje de la cremallera/pasadores)
Y_PIN_PINON = None                              # se calcula mas abajo

# Cremallera (ver r1_lib.rack_profile): linea primitiva en Y_PRIM_RACK, barra de 9 mm bajo la raiz
RACK_BARRA_H = 7.0
RACK_LARGO = 76.0
RACK_N_DIENTES = 11
# La cremallera va con los dientes hacia ATRAS (-Y) y el piñon/motor de direccion DETRAS de ella: asi el frente queda
# libre para el barrido del sensor. Linea primitiva: Y_PRIM_RACK; barra por delante de ella.
Y_PRIM_RACK = Y_RACK_CENTRO - (1.25 * MOD_DIR + RACK_BARRA_H / 2.0)   # tal que el centro de la barra = Y_RACK_CENTRO
Y_PIN_PINON = Y_PRIM_RACK - R_PRIM_PINON        # eje vertical del piñon / motor de direccion (x = 0)

Z_MOT_DIR_CARA = Z_PLACA_SUP1                   # cara del reductor del motor de direccion apoyada sobre la placa superior
# punta del eje = cara - 11.5 ; piñon (cara 5) en la punta, cuello 3.5 contra la placa
PINON_CARA_Z0 = Z_MOT_DIR_CARA - MOT_EJE_SALE   # 39.5
PINON_CARA_H, PINON_CUELLO_H = 5.0, 3.5

# ---------------------------------------------------------------------------------------------
# 4. Envolventes de componentes (bloques de volumen) - decision (c) de Patricia
# ---------------------------------------------------------------------------------------------
BAT_SAMSUNG = (140.0, 70.0, 15.0)   # X, Y, Z  [RV huella 140x70; espesor 15 = S, MEDIR]
BAT_AZUL = (92.0, 58.0, 20.0)       # [RV huella 58x92; espesor 20 = S, MEDIR]
L298N = (43.0, 43.0, 27.0)          # [RV dado por Patricia]
TANG = (70.0, 26.0, 10.0)           # [RV dado por Patricia]
PCB = (114.0, 100.0, 1.6)           # X, Y, Z   [RV informe: 114 x 100 mm; 114 se pone a lo ancho]
HC06 = (37.0, 16.0, 6.0)            # [S] HC-06 acostado; MEDIR
VL53 = (25.0, 12.2, 5.0)            # [RV huella 25 x 12.2; alto 5 = S]
SR04 = (45.0, 13.5, 20.0)           # X ancho, Y fondo, Z alto [RV plano: placa 45x20, 1.5 + capsulas 12]
SERVO = (23.0, 12.5, 23.0)          # [S] servo tipo micro; MEDIR el real
Y_RADAR = 172.0                     # eje vertical del barrido (>= 26 mm de radio + 3 de holgura delante del motor de direccion)
MAST_RADAR = 13.0                   # largo del mastil (separador hexagonal) del radar
Z_RADAR_SERVO0 = 51.0 + MAST_RADAR  # base del servo (mastil sobre la placa superior, z = 51)
Z_RADAR_SENSOR0 = Z_RADAR_SERVO0 + SERVO[2] + 2.0   # sensor sobre la bocina
RADAR_RADIO_BARRIDO = 26.2          # radio de la placa+capsulas al girar sobre su eje

VL53_FOV = 25.0                     # grados, angulo COMPLETO del campo de vision [RV: ST VL53L0X datasheet DocID029104 Rev 1 (mayo 2016), seccion 5.1,
                                    # 'VL53L0X system FOV is 25degrees', pag. 25/40]
VL53_X = 50.0                       # |x| del centro de cada VL53L0X (regla de montaje: ver ORDEN_NOCHE.md / verificar_r1.py seccion 4b)
VL53_TILT = 0.0                     # inclinacion hacia AFUERA en grados (giro alrededor de Z)
VL53_Y = 172.5                      # centro en Y del modulo (frente del modulo en y = 172.5 + 6.1)
Y_BATERIAS_C = 81.0                 # centro en Y de la zona de baterias (Samsung: y 46..116)
Z_SAMSUNG0 = Z_PISO1
Z_AZUL0 = Z_SAMSUNG0 + BAT_SAMSUNG[2] + 1.6   # sobre la Samsung con placa separadora de 1.6 mm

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
