# Resultados de verificar_r1.py (Python puro, sin SolidWorks)

## 1. Piezas: dos metodos de volumen + masa

| Pieza | Cant. | Material | Vol. formula (mm3) | Vol. trama (mm3) | Dif. % | Masa c/u (g) | Estado Python |
|---|---:|---|---:|---:|---:|---:|---|
| R1-01D_chumacera_Al | 1 | aluminio | 5506.4 | 5508.7 | 0.042 | 14.9 | OK |
| R1-01I_chumacera_Al | 1 | aluminio | 5506.4 | 5508.7 | 0.042 | 14.9 | OK |
| R1-01R_rodamiento_626ZZ | 2 | comprada | 1530.8 | 1530.9 | 0.005 | 8.0 | OK |
| R1-02_eje_trasero | 1 | acero | 6075.9 | 6075.7 | 0.003 | 47.7 | OK |
| R1-03A_engrane_eje_16T | 1 | acero | 3868.7 | 3869.0 | 0.009 | 30.4 | OK |
| R1-03B_engrane_motor_16T | 1 | acero | 2376.5 | 2377.1 | 0.026 | 18.7 | OK |
| R1-04D_placa_motor_Al | 1 | aluminio | 3538.6 | 3537.6 | 0.027 | 9.6 | OK |
| R1-04I_placa_apoyo_Al | 1 | aluminio | 3714.9 | 3714.0 | 0.025 | 10.0 | OK |
| R1-04S_sep_hex_10 | 6 | acero | 213.4 | 213.5 | 0.004 | 1.7 | OK |
| R1-04S_sep_hex_5 | 4 | acero | 106.7 | 106.7 | 0.004 | 0.8 | OK |
| R1-04S_sep_hex_25 | 4 | acero | 533.6 | 533.6 | 0.004 | 4.2 | OK |
| R1-04S_sep_hex_38 | 4 | acero | 811.1 | 811.1 | 0.004 | 6.4 | OK |
| R1-04S_sep_hex_13 | 2 | acero | 277.5 | 277.5 | 0.004 | 2.2 | OK |
| R1-05A_cremallera_m1 | 1 | aluminio | 4457.8 | 4469.7 | 0.267 | 12.0 | OK |
| R1-05B_pinon_direccion_16T | 1 | acero | 1166.2 | 1166.1 | 0.008 | 9.2 | OK |
| R1-05C_biela_acero | 2 | acero | 1205.4 | 1202.6 | 0.226 | 9.5 | OK |
| R1-05D_pivote_acero_D4 | 2 | acero | 388.4 | 388.5 | 0.018 | 3.0 | OK |
| R1-05E_eje_rueda_del_D5 | 2 | acero | 479.7 | 480.0 | 0.059 | 3.8 | OK |
| R1-06D_mangueta_Al | 1 | aluminio | 4708.5 | 4710.7 | 0.046 | 12.7 | OK |
| R1-06I_mangueta_Al | 1 | aluminio | 4708.5 | 4708.6 | 0.003 | 12.7 | OK |
| R1-07A_placa_dir_inf_Al | 1 | aluminio | 7899.2 | 7940.1 | 0.517 | 21.3 | OK |
| R1-07B_placa_dir_sup_Al | 1 | aluminio | 20455.2 | 20470.0 | 0.073 | 55.2 | OK |
| R1-08A_bandeja_base_PLA | 1 | PLA | 93977.0 | 93802.1 | 0.186 | 69.9 | OK |
| R1-08B_deck_computo_PLA | 1 | PLA | 30203.7 | 30203.9 | 0.001 | 22.5 | OK |
| R1-09A_env_JGA25-130 | 1 | envolvente | 31512.5 | 31512.6 | 0.000 | 100.0 | OK |
| R1-09B_env_JGA25-60 | 1 | envolvente | 31512.5 | 31512.6 | 0.000 | 100.0 | OK |
| R1-09C_rueda_trasera_64x22 | 2 | comprada | 70103.0 | 70104.9 | 0.003 | 21.0 | OK |
| R1-09D_rueda_delantera_64x22 | 2 | comprada | 70292.5 | 70297.6 | 0.007 | 21.0 | OK |
| R1-09E_bateria_samsung | 1 | envolvente | 147000.0 | 147000.0 | 0.000 | 0.0 | OK |
| R1-09F_caja_azul | 1 | envolvente | 106720.0 | 106646.4 | 0.069 | 0.0 | OK |
| R1-09G_L298N | 1 | envolvente | 49923.0 | 49923.0 | 0.000 | 0.0 | OK |
| R1-09H_Tang_Nano_9K | 1 | envolvente | 18200.0 | 18184.4 | 0.085 | 0.0 | OK |
| R1-09I_PCB_114x100 | 1 | envolvente | 18240.0 | 18229.1 | 0.060 | 0.0 | OK |
| R1-09J_HC06_acostado | 1 | envolvente | 3552.0 | 3550.3 | 0.049 | 0.0 | OK |
| R1-09K_VL53L0X | 2 | envolvente | 1525.0 | 1524.3 | 0.046 | 0.0 | OK |
| R1-09L_servo_radar | 1 | envolvente | 6612.5 | 6610.7 | 0.027 | 0.0 | OK |
| R1-09M_HC-SR04 | 1 | envolvente | 12150.0 | 12150.0 | 0.000 | 0.0 | OK |

