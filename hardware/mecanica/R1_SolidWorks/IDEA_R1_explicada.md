# DK72-R1: la idea explicada (versión 2, corregida)

Autora: Renata (mecánica). Para: Santiago. Fecha: 2026-10-27, para la presentación del miércoles 28-oct (**solo CAD en SolidWorks**).
Estado: **todo está preparado, nada se corrió en SolidWorks** (no se abrió ni se inició; Santiago lo abrirá cuando llegue la hora de diseñar). Lo que sí se corrió es la verificación en Python (sección 7).

Rótulos: **[RV]** requisito verificado (medido por Santiago, ficha, plano o palabras del profesor reportadas por él) · **[I]** interpretación (deducción mía) · **[S]** supuesto (lo elegí yo; hay que confirmarlo) · **[D]** desconocido.

**Leyenda para las diapositivas:** "Cotas de DISEÑO (supuestos), no medidas". Santiago no tiene todavía rodamientos 626ZZ, eje Ø6 ni piñones de acero, y no puede medir hasta mañana.

---

## 1. La idea en pocas líneas

El R1 es un carro **más corto y más bajo** que el del Corte 2, con la misma lógica (tracción trasera, dirección Ackermann por piñón y cremallera) y cinco cambios de fondo:

1. **Más pequeño:** bandeja de 196 mm de largo en vez de 300 mm; batalla de 160 mm en vez de 197 mm [S, decisión de diseño]; cuerpo de 160 mm de ancho [RV, meta del equipo].
2. **Solo motores JGA25:** JGA25-130 para tracción y JGA25-60 para dirección [RV, decisión de Santiago]. Misma familia: cuerpo Ø25, eje Ø4 con plano en D [RV, plano de Seeed].
3. **Tracción de 130 rpm** en vez de las 60 rpm del Corte 2 (46 rpm con carga) [RV: Excel del Corte 2 y ficha del vendedor].
4. **Dirección que gira entre 30 y 40 grados** en la rueda interior (35 nominal, tope ajustable hasta 40) [RV, pedido de Santiago]. El Corte 2 giraba unos 10 grados reales [I, observación de Santiago].
5. **Más acero donde hay carga** (eje, engranes, rodamientos, bielas, pivotes) y **radar HC-SR04** al frente como parte base.

Además se ordena en **tres capas** al estilo F1TENTH: abajo chasis con motores y baterías; en medio el cómputo (PCB, L298N, Tang Nano, HC-06); arriba los sensores.

### Corte 2 contra Corte 3 (la tabla para la diapositiva)

| | Corte 2 | R1 (Corte 3) | Rótulo |
|---|---|---|---|
| Motor de tracción | JGA25-370 de 60 rpm (46 rpm con carga), 12 V | **JGA25-130**, 130 rpm sin carga, 100 rpm con carga | [RV] Excel del Corte 2 y ficha del vendedor |
| Motor de dirección | JGA25 | JGA25-60 | [RV] |
| Chasis | placa de 200 x 300 mm (310 en el informe) en 4 cuartos | bandeja de **196 mm** de largo, 160 mm de ancho, con costillas | [RV] medida de Santiago; [S] el 196 |
| Ancho total con ruedas | ~245 mm | **226 mm** | [I] el 245 es "creo que" de Santiago |
| Altura | 125 mm (HC-06) | **114.5 a 118.5 mm** (el motor de dirección vertical es lo más alto) | [S]; depende del largo L del reductor [D] |
| Batalla / vía | 197 mm / 223 mm (el CAD usaba 190 / 229) | **160 mm / 204 mm** | [RV] 197 y 223 de Santiago, **confirmar con regla**; el 160/204 es [S] |
| Eje trasero | tubo/varilla delgado que se dobla | **acero Ø6**, 2 rodamientos pegados a las ruedas | [S] |
| Engranes | 16T; el del eje estaba **flojo** | 16T de acero con **plano en D + prisionero M3 + cuello** | [RV] 16T; [S] el resto |
| Dirección | piñón 14T m1.5, cremallera de 158 mm, pasadores en ranura, topes ±7.5 mm | piñón 16T m1, cremallera de 76 mm, **bielas rígidas**, 6.7 a 7.6 mm de carrera para 30-40 grados | [RV] Corte 2 (`carro_params.py`); [S] R1 |
| Ángulo interior | CAD: 19.9 grados a ±7.5 mm; real ~10 grados | **35 grados** nominal, hasta 40 | [RV] CAD; [I] real |
| Radio de giro (a su ángulo útil) | 1.23 m a 10 grados; 0.72 m a 18 | **0.33 m** a 35 grados | [I] cálculo propio |
| Radar | no tenía | **HC-SR04 con servo** (servo pendiente de confirmación escrita) | [S] |

