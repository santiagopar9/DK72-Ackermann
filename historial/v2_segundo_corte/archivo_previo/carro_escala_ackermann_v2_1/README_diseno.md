# Carro a escala con chasis FPGA — memoria de diseño (v2)

**Tracción trasera por engranajes + dirección Ackermann de palanca central y dos bielas**
2 × motorreductor JGA25-370 12 V · Tang Nano 9K sobre protoboard de 190 mm · mando por joystick

Cotas en milímetros. Referencia: **X** adelante, **Y** izquierda, **Z** arriba, origen en el centro del vehículo a nivel del suelo.

> **Qué cambió respecto a la v1.** La primera versión no daba campo de giro: el neumático delantero se metía 16,5 mm dentro de la placa de chasis a tope de dirección, y la trasera se solapaba 0,5 mm incluso con las ruedas rectas. Se corrigieron tres cosas: la vía subió de 130 a 150 mm, el chasis se estrechó de 104 a 76 mm en la zona de las ruedas directrices (pasos de rueda), y la dirección pasó de biela de arrastre a un solo lado a **palanca central con dos bielas simétricas**, como en el bosquejo. La holgura mínima verificada ahora es de **6,2 mm** en todo el barrido.

---

## 1. Resumen del vehículo

| Parámetro | Valor |
|---|---|
| Largo × ancho × alto | 280 × 177 × 93 mm |
| Distancia entre ejes | 190 mm |
| Vía (ambos ejes) | 150 mm |
| Ruedas | Ø65 × 27 mm, eje Ø8 |
| Altura de los ejes | 32,5 mm |
| Despeje al suelo (chasis) | 16 mm |
| Placa de chasis | 275 mm de largo × 92 mm atrás / 76 mm en los pasos de rueda × 4 mm |
| Deck de electrónica | 200 × 70 × 4 mm, a 36 mm sobre el chasis |
| Radio de giro mínimo | 470 mm (igual a izquierda y derecha) |
| Holgura mínima rueda–chasis | 6,2 mm (a tope de dirección, en x = 128 mm) |

La protoboard de 190 mm no cabe junto a los dos motores en una sola planta, así que el vehículo tiene **dos niveles**: el chasis lleva la mecánica y la batería, y un deck sobre cuatro separadores M3 de 36 mm lleva la protoboard con el Tang Nano 9K. El motor de dirección va **por delante del eje delantero**, fuera de la huella del deck; ese es el precio de mantener el carro plano.

---

## 2. Tracción trasera (1 × JGA25-370)

Un motorreductor montado **transversalmente sobre el chasis**, con su eje a la misma altura que el eje trasero.

| Parámetro | Valor |
|---|---|
| Piñón | m 1,5 · z12 · Ø primitivo 18 · Ø exterior 21 |
| Corona | m 1,5 · z24 · Ø primitivo 36 · Ø exterior 39 |
| Relación | i = 2,0 (reduce velocidad, duplica par) |
| Distancia entre centros | 27,0 mm |
| Ancho de diente | 8 mm |
| Eje trasero | Ø8 × 164 mm, acero rectificado |
| Soportes | 2 chumaceras a ±40 mm con rodamiento 688ZZ (8×16×5) |
| Plano de engranajes | y = +17 mm |

El **eje trasero es rígido**: ambas ruedas giran solidarias, sin diferencial. Con un JGA25-370 de ~130 rpm de salida: **65 rpm en rueda ≈ 0,22 m/s** y el doble de par. La corona baja hasta z = 13 mm, por eso el chasis lleva una ventana de 54 × 26 mm.

---

## 3. Dirección Ackermann: palanca central + 2 bielas

Es la disposición del bosquejo, y resulta ser también la mejor mecánicamente.

```
motor JGA25-370 (eje vertical)
   -> palanca central, 2 pernos a 28 mm del eje
        -> biela izquierda (73,15) -> brazo mangueta izq. (40) -> rueda izquierda
        -> biela derecha   (73,15) -> brazo mangueta der. (40) -> rueda derecha
```

Al girar la palanca, un perno retrocede y el otro avanza. Como los dos brazos de mangueta están inclinados hacia adentro, la rueda interior gira más que la exterior: eso **es** la condición de Ackermann.

