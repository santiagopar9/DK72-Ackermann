# Resultados de masas_cm.py (Python puro, sin SolidWorks)

Centro de masa respecto al sistema del carro: x lateral (+ derecha), y desde el EJE TRASERO hacia el frente, z desde el PISO. Objetivo de la bitacora: 45 % de la carga adelante => CM a 0.45 x L = 72 mm del eje trasero; |x| < 2 mm.

### Escenario A: baterias medidas (34 g y 60 g, sin asignar: Samsung 60 g, caja azul 34 g)

- Masa total 1106 g (peso 10.85 N) | CM: x = +7.4 mm, y = 75.4 mm (47 % de la longitud, objetivo 45 % = 72 mm), z = 41.9 mm
- Carga por eje: delantero 47 % (5.12 N), trasero 53 % (5.73 N); por rueda delantera 2.56 N, trasera 2.87 N (si x = 0)
- Sin radar (servo + HC-SR04 + mastil): masa 1084 g, z_cm = 41.1 mm -> el radar sube el CM 0.8 mm y lo mueve 2.0 mm hacia adelante
- con radar: h_cm = 41.9 mm | SSF = t/(2 h) = 204/(2 x 41.9) = **2.43** | aceleracion lateral de vuelco = g x SSF = 23.9 m/s2 (deslizamiento: mu g = 5.9 m/s2 con mu = 0.6 [S])

### Escenario B: baterias tipicas de su tipo (Samsung 200 g, caja azul 150 g) [S]