### Por qué falló el Corte 2 (corregido con lo que dijeron Santiago y Camila)

Fuentes: Excel `Informacion carro 2do corte.xlsx` (respuestas de Santiago y Camila) [RV], la foto `debajo.jpeg` [I] y lo dicho por Santiago hoy [RV].

El piñón del motor mueve un engranaje atravesado en un "tubo" que une las dos ruedas. Hubo **dos causas**:

| Causa | Qué pasaba | Qué hace el R1 |
|---|---|---|
| **(a) Engranaje no fijado al eje** | El engranaje del eje estaba **flojo** (según el Excel); a veces el contacto con el piñón era malo y las ruedas no giraban [RV] | **Plano en D** en el eje + **prisionero M3** + **cuello** en el engranaje: el engrane no puede girar libre sobre el eje (sección 3) |
| **(b) Eje demasiado flexible** | El tubo "es muy endeble"; se pandea con el peso y las ruedas se doblan [RV, Excel]. Según Santiago, la varilla era **de PLA** [RV, palabras de Santiago] (el CAD la describe de acero Ø4 [I]: contradicción por aclarar) | **Eje de acero Ø6** con el engranaje a 1.5 mm de un rodamiento |

**Cuánto cambia el cálculo de flecha** (E del PLA ≈ 2.5 GPa [S], E del acero ≈ 200 GPa; mismo Ø4, luz de 168 mm entre apoyos; cálculo propio [I]):

| Caso | Acero Ø4 | PLA Ø4 (1/80 de rigidez) | R1: acero Ø6, engrane junto al rodamiento |
|---|---:|---:|---:|
| Al apoyar el carro en el piso: las cargas de las ruedas (3.66 N c/u) levantan el centro del eje | 0.077 mm | **6.2 mm** | 0.008 mm |
| Fuerza del engrane en el centro (0.9 kgf·cm) | 0.31 mm | **24.5 mm** | 0.002 mm |

El diente del módulo 1.5 tiene ~3.4 mm de profundidad. Con **PLA, al apoyar el carro en el piso el centro del eje se levantaría ~6 mm**: más que un diente completo, y por eso los dos engranajes perdían contacto. Con acero Ø4 sería 0.08 mm. La conclusión cambia mucho respecto a mi diagnóstico anterior, que suponía acero: **sí, el cálculo cambia unas 80 veces**. Estos números con PLA son de orden de magnitud: la teoría lineal ya no vale con deformaciones de milímetros y una varilla impresa es más débil que el valor de catálogo del material.

---

## 2. Cada decisión: qué se eligió, qué se descartó y los números

### 2.1 Tamaño general

| Dato | Corte 2 | R1 | Rótulo |
|---|---|---|---|
| Largo de la bandeja | 300 mm (310 en el informe) | **196 mm** (-35 %) | [RV] el 300 (duda 300/310); [S] el 196 |
| Ancho del cuerpo | 200 mm | **160 mm** | [RV] meta del equipo |
| Ancho total con ruedas | ~245 mm | **226 mm** | [S] |
| Largo total con ruedas | no medido | 224 mm (de atrás de la rueda trasera al frente de la delantera) | [S] |
| Altura total | 125 mm | **114.5 mm** (L del reductor 28.7) a **118.5 mm** (L 32.7) | [S]/[I] |
| Batalla | 197 mm | **160 mm** (-19 %) | [S] |
| Vía | 223 mm | **204 mm** | [S] |
| Rueda | Ø64 x 21 g (el CAD usaba Ø65 x 20) | Ø64 x 22 | [RV] Ø64 y masa; [I] el ancho 22 sale de 245 - 223 |

**Qué se descartó.** Conservar la batalla de 197 mm con una bandeja de ~240 mm. Se eligió 160 mm porque la lista de piezas lo permite: a lo largo del carro caben el tren trasero (0 a 40 mm), las baterías apiladas (46 a 116 mm), el motor de dirección (117 a 142 mm) y el eje delantero (160 mm). Lo que fija el largo es la **PCB de 100 mm** de fondo [RV, informe: 114 x 100] más el **motor de dirección de 25 mm** [RV, Ø25]. Acortar más no cabe [I]. El costo es un carro más sensible al volante.

