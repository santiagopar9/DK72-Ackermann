# Verificación final DK72-R1 (rev3b)

| Prueba | Resultado |
|---|---|
| Interferencias booleanas, dirección -40, -35, -20, 0, 20, 35, 40 grados | 0 pares con interferencia > 0.5 mm3 |
| Radar HC-SR04 (servo SG90) a -90, -45, +45, +90 con dirección 0, +40 y -40 | 0 interferencias |
| Distancia entre ejes engrane motor - engrane eje (16T/16T, m1.5) | 24.000 mm = teórico |
| Piñón 16T m1 - cremallera: eje del piñón menos radio primitivo | 43.50 mm = línea primitiva de la cremallera |
| Carrera de cremallera para 40 grados de rueda interior | 7.92 mm <= 8.1 mm |
| Holgura mínima entre piezas giratorias y su entorno | >= 0.5 mm (engranes de tracción 0.10 mm = contacto de dientes) |
| Altura libre al piso | 8.05 mm |
| Caja total del carro | 234 x 258 x 113.6 mm |
| Masa / centro de masa / reparto | 1657 g [S] / (4.8, 83.2, 41.1) mm / 57.7 % trasero - 42.3 % delantero |
| STEP SolidWorks (Y arriba) y Fusion (Z arriba) | 238 componentes y volumen idénticos: SINCRONIA OK |

Motor JGA25-370 60 rpm: tracción limitada por adherencia (5.65 N vs 14.5 N del motor), pendiente máx. ~17.6 grados, 0.19 m/s. Dirección: margen de par 2.4 a 10 veces; limitar el par al ~57 % en el tope para no pandear la biela (firmware, Camila).
Pendientes: caucho 1.5 mm [S] (termoencogible), eje trasero rígido (rueda libre o subviraje), cola del encoder [D].