| Componente | Masa (g) | x (mm) | y (mm) | z (mm) | Fuente de la masa |
|---|---:|---:|---:|---:|---|
| bateria_samsung | 200.0 | 0.0 | 81.0 | 22.5 | [S]/[D] escenario |
| caja_azul | 150.0 | -0.0 | 81.0 | 41.6 | [S]/[D] escenario |
| motor_traccion | 100.0 | 38.3 | 24.0 | 32.0 | [S] ficha 90-110 g |
| motor_direccion | 100.0 | 0.0 | 129.9 | 82.7 | [S] ficha 90-110 g |
| bandeja_base | 69.9 | 0.3 | 82.3 | 14.1 | [S] 60 % relleno |
| placa_dir_sup | 55.2 | -0.1 | 144.3 | 49.5 | [S] 2.70 g/cm3 |
| eje_trasero | 47.7 | 0.0 | 0.0 | 31.9 | [S] 7.85 g/cm3 |
| pcb | 45.0 | -0.0 | 52.0 | 56.2 | [S] con componentes |
| tornilleria_inserts | 45.0 | 0.0 | 70.0 | 35.0 | [S] M3 de acero + insertos de latón, distribuido |
| cableado | 40.0 | 0.0 | 60.0 | 40.0 | [S] distribuido |
| engrane_eje | 30.4 | 76.6 | 0.0 | 32.0 | [S] 7.85 g/cm3 |
| l298n | 30.0 | -32.1 | 25.9 | 70.5 | [S] |
| deck_computo | 22.5 | -0.0 | 52.9 | 54.2 | [S] 60 % relleno |
| placa_dir_inf | 21.3 | -0.1 | 159.2 | 21.5 | [S] 2.70 g/cm3 |
| rueda_tras_der | 21.0 | 102.0 | -0.0 | 32.0 | [RV] |
| rueda_tras_izq | 21.0 | -102.0 | 0.0 | 32.0 | [RV] |
| rueda_del_der | 21.0 | 102.0 | 160.0 | 32.0 | [RV] |
| rueda_del_izq | 21.0 | -102.0 | 160.0 | 32.0 | [RV] |
| tang | 20.0 | -0.0 | 78.0 | 62.0 | [S] |
| engrane_motor | 18.7 | 76.3 | 24.0 | 32.0 | [S] 7.85 g/cm3 |
| chumacera_izq | 14.9 | -85.2 | 12.3 | 32.3 | [S] 2.70 g/cm3 |
| chumacera_der | 14.9 | 85.2 | 12.3 | 32.3 | [S] 2.70 g/cm3 |
| mangueta_der | 12.7 | 81.6 | 155.9 | 36.8 | [S] 2.70 g/cm3 |
| mangueta_izq | 12.7 | -81.6 | 155.9 | 36.8 | [S] 2.70 g/cm3 |
| cremallera | 12.0 | -0.0 | 142.4 | 40.0 | [S] 2.70 g/cm3 |
| mensula_L_direccion_Al | 12.0 | 0.0 | 113.9 | 60.0 | [S] aluminio 3 mm |
| placa_apoyo_izq | 10.0 | -71.5 | 24.0 | 30.0 | [S] 2.70 g/cm3 |
| cuna_traccion_Al | 10.0 | 54.0 | 24.0 | 22.0 | [S] bloque de aluminio 10 mm de ancho |
| placa_motor | 9.6 | 71.5 | 24.0 | 29.9 | [S] 2.70 g/cm3 |
| biela_der | 9.5 | 53.0 | 142.7 | 45.5 | [S] 7.85 g/cm3 |
| biela_izq | 9.5 | -53.0 | 142.7 | 45.5 | [S] 7.85 g/cm3 |
| abrazadera_traccion | 9.4 | 54.0 | 24.0 | 44.0 | [S] tira de acero 10 x 1.2 x 100 mm |
| abrazadera_direccion | 9.4 | 0.0 | 129.9 | 67.0 | [S] tira de acero 10 x 1.2 x 100 mm |
| pinon_dir | 9.2 | 0.0 | 130.0 | 42.8 | [S] 7.85 g/cm3 |
| servo_radar | 9.0 | -0.1 | 172.0 | 75.5 | [S] |
| hc_sr04 | 9.0 | -0.1 | 172.1 | 99.0 | [S] |
| rodamiento_der | 8.0 | 86.0 | -0.0 | 32.0 | [S] |
| rodamiento_izq | 8.0 | -86.0 | 0.0 | 32.0 | [S] |
| hc06 | 8.0 | 33.9 | 18.0 | 60.0 | [S] |
| arduino_nano_nido | 7.0 | 45.0 | 52.0 | 65.0 | [S] Arduino Nano; modelo [D] |
| sep38_-1_6 | 6.4 | -56.0 | 6.0 | 34.0 | [S] 7.85 g/cm3 |
| sep38_-1_42 | 6.4 | -56.0 | 42.0 | 34.0 | [S] 7.85 g/cm3 |
| sep38_1_6 | 6.4 | 56.0 | 6.0 | 34.0 | [S] 7.85 g/cm3 |
| sep38_1_42 | 6.4 | 56.0 | 42.0 | 34.0 | [S] 7.85 g/cm3 |
| sep25_-1_153 | 4.2 | -48.0 | 153.0 | 35.5 | [S] 7.85 g/cm3 |
| sep25_-1_163 | 4.2 | -48.0 | 163.0 | 35.5 | [S] 7.85 g/cm3 |
| sep25_1_153 | 4.2 | 48.0 | 153.0 | 35.5 | [S] 7.85 g/cm3 |
| sep25_1_163 | 4.2 | 48.0 | 163.0 | 35.5 | [S] 7.85 g/cm3 |
| semieje_del_der | 3.8 | 100.8 | 160.0 | 32.0 | [S] 7.85 g/cm3 |
| semieje_del_izq | 3.8 | -100.8 | 160.0 | 32.0 | [S] 7.85 g/cm3 |
| pivote_der | 3.0 | 86.0 | 160.0 | 35.5 | [S] 7.85 g/cm3 |
| pivote_izq | 3.0 | -86.0 | 160.0 | 35.5 | [S] 7.85 g/cm3 |
| sep13_izq | 2.2 | -8.0 | 174.0 | 57.5 | [S] 7.85 g/cm3 |
| sep13_der | 2.2 | 8.0 | 174.0 | 57.5 | [S] 7.85 g/cm3 |
| vl53_izq | 2.0 | -50.1 | 172.4 | 28.5 | [S] |
| vl53_der | 2.0 | 49.9 | 172.4 | 28.5 | [S] |
| sep10_der_0 | 1.7 | 78.0 | 12.0 | 46.0 | [S] 7.85 g/cm3 |
| sep10_izq_0 | 1.7 | -78.0 | 12.0 | 46.0 | [S] 7.85 g/cm3 |
| sep10_der_1 | 1.7 | 78.0 | 36.0 | 46.0 | [S] 7.85 g/cm3 |
| sep10_izq_1 | 1.7 | -78.0 | 36.0 | 46.0 | [S] 7.85 g/cm3 |
| sep10_der_2 | 1.7 | 78.0 | 24.0 | 14.0 | [S] 7.85 g/cm3 |
| sep10_izq_2 | 1.7 | -78.0 | 24.0 | 14.0 | [S] 7.85 g/cm3 |
| sep5_-1_153 | 0.8 | -48.0 | 153.0 | 17.5 | [S] 7.85 g/cm3 |
| sep5_-1_163 | 0.8 | -48.0 | 163.0 | 17.5 | [S] 7.85 g/cm3 |
| sep5_1_153 | 0.8 | 48.0 | 153.0 | 17.5 | [S] 7.85 g/cm3 |
| sep5_1_163 | 0.8 | 48.0 | 163.0 | 17.5 | [S] 7.85 g/cm3 |

