# REQUISITOS_DISENO_R1: abrazaderas de motor, espacios fijos, masas y estabilidad

Autora: Renata (mecánica). Para: Santiago y Patricia. Fecha: 2026-10-27.
Estado: **solo documento y cálculos en Python. No se abrió SolidWorks, no se modeló nada nuevo.** Todo está marcado: **[RV]** requisito verificado (medido, ficha, plano o palabras del docente relatadas por Santiago) · **[I]** interpretación · **[S]** supuesto · **[D]** desconocido.

Prioridades de Santiago aplicadas: (1) cada componente con su espacio **fijo**, (2) masas bien distribuidas, (3) **estabilidad** crucial, (4) **abrazaderas de acero** para los motores.

Archivos de apoyo (reproducibles): `masas_cm.py` → `resultados_masas_cm.md`; `verificar_r1.py` → `resultados_verificacion.md`.

---

## A. Abrazaderas de acero para los motores JGA25

### A.1 Qué es y por qué se pidió [RV + I]

En el Corte 2 los motores "bailaban" en los soportes impresos y el profesor dijo que se pusieran **abrazaderas de acero** [RV: palabras del docente relatadas por Santiago]. Una **abrazadera** es una tira de acero que rodea el cilindro del motor y lo aprieta contra una **cuna** (un asiento con forma de media luna). Sirve para que el motor no pueda moverse en ninguna dirección. **No son las bridas de nylon (cable ties):** esas siguen sin ir en el Corte 3 (para los cables: clips impresos atornillados).

Un motor que se sujeta solo por su cara con dos tornillos pequeños queda como un **voladizo**: es una palanca de ~33 mm con 100 g en el extremo. Cualquier vibración lo hace "bailar" sobre esos tornillos. La abrazadera agarra el motor **más lejos de la cara**, a la mitad de su largo, y acorta la palanca a la mitad.

### A.2 Datos del motor que mandan (plano de Seeed y ficha)

| Dato | Valor | Rótulo |
|---|---|---|
| Cuerpo del reductor | Ø25 mm, largo **L** (depende de la relación) | [RV] plano Seeed `JGA25_datasheet.PDF` pág. 2 |
| Cuerpo del motor (la "lata") | Ø24.4 mm, 30.8 mm de largo | [RV] plano |
| Resalte trasero | 4 mm | [RV] plano |
| Eje | Ø4 con plano en D (3.5 mm al plano), saliente total 11.5 ±0.5 mm desde la cara | [RV] plano |
| Cara de montaje | 2 x M3 separados 17 mm, **profundidad máxima de rosca 3.5 mm**, resalte Ø7 de 2.5 mm | [RV] plano |
| Largo total con encoder | 70-85 mm | [RV] `Fichatecnica_JGA25.pdf` |
| Peso | 90-110 g (uso 100 g) | [RV] ficha / [S] el valor |
| **L del reductor** de nuestros motores (130 y 60 rpm) | 28.7 a 32.7 mm (el de 350 rpm mide 21) | [I] STL del Corte 2 medido Ø25 x 63.5 mm; **sin calibrador** |
| Par de calado (parada) | 4.4 kgf·cm = **0.43 N·m** (el JGA25-130; el de 60 rpm es [D]) | [RV] ficha del vendedor |

### A.3 Qué tramo del cilindro abrazar y cuál NO

```
Motor visto de lado (la cara de montaje a la izquierda):

 cara     |<---- reductor (carcasa metalica Ø25, largo L) ---->|<-- lata del motor Ø24.4, 30.8 -->|<4>
  de   ###|=====================================================|=================================|##|
montaje   |  2xM3     ZONA DE LA ABRAZADERA              junta  |  NO apretar (lata delgada)      |  encoder y
 + eje ->      |         [  10 mm  ]                      ^     |                                   | terminales
                         centrada a L/2 de la cara        NO apretar la union reductor-motor            NO tapar
```