**La altura casi no baja** (de 125 a 114-118 mm): el motor de dirección va vertical y, con el reductor más largo de lo que supuse (sección 2.4), es lo más alto del carro. Con el motor horizontal la altura bajaría, pero ocuparía una franja de 25 x 65 mm del piso donde van las baterías [I]. Se eligió vertical por el largo, no por la altura.

### 2.2 Radio de giro (modelo de bicicleta, R = L / tan(delta) + t/2)

R se mide desde el centro del eje trasero; L = batalla, t = vía.

| Giro de la rueda interior | R del R1 (L=160, t=204) | R con la geometría del Corte 2 (L=197, t=223) si llegara al mismo ángulo | Diámetro que barren las llantas del R1 | Ancho de pasillo barrido por las ruedas del R1 |
|---:|---:|---:|---:|---:|
| 30 grados | 379 mm | 453 mm | 1.04 m | 253 mm |
| **35 grados (nominal)** | **331 mm** | 393 mm | 0.95 m | 256 mm |
| 40 grados | 293 mm | 346 mm | 0.88 m | 258 mm |

Referencia [I]: con 10 grados reales el Corte 2 daba R = 1.23 m. El R1 a 35 grados da 0.33 m. El diámetro incluye solo llantas (sin carrocería ni sensores). El ancho de la U del profesor es [D].

### 2.3 Dirección: qué mecanismo y cuánta carrera

**Qué había en el Corte 2.** Piñón de 14 dientes módulo 1.5, cremallera de 158 mm con 28 dientes, dos bielas con **ranura** de 3.3 x 11.5 mm donde entra un pasador de la cremallera, topes a ±7.5 mm (el CAD da 19.9 y 15.5 grados) [RV: `carro_params.py`].

**Contradicción que no resuelvo yo.** Santiago dice que la cremallera estaba **detrás** del eje delantero. El archivo `carro_params.py` pone los pasadores **delante** del pivote (+22 mm) y dice que "detrás sale anti-Ackermann"; la foto `debajo.jpeg` muestra la cremallera pegada al borde frontal, a la altura o un poco más adelante que el centro de las ruedas [I]. **Hay que mirarlo en el carro** (ver pregunta 8). Lo que sigue **no depende** de la respuesta.

**Qué cambia en el R1** (no es "pasar de delante a detrás"): se mantiene la idea de piñón y cremallera, pero:

1. La **ranura** se reemplaza por una **biela rígida** de acero de 46 mm.
2. La cremallera pasa de 158 mm a **76 mm** y se pone **detrás** del eje delantero, donde la protege el cuerpo.
3. Hay más **giro** para la misma carrera: 35 grados con 7.3 mm en vez de 19.9 grados con 7.5 mm.

Datos de diseño [S]: pivotes a x = ±86 (K = 172 mm), brazo de 20 mm a 30 grados hacia atrás y adentro, pasadores de la cremallera a ±30 mm, piñón de 16 dientes módulo 1 (Ø primitivo 16 mm).

| Giro interior | Giro exterior del mecanismo | Exterior ideal de Ackermann | Error | **Carrera de la cremallera** | Giro del piñón |
|---:|---:|---:|---:|---:|---:|
| 30 grados | 20.4 | 19.6 | +0.8 | **6.73 mm** | 48 grados |
| **35 grados** | 21.9 | 21.8 | +0.2 | **7.26 mm** | 52 grados |
| 40 grados | 22.9 | 23.8 | -0.9 | **7.58 mm** | 54 grados |

Carrera mecánica disponible: ±8 mm (sobra para 40). **Longitud del brazo: 20 mm. Biela: 46 mm. No hay ranura.** El error contra el Ackermann ideal no pasa de 1 grado [I, cálculo en Python; sin probar en el carro].

**Qué se descartó y por qué.**
- **La ranura del Corte 2:** con topes de ±8 mm solo daba 21.3 grados interiores; para 35 grados hubieran hecho falta 12.9 mm de carrera y una ranura hasta 29.5 mm [I, cálculo propio con la geometría de `carro_params.py`].
- **Cremallera detrás con ranura y el brazo hacia adentro:** el cálculo da "anti-Ackermann" (la rueda exterior gira más que la interior). Con biela rígida y brazo hacia atrás-adentro sí da Ackermann [I].
- **Motor de dirección horizontal por el centro:** descartado por el espacio (arriba).

**Verificado en seco (Python):** no hay choque de la llanta con la bandeja, las placas, las bielas ni la mangueta a 30, 35 y 40 grados [I]. Holgura mínima de la llanta a la costilla delantera: 6.6 mm a 35 grados y 4.3 mm a 40 grados.

### 2.4 Tren trasero y motores (con la ficha y el plano de Seeed)