- Masa total 1362 g (peso 13.36 N) | CM: x = +6.0 mm, y = 76.5 mm (48 % de la longitud, objetivo 45 % = 72 mm), z = 39.9 mm
- Carga por eje: delantero 48 % (6.39 N), trasero 52 % (6.97 N); por rueda delantera 3.19 N, trasera 3.49 N (si x = 0)
- Sin radar (servo + HC-SR04 + mastil): masa 1340 g, z_cm = 39.2 mm -> el radar sube el CM 0.7 mm y lo mueve 1.6 mm hacia adelante
- con radar: h_cm = 39.9 mm | SSF = t/(2 h) = 204/(2 x 39.9) = **2.56** | aceleracion lateral de vuelco = g x SSF = 25.1 m/s2 (deslizamiento: mu g = 5.9 m/s2 con mu = 0.6 [S])

### Escenario C: como B pero la caja azul pesa mas (Samsung 150 g, caja azul 200 g) [S]

- Masa total 1362 g (peso 13.36 N) | CM: x = +6.0 mm, y = 76.5 mm (48 % de la longitud, objetivo 45 % = 72 mm), z = 40.6 mm
- Carga por eje: delantero 48 % (6.39 N), trasero 52 % (6.97 N); por rueda delantera 3.19 N, trasera 3.49 N (si x = 0)
- Sin radar (servo + HC-SR04 + mastil): masa 1340 g, z_cm = 39.9 mm -> el radar sube el CM 0.7 mm y lo mueve 1.6 mm hacia adelante
- con radar: h_cm = 40.6 mm | SSF = t/(2 h) = 204/(2 x 40.6) = **2.51** | aceleracion lateral de vuelco = g x SSF = 24.6 m/s2 (deslizamiento: mu g = 5.9 m/s2 con mu = 0.6 [S])

## Estabilidad dinamica (escenario B)