Resultado: 37 piezas, TODAS pasan (dif. <= tolerancia y contornos sin auto-interseccion)

## 2. Colocaciones y dimensiones totales

Rotaciones impropias (det != +1): 0
Caja global del carro (radar incluido): X -113.0..113.0 (226.0 mm), Y -32.0..192.0 (224.0 mm), Z 0..118.5 mm
Cuerpo (bandeja) 160 de ancho central; largo de bandeja 196 mm (y -16..180); vs chasis anterior 200 x 300 (310 segun el informe)

## 3. Pila axial del tren trasero (lado derecho, x en mm)

- placa de motor (Al)                          x =   70.0 ..   73.0
- cuello del engrane de eje (inboard)          x =   67.5 ..   73.5
- engrane de eje 16T (cara 8)                  x =   73.5 ..   81.5
- engrane de motor 16T (cara 5)                x =   73.5 ..   78.5
- cuello del engrane de motor                  x =   78.5 ..   81.5
- chumacera de aluminio + rodamiento 626ZZ     x =   83.0 ..   89.0
- rueda trasera (Ø64 x 22)                     x =   91.0 ..  113.0

- punta del eje del motor: x = 81.5 (cara del reductor en 70.0 + 11.5 de eje) | fin del engrane de eje: 81.5
- holgura engrane -> chumacera: 1.5 mm | chumacera -> rueda: 2.0 mm | punta eje motor vs cara chumacera: 1.5 mm
- distancia entre centros engranes: 24.0 mm (= m x Z = 1.5 x 16)
- luz entre el cuerpo del motor (Ø25) y el eje (Ø6): 8.5 mm
- luz de los separadores de la chumacera al cuerpo del motor: 3.2, 3.2, 2.8 mm (cabeza de tornillo Ø5.5 incluida)
- flecha del eje Ø6 en el engrane, carga nominal 0.9 kgf.cm: 0.0023 mm | al bloqueo 4.4 kgf.cm: 0.011 mm (2o corte, eje D4: 0.31 / 1.50 mm)

## 4. Direccion (Ackermann, modelo de bicicleta) y barrido de ruedas

Pivotes a x = +-86 (K = 172 mm), brazo 20 mm a 30 grados atras-adentro, biela rigida de 46.0 mm, pasadores de la cremallera a +-30 mm, piñón Ø primitivo 16 mm.

| delta interior | delta exterior (mecanismo) | delta exterior ideal (K) | error | carrera cremallera | giro del piñón | R = L/tan(d)+t/2 (L=160, t=204) | R con el chasis anterior (L=197, t=223) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10.0 | 8.88 | 8.43 | +0.45 | 2.81 mm | 20 grados | 1009 mm | 1229 mm |
| 20.0 | 15.69 | 14.66 | +1.03 | 5.10 mm | 37 grados | 542 mm | 653 mm |
| 30.0 | 20.42 | 19.61 | +0.81 | 6.73 mm | 48 grados | 379 mm | 453 mm |
| 35.0 | 21.94 | 21.78 | +0.16 | 7.26 mm | 52 grados | 331 mm | 393 mm |
| 40.0 | 22.86 | 23.81 | -0.94 | 7.58 mm | 54 grados | 293 mm | 346 mm |