| Elemento | Elección | Alternativa descartada y razón | Rótulo |
|---|---|---|---|
| Eje | Acero Ø6, 224 mm, plano en D de 5.5 mm | Ø4 del Corte 2 (PLA o acero): se flexiona (sección 1) | [S] |
| Rodamientos | **626ZZ** (6 x 19 x 6), dos, pegados a las ruedas | 624ZZ (4 x 13 x 5): solo sirve para Ø4 | [S] serie ISO; confirmar con calibrador |
| Reducción | Dos piñones 16T iguales, módulo 1.5, 24 mm entre centros, 1:1 | Cambiar la relación: no hace falta | [RV] 16T; [S] módulo (se deduce midiendo el Ø exterior / 18) |
| Posición del engrane | Pegado al rodamiento (1.5 mm) | En el centro del eje como en el Corte 2 | [I] |
| Fijación del engrane | Plano en D + prisionero M3 + cuello | Engrane suelto o pegado (causa del Corte 2) | [S] |
| Motor | JGA25-130 transversal contra una placa de aluminio de 3 mm | Soporte impreso | [RV] 2xM3 a 17 mm |

**Datos del motor JGA25** [RV, plano de Seeed `JGA25_datasheet.PDF` pág. 2 y `JGA25-130RPM-DIMENTIONS.jpeg`]: cuerpo del reductor Ø25, motor Ø24.4, eje Ø4 con plano en D a 3.5 mm, parte D de 8 mm, saliente total 11.5 ±0.5 mm desde la cara de montaje, resalte Ø7 de 2.5 mm, 2xM3 a 17 mm (profundidad máxima de rosca 3.5 mm), cuerpo del motor de 30.8 mm y resalte trasero de 4 mm.

**El largo L del reductor depende de la relación** [RV, plano]: Seeed da L = 21 mm solo para la variante de 350 rpm. Los nuestros (130 y 60 rpm) llevan más etapas y son más largos. Con el STL del Corte 2 (que medí: Ø25 x 63.5 mm desde la cara) sale L ≈ 28.7 mm (si el 63.5 cuenta el resalte trasero de 4 mm) o ≈ 32.7 mm [I, sin calibrador]. La ficha del vendedor da 70-85 mm de largo total con encoder, que cuadra con 11.5 + L + 34.8 solo para L entre 24 y 38.7 [RV: `Fichatecnica_JGA25.pdf`; el L = 22 que usé antes queda en 68 mm, **fuera** de ese rango]. **Uso L = 32.7 mm (el más largo, conservador).**

| L del reductor | Altura total del R1 (motor de dirección vertical más alto) | Motor de tracción: extremo interior (x) | Choques nuevos |
|---:|---:|---:|---|
| 22 mm (descartado) | 109.0 mm | 13.2 | ninguno |
| 28.7 mm | 114.5 mm | 6.5 | ninguno |
| **32.7 mm (diseño)** | **118.5 mm** | 2.5 | ninguno |

Con L = 32.7 el motor de tracción llega a 2.5 mm del centro del carro: sigue sin tocar nada. **Otras notas de la ficha** [RV]: encoder incremental de 2 canales, 11-13 pulsos/vuelta en el eje del motor (se multiplican por la relación), 3.3-5 V, 90-110 g por motor (uso 100 g mientras no se pese). **El modelo exacto de motor hay que confirmarlo:** Seeed dice que el JGA25-370 sin sufijo no trae encoder (el con encoder es el -371) [RV]. La familia N20/PIAKO queda descartada.

Velocidad ideal con rueda Ø64: 100 rpm dan 0.335 m/s y 130 rpm dan 0.436 m/s [RV, cálculo verificado]. Con el L298N bajan unos 2 V y la velocidad en vacío cae a ~100 rpm [S].

### 2.5 Baterías y capas

- **Samsung 140 x 70 mm [RV huella]** acostada a lo ancho, pegada al piso. **Caja azul 58 x 92 mm [RV huella]** (en la foto es el portapilas de 3 celdas 18650) apilada encima. **Espesores 15 y 20 mm [S]: hay que medirlos.**
- Se descartó ponerlas lado a lado: pedirían 128 mm de largo (o 232 de ancho). Apiladas ocupan 70 mm de largo. Costo: el tope de la caja azul queda a 51.6 mm del piso [S].

---

## 3. Qué piezas serían de acero y por qué (en simple)

**Regla:** metal donde hay **carga, desgaste o precisión**; plástico solo donde hay que **poner cosas en su lugar**.

