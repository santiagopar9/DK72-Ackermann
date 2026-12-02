# ORDEN_NOCHE: qué correr y en qué orden (presentación del miércoles 28-oct, solo CAD)

Autora: Renata. Todo lo de este documento está **preparado pero NO corrido en SolidWorks**: SolidWorks no se abrió ni se inició. Lo que sí se corrió es la verificación en Python (sin SolidWorks), y se resume en la sección 5.

Rótulos: **[RV]** requisito verificado · **[I]** interpretación · **[S]** supuesto · **[D]** desconocido.
**Regla para las diapositivas:** en cada una donde salga una cota del R1 poné la leyenda **"Cotas de DISEÑO (supuestos), no medidas"**. Santiago no tiene los rodamientos, el eje Ø6 ni los piñones de acero y no puede medir nada hasta mañana.

---

## 1. Antes de empezar (5 minutos)

1. Abrí SolidWorks vos (pantalla de inicio, sin documentos abiertos). **El script no lo abre.**
2. Abrí una terminal en `Tercer_Corte\R1_SolidWorks\`.
3. Prueba de conexión sin riesgo: `python construir_todo_sw.py --bloques B4`. Si SolidWorks no está abierto, el script dice "SolidWorks NO esta abierto" y termina sin hacer nada.
4. Si algo falla de forma rara con una pieza, **no pares**: el script maestro registra el error en `log_construccion.txt` y sigue con la siguiente.

## 2. Orden de ejecución (el que mejor se ve en pantalla aunque algo falle)

Tiempos por bloque: **[S] estimados, sin haberlos medido en esta máquina**. Cada pieza abre un documento, dibuja, extruye, verifica el volumen, guarda y toma una foto. Los engranajes tienen ~300 segmentos por contorno y son los más lentos.

| Orden | Comando | Qué construye | Piezas | Tiempo [S] | Por qué en este orden |
|---|---|---|---:|---|---|
| 1 | `python construir_todo_sw.py --bloques B3` | Bandeja base y deck de cómputo | 2 | 3-5 min | Es la "base" que ocupa la pantalla: con esto solo ya hay carro |
| 2 | `python construir_todo_sw.py --bloques B4` | Ruedas, motores, baterías, PCB, L298N, Tang Nano, HC-06, 2 VL53L0X, servo y HC-SR04 | 13 | 10-15 min | Son cajas y cilindros simples; dan la distribución de capas y el radar |
| 3 | `python construir_todo_sw.py --bloques B1` | Tren trasero: eje Ø6, chumaceras + rodamientos, engranes 16T, placas, separadores | 13 | 20-30 min | Es lo que más cambia contra el Corte 2 (la causa del fallo) |
| 4 | `python construir_todo_sw.py --bloques B2` | Dirección: cremallera, piñón, bielas, pivotes, semiejes, manguetas, placas | 9 | 15-25 min | Es la pieza que "se mueve" en la presentación (0/35/40 grados) |
| 5 | `python construir_todo_sw.py --solo-ensamble` | Ensamble, guardado e imágenes | 1 | 5-10 min | Usa los `.SLDPRT` que existan; omite los que falten y lo avisa |

Si preferís un solo comando y dejarlo corriendo: `python construir_todo_sw.py` (hace B1, B2, B3, B4 y B5 seguidos; **45-80 min [S]**).

**Si el tiempo aprieta**, el mínimo que "se ve completo" es el orden 1 + 2 + 5: bandeja, ruedas, electrónica, sensores y radar (≈ 25 min [S]). Después se agrega B1 y B2 y se vuelve a correr `--solo-ensamble`.

### Lo que sale al terminar

- `piezas\*.SLDPRT` (una por pieza) y `piezas\DK72-R1_ensamble.SLDASM`.
- `imagenes_solidworks\`: `R1_isometrica.png`, `R1_superior.png`, `R1_lateral.png`, `R1_frontal.png`, `R1_direccion_0.png`, `R1_direccion_35.png`, `R1_direccion_40.png`.
- `log_construccion.txt` y `resultado_construccion.json` con el estado de cada pieza: OK / FALLO / SALTADA.
- Cada pieza se verifica por **volumen contra SolidWorks** (`verificar_volumen`, tolerancia 1 %). Si no coincide, no se guarda como válida y se marca FALLO.

## 3. Lista priorizada de piezas (para que el ensamble se vea completo y creíble)

| Prioridad | Qué se ve en pantalla | Pieza(s) | Bloque | Quedaría sin ella |
|---:|---|---|:--:|---|
| 1 | Bandeja (la "placa alargada") | R1-08A bandeja base; R1-08B deck de cómputo | B3 | Carro sin cuerpo |
| 2 | Ruedas | R1-09C traseras x2, R1-09D delanteras x2 | B4 | Carro sin ruedas |
| 3 | Eje trasero + chumaceras + motor | R1-02 eje Ø6; R1-01D/I chumaceras; R1-01R rodamientos x2; R1-09A motor JGA25-130; R1-04D/I placas; R1-04S separadores | B1/B4 | Tracción incompleta |
| 4 | Engranajes 16T con cuello | R1-03A engrane de eje; R1-03B engrane de motor | B1 | Sin el punto central de la historia (acero + D-cut + prisionero) |
| 5 | Dirección: cremallera, bielas, mangueta, motor | R1-05A cremallera; R1-05B piñón; R1-05C bielas x2; R1-06D/I manguetas; R1-05D pivotes; R1-05E semiejes; R1-07A/B placas; R1-09B motor JGA25-60 | B2/B4 | Sin la dirección a 35/40 grados |
| 6 | Baterías | R1-09E Samsung 140x70; R1-09F caja azul 58x92 | B4 | Sin la capa 1 |
| 7 | Electrónica | R1-09I PCB 114x100; R1-09G L298N; R1-09H Tang Nano 9K; R1-09J HC-06 acostado | B4 | Sin la capa 2 |
| 8 | Sensores | R1-09K VL53L0X x2 (frente); R1-09L servo + R1-09M HC-SR04 (radar, parte base) con su mástil | B4 | Sin la capa 3 |

El **radar es parte base del R1** (Santiago: el HC-SR04 está permitido y es casi obligatorio). El **servo** que lo gira queda marcado como **PENDIENTE DE CONFIRMACIÓN POR ESCRITO del profesor** [S]: sigue en el CAD, no se quitó.

## 4. Lo que NO está en el CAD (pendiente, no necesario para la presentación)

- Agujeros radiales para los **prisioneros M3** (engranajes, ruedas, collares).
- **Clips impresos atornillados** para cables y **canales de cable**. **No hay bridas (cable ties) en el diseño del Corte 3**: solo clips impresos con tornillo.
- **Cubierta** desmontable.
- **Insertos de latón M3** y **tornillería M3** (van en la lista de materiales; no se modelan uno por uno).
- Sujeción de la **caja azul y de la Samsung** al piso (correas atornilladas o topes): hoy son solo bloques.
- Soportes de los **VL53L0X** (el CAD los pone como cajas; la regla de montaje está en la sección 6).
- Guía de la cremallera y topes ajustables a 30-35-40 grados, y la fijación del semieje delantero a la mangueta (**DETALLE PENDIENTE**).
- Imán y placa del **AS5600**, y el buzzer.
- **Abrazaderas de acero de los motores, cunas y ménsula** (requisito del docente): diseñadas en `REQUISITOS_DISENO_R1.md`, sección A; todavía NO modeladas. Los **nidos** de baterías y electrónica (topes y retenedores) también están solo descritos (sección B).

## 5. Qué se verificó en seco (Python) y qué NO

**Corrió en Python, sin SolidWorks (resultado real en `resultados_verificacion.md`):**

- 37 de 37 piezas pasan: volumen por fórmula contra volumen por trama (dos métodos independientes) con diferencia menor que 1 %, y contornos sin auto-intersección.
- 59 colocaciones válidas a 0, 35 y 40 grados (todas con rotación propia, determinante +1); las bielas conservan su largo de 46 mm a 35 y 40 grados.
- Pila axial del tren trasero (holguras de 1.5 mm entre el engrane y la chumacera, 2.0 mm entre chumacera y rueda).
- Barrido de la rueda delantera a 30/35/40 grados: sin choque con la bandeja, las placas, las bielas ni las manguetas (2D por niveles).
- Cono del VL53L0X contra la rueda: ver sección 6.
- Distribución: baterías, PCB y módulos dentro de sus límites; campo libre del radar.

**NO corrió y NO se debe presentar como verificado:**

- Nada de la construcción en SolidWorks: ningún `.SLDPRT`, ningún ensamble, ninguna imagen de SolidWorks. Las imágenes de `imagenes_python\` son esquemas de Python, no renders.
- Detalles de la API que pueden fallar al primer intento: el sentido de la extrusión inversa (el script lo comprueba y lo corrige solo), `ShowNamedView2` para las vistas, `Transform2` del ensamble y el color de los componentes (si falla el color, el ensamble queda sin color y sigue).
- Cinco pares de piezas del tren trasero salen como posibles choques de cajas envolventes (falsos positivos por la caja; el análisis a mano da holgura de 2.8 a 3.2 mm). Confirmar con "Interferencia" de SolidWorks una vez armado.

## 6. Regla de montaje de los VL53L0X (cono contra la rueda interior en el giro máximo)

**Dato:** FoV del VL53L0X = **25 grados** completos [RV: ST, hoja de datos VL53L0X DocID029104 Rev 1 (mayo 2016), sección 5.1, "VL53L0X system FOV is 25degrees"; el informe del Corte 2 cita DS11555, que no se pudo abrir esta noche]. Hay reportes de que el cono medido es más angosto, cerca de 15 grados [fuente secundaria: foro de ROS], lo que juega a favor.

**Método** (en `verificar_r1.py`, sección 4b): cono horizontal 2D con vértice en el frente del sensor (y = 178.6), semiángulo de 12.5 grados, contra la rueda delantera (Ø64 x 22, a la altura del sensor, z = 28.5) a 0, 30, 35 y 40 grados, para la rueda interior y la exterior, con el sensor inclinado 0, 10 y 20 grados hacia afuera. Margen = ángulo entre el borde del cono y la esquina más cercana de la rueda.

| x del sensor (centro) | 0 grados de inclinación | 10 grados | 20 grados |
|---:|---|---|---|
| 40 mm | 57.6 grados de margen | 47.6 | 37.6 |
| 50 mm | 53.4 | 43.4 | 33.4 |
| 60 mm | 42.8 | 32.8 | 22.8 |
| 65 mm | 33.8 | 23.8 | 13.8 |
| 70 mm | 20.6 | 10.6 | **0.6 (justo)** |

(Margen del peor caso entre 0, 30, 35 y 40 grados.)

**Regla de montaje [S, margen mínimo de 3 grados elegido por Renata]:** usar **x ≤ 65 mm con inclinación de 0 a 20 grados**, o x ≤ 70 mm con inclinación de 0 a 10 grados. **El diseño usa x = 50 mm y 0 grados** (margen de 53 grados).

**Diferencia con el cálculo rápido de Patricia** (esquina en x ≈ 73, y ≈ 192 a 40 grados; margen ~19 mm con el sensor en x = 50 y ~6 mm en x = 60) [I]: esa esquina corresponde a una rueda cuyo frente se mueve **hacia adentro**. En un giro a la derecha, el frente de la rueda **interior** (la que gira 40 grados) se mueve hacia **afuera**, alejándose del sensor (su esquina delantera interior queda en x ≈ 110, y ≈ 181). La que se mueve hacia adentro es la rueda **exterior**, que solo gira unos 23 grados cuando la interior gira 40 (esquina delantera interior en |x| ≈ 78, y ≈ 191). Con esa rueda y el sensor en |x| = 50 el margen angular es 53 grados (≈ 20 mm laterales a 13 mm delante del sensor, que coincide con el orden de magnitud de tu cálculo); con el sensor en |x| = 70 el margen baja a ≈ 20 grados. Conviene que lo revisemos juntas con tu geometría. Si el cono real es más ancho de 25 grados, la regla se aprieta. **Esta regla es de diseño [S]; sin medir en el carro.**

## 7. Lista de compras (NO llega antes del miércoles; la presentación es solo CAD)

Todo se modela igual con los valores de diseño marcados [S]. Confirmar con calibrador cuando llegue.

| Qué | Cant. | Valor de diseño | Qué confirmar |
|---|---:|---|---|
| Rodamientos 626ZZ (6 x 19 x 6) | 2 | [S] serie ISO | Medidas reales |
| Eje de acero Ø6 x 224 mm con plano en D (5.5 mm de lado a lado) | 1 | [S] | Diámetro y plano |
| Piñones de acero 16T, módulo 1.5 | 2 | [S] m = Ø exterior / 18 | Módulo, agujero, cuello |
| Chumaceras de aluminio 6 mm (corte por chorro de agua o CNC, escariado Ø19.00) | 2 | [S] | Si el taller las hace |
| Placas de aluminio 3 mm: motor, apoyo, dirección inferior y superior | 4 | [S] | Espesor disponible |
| Manguetas de aluminio | 2 | [S] | — |
| Cremallera módulo 1 y piñón de dirección 16T módulo 1 | 1 + 1 | [S] | Módulo disponible |
| Bielas planas de acero 8 x 3 mm; pivotes Ø4; ejes Ø5 | 2 + 2 + 2 | [S] | — |
| Separadores hexagonales M3 de acero: 5, 10, 13, 25 y 38 mm | 4 + 6 + 2 + 4 + 4 | [S] | — |
| Insertos de latón M3 heat-set | ~40 | [S] piloto 4.1 mm (guía de clase: 4.0-4.2) | Ø exterior y largo |
| Tornillería M3 de acero y tuercas | varios | [RV] pedido del docente | — |
| Servo (radar) y HC-SR04 | 1 + 1 | [S] | **Confirmación escrita del servo** |

## 8. Cómo mostrar el "carro del Corte 2" y el "carro del Corte 3"

Ver `INVENTARIO_CORTE2.md`: el Corte 2 existe como STEP, F3D y STL de Fusion; el ensamble completo se puede abrir en SolidWorks con **Archivo → Abrir → `carro_completo_chasis_partido.step`** (no probado en esta máquina). Para la comparación, la tabla Corte 2 vs Corte 3 está en `IDEA_R1_explicada.md`, sección 1.