Carrera necesaria: 6.73 mm (30 grados), 7.26 mm (35 nominal), 7.58 mm (40 grados); carrera mecanica disponible +-8.0 mm. Longitud de brazo 20 mm (pivote -> pasador), biela 46.0 mm; NO hay ranura: la biela rigida reemplaza la ranura del 2o corte (con cremallera detras del eje y ranura la direccion saldria anti-Ackermann).

### Barrido de la rueda (choque 2D por nivel z, giro a la derecha; el giro a la izquierda es simétrico)

- 30 grados: rueda interior 30.0, exterior 20.4 | holgura de la esquina trasera-interior a la costilla delantera (x=67): 8.9 mm | SIN CHOQUES
- 35 grados: rueda interior 35.0, exterior 21.9 | holgura de la esquina trasera-interior a la costilla delantera (x=67): 6.6 mm | SIN CHOQUES
- 40 grados: rueda interior 40.0, exterior 22.9 | holgura de la esquina trasera-interior a la costilla delantera (x=67): 4.3 mm | SIN CHOQUES

Resultado barrido: sin choques 2D a 30/35/40 grados

## 4b. Cono del VL53L0X contra la rueda delantera (2D, a la altura del sensor)

FoV = 25 grados completos [RV: ST, hoja de datos VL53L0X DocID029104 Rev 1 (mayo 2016), seccion 5.1: 'VL53L0X system FOV is 25degrees'; el informe cita DS11555, que no se pudo abrir esta noche]. Semiangulo 12.5 grados. Vertice en el frente del sensor (y = 178.6). Margen > 0: la rueda queda FUERA del cono; < 0: la rueda entra en el cono y falsea la lectura.
Se prueba la rueda DERECHA con el sensor derecho (rueda interior en un giro a la derecha) y la rueda IZQUIERDA con el sensor izquierdo (rueda exterior); el giro a la izquierda es el espejo. Margen minimo de cada celda sobre 0, 30, 35 y 40 grados; * = la rueda entra en el cono.

| x del sensor | inclinacion hacia afuera | 0 grados | 30 grados | 35 grados | 40 grados | peor caso | lectura |
|---:|---:|---:|---:|---:|---:|---:|---|
| 40 | 0 | 63.0 | 58.6 | 58.0 | 57.6 | 57.6 | OK (margen >= 3 grados) |
| 40 | 10 | 53.0 | 48.6 | 48.0 | 47.6 | 47.6 | OK (margen >= 3 grados) |
| 40 | 20 | 43.0 | 38.6 | 38.0 | 37.6 | 37.6 | OK (margen >= 3 grados) |
| 45 | 0 | 61.5 | 57.0 | 56.3 | 55.9 | 55.9 | OK (margen >= 3 grados) |
| 45 | 10 | 51.5 | 47.0 | 46.3 | 45.9 | 45.9 | OK (margen >= 3 grados) |
| 45 | 20 | 41.5 | 37.0 | 36.3 | 35.9 | 35.9 | OK (margen >= 3 grados) |
| 50 | 0 | 59.6 | 53.9 | 53.5 | 53.4 | 53.4 | OK (margen >= 3 grados) |
| 50 | 10 | 49.6 | 43.9 | 43.5 | 43.4 | 43.4 | OK (margen >= 3 grados) |
| 50 | 20 | 39.6 | 33.9 | 33.5 | 33.4 | 33.4 | OK (margen >= 3 grados) |
| 55 | 0 | 57.4 | 49.7 | 49.2 | 48.9 | 48.9 | OK (margen >= 3 grados) |
| 55 | 10 | 47.4 | 39.7 | 39.2 | 38.9 | 38.9 | OK (margen >= 3 grados) |
| 55 | 20 | 37.4 | 29.7 | 29.2 | 28.9 | 28.9 | OK (margen >= 3 grados) |
| 60 | 0 | 54.4 | 44.0 | 43.2 | 42.8 | 42.8 | OK (margen >= 3 grados) |
| 60 | 10 | 44.4 | 34.0 | 33.2 | 32.8 | 32.8 | OK (margen >= 3 grados) |
| 60 | 20 | 34.4 | 24.0 | 23.2 | 22.8 | 22.8 | OK (margen >= 3 grados) |
| 65 | 0 | 50.6 | 35.9 | 34.6 | 33.8 | 33.8 | OK (margen >= 3 grados) |
| 65 | 10 | 40.6 | 25.9 | 24.6 | 23.8 | 23.8 | OK (margen >= 3 grados) |
| 65 | 20 | 30.6 | 15.9 | 14.6 | 13.8 | 13.8 | OK (margen >= 3 grados) |
| 70 | 0 | 45.3 | 24.0 | 21.9 | 20.6 | 20.6 | OK (margen >= 3 grados) |
| 70 | 10 | 35.3 | 14.0 | 11.9 | 10.6 | 10.6 | OK (margen >= 3 grados) |
| 70 | 20 | 25.3 | 4.0 | 1.9 | 0.6 | 0.6 | justo |