- **SÍ abrazar el reductor** (la carcasa metálica de Ø25), con una tira de 10 mm de ancho centrada a **L/2 de la cara** (para L = 32.7 mm: a 16 mm de la cara, ocupando de 11 a 21 mm). Queda a ≥ 9 mm de la cara y a ≥ 9 mm de la junta [S].
- **NO apretar la junta reductor-motor** (donde la carcasa se une a la lata): es la parte más débil y desalineable.
- **NO abrazar la lata del motor** (Ø24.4): es de chapa delgada; apretarla deforma los rodamientos del rotor [I].
- **NO tapar los terminales ni el encoder**, que están en la cola (los últimos 4 mm más el encoder).
- La **cara** se atornilla a la placa con los 2 tornillos M3 (sección A.5).

### A.4 Esquema de la abrazadera (tipo omega) y la cuna

```
Vista del motor desde su cola (cortado por el plano de la abrazadera):

            tira de acero 10 x 1.2 mm (omega, 300 grados)
             ___________
            /           \            <- la tira envuelve el reductor
        __ |  motor Ø25  | __        <- orejas con agujero Ø3.2 para M3
   ====[o]=|   (corte)   |=[o]====      que se atornillan a los hombros de la cuna
   hombro  |_____________|  hombro
  de la cuna \_________/ cuna de aluminio con asiento semicircular R = 12.6
   =========================================  (se atornilla a la placa o a la bandeja)

Cotas de partida [S] (ajustar con la abrazadera que se consiga):
  tira: acero (galvanizado o inoxidable), 10 mm de ancho, 1.2 mm de espesor, largo desarrollado ~95 mm
        = arco de 300 grados de Ø26.2 medio (68.6 mm) + 2 orejas de 12 mm
  diametro interior de la tira: 25.0 mm (con las orejas separadas ~2 mm antes de apretar)
  agujeros de las orejas: Ø3.2 (M3), a +-17.5 mm del eje del motor
  cuna: bloque de aluminio, asiento R = 12.6 (Ø25.2: 0.2 mm de holgura), ancho 10 mm (igual a la tira), 2 agujeros M3 roscados en los hombros
```

### A.5 Cómo se coloca, paso a paso (para alguien que nunca lo hizo)

1. **Atornillar la placa a la cara del motor** con 2 tornillos M3 **de 6 mm de largo**: la placa de aluminio tiene 3 mm de espesor, así que entran 3 mm al motor. **No usar tornillos más largos**: la rosca del motor llega solo a 3.5 mm [RV: plano] y un tornillo largo toca fondo, se atasca o rompe la rosca.
2. **Apoyar el motor en la cuna** (el reductor Ø25 en el asiento R = 12.6).
3. **Poner la tira** sobre el reductor a L/2 de la cara y atornillar las dos orejas a los hombros de la cuna con M3 + arandela de presión (o Nord-Lock).
4. **Apretar de a poco y por turnos**, un tornillo y luego el otro, hasta que el motor **no gire ni se mueva con la mano** y las orejas queden casi juntas. **Par de apriete ≤ 0.5 N·m** [S] (apretar "a mano más un cuarto de vuelta" con destornillador chico). No hace falta más: no se busca que la fricción aguante el par de calado (eso lo aguantan los 2 tornillos de la cara; ver abajo).
5. **Revisar** que la tira no abolló la carcasa (pasar la uña) y que el motor gira libre sin rozar.

**Tornillería:** M3 en acero (el mismo del resto) porque la cuna es de aluminio **roscado** (hilos hechos con macho M3 en 10 mm de aluminio: sin insertos). Si la abrazadera comercial trae agujeros de 4.2 mm usá M4 y escariá la cuna a M4. **Insertos de latón M3** solo en piezas de PLA (por ejemplo en las costillas de la bandeja), no en la cuna de aluminio. **Tuerca cautiva** (tuerca M3 en un nido hexagonal) es la alternativa si la cuna fuera de PLA o de una placa delgada.

### A.6 Por qué una abrazadera por motor basta (y por qué no es para el par de calado)

Números [I, cálculo propio]:

- **Par de reacción al calado:** T = 4.4 kgf·cm = 0.43 N·m. Los dos tornillos de la cara están a ±8.5 mm del eje: cada uno resiste F = T / (2 x 0.0085 m) = **25 N** (cortante). Un M3 de acero aguanta mucho más (del orden de cientos de newtons [S]); **el par de calado no es el problema**. Con el carro andando el par real es 0.09-0.2 N·m, no 0.43.
- **Voladizo del motor:** el CG del motor está a ~33 mm de la cara (67.5 mm de largo total sin eje). Peso 100 g = 0.98 N. Momento estático en la cara: 0.98 N x 0.033 m = **0.032 N·m**. Con un golpe de 5 g: 0.16 N·m, es decir ~9 N por tornillo en tracción (par de tornillos a 17 mm). Resiste, pero la rosca de 3.5 mm y el aflojamiento por vibración son lo que hace que baile.
- **Con la abrazadera a L/2 (16 mm de la cara)** la palanca efectiva baja de 33 a ~17 mm: el momento sobre los tornillos de la cara se reduce a la mitad y el motor queda sujeto en dos puntos separados (cara + abrazadera). **Una abrazadera es el mínimo; dos abrazaderas no hacen falta** y la segunda tendría que ir en la lata, que no debe apretarse.

### A.7 Las dos aplicaciones

| | Motor de **tracción** (transversal) | Motor de **dirección** (vertical) |
|---|---|---|
| Eje del motor | Paralelo al eje trasero, en y = 24, z = 32 | Vertical, en x = 0, y = 129.9; la cara apoya sobre la placa superior (z = 51) |
| Cara de montaje | Placa de aluminio 3 mm en x = 70 a 73 | Placa superior de aluminio, z = 48 a 51 |
| Abrazadera a L/2 de la cara | **x = 70 - L/2 = 53.7 mm** (L = 32.7); tira de x = 48.7 a 58.7. Con L = 28.7: x = 55.7 | **z = 51 + L/2 = 67.4 mm**; tira de z = 62.4 a 72.4. Con L = 28.7: z = 65.4 |
| Cuna | Bloque de aluminio de 10 mm (en X) sobre la bandeja, asiento centrado en z = 32; se atornilla con 2 M3 desde **abajo** de la bandeja a hilos hechos en el bloque | Ménsula de aluminio en L (base 3 mm sobre la placa superior + columna + losa de 10 mm de espesor con asiento semicircular), del lado delantero del motor (+Y) para no tocar la placa |
| Qué evitar | La zona de los engranes (x > 70) y los separadores de la chumacera | La zona del piñón (z < 51) y el cilindro de barrido del radar |

Esquema de la ménsula del motor de dirección (vista lateral, el frente a la derecha):

```
  z=72  ____________  <- losa de 10 mm con asiento y abrazadera
        |  [motor]  |
        |           |            motor de direccion (vertical, Ø25)
  z=62  |___________|=====
            ||  columna 6 mm
  z=51  ======##=====================  placa superior de aluminio (z 48-51)
          2xM3 desde arriba a hilos hechos en la placa de 3 mm (6 hilos)
```

### A.8 Si no se consigue abrazadera comercial