| Elemento | Valor |
|---|---|
| Pernos maestros | Ø5, verticales, en x = +95, y = ±52 |
| Voladizo mangueta (perno maestro → centro de rueda) | 23 mm |
| Brazo de mangueta | 40,0 mm a 20,5° hacia adentro |
| Biela (×2, idénticas) | 73,15 mm entre centros |
| Palanca central | pernos a radio 28 mm, eje en x = +130 |
| Recorrido de la palanca | ±18° (topes mecánicos) |
| Plano de las bielas | z = 12 mm |

### Ventaja frente a la biela de arrastre a un lado

La simetría es **por construcción**: girar la palanca +φ produce exactamente la imagen especular de −φ. No hay que compensar nada para que el radio de giro sea igual a ambos lados, y el error Ackermann bajó de 0,78° a **0,348° RMS**. Un coche de calle anda entre 1° y 3°.

### Recorrido

| Estado | Palanca | Rueda interior | Rueda exterior |
|---|---|---|---|
| Tope izquierda | −18° | 29,98° | 22,02° |
| Recto | 0° | 0° | 0° |
| Tope derecha | +18° | 29,98° | 22,02° |

Radio de giro **470 mm** a ambos lados. El ángulo interior se limitó a 30° justamente por la holgura con el chasis: es el número que fija el tope.

---

## 4. Verificación de holguras

Se barrió la dirección completa y se comparó la envolvente del neumático contra el perfil real del chasis (lámina `10_holguras.png`):

| Par | Holgura |
|---|---|
| Neumático delantero – chasis (a tope) | **6,2 mm** en x = 128 mm |
| Neumático trasero – chasis | 15,5 mm |
| Biela – neumático (todo el barrido) | 18,5 mm |
| Cubo de rueda – viga delantera | 6,0 mm |
| Deck – envolvente delantera | 9,2 mm |

El punto crítico es el borde delantero del paso de rueda. Si al construirlo querés más margen, la vía se puede subir a 156 mm con espaciadores de 3 mm en cada cubo: la holgura pasa a ~9 mm sin tocar nada más.

---

## 5. Control con joystick desde el Tang Nano 9K

El JGA25-370 es un motor de corriente continua, no un servo: no conoce su posición. Para que el joystick mande posición hay que cerrar el lazo:

1. **Joystick analógico** → el Tang Nano 9K no tiene ADC. Usá un **MCP3008 (SPI)** o un **ADS1115 (I²C)**, o un joystick digital. Eje X = dirección, eje Y = tracción.
2. **Consigna** → mapeá el eje X a un ángulo de palanca dentro de [−18°, +18°].
3. **Realimentación** → usá la versión **con encoder** del JGA25-370 en la dirección. El FPGA decodifica la cuadratura y cuenta pulsos.
4. **PID de posición** en el FPGA → PWM + signo al puente H.
5. **Homing al arrancar**: girá despacio contra un tope, detectá el bloqueo (el conteo se detiene con PWM aplicado) y poné el contador a cero desde esa referencia.
6. **Tracción**: PWM en lazo abierto alcanza; con el encoder trasero podés cerrar un PI de velocidad.

Sobre la resolución: ±18° de palanca es un recorrido corto, pero un JGA25-370 con encoder de 11 PPR y reductora ~34:1 da del orden de 1500 cuentas por vuelta del eje de salida, o sea ~4 cuentas por grado de palanca. Sobra.

Necesitás un **puente H doble** de 12 V (L298N, TB6612 o BTS7960). Alimentá el Tang Nano a 5 V/3,3 V desde un convertidor reductor, **nunca directo de los 12 V**, y **uní las masas** de potencia y lógica.

---

## 6. Lista de materiales

### Comerciales