- Giro a 35 grados interiores, R = 0.33 m: velocidad limite por DESLIZAMIENTO = sqrt(mu g R) = 1.39 m/s; por VUELCO = sqrt(g SSF R) = 2.88 m/s. Velocidad de diseño (100 rpm, Ø64) = 0.34 m/s -> aceleracion lateral v2/R = 0.34 m/s2 (5.8 % de mu g).
- Giro a 40 grados interiores, R = 0.29 m: velocidad limite por DESLIZAMIENTO = sqrt(mu g R) = 1.31 m/s; por VUELCO = sqrt(g SSF R) = 2.71 m/s. Velocidad de diseño (100 rpm, Ø64) = 0.34 m/s -> aceleracion lateral v2/R = 0.38 m/s2 (6.5 % de mu g).
- Transferencia de carga lateral en el giro: dN = m a_y h / t = 1.362 kg x 0.34 m/s2 x 0.040 m / 0.204 m = 0.090 N (de un peso de 13.36 N, o sea 0.7 %)
- Frenado con a = 1.0 m/s2 [S entrada]: transferencia de carga al eje delantero dN = m a h / L = 0.340 N (5 % del peso estatico trasero)
- Frenado con a = 2.0 m/s2 [S entrada]: transferencia de carga al eje delantero dN = m a h / L = 0.679 N (10 % del peso estatico trasero)
- Frenado con a = 4.0 m/s2 [S entrada]: transferencia de carga al eje delantero dN = m a h / L = 1.359 N (19 % del peso estatico trasero)
- Aceleracion de frenado que levantaria la cola (cabeceo) = g (L - y_cm)/h = 20.5 m/s2; aceleracion que levantaria el frente = g y_cm/h = 18.8 m/s2 (el motor entrega ~2 m/s2 ideal [RV calculo])

## Cuanto mejoran las decisiones de diseño (escenario B)

- Motor de direccion horizontal en vez de vertical (z de 83 a 32 mm): z_cm baja 3.7 mm (de 39.9 a 36.2) y SSF pasa de 2.56 a 2.82
- Intercambiar el orden de las baterias (la Samsung de 200 g arriba): z_cm sube 0.7 mm; con la mas pesada abajo (como esta) es lo mejor
- Quitar el radar: z_cm baja 0.7 mm

## Balanceo: el CM sale corrido hacia la derecha (+x) por el motor de traccion y sus engranes (todo del lado derecho)

- A: sin cambios x = +7.4, y = 75.4 mm
    A. Samsung 6 mm a la izquierda y caja azul 30 mm a la izquierda -> x = +6.2 mm, y = 75.4 mm (47 % delante), z = 41.9 mm
    B. = A + HC-06 reubicado a x = -46 (franja izquierda de la PCB) -> x = +5.6 mm, y = 75.9 mm (47 % delante), z = 41.9 mm
    C. = B + Samsung y caja azul 4 mm hacia atras (y) -> x = +5.6 mm, y = 75.5 mm (47 % delante), z = 41.9 mm
- B: sin cambios x = +6.0, y = 76.5 mm
    A. Samsung 6 mm a la izquierda y caja azul 30 mm a la izquierda -> x = +1.9 mm, y = 76.5 mm (48 % delante), z = 39.9 mm
    B. = A + HC-06 reubicado a x = -46 (franja izquierda de la PCB) -> x = +1.4 mm, y = 76.8 mm (48 % delante), z = 39.9 mm
    C. = B + Samsung y caja azul 4 mm hacia atras (y) -> x = +1.4 mm, y = 75.8 mm (47 % delante), z = 39.9 mm
- C: sin cambios x = +6.0, y = 76.5 mm
    A. Samsung 6 mm a la izquierda y caja azul 30 mm a la izquierda -> x = +1.0 mm, y = 76.5 mm (48 % delante), z = 40.6 mm
    B. = A + HC-06 reubicado a x = -46 (franja izquierda de la PCB) -> x = +0.5 mm, y = 76.8 mm (48 % delante), z = 40.6 mm
    C. = B + Samsung y caja azul 4 mm hacia atras (y) -> x = +0.5 mm, y = 75.8 mm (47 % delante), z = 40.6 mm

Margenes de esas reubicaciones: la Samsung (140 mm) corrida 6 mm queda a 2 mm de la costilla izquierda (x = -78); la caja azul (92 mm) corrida 30 mm queda en x de -76 a +16, dentro de la huella de la Samsung (x de -76 a +64). El corrimiento hacia atras de 4 mm exige mover los 2 separadores de 38 mm del deck de y = 42 a y = 38? NO: chocarian con el motor de traccion (y hasta 36.5); se mueven a y = 6 y y = 108 (ver REQUISITOS_DISENO_R1.md).