1. **Tira de acero doblada:** fleje de acero de 10 x 1.2 mm, cortar 95 mm, doblar sobre un tubo o barra de Ø25 mm (por ejemplo un tubo de 1" ≈ Ø25.4 o el propio motor envuelto en cinta de papel para proteger), taladrar Ø3.2 en las orejas.
2. **Abrazadera de manguera sin fin de acero (20-32 mm):** se consigue en ferreterías; se pasa por dos ranuras de la cuna y rodea el motor. Es más voluminosa y el tornillo de apriete sobresale, pero resuelve sin fabricar.
3. **Soporte de motor JGA25 comercial** (escuadra de acero que va con los 2 tornillos de la cara): existe para los motores tipo GA25 [S: no verificado que se consiga aquí]; no sustituye la abrazadera, pero mejora la cara.

### A.9 Qué comprar y qué modelar en CAD

| Comprar [S] | Cant. |
|---|---:|
| Abrazaderas omega de acero para tubo Ø25 mm, 10 mm de ancho (o fleje de acero 10 x 1.2 mm, 0.5 m) | 2 + 2 de repuesto |
| Tornillos M3 x 6 de acero (cara del motor) | 4 + repuestos |
| Tornillos M3 x 8 de acero y arandelas de presión (orejas de la abrazadera) | 4 + repuestos |
| Bloque o barra de aluminio 10 x 40 x 20 mm (cuna) y escuadra de aluminio 3 mm (ménsula) | 1 + 1 |

| Modelar en CAD (cuando Santiago apruebe; hoy NO) | Tipo |
|---|---|
| `cuna_traccion_Al` (bloque con asiento R12.6, 2 agujeros de fijación y 2 roscados) | 2.5D, extrusión de 10 mm |
| `abrazadera_acero` (tira de 10 x 1.2 mm, arco de 300 grados y 2 orejas) x 2 | 2.5D, extrusión de 10 mm |
| `mensula_L_direccion_Al` (base, columna y losa con asiento) | 2.5D en 2 capas |
| Tornillos M3: no se modelan uno a uno (van en la lista de materiales) | — |

---

## B. Espacio fijo de cada componente (nidos)

**Regla:** cada componente tiene una **caja de ubicación** (su caja + 1 mm de holgura por lado), con **topes** en los cuatro lados y un **retenedor atornillado** (tira de acero o aluminio de 1.2-3 mm + tornillos M3 a **insertos de latón** en piezas de PLA o a hilos en piezas de aluminio). **Sin cinta, sin bridas de nylon, sin pegamento.** Coordenadas en el sistema del carro (origen: centro del eje trasero, al piso; +X derecha, +Y frente, +Z arriba), en mm.

| Componente | Caja del nido (con 1 mm de holgura) x · y · z | Topes | Cómo se sujeta | Cables y acceso | Depende de |
|---|---|---|---|---|---|
| **Samsung 140 x 70** | x -71 a 71 · y 45 a 117 · z 15 a 31 | Costillas laterales (x = ±78) con 4 topes impresos; frente y atrás con 2 pestañas | 2 correas de aluminio 12 x 1.5 mm sobre la batería, atornilladas a 4 torres con insertos M3 (en x = ±74, y = 49 y 113) | Conector hacia el costado izquierdo; se extrae levantando la caja azul y luego la Samsung (por arriba, quitando el deck) | **Espesor 15 mm [S]**; posición lateral (ver C: se corre hasta 6 mm a la izquierda) |
| **Caja azul 58 x 92** (3 celdas 18650) | x -47 a 47 · y 51 a 111 · z 31.6 a 52.6 (apilada sobre la Samsung) | 4 topes impresos sobre la Samsung | 1 tira de acero 12 x 1.2 mm (cabe en el hueco de 1.4 mm que queda hasta el deck) a las mismas torres | Cables al costado izquierdo; se extrae primero | **Espesor 20 mm [S]**; se corre hasta 30 mm a la izquierda (ver C) |
| **PCB 114 x 100** | x -58 a 58 · y 1 a 103 · z 55.4 a 58 | Esquinas del deck | Sobre el deck, 4 tornillos M3 a insertos (agujeros de la PCB **[D]**) | Conectores hacia los bordes | Posición de los agujeros de montaje [D] |
| **L298N 43 x 43 x 27** | x -54.5 a -9.5 · y 3.5 a 48.5 · z 57 a 85 | 4 pilares con inserto | 4 separadores M3 de 6-8 mm, el disipador sin tapa encima | Ventilación libre arriba (≥ 30 mm) y a los lados | Posición de agujeros del módulo [D] |
| **Tang Nano 9K 70 x 26 x 10** | x -36 a 36 · y 64 a 92 · z 57 a 68 | 2 topes | Sobre sus conectores en la PCB + 2 tornillos M3 si la PCB tiene agujeros [D] | USB-C accesible al borde | Agujeros [D] |
| **HC-06 acostado** | x 14.5 a 53.5 · y 9 a 27 · z 57 a 64 (**o** x -48 a -40 · y 56 a 94 en la franja izquierda de la PCB, ver C) | Tope y pestaña | Pestaña con M3 | Antena hacia el borde, sin metal encima | **Dimensiones 37 x 16 x 6 [S]** |
| **Arduino (radar)** | Nido para un **Nano** (18 x 45): x 36 a 54 · y 29 a 75 · z 57 a 70; un **Uno** (68.6 x 53.4) **no cabe** en la PCB | Topes | 2 tornillos M3 | USB accesible | **Modelo [D]** |
| **2 VL53L0X** | Izq: x -63.5 a -36.5 · y 165.4 a 179.6 · z 26 a 32; Der: x 36.5 a 63.5 (mismos y, z) | Soporte impreso en el frente, 2 tornillos M2 [S] | Orientados al frente (inclinación 0 grados; regla en `ORDEN_NOCHE.md` §6) | Cable por el frente de la bandeja | Agujeros de 16 mm [RV] |
| **Radar: servo 23 x 12.5 x 23 + HC-SR04 45 x 13.5 x 20** | Servo: x -12.5 a 12.5 · y 164.8 a 179.2 · z 64 a 88; HC-SR04: x -23.5 a 23.5 · y 164.2 a 179.8 · z 89 a 110. Cilindro libre de barrido Ø59 centrado en (0, 172) | Mástil de 2 separadores hexagonales de 13 mm | Servo con 2 tornillos a la pestaña de la placa superior; sensor en la bocina con 2 M2 | Cable por el mástil | **Servo [S], pendiente de confirmación escrita**; agujeros Ø2 → M2 |
| **Motor de tracción** | x 1.5 a 71 · y 10.5 a 37.5 · z 19.5 a 45.5 (L = 32.7); con L = 28.7 empieza en x = 5.5 | Placa de la cara + cuna | Placa (2 x M3 x 6) + abrazadera a L/2 (sección A) | Terminales y encoder hacia el centro | **L del reductor [I]** |
| **Motor de dirección** | x -13.5 a 13.5 · y 116.4 a 143.4 · z 51 a 119.5 (L = 32.7); con L = 28.7 el tope es z = 115.5 | Placa superior + ménsula | Placa (2 x M3 x 6) + abrazadera a z = 67 | Cable hacia atrás | **L del reductor [I]** |
| **Deck de cómputo** | x -61 a 61 · y -1 a 109 · z 53 a 56.4 | — | 4 separadores hexagonales de acero de 38 mm | — | — |

```
Esquema del nido de las baterias (vista superior, nivel 1; x horizontal, y hacia arriba)

        costilla izq.                                           costilla der.
        x=-78                                                   x=+78
          |  torre   [caja azul 92 x 58]   torre  |
          |  inserto ____________________  inserto|    y=111
          |   o     |                    |    o   |
          |    ___________________________      |     <- correa de aluminio (y=113)
          |   |      Samsung 140 x 70      |    |   y=116
          |   |____________________________|    |   y=46
          |    o     correa (y=49)         o    |
        torre                               torre
```

**Cambio pendiente en el CAD** (no se hizo): los separadores del deck en y = 42 chocan por 0.2 mm con el nido de la Samsung (y desde 45); pasar a y = 41 (queda a 1.3 mm del motor de tracción y a 0.8 mm del nido).

Lo que **depende de medidas que faltan**: espesores de las baterías (15 y 20 mm [S]), largo L del reductor, agujeros de la PCB y del L298N, dimensiones del HC-06 y del Arduino, modelo del servo.

---

## C. Presupuesto de masas y centro de masa

Fuente de los números: `masas_cm.py` (usa la geometría del CAD; centroide por rebanadas). Masas: metal y PLA por volumen x densidad [S]; ruedas 21 g [RV]; **motores 100 g c/u [S, ficha 90-110 g]**; electrónica [S, orden de magnitud: Tang 20 g, L298N 30 g, PCB 45 g, HC-06 8 g, 2 VL53L0X 4 g, servo 9 g, HC-SR04 9 g, Arduino Nano 7 g, cableado 40 g, tornillería e insertos 45 g]. **Las masas de las baterías son [D]** y se probaron tres escenarios.

### Masas principales (escenario B: Samsung 200 g, caja azul 150 g [S])

| Componente | Masa (g) | x | y | z | Fuente |
|---|---:|---:|---:|---:|---|
| Samsung 140x70 | 200 | 0 | 81 | 22.5 | [S] (34 o 60 g medidos [D], sospechosos) |
| Caja azul | 150 | 0 | 81 | 41.6 | [S] |
| Motor de tracción | 100 | 38.3 | 24 | 32 | [S] ficha |
| Motor de dirección | 100 | 0 | 129.9 | 82.7 | [S] ficha |
| Bandeja base PLA | 69.9 | 0.3 | 82.3 | 14.1 | [S] |
| Placa superior de dirección (Al) | 55.2 | 0 | 144.3 | 49.5 | [S] |
| Eje trasero Ø6 (acero) | 47.7 | 0 | 0 | 31.9 | [S] |
| PCB | 45 | 0 | 52 | 56.2 | [S] |
| Tornillería e insertos | 45 | 0 | 70 | 35 | [S] |
| Cableado | 40 | 0 | 60 | 40 | [S] |
| Engrane de eje 16T | 30.4 | 76.6 | 0 | 32 | [S] |
| L298N | 30 | -32 | 26 | 70.5 | [S] |
| Deck de cómputo | 22.5 | 0 | 52.9 | 54.2 | [S] |
| 4 ruedas | 84 | ±102 | 0 / 160 | 32 | [RV] |
| Engrane de motor 16T | 18.7 | 76.3 | 24 | 32 | [S] |
| 2 chumaceras de aluminio | 29.8 | ±85 | 12 | 32 | [S] |
| Abrazaderas, cunas y ménsula | 40.8 | varios | | | [S] |
| (resto: separadores, bielas, manguetas, cremallera, etc.) | ~110 | | | | [S] |

Tabla completa en `resultados_masas_cm.md`.

### Centro de masa (sin ningún ajuste)

| Escenario de baterías | Masa total | x (objetivo \|x\| < 2) | y desde el eje trasero (objetivo 72 mm = 45 %) | z | Carga delantera / trasera |
|---|---:|---:|---:|---:|---|
| A: 34 + 60 g (las medidas, dudosas) | 1106 g | **+7.4 mm** | 75.4 mm (47 %) | 41.9 mm | 47 % / 53 % |
| B: 200 + 150 g [S] | 1362 g | **+6.0 mm** | 76.5 mm (48 %) | 39.9 mm | 48 % / 52 % |
| C: 150 + 200 g [S] | 1362 g | **+6.0 mm** | 76.5 mm (48 %) | 40.6 mm | 48 % / 52 % |

**Resultado: NO cumple en lateral.** El CM queda **6 a 7 mm a la derecha** porque el motor de tracción (100 g a x = 38), los dos engranes de acero (49 g a x = 76) y la placa y cuna de ese lado cargan todo a la derecha. La desviación longitudinal (47-48 % contra el objetivo de 45 %) es de 3 puntos: **aceptable** [I]; la bitácora la llama "meta inicial, no una ley". Con x = 6 mm la rueda derecha lleva ~53 % de la carga (3.5 N contra 3.2 N en el eje trasero con el escenario B).

### Qué mover, cuánto y qué logra (escenario B / C / A)

| Cambio | x resultante en B | en C | en A |
|---|---:|---:|---:|
| 1. Samsung 6 mm a la izquierda y caja azul 30 mm a la izquierda (cabe: la Samsung queda a 2 mm de la costilla; la azul dentro de su huella) | **+1.9** | **+1.0** | +6.2 |
| 2. + HC-06 a la franja izquierda de la PCB (x = -46) | +1.4 | +0.5 | +5.6 |
| 3. + baterías 4 mm hacia atrás | +1.4 (y = 75.8) | +0.5 | +5.6 |

- **Con baterías normales (B o C) el cambio 1 basta** para quedar en |x| < 2 mm y el 2 deja margen. Los cambios son gratis (solo cambia dónde se pone cada bloque).
- **Con las baterías de 34 y 60 g (A) no alcanza**: el desbalance de ~8 kg·mm no se compensa con baterías tan livianas. Habría que **pesar las baterías antes de decidir**. Si de verdad pesan 94 g en total, la alternativa es poner la **placa de apoyo y la chumacera izquierdas en acero** (+~60 g, contrapeso a x = -80) o aceptar 6 mm de desvío (SSF efectivo 2.4, ver D).
- **Longitudinal:** el CM está 3-4 mm más adelante que el objetivo. Para bajarlo 4 mm habría que mover ~71 g unos 86 mm hacia atrás: **no se justifica** [I]. Mover las baterías 4 mm atrás solo gana 1 mm. Se acepta 47-48 % delante.
- **Altura del CM:** 39.9 a 41.9 mm sobre el piso (la rueda tiene radio 32 mm), con el radar incluido.

---

## D. Estabilidad

Entradas: vía t = 204 mm [S], batalla L = 160 mm [S], h = altura del CM (de C), velocidad de diseño 100 rpm con rueda Ø64 → 0.335 m/s [RV, cálculo verificado], μ de llanta-piso **= 0.6 [S, no medido]**, g = 9.81 m/s².

### Fórmulas y resultados (escenario B, con radar)

| Qué | Fórmula | Resultado |
|---|---|---|
| **Factor estático de estabilidad** (vuelco) | SSF = t / (2 h) = 204 / (2 x 39.9) | **2.56** (A: 2.43; C: 2.51) |
| Aceleración lateral de vuelco | g x SSF | 25 m/s² |
| Aceleración lateral de deslizamiento | μ g | 5.9 m/s² [S] |
| Velocidad límite en giro a 35 grados (R = 0.33 m) | deslizamiento √(μ g R); vuelco √(g SSF R) | **1.39 m/s** (desliza antes) y 2.88 m/s |
| Velocidad límite a 40 grados (R = 0.29 m) | idem | 1.31 m/s y 2.71 m/s |
| Aceleración lateral a la velocidad de diseño, 35 grados | v² / R = 0.335² / 0.33 | 0.34 m/s² (6 % de μ g) |
| Transferencia de carga lateral en ese giro | ΔN = m a_y h / t = 1.362 x 0.34 x 0.040 / 0.204 | **0.09 N** (0.7 % del peso de 13.4 N) |
| Transferencia de carga al frenar | ΔN = m a h / L; a = 1 / 2 / 4 m/s² [S] | 0.34 / 0.68 / 1.36 N (5 / 10 / 19 % del peso estático trasero) |
| Aceleración que levantaría la cola al frenar | g (L - y_cm) / h = 9.81 x 83.5 / 39.9 | 20 m/s² |
| Aceleración que levantaría el frente al arrancar | g y_cm / h | 19 m/s² (el motor da ~2 m/s²) |

**Lectura:** a la velocidad de diseño (0.34 m/s) el carro está **muy lejos** del vuelco y del deslizamiento: la aceleración lateral es el 6 % de la que desliza. Con SSF = 2.5 un carro de calle está en 1.2-1.5 [S: valor de referencia habitual], o sea **bastante estable contra vuelco**. **El límite real es el deslizamiento** (1.4 m/s): si en el futuro se sube la velocidad, la llanta pierde agarre mucho antes de que el carro vuelque. La batalla corta (160 mm) hace el carro más sensible a la dirección, no más propenso a volcar [I].

### El desvío lateral del CM empeora un lado

Con x = +6 mm, el vuelco hacia la **derecha** (distancia del CM a la línea de contacto de la rueda derecha = 102 - 6 = 96 mm) tiene SSF = 96 / 39.9 = **2.41** en vez de 2.56, y ese lado lleva 53 % de la carga. Es poco, pero es una razón más para aplicar el cambio 1 de la sección C.

### Efecto del radar arriba (masa alta)

Radar completo (servo 9 g + HC-SR04 9 g + mástil 4.4 g = ~22 g a z = 57-110 mm): **sube el CM 0.7-0.8 mm** (de 39.2 a 39.9 mm en B) y lo mueve 1.6-2 mm hacia el frente. El SSF baja de 2.60 a 2.56. **Es despreciable** [S: masas de servo y sensor típicas]. El motor de dirección (100 g a z = 83 mm) pesa mucho más en la altura del CM que el radar.

### Qué decisiones de diseño mejoran la estabilidad (con números)

| Decisión | Efecto en z_cm | SSF |
|---|---:|---:|
| **Baterías al piso**, la más pesada abajo (ya aplicado) | Intercambiar el orden sube z_cm 0.7 mm | — |
| Motor de dirección **horizontal** en vez de vertical (z de 83 a 32 mm) | **-3.7 mm** (de 39.9 a 36.2) | **2.56 → 2.82** |
| Quitar el radar | -0.7 mm | 2.56 → 2.61 |
| Aplicar el cambio 1 de C (corrimiento lateral de baterías) | — | recupera 2.41 → 2.56 del lado derecho |
| Piso de la bandeja más bajo o motores en bolsillos | z_cm baja ~1 mm por cada 2-3 mm que baje el piso [I] | pequeño |
| Ensanchar la vía (por ejemplo a 224 mm) | — | 2.56 → 2.81 (cuesta ancho total y más voladizo) |

La mejora grande sería el **motor de dirección horizontal**, pero ocuparía una franja de 25 x 65 mm del piso donde van las baterías (sección 2.1 de `IDEA_R1_explicada.md`). **Como a 0.34 m/s la estabilidad ya sobra unas 17 veces contra el deslizamiento, no se justifica cambiarlo ahora**; sí vale la pena para una versión más rápida.

---

## E. Alturas con L = 28.7 a 32.7 mm del reductor (corrección)

Ya aplicadas en `r1_params.py` (L = 32.7 por defecto, variable `R1_MOT_L`), en `verificar_r1.py` y en `IDEA_R1_explicada.md`:

| L del reductor | Altura total del R1 | Extremo interior del motor de tracción | Choques nuevos |
|---:|---:|---:|---|
| 22 mm (descartado: contradice los 70-85 mm de la ficha) | 109.0 mm | x = 13.2 | ninguno |
| 28.7 mm | 114.5 mm | x = 6.5 | ninguno |
| **32.7 mm (diseño)** | **118.5 mm** | x = 2.5 | ninguno |

El motor de dirección vertical es lo más alto (118.5 mm); el radar llega a 109 mm, delante y por debajo, sin que el motor tape su vista horizontal.

---

## Qué quedó como supuesto (resumen honesto)

- **Todas** las masas de baterías, electrónica, cableado y tornillería; las de metal y PLA salen de volumen x densidad con 60 % de relleno en PLA.
- **100 g por motor** (ficha 90-110 g).
- **μ = 0.6**; las desaceleraciones de frenado de 1, 2 y 4 m/s²; la vía de 204 y la batalla de 160.
- **L del reductor** 28.7-32.7 mm (STL del Corte 2, sin calibrador).
- **Espesores de baterías** (15 y 20 mm), dimensiones del HC-06 y del servo, **modelo del Arduino**, agujeros de montaje de PCB y L298N.
- **Dimensiones de la abrazadera y de la cuna** (10 x 1.2 mm; R 12.6), el par de apriete (≤ 0.5 N·m) y que exista abrazadera comercial de 25 mm.
- **Nada de esto se probó en SolidWorks ni en el carro.**