| Pieza | Material | Por qué |
|---|---|---|
| Eje trasero Ø6 | Acero | Lleva el peso y el par; si se dobla se pierde el contacto (causa (b) del Corte 2) |
| Dos piñones 16T (eje y motor) | Acero | Los dientes se desgastan en plástico [RV, pedido del docente según Santiago] |
| Rodamientos 626ZZ | Acero | Son de acero por naturaleza |
| Piñón de dirección 16T | Acero | Mismo motivo |
| Bielas, pivotes, semiejes delanteros | Acero | Pequeñas, muy cargadas, giran |
| Separadores hexagonales | Acero | Mantienen una distancia fija entre placas metálicas |
| Tornillería M3 y tuercas | Acero | [RV] pedido del docente |
| Chumaceras (2) | **Aluminio** | Ver abajo |
| Placas de motor y de dirección, manguetas | Aluminio | Cargan, pero el acero pesaría el triple |
| Cremallera | Aluminio | En acero pesaría ~35 g en vez de 12 g [I] |
| Insertos M3 | Latón | [RV] pedido del docente |
| Bandeja base y deck de cómputo | PLA | Solo ubican baterías y electrónica |

### La causa (a) del Corte 2 y cómo se evita: plano en D, prisionero M3 y cuello

```
Eje visto de frente (corte):         Engrane con cuello visto de lado:

     ____                                 _________ ___
    /    \   <- eje redondo Ø6          |  dientes |cuello|   <- el cuello es un cilindro extra
   |      |                              |_________|      |      que "sostiene" el prisionero
   |______|   <- PLANO (D-cut)           |  agujero en D   |
                   donde aprieta el          ^ prisionero M3 entra por el costado y
                   prisionero                 aprieta SOBRE EL PLANO del eje
```

El **plano en D** es una cara plana del eje: el engranaje no puede girar sobre el eje porque su agujero tiene la misma forma. El **prisionero M3** es un tornillo sin cabeza que entra por el costado del cuello y aprieta contra el plano: así el engranaje tampoco se desliza a lo largo del eje. El **cuello** es el cilindro extra del engranaje que da espesor al tornillo. El engrane del Corte 2 estaba flojo justamente por no tener nada de esto [RV, Excel].

### "Chumacera": qué es y cómo queda

Una **chumacera** es el **soporte que sostiene un rodamiento**. El rodamiento es el anillo con bolitas por donde pasa el eje; la chumacera es el bloque que lo agarra y lo une al carro. En el R1 es una pieza de **aluminio** (corte por chorro de agua o CNC) con un agujero de Ø19 para el rodamiento 626ZZ.

```
Vista superior del lado derecho del tren trasero (X crece hacia la derecha), medidas en mm:

 centro   placa de     engranes 16T      CHUMACERA +        rueda
 carro    motor (Al)   (acero)           rodamiento 626ZZ   trasera
   |         |            |                  |                 |
 ..###..|  |  |=====[eje Ø6 de acero que atraviesa todo]===========
         |  |   ()()           [####]           (    )
 motor->|  |    engranan      ^ bloque de aluminio, pegado al engrane (1.5 mm)
              con el eje      sujeta el rodamiento y se une a la placa por 3 separadores
x:     70-73    73.5-81.5         83-89              91-113
```

**Por qué de aluminio y no de acero:** de acero pesarían ~87 g las dos; de aluminio ~30 g [I]. Si el docente exige acero se cambia el material sin cambiar el diseño. **"Chumacera de acero" sigue como pregunta** (sección 6).

### Abrazaderas de acero para los motores (sí van) y bridas de nylon (no van)

- **Abrazaderas de acero para los motores: SÍ.** En el Corte 2 los motores "bailaban" en los soportes impresos y el profesor dijo que se pusieran abrazaderas de acero [RV: palabras del docente relatadas por Santiago]. Una abrazadera es una **tira de acero que rodea el motor y lo aprieta contra un asiento con forma de media luna (la cuna)**, para que no pueda moverse. Se abraza el **reductor** (Ø25) a la mitad de su largo; no se aprieta la lata del motor, la junta reductor-motor ni la cola con el encoder. Una abrazadera por motor, más los 2 tornillos M3 de la cara. Explicación completa, esquemas, medidas y paso a paso en `REQUISITOS_DISENO_R1.md`, sección A.
- **Bridas de nylon (cable ties): NO** van en el diseño del Corte 3 [decisión de Santiago]. Son las tiras de plástico que se aprietan alrededor de los cables. Para los cables: **clips impresos atornillados**. Estos clips y los canales de cable todavía no están modelados.
- Mi lectura anterior confundía las dos cosas; la corrección viene de Santiago y del docente.