REGLA DE MONTAJE [S: margen minimo de 3 grados elegido por Renata]: con inclinacion 0 grados, x maximo = 70.0 mm; con 10 grados, x maximo = 70.0 mm; con 20 grados, x maximo = 65.0 mm. Se usa x = 50 mm y 0 grados (ya en r1_params.py: VL53_X, VL53_TILT).

## 5. Distribucion y niveles (principios F1TENTH)

- bateria_samsung  x -70..70, y 46..116, z 15.0..30.0 -> dentro del cuerpo central (rampas y costillas libres)
- caja_azul        x -46..46, y 52..110, z 31.6..51.6 -> dentro del cuerpo central (rampas y costillas libres)
- motor de traccion: x 2.5..70.0, y 11.5..36.5, z 19.5..44.5 (debajo del deck z=53.0 y detras de la bateria y=46)
- l298n  sobre la PCB: x -54..-10, y 4..48, tope z = 84.0 -> OK
- hc06   sobre la PCB: x 16..52, y 10..26, tope z = 63.0 -> OK
- tang   sobre la PCB: x -35..35, y 65..91, tope z = 67.0 -> OK
- PCB 114 x 100: x -57..57 (deck +-60), y 2..102 (deck 0..108; motor de direccion desde y=117.4)
- caja azul tope z = 51.6 vs deck z = 53.0 -> holgura 1.4 mm
- motor de direccion (vertical): y 117.4..142.4, z 51.0..118.5 -> es el punto mas alto del bloque inferior; el deck (y<=108) no lo toca
- radar HC-SR04 (parte BASE; servo pendiente de confirmacion escrita): z 89.0..109.0 | motor de direccion (vertical) llega a z = 118.5: el motor es el punto mas alto del carro (sube la altura total); para que el radar sea el mas alto habria que alargar el mastil de 13 a 24 mm. El motor esta DETRAS del sensor (y 142 vs 172), asi que no tapa su vista horizontal al frente.
- campo del radar: eje a y=172; el motor de direccion esta a 29.6 mm del eje; radio de barrido 26.2 mm -> holgura 3.4 mm OK
- VL53L0X derecho: x 37.5..62.5 (el cilindro de barrido del radar llega a |x| = 26.2 -> separacion 11.3 mm)

## 6. Interferencia entre cajas globales (AABB) fuera de contactos esperados

- engrane_eje <-> placa_motor: solape de cajas 3.0 x 6.3 x 26.7 mm (REVISAR: puede ser falso positivo por caja envolvente)
- engrane_eje <-> motor_traccion: solape de cajas 2.5 x 1.8 x 25.0 mm (REVISAR: puede ser falso positivo por caja envolvente)
- engrane_eje <-> sep10_der_0: solape de cajas 8.5 x 4.1 x 2.5 mm (REVISAR: puede ser falso positivo por caja envolvente)
- engrane_motor <-> sep10_der_0: solape de cajas 8.0 x 4.2 x 2.7 mm (REVISAR: puede ser falso positivo por caja envolvente)
- engrane_motor <-> sep10_der_1: solape de cajas 8.0 x 4.2 x 2.7 mm (REVISAR: puede ser falso positivo por caja envolvente)

## 7. Tabla de masas y centro de masa (aproximado)

