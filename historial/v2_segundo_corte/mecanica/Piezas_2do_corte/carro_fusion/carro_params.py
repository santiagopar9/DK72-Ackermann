# -*- coding: utf-8 -*-
# Parametros compartidos del carro Ackermann (todas las piezas importan este modulo). Medidas en mm.
# Sistema de coordenadas: origen centro de la placa, +Y frente, Z arriba, cara superior del chasis Z = 4.
import math

# ---- chasis ----
ANCHO_CHASIS, LARGO_CHASIS, ESP_CHASIS = 200.0, 300.0, 4.0

# ---- geometria Ackermann (datos del proyecto: pivotes a +-80, pasadores a +-71.45, brazo 22, wheelbase 190) ----
WHEELBASE = 190.0
X_PIVOTE = 80.0                       # kingpin (eje de giro de cada rueda delantera), X = +-80
Y_PIVOTE = 109.25                     # eje delantero (centro de las llantas delanteras)
X_PASADOR = 71.45                     # pasadores de la cremallera, X = +-71.45 (142.9 mm entre si)
R_BIELA = 22.0                        # distancia pivote -> pasador (centro de la ranura)
SEN_ALFA = (X_PIVOTE - X_PASADOR) / R_BIELA
ALFA = math.asin(SEN_ALFA)            # inclinacion del brazo hacia adentro (22.9 grados)
COS_ALFA = math.cos(ALFA)
# OJO: los pasadores van DELANTE del pivote (+Y). Con la cremallera detras del pivote la direccion sale anti-Ackermann
# (la rueda exterior gira mas que la interior); delante da el Ackermann exacto (19.9 / 15.5 grados a 7.5 mm).
Y_PASADOR = Y_PIVOTE + R_BIELA * COS_ALFA        # 129.52 mm
Y_TRAS = Y_PIVOTE - WHEELBASE                    # eje trasero: -80.75

# ---- altura de los ejes y llantas ----
Z_EJE = 27.0
D_LLANTA = 65.0
ANCHO_LLANTA = 20.0
# la llanta delantera empieza 1 mm despues del tope de la mangueta (pivote + 23.55)
X_LLANTA_INT = X_PIVOTE + 23.55 + 1.0            # 104.55 (cara interior de las 4 llantas)

# ---- varillas guia de la cremallera (detras de ella) ----
Y_VARILLA = Y_PASADOR - 4.0 - 7.5     # 118.02: 7.5 mm detras de la cara trasera de la cremallera

# ---- motor de direccion (acostado, eje a lo largo de Y) ----
Y_RACK0 = Y_PASADOR - 4.0             # la cremallera mide 8 mm de ancho en Y
Y_RACK1 = Y_PASADOR + 4.0
Y_CARA_MOTOR_DIR = Y_PASADOR - 8.0    # cara del reductor (el piñon ocupa Y = cara + 4 .. cara + 12)
Y_PINON = Y_CARA_MOTOR_DIR + 4.0

# ---- topes mecanicos de la cremallera ----
# Carrera necesaria +-7.5 mm; los bloques de las varillas (C y C2) son el tope duro a +-8.0 mm. Las correderas ocupan
# X = 35..47 (centradas a 41), asi que las caras de los bloques quedan a 35-8 = 27 (interior) y 47+8 = 55 (exterior).
CARRERA_UTIL = 7.5
CARRERA_TOPE = 8.0
X_TOPE_INT = 35.0 - CARRERA_TOPE      # 27.0: cara exterior del bloque interior C2
X_TOPE_EXT = 47.0 + CARRERA_TOPE      # 55.0: cara interior del bloque exterior C

# ---- encoder magnetico AS5600 (frente al piñon) ----
D_CUBO_PINON, H_CUBO_PINON = 10.0, 4.0          # cubo frontal del piñon (Y = 133.52..137.52)
D_IMAN, H_IMAN = 6.0, 2.5                       # iman diametral
Y_PINON_FRENTE = Y_PINON + 8.0                  # cara frontal del engrane (punta del eje del motor)
Y_IMAN_CARA = Y_PINON_FRENTE + H_CUBO_PINON - 0.1     # cara del iman (0.1 mm hundida)
GAP_IMAN_IC = 2.0                               # distancia cara del iman -> cara superior del IC (recomendado 0.5 a 3 mm)
PCB_LADO, PCB_ESP = 23.0, 1.6
PCB_SEP = 17.0                                  # separacion de agujeros de montaje (17 x 17)
Y_PCB_FRENTE = Y_IMAN_CARA + GAP_IMAN_IC + 1.75 # cara de componentes del PCB (el IC sobresale 1.75 mm hacia -Y)
LARGO_CHASIS_FRENTE = 160.0                     # el chasis se alarga al frente hasta Y = 160 (atras sigue en -150)

# ---- motor de traccion (eje hacia -X, engranes en el centro X = -4..4) ----
Y_MOTOR_TRAC = Y_TRAS + 24.0
X_CARA_MOTOR_TRAC = 8.0               # cara del reductor; el eje de salida apunta a -X
X_ENGRANE = -4.0                      # los dos engranes ocupan X = -4 .. 4