### Insertos de latón M3

Un **inserto** es un casquillo de latón con rosca M3 que se **derrite con el cautín dentro de un agujero** de la pieza impresa; el tornillo de acero se enrosca en el latón y no en el plástico. Agujero piloto: **4.0 a 4.2 mm** [fuente: guía de clase de F1TENTH de Santiago]; uso 4.1 mm. El diámetro exterior real de tus insertos es [D]. Pared mínima alrededor: 2 mm [S].

---

## 4. Las capas y dónde va cada cosa

Sistema de coordenadas: origen en el centro del eje trasero, al piso; +X derecha, +Y frente, +Z arriba. Medidas en mm.

```
VISTA LATERAL (el frente del carro a la derecha)

 z=118  .                               | motor de |   [HC-SR04 radar]  z 89-109  <- NIVEL 3 (sensor)
        .                               | direccion|   [  servo     ]
 z=84   .      [L298N 27 alto]          | vertical |
        .      [Tang][HC-06]            | JGA25-60 |   mira al frente: nada lo tapa
 z=57   .   ===PCB 114x100==== NIVEL 2  |          |
 z=55   .   ===deck de computo (PLA)=== |__________|   <- piñón y cremallera abajo (z 36-44)
 z=52   .         [caja azul 58x92]                          NIVEL 1
 z=32   . (rueda)  [Samsung 140x70]   <-- apiladas, al piso   (rueda)
 z=15   . motor JGA25-130 transv.  ____bandeja PLA____
 z=0    _______________________________________________________
       y=-32  eje trasero (y=0)                   eje delantero (y=160)       y=192
```

```
VISTA SUPERIOR (el frente arriba)

                       y=192   frente
            _____ ______________________________ _____
           |rueda| [VL53L0X]    [radar]   [VL53L0X] |rueda|   <- sensores al frente
           |     |        [motor de direccion]      |     |
           |_____|  ==== cremallera (y=143) ====   |_____|   <- eje delantero y=160
                    | bandeja angosta (134 mm) |
              ______|__________________________|______
             | [Samsung 140x70 abajo][caja azul encima] |   cuerpo central 160 mm
             | PCB 114x100 (nivel 2): L298N | Tang | HC-06 |
             |_____ ______________________ ____________|
                   | motor JGA25-130 + engranes |   <- y=24
           _____ __|______ eje trasero y=0 ______|__ _____
          |rueda|  chumacera                chumacera |rueda|
          |_____|                                     |_____|
```

| Componente | Capa | Dónde (x, y, z) | Rótulo |
|---|---|---|---|
| Samsung 140 x 70 | 1 | x ±70, y 46 a 116, z 15 a 30 | [RV] huella, [S] espesor 15 |
| Caja azul 58 x 92 | 1 (apilada) | x ±46, y 52 a 110, z 31.6 a 51.6 | [RV] huella, [S] espesor 20 |
| Motor de tracción | 1 | y = 24, z = 32 | [RV] Ø25; largo [I] |
| Motor de dirección (vertical) | 1 | x = 0, y = 130, z 51 a 118.5 | [S] |
| PCB 114 x 100 | 2 | x ±57, y 2 a 102, z 55 a 57 | [RV] medida del informe |
| L298N 43 x 43 x 27 | 2 | x -54 a -10, y 4 a 48; disipador libre arriba | [RV] medidas dadas |
| Tang Nano 9K 70 x 26 x 10 | 2 | x ±35, y 65 a 91 | [RV] medidas dadas |
| HC-06 | 2, acostado | x 16 a 52, y 10 a 26 | [S] 37 x 16 x 6 |
| 2 VL53L0X | 3 (frente) | x ±50, y 166 a 179, z 26 | [RV] 25 x 12.2; alto [S] |
| HC-SR04 + servo (radar) | 3 | eje en y = 172, z de 64 a 109 | [S], parte base |

### Los VL53L0X y la rueda en el giro máximo (regla de montaje)

**FoV del VL53L0X = 25 grados** completos [RV: hoja de datos ST VL53L0X, DocID029104 Rev 1 (mayo 2016), sección 5.1, "VL53L0X system FOV is 25degrees"; el informe cita DS11555, no abierto esta noche]. Hay reportes de que el cono medido es más angosto (~15 grados) [fuente secundaria: foro de ROS].

Verificación 2D (en `verificar_r1.py`, sección 4b) del cono contra la rueda delantera de su lado a 0, 30, 35 y 40 grados, con el sensor inclinado 0, 10 y 20 grados hacia afuera:

| x del sensor | 0 grados | 10 grados | 20 grados |
|---:|---|---|---|
| 50 mm (diseño) | 53 grados de margen | 43 | 33 |
| 65 mm | 34 | 24 | 14 |
| 70 mm | 21 | 11 | **0.6 (justo)** |

**Regla de montaje [S, margen mínimo de 3 grados]:** x ≤ 65 mm con inclinación de 0 a 20 grados, o x ≤ 70 mm con 0 a 10 grados. **Diseño: x = 50 mm y 0 grados.** La rueda que más se acerca al cono es la **exterior** (gira ~23 grados cuando la interior gira 40, y su frente se mueve hacia adentro); la interior se aleja del sensor. Esto explica la diferencia con el cálculo rápido de Patricia (esquina en x ≈ 73): esa esquina corresponde a una rueda cuyo frente va hacia adentro girada 40 grados, y eso no ocurre en la geometría Ackermann [I]. Conviene revisarlo juntas.

### El radar HC-SR04 con servo

- **Parte base del R1** (Santiago: el HC-SR04 está permitido y es casi obligatorio). **El servo queda pendiente de confirmación por escrito del profesor** [S]; sigue en el CAD.
- HC-SR04: 45 x 20 mm con cápsulas de 12 mm [RV, plano]. Gira sobre un eje vertical por su centro, barrido de ±60 grados [S].
- Necesita un **cilindro libre de Ø ≈ 59 mm** (radio de barrido 26.2 mm + holgura): el motor de dirección queda a 3.4 mm de ese cilindro y los VL53L0X a 11 mm [I].
- Va sobre un mástil de 13 mm; **el motor de dirección (118.5 mm) es más alto que el radar (109 mm)**, pero está **detrás** del sensor (y = 142 contra 172), así que **no tapa su vista horizontal**. Para que el radar sea el punto más alto habría que alargar el mástil a ~24 mm y la altura total subiría a ~121 mm [I].
- El HC-SR04 es de 5 V y la FPGA acepta 3.3 V: la señal ECHO necesita adaptación de nivel.

### Los principios de F1TENTH que se adaptaron

| Principio | Cómo se refleja en el R1 |
|---|---|
| Capas: chasis, cómputo, sensor | 3 niveles; el sensor al frente y sin nada delante |
| Centro de masa bajo | Samsung al piso y caja azul encima, todo debajo de z = 52 |
| Ackermann con modelo de bicicleta | Tabla de la sección 2.2 con L = 160 mm |
| Placas rígidas y sustituibles | Placas de aluminio de 3 mm; deck de PLA aparte |
| Piñón con cuello y D-cut | Cuello de 6 mm (eje) y 3 mm (motor) para el prisionero M3 |
| Insertos con piloto 4.0-4.2 mm | Piloto de 4.1 mm |
| **No se copió** | La escala 1:10, la Jetson, el VESC ni el LiDAR |

**La imagen del chasis de 270 x 118 mm** (WhatsApp (4), ancho total 197 mm, rueda Ø75) es una estimación de ChatGPT de un chasis comercial genérico: **no es requisito**. Se usa solo como inspiración de estilo (placa alargada, dirección en un extremo). Ojo: ahí 197 mm es el ancho total entre ruedas, y coincide con el 197 mm que usamos como batalla: **hay que confirmar la batalla con regla**. Las medidas del R1 usan rueda Ø64 real.

---

## 5. Valores de diseño que NO se pudieron medir (para la leyenda de cada diapositiva)

Rodamiento 626ZZ y eje Ø6 con plano de 5.5 mm; módulo 1.5 de los piñones; masa de baterías; espesores de baterías; L del reductor (28.7 a 32.7); posición exacta del plano D del eje del motor; modelo exacto del motor (370 o 371); diámetro del buje de las ruedas. **La presentación es solo CAD: no hace falta que lleguen las compras antes del miércoles** (lista en `ORDEN_NOCHE.md`, sección 7).

---

## 6. Dudas abiertas que dependen de Santiago