| Concepto | Cant. | Masa unitaria (g) | Total (g) | Calidad |
|---|---:|---:|---:|---|
| R1-01D_chumacera_Al | 1 | 14.9 | 14.9 | [S] densidad 2.70 |
| R1-01I_chumacera_Al | 1 | 14.9 | 14.9 | [S] densidad 2.70 |
| R1-01R_rodamiento_626ZZ | 2 | 8.0 | 16.0 | [S] |
| R1-02_eje_trasero | 1 | 47.7 | 47.7 | [S] densidad 7.85 |
| R1-03A_engrane_eje_16T | 1 | 30.4 | 30.4 | [S] densidad 7.85 |
| R1-03B_engrane_motor_16T | 1 | 18.7 | 18.7 | [S] densidad 7.85 |
| R1-04D_placa_motor_Al | 1 | 9.6 | 9.6 | [S] densidad 2.70 |
| R1-04I_placa_apoyo_Al | 1 | 10.0 | 10.0 | [S] densidad 2.70 |
| R1-04S_sep_hex_10 | 6 | 1.7 | 10.1 | [S] densidad 7.85 |
| R1-04S_sep_hex_5 | 4 | 0.8 | 3.4 | [S] densidad 7.85 |
| R1-04S_sep_hex_25 | 4 | 4.2 | 16.8 | [S] densidad 7.85 |
| R1-04S_sep_hex_38 | 4 | 6.4 | 25.5 | [S] densidad 7.85 |
| R1-04S_sep_hex_13 | 2 | 2.2 | 4.4 | [S] densidad 7.85 |
| R1-05A_cremallera_m1 | 1 | 12.0 | 12.0 | [S] densidad 2.70 |
| R1-05B_pinon_direccion_16T | 1 | 9.2 | 9.2 | [S] densidad 7.85 |
| R1-05C_biela_acero | 2 | 9.5 | 18.9 | [S] densidad 7.85 |
| R1-05D_pivote_acero_D4 | 2 | 3.0 | 6.1 | [S] densidad 7.85 |
| R1-05E_eje_rueda_del_D5 | 2 | 3.8 | 7.5 | [S] densidad 7.85 |
| R1-06D_mangueta_Al | 1 | 12.7 | 12.7 | [S] densidad 2.70 |
| R1-06I_mangueta_Al | 1 | 12.7 | 12.7 | [S] densidad 2.70 |
| R1-07A_placa_dir_inf_Al | 1 | 21.3 | 21.3 | [S] densidad 2.70 |
| R1-07B_placa_dir_sup_Al | 1 | 55.2 | 55.2 | [S] densidad 2.70 |
| R1-08A_bandeja_base_PLA | 1 | 69.9 | 69.9 | [S] relleno efectivo 60 % |
| R1-08B_deck_computo_PLA | 1 | 22.5 | 22.5 | [S] relleno efectivo 60 % |
| R1-09C_rueda_trasera_64x22 | 2 | 21.0 | 42.0 | [RV] medida |
| R1-09D_rueda_delantera_64x22 | 2 | 21.0 | 42.0 | [RV] medida |

Subtotales: metal (acero + aluminio) 362 g | PLA 92 g | ruedas 92 g [RV] | rodamientos 16 g [S]

Pendientes de PESAR (no hay dato; el total NO cierra con 1357 g hasta pesarlos): motores JGA25-130 y JGA25-60, baterias Samsung y caja azul (34 y 60 g [D] parecen bajas), Tang Nano 9K, L298N, PCB, HC-06, 2 VL53L0X, cableado, tornilleria M3, insertos.

- Escenario A: baterias medidas (34+60) y motores 100 g c/u [S, ficha 90-110 g]: total ~ 1071 g (metal+PLA+ruedas+rodamientos 562 + baterias 94 + motores 200 + electronica/cables 170 + tornilleria 45)
- Escenario B: baterias tipicas ~200+150 g [S] y motores 100 g c/u [S]: total ~ 1327 g (metal+PLA+ruedas+rodamientos 562 + baterias 350 + motores 200 + electronica/cables 170 + tornilleria 45)
- Referencia: 2o corte pesaba 1357 g (±5 %). La comparacion con R1 solo es valida cuando se pesen las baterias y la electronica.

Imagenes de esquema escritas en imagenes_python/ (R1_vista_superior.png, R1_vista_lateral.png, R1_direccion_0_35_40.png).

RESUMEN: piezas OK | pila axial OK | barrido OK | distribucion OK