| # | Componente | Cant. | Notas |
|---|---|---|---|
| 3 | Rueda Ø65 × 27 con cubo para eje Ø8 | 4 | |
| 4 | Motorreductor JGA25-370 12 V | 2 | con encoder de cuadratura |
| 8 | Eje de acero Ø8 × 164 mm | 1 | rectificado |
| — | Rodamiento 688ZZ (8×16×5) | 2 | |
| 14 | Protoboard 190 mm | 1 | |
| 14 | Tang Nano 9K | 1 | 61 × 23 mm |
| 15 | Separador M3 × 36 mm | 4 | |
| — | Batería 12 V (105 × 35 × 25) | 1 | LiPo 3S o pack AA |
| — | Puente H doble 12 V | 1 | L298N / TB6612 / BTS7960 |
| — | Convertidor 12 V → 5 V | 1 | |
| — | ADC SPI o I²C para el joystick | 1 | MCP3008 / ADS1115 |
| — | Tornillería M3, tuercas, arandelas | — | |
| — | Rótulas M3 (opcional, para las bielas) | 4 | |

### Fabricables

| # | Pieza | Cant. | Proceso |
|---|---|---|---|
| 1 | Placa de chasis 275 × 92/76 × 4 | 1 | corte láser / CNC |
| 2 | Deck de electrónica 200 × 70 × 4 | 1 | corte láser / CNC |
| 5 | Piñón m1,5 z12 | 1 | impresión 3D PETG |
| 6 | Corona m1,5 z24 | 1 | impresión 3D PETG |
| 7 | Soporte de rodamiento | 2 | impresión 3D PETG |
| 9 | Viga del eje delantero 16 × 116 × 12 | 1 | aluminio o impresión 3D |
| 10 | Mangueta con brazo (izq. y der. en espejo) | 2 | impresión 3D PETG |
| 11 | Biela de dirección 73,15 | 2 | impresión 3D PETG |
| 12 | Palanca central (pernos a ±28) | 1 | impresión 3D PETG |
| 13 | Escuadra del motor de tracción | 1 | impresión 3D PETG |

Impresión: bielas y manguetas con al menos 4 perímetros y 40 % de relleno. Los engranajes, planos.

---

## 7. Orden de montaje

1. Cortá la placa de chasis y el deck.
2. Montá las chumaceras, pasá el eje trasero y calá la corona en y = +15.
3. Atorníllá la escuadra a la cara del reductor del motor de tracción, fijala al chasis y pasá una brida plástica alrededor del cuerpo por las dos ranuras. Engraná el piñón (verificá los 27,0 mm entre centros).
4. Atornillá la viga delantera con sus dos montantes; los pernos maestros deben quedar **verticales**.
5. Montá las manguetas sobre los pernos maestros con arandelas, sin holgura.
6. Atorníllá el motor de dirección directamente bajo la placa: el eje baja por el agujero de Ø9 y los dos M3 entran en la cara del reductor. Calá la palanca central en el eje.
7. Conectá las dos bielas. Con la palanca a 0° las ruedas deben quedar rectas y paralelas: **ese es el ajuste de convergencia**, hacelo con las bielas antes de apretar.
8. **Antes de energizar**: girá la palanca a mano de tope a tope y confirmá que ninguna rueda roza el chasis.
9. Montá los separadores, el deck, la protoboard y el Tang Nano.
10. Cableá potencia y lógica por separado, uniendo solo las masas.

---

## 8. Archivos

```
GUIA_IMPRESION.md              como mandar los archivos a imprimir
fabricacion/stl/               STL binario en mm  (formato universal)
fabricacion/3mf/               3MF con unidades declaradas
fabricacion/corte_laser/       DXF y SVG de las placas planas
fabricacion/INFORME_mallas.txt validacion de las mallas
11_piezas_fabricacion.png      lamina de control de lo que se imprime
01_general.png                 render general con referencias
02..05_vista_*.png             planta, lateral, frontal, posterior acotadas
06_despiece.png                vista explotada
07_direccion_topes.png         dirección en los tres estados
08_cinematica_direccion.png    análisis Ackermann y respuesta del mando
09_transmision_trasera.png     detalle de la tracción
10_holguras.png                verificación de campo de giro
piezas/                        15 renders acotados, uno por pieza
fuente/                        modelo paramétrico en Python
```

El modelo es **paramétrico**. En `model.py` cambiás vía, distancia entre ejes, diámetro de rueda o módulo de engranaje; `steer.optimize()` recalcula las longitudes de bielas y brazos, y `clearance.report()` vuelve a verificar las holguras.