1. **Batalla** con regla (el 197 coincide con el ancho total de la imagen ajena).
2. **Cremallera del Corte 2:** ¿delante o detrás del eje delantero? Mirando el carro: ¿los brazos van de la cremallera hacia **adelante** o hacia **atrás** hasta las manguetas?
3. **Varilla del Corte 2:** ¿era de PLA (como dijiste hoy) o de acero Ø4 (como dice el CAD)?
4. **¿"Chumacera de acero"** exige carcasa de acero o basta rodamiento de acero y carcasa de aluminio?
5. Espesor y masa de la **Samsung** y de la **caja azul**.
6. **L del reductor** del JGA25-130 y del JGA25-60 (de la cara de montaje a la cara trasera).
7. Modelo exacto del motor: JGA25-370 (sin encoder) o JGA25-371 (con encoder).
8. Prueba en el carro: ¿qué toca cuando la dirección llega al tope (llanta con chasis, biela, cremallera)?
9. **Servo del radar:** confirmación **escrita** del profesor.
10. **Abrazaderas de motor:** ¿se consigue una abrazadera omega de acero para tubo de Ø25 mm (10 mm de ancho)? Si no, ¿aceptan un fleje de acero doblado o una abrazadera de manguera de 20-32 mm?
11. Diámetro exterior y largo de los **insertos** de latón.
12. Tamaño de la **cama de la impresora** (para el R1 físico, después del miércoles).
13. **Pesar las dos baterías** (cambia el balance lateral del carro: ver `REQUISITOS_DISENO_R1.md`, sección C).

(Decididas por Santiago: **radar = parte base**, **sin bridas de nylon pero con abrazaderas de acero para los motores**, **CAD en SolidWorks (cuando él lo abra)**, **valores de diseño aunque no estén medidos**.)

---

## 7. Qué hay hecho (todo en `Tercer_Corte\R1_SolidWorks\`)

| Archivo | Qué es |
|---|---|
| `construir_todo_sw.py` | **Script maestro**: construye por bloques B1-B4, ensambla, guarda y exporta imágenes a `imagenes_solidworks\`; no se detiene si una pieza falla |
| `ORDEN_NOCHE.md` | Orden de ejecución, tiempos estimados, lista de piezas, pendientes y lista de compras |
| `INVENTARIO_CORTE2.md` | Qué material gráfico del Corte 2 existe en el disco |
| `r1_params.py`, `r1_piezas.py` | Parámetros y 37 piezas |
| `ensamble_r1.py` | Ensamble por posicionamiento, con el giro de la dirección a 0/35/40 grados |
| `verificar_r1.py`, `resultados_verificacion.md` | Verificación completa en Python |
| `abrir_corte2_step.py` | Intenta abrir el STEP del Corte 2 en SolidWorks (**no probado**) |
| `REQUISITOS_DISENO_R1.md`, `masas_cm.py`, `resultados_masas_cm.md` | Abrazaderas de motor, espacios fijos (nidos), masas, centro de masa y estabilidad |

**Corrió en Python (sin SolidWorks):** 37 de 37 piezas con volumen por fórmula y por trama dentro del 1 % y sin contornos que se crucen; 59 colocaciones válidas a 0, 35 y 40 grados (las bielas conservan su largo); pila axial del tren trasero; dirección a 30/35/40 grados sin choques 2D; cono del VL53L0X; baterías, PCB y módulos dentro de sus límites; masa aproximada. Se probó el script maestro en modo seco (`--seco`): las 37 piezas pasan.

**NO corrió:** nada de la construcción en SolidWorks. Detalles de la API que pueden fallar al primer intento: sentido de la extrusión inversa (el script lo comprueba y lo corrige), vistas con `ShowNamedView2`, transformaciones del ensamble y color. Cinco pares de piezas del tren trasero salen como posibles choques de cajas envolventes (falsos positivos; el análisis a mano da 2.8 a 3.2 mm de holgura).

**El CAD no incluye todavía:** agujeros radiales de los prisioneros, clips y canales de cable, cubierta, insertos, tornillería, sujeción de las baterías, soportes de los VL53L0X, guía de la cremallera y topes ajustables, fijación del semieje delantero.

**Masa** (con motores de 100 g [S]): metal ~362 g, PLA ~92 g, ruedas 92 g [RV]. Con baterías medidas (34+60 g) el R1 quedaría en ~1071 g y con baterías normales de ese tipo en ~1327 g [S]. No se puede cerrar hasta pesar baterías y electrónica. **No prometo 1.20 kg.**

---

## Dos preguntas para que justifiques la idea

1. **Causas del fallo:** el Corte 2 tuvo dos causas (engranaje flojo y eje flexible). Explicá con tus palabras qué hace el **plano en D con prisionero** y qué hace el **eje de acero Ø6 con el engranaje pegado al rodamiento**, y a cuál de las dos causas ataca cada uno.
2. **Sensor y rueda:** en un giro a la derecha, ¿qué rueda delantera se acerca más al cono del VL53L0X de su lado, la interior o la exterior, y por qué? (Pista: pensá hacia dónde se mueve el frente de cada rueda.)
