# Estado actual del proyecto — Carro Ackermann v2

> Generado el 2026-09-07. Reemplaza, en todo lo que se contradiga, al `CLAUDE.md` original y a los PDFs de v1 (`Cableado_General_Proyecto.pdf`, `Guia_PCB_EasyEDA_Ackermann.pdf`) — esos documentos tenían datos que ya se corrigieron con evidencia real (código, multímetro, o decisiones tomadas en conversación con Camila). Ver la sección final para el detalle de qué cambió y por qué.

---

## 1. Qué hay en esta carpeta

- `codigo/` — los 27 archivos `.v` + `tangnano9k.cst` + `build.ps1`, en su versión más reciente y revisada. Todos pasaron por revisión línea por línea (ver §2).
- `netlist_pcb.html` — copia local de la guía de PCB. La versión viva y actualizable está publicada en: https://claude.ai/code/artifact/a1ef0f25-915c-4b5e-b18e-ec136b881dbd
- Este archivo.

## 2. Estado del código — revisado 100%, archivo por archivo

**Sin hallazgos, listos:** `i2c_master_generico.v`, `i2c_arbitro.v`, `as5600_driver.v`, `ads1115_driver.v`, `control_direccion.v`, `control_traccion.v`, `eje_delantero_posicion.v`, `joystick_decoder.v`, `medidor_velocidad.v`, `modo_selector.v`, `selector_fuente.v`, `uart_rx.v`, `uart_tx.v`, `protocolo_app.v`, `telemetria_tx.v`, `parpadeo.v`, `pwm.v`, `quad_decoder.v`, `logica_auto.v` (ver detalle abajo), `tangnano9k.cst`.

**Testbenches reales, simulados y pasando (2026-10-01, Icarus Verilog, instalado para esto):**
- `tb_i2c_master_generico.v` — 7 casos (escritura/lectura simple, lectura multibyte con verificación de empaquetado, dirección sin respuesta/NACK, reset a mitad de transacción, saturación MAX_BYTES=4, num_bytes=0), 15/15 chequeos OK. Modelo de esclavo real sobre scl/sda con ACK/NACK bit a bit.
- `tb_i2c_arbitro.v` — 4 casos (orden round-robin completo, aislamiento de done/ack_error por cliente, no arranca turno nuevo si el maestro está ocupado, reset a mitad de turno), 12/12 chequeos OK. Maestro genérico reemplazado por un maestro falso configurable, para aislar la verificación del árbitro de la del protocolo I2C real (que ya cubre el testbench de arriba).
- Nota honesta: esto cubre simulación funcional (comportamiento correcto), no síntesis — falta confirmar "cero latches inferidos" corriendo Gowin EDA o Yosys, que Santiago sí tiene localmente. Sigue siendo el primer paso real del criterio de terminado del proyecto para estos dos módulos, que antes tenían 0 testbenches ejecutados confirmados.

**Con riesgo anotado, no bloqueante:** `vl53l0x_driver.v` — no replica la calibración/inicialización oficial del sensor (SPAD, referencia). El comentario del propio archivo dice que esto da "menos precisión"; nuestra evaluación es que es más probable que **no rangee en absoluto** sin esa secuencia, no solo que sea menos preciso — pero no se puede confirmar sin el sensor físico. **Acción pendiente: probar el ranging apenas llegue el VL53L0X, antes de avanzar con `logica_auto.v` en hardware real.**

**Bugs reales encontrados y corregidos en el camino** (por si aparece una versión vieja de estos archivos en otro lado, no usarla):
- `i2c_master_generico.v`: el maestro solo revisaba la señal `start` durante su `tick` interno (1 de cada ~67 ciclos). Un pulso de `start` de 1 ciclo desde `i2c_arbitro.v` casi nunca coincidía, causando bloqueo total desde la primera transacción. Corregido con una bandera `start_pending` que captura `start` en cualquier ciclo.
- `logica_auto.v` (versión Corte 2 original): usaba umbrales binarios (`distancia < 300mm`) y constantes fijas — el patrón ON/OFF que el `CLAUDE.md` prohíbe explícitamente para este modo, con fórmulas continuas ya especificadas (`v_ref`, `θ_ref`). Reescrito con las fórmulas continuas en punto fijo Q8; el único estado discreto que queda es la maniobra de reversa (justificada: caso físico de "sin espacio para girar", no un sustituto de la fórmula).
- `logica_auto.v`: el tope `ANGULO_MAX_GRADOS` seguía en 45° (dato viejo del `CLAUDE.md` original) — corregido a 20°, igual que `eje_delantero_posicion.v` (ver §4).
- `eje_delantero_posicion.v` / `top.v`: el límite mecánico de dirección estaba en 18° (dato de v1, mecanismo viejo) — corregido a 20°, el nuevo objetivo de diseño para el piñón-cremallera (ver §4).
- `tangnano9k.cst`: `rst_n`, `led_direccional_izq` y `led_direccional_der` estaban declarados `LVCMOS33`, pero esos pines están en el Banco 3, cableado físicamente a 1.8V en la placa — corregidos a `LVCMOS18`. Esto no depende de qué toolchain compile el bitstream final, es un hecho eléctrico de la placa (ver §5).
- `tangnano9k.cst`: los nombres de LED (`led_izq`, `led_der`, `led_f`, `led_r`, `led_in3`, `led_in4`) no coincidían con los puertos reales de `top.v` (Segundo Corte) — corregidos a `led_direccional_izq`/`led_direccional_der`.

## 3. Pinout completo confirmado (Tang Nano 9K)

| Señal | Pin | Estado |
|---|---|---|
| `clk` | 52 | documentado |
| `rst_n` | 3 | documentado — LVCMOS18 (Banco 3, 1.8V físico) |
| `en_general` | 41 | **confirmado** contra la placa física |
| `in1_trasero` | 29 | documentado |
| `in2_trasero` | 30 | **confirmado** |
| `ena_trasero` | 25 | **confirmado** |
| `in3_delantero` | 26 | **confirmado** |
| `in4_delantero` | 33 | **confirmado** |
| `enb_delantero` | 34 | **confirmado** |
| `encoder_a_trasero` | 42 | **confirmado** (Santiago, multímetro) |
| `encoder_b_trasero` | 51 | **confirmado** (Santiago, multímetro) |
| `encoder_a_delantero` | 53 | documentado — cableado, no usado por el lazo (lo reemplaza el AS5600) |
| `encoder_b_delantero` | 54 | documentado — ídem |
| `scl` | 27 | **confirmado** |
| `sda` | 28 | documentado |
| `uart_rx` (HC-06 TX) | 35 | documentado — antes era `limite_izq`, obsoleto en v2 |
| `uart_tx` (HC-06 RX) | 40 | documentado — antes era `limite_der`, obsoleto en v2 |
| `xshut_izquierdo` | 36 | **confirmado** (Camila, multímetro) |
| `xshut_derecho` | 37 | **confirmado** (Camila, multímetro) |
| `switch_fuente` | 38 | **confirmado** (Camila, multímetro) |
| `buzzer` | 39 | **confirmado** (Camila, multímetro) |
| `led_direccional_izq` | 11 | documentado — LVCMOS18 (Banco 3) |
| `led_direccional_der` | 13 | documentado — LVCMOS18 (Banco 3) |

"Documentado" = consistente en el código y los archivos fuente, no verificado a ojo por ninguno de los dos. "Confirmado" = alguien lo verificó físicamente con multímetro/serigrafía. Ningún pin usa el rango 68-75 (HDMI, prohibido).

## 4. Mecánica — decisiones vigentes

> Actualizado 2026-09-30 con datos reales del chat de SolidWorks (`Resumen_Chat_SolidWorks_Carro_Ackermann.pdf`, sesión del 30-sep-2026). Esto reemplaza el estado "todavía sin definir" que tenía esta sección — las cotas principales del chasis y la dirección YA están definidas, no son invención de ejemplo (las únicas cotas de relleno fueron las de los scripts de prueba del pipeline Python↔SolidWorks, `cubo_agujero` y `eje_escalonado`, que no son piezas del carro).

- **Chasis nuevo, desde cero.** El chasis de Corte 1 ("carro verde") se descarta por completo. **Envolvente máxima: 250×200 mm** (alto no importa). **Vía delantera: 160 mm. Distancia entre ejes (batalla): 190 mm. Diámetro de rueda: 65 mm** (ruedas nuevas a comprar, no las de Corte 1).
- **Mecanismo de dirección: piñón-cremallera con dos bielas bell-crank**, diseñado de cero (no se reutiliza la palanca+bielas de v1). Módulo 1.5, ángulo de presión 20°, giro de −20° a +20° por rueda (coincide con el objetivo ±20° ya acordado con Camila para el AS5600).
  - **Piñón:** Z=14, diámetro primitivo 21 mm, diámetro exterior 24 mm, ancho 8 mm, agujero tipo D de 4.15 mm (acopla al eje D de 4 mm del motor de dirección).
  - **Cremallera:** 158 mm de largo, 12 mm de alto, 8 mm de ancho de cara, 28 dientes, dos pasadores de 3 mm separados 142.9 mm entre ejes. Diente fino para FDM (punta 1.26 mm, fondo 0.99 mm) — justo con boquilla de 0.4 mm, imprimir acostada y con capas finas.
  - Script `pieza_dir_02_cremallera.py` ya escrito con esta geometría (volumen esperado 13 376.8 mm³, validado por fórmula del cordón); pendiente de ejecutarse en SolidWorks y confirmar.
  - **Corrección 2026-10-01 (Santiago):** la mangueta-biela (DIR-01) y el soporte de motor de dirección (DIR-04) NO tienen cotas ya definidas — la "conversación de la biela" que mencionaba el resumen de SolidWorks fue exploratoria, sin números reales fijados. No inventar ni asumir que esas cotas existen en algún lado.
  - **Prototipo físico (foto `Diseño_base.jpeg`, 2026-10-01):** existe una maqueta impresa en PLA de la dirección piñón-cremallera con las dos bielas bell-crank (verde), que valida el CONCEPTO del mecanismo (piñón-cremallera + bell-crank funciona). **Corrección 2026-10-01 (Santiago):** la maqueta en sí NO se usa como referencia de cotas — DIR-01 (mangueta-biela) y DIR-04 (soporte motor de dirección) se diseñan desde cero en CAD, no se mide/copia la maqueta física. Queda solo como prueba de concepto, no como plano.
  - **Pendiente nuevo, explícito de Santiago:** falta agregar el diferencial/eje trasero — la maqueta de la foto es solo el módulo de dirección, no incluye la parte trasera de tracción. Aclaración importante: **no reutilizar el diseño trasero del carro de Corte 1** ("no como el carro del primer corte que hicimos") — el eje trasero/diferencial se diseña nuevo, igual que el resto.
  - Santiago no puede compartir datasheets de los componentes comprados — las cotas de motor/L298N/Tang Nano/etc. se toman por calibrador directo sobre la pieza física, no por datasheet. Confirma el método que ya tenía Renata, no lo cambia.
- **Motores: JGA25-370, 60 RPM, 12 V, con encoder Hall integrado, eje tipo D de 4 mm** — uno para tracción y uno para dirección (mismo modelo para los dos).
- **Rango de dirección objetivo: ±20°** (acordado entre Santiago y Camila, y ahora también el rango de giro de diseño del piñón-cremallera). No es una medida del mecanismo viejo (que era ±18°) ni el dato original del `CLAUDE.md` (±45°, superado) — es una meta de diseño para el mecanismo nuevo.
- **Geometría Ackermann real**: la diferencia de ángulo entre rueda interior y exterior en una curva la resuelve la geometría de los brazos de dirección (trapecio/bell-crank), no el control — el AS5600 mide un solo ángulo (columna/cremallera) y el resto es mecánico.
- **AS5600 no disponible para comprar** (pendiente verificar si esto sigue así — el resumen de SolidWorks ya lista "soporte AS5600 con imán" como pieza de montaje, verificar con Santiago si consiguió el imán diametral y el sensor). Si no aparece, alternativas evaluadas: **MT6701** (sustituto más citado del AS5600 por escasez de stock, mismo principio magnético/I²C) o **AS5048B** (misma familia AMS, 14 bits en vez de 12). Ninguno de los dos tiene su dirección I²C ni mapa de registros verificado todavía.
- **Se evaluó y se descartó** reemplazar el AS5600 por el encoder propio del motor de dirección — sin referencia absoluta al arrancar, deriva acumulada, y relación pulsos→grados dependiente de una reducción y geometría que ahora sí está definida (ver arriba) pero no se usó para esa alternativa.
- **Material de impresión: PLA.** Restricciones del docente vigentes: sin HC-SR04, sin servomotor.
- **Conteo de piezas del carro** (SolidWorks, 2026-09-30, corregido 2026-10-01 — ver nota debajo): **16 tipos / 20 unidades impresas** + modelos envolventes (bloques con huecos de tornillo, cotas por calibrador, para verificar espacios de ensamble — no se imprimen): motor JGA25-370, rueda, L298N, Tang Nano 9K, HC-06, AS5600 con imán, sensor de distancia, buzzer, PCB propia, batería, interruptor, rodamiento 624ZZ. **Ya NO incluye joystick ni OLED** (ver corrección abajo) — de los 14 envolventes originales quedan 12.
  | Grupo | Piezas | Tipos | Unid. | Estado |
  |---|---|---|---|---|
  | Dirección | DIR-01 mangueta-biela (2, espejadas, diseño desde cero); DIR-02 cremallera; DIR-03 piñón; DIR-04 soporte motor dirección (diseño desde cero); DIR-05 guía de cremallera (2); DIR-06 buje de pivote (2, opcional) | 6 | 9 | DIR-02/03 cotas definidas; DIR-01/04 a diseñar desde cero (no copiar de la maqueta física, ver abajo); DIR-05/06 sin geometría definida |
  | Estructura | EST-01 chasis; EST-02 deck de electrónica; EST-03 soporte eje trasero (2) | 3 | 4 | Faltan algunas cotas |
  | Tracción | TRA-01 soporte motor tracción; engranajes z12/z24 si se mantiene el tren del v1 | 3 | 3 | Pendiente decisión |
  | Montajes | Soporte AS5600 con imán; soporte sensor de distancia; soporte de batería; panel buzzer | 4 | 4 | Faltan medidas |
- **Corrección 2026-10-01 (Santiago):** el joystick físico sale también del alcance MECÁNICO, no solo del eléctrico — no va dentro del carro, no hace falta panel ni envolvente para él. El OLED ya se había confirmado fuera del bus I2C/PCB — tampoco necesita envolvente ni soporte. El "panel joystick/OLED/buzzer" original queda reducido a solo buzzer.
- **Flujo de modelado confirmado y funcionando:** scripts Python (pywin32 + API COM de SolidWorks) generan cada pieza completa (agujeros, ranuras, dientes incluidos) como `.SLDPRT` editable; el ensamble final lo hace Santiago a mano en SolidWorks. Cuando falta una cota se le pide a Santiago que la mida con calibrador — nunca se inventa; si se usa un valor típico, se marca explícitamente como "a verificar".

## 5. Toolchain de compilación

- **Bitstream final (el que se graba en la Tang Nano):** OSS CAD Suite (Yosys + nextpnr-himbaechel), vía `build.ps1` (`prog` = SRAM temporal, `flash` = memoria permanente). Ya viene probado contra hardware real desde Corte 1.
- **Gowin FPGA Designer** (el que usa Santiago): se usa como chequeo de portabilidad — compilar periódicamente para detectar errores específicos de un solo flujo (como el problema de puertos tipo array que ya se evitó usando buses planos en vez de arrays).
- **Un solo `.cst`** sirve para los dos flujos — no se mantienen versiones separadas con `IO_TYPE` distinto, porque el voltaje de un banco es un hecho físico de la placa, no una preferencia de cada toolchain (ver el bug de `rst_n`/LEDs en §2).
- Regla de escritura de RTL compartida entre los dos equipos: nada de puertos tipo array, nada de primitivas de un vendor específico a mano.

## 6. PCB

> Actualizado 2026-10-01: Santiago confirmó explícitamente que **`pcb_carrito_fpga.md` es la ÚNICA guía vigente** para la PCB — reemplaza a `netlist_pcb.html` (mi guía anterior), no la complementa. Lo que sigue refleja esa decisión.

- **Bluetooth: HC-06 confirmado** (no HC-05 — el modo maestro del HC-05 no aporta nada acá, porque quien inicia la conexión Bluetooth es el celular, no el carro).
- **Decisión vigente: PCB a 2 capas, con plano de tierra continuo** — reemplaza la decisión anterior de 1 capa/sin plano de tierra. La rúbrica del docente pide plano de tierra como buena práctica de "Excelente" en C5, y JLCPCB cobra prácticamente lo mismo por 2 capas.
- **Joystick físico + ADS1115 + OLED: retirados de la PCB y del BOM**, confirmado. No rutear conector para ninguno de los tres.
- **Sin etapa de alimentación de 12V en la placa**: la PCB es puramente lógica (3.3V), alimentada por power bank/USB. El L298N (12V, motores) se alimenta aparte, no a través de la PCB — medido: con USB de PC el riel de 3.3V caía a 0.8V al intentar pasar la potencia de motores por la misma placa.
- **Filosofía de componentes confirmada por Santiago**: no poner un componente/etapa que no se necesita — preferir borneras de tornillo que lleven la señal/alimentación hacia afuera (al L298N, a los motores) en vez de integrar esa etapa en la PCB. JST fijo se reserva para los sensores I2C delicados (AS5600/sustituto, VL53L0X×2) por riesgo de inversión de polaridad con bornera (ya hubo un VL53L0X dañado así).
- **Regla de cero jumpers** del profesor: se respeta con headers hembra + borneras de tornillo + JST fijo — nada de cables sueltos tipo protoboard.
- **Pendiente crítico, bloqueante para Gerbers:** `pcb_carrito_fpga.md` lista los pines **68 y 69 como "libres para header de repuesto"** — son HDMI, prohibidos (ver CLAUDE.md, incidente real de Corte 1). Hay que sacarlos de ese header antes de fabricar. No se reemplazaron todavía por no tener un pinout físico completo y confiable del Tang Nano 9K más allá de lo ya usado en este `.cst` — la opción más segura es asignar los pines del header de repuesto directamente en Gowin EDA (que valida contra la base real de pines/bancos del chip y rechaza un pin inválido) en vez de tomarlos de una guía escrita, o simplemente omitir ese header de repuesto si no hace falta ahora mismo.
- Guía completa paso a paso vigente: `pcb_carrito_fpga.md`. `netlist_pcb.html` queda como referencia histórica, no como plan a seguir.

### Auditoría pin-por-pin de `pcb_carrito_fpga.md` (2026-10-01) — 2 hallazgos bloqueantes

1. **LEDs direccionales en pin equivocado.** La guía asigna pines 55/56 (banco SSPI) y argumenta que "ya funcionan ahí" — pero ningún `top.v` real del repo (ni `v2_ACTUALIZADO/codigo/top.v`, ni ninguna copia de Camila) tiene los LEDs en 55/56. Los tres coinciden en pines **11/13** (Banco 3, LVCMOS18, ya confirmado por multímetro). Si se fabrica con 55/56, los LEDs no encienden nunca y los pines reales (11/13) quedan sin conector.
2. **`en_general` (switch general, pin 41) no aparece en la guía.** En su lugar, el pin 41 se asigna a una señal `debug_joy_atras` que no existe en ningún `.v` del repo. Origen probable: `Camila/top.v` tiene un comentario explícito — *"en_general ELIMINADO a propósito: el carro queda siempre habilitado... decisión consciente de Camila, no un descuido"* — es decir, `pcb_carrito_fpga.md` parece estar basada en una rama del firmware donde Camila sacó el corte de emergencia por switch físico a propósito, distinta de la rama que Santiago tiene como autoritativa (`en_general` confirmado en pin 41). Consecuencia si se fabrica tal cual: con el pull-up interno sin bornera, `en_general` queda flotando en 1 → el carro queda permanentemente deshabilitado (falla segura, pero inexplicable sin mirar el `.cst`).
3. Hallazgos menores: conteo de borneras dice "10" en el cuerpo pero "11" en el checklist final (residuo de cuando incluía el OLED); AS5600/VL53L0X×2 aparecen con footprint de bornera en la tabla formal pese a que el texto reconoce el riesgo de polaridad y la decisión ya tomada es JST-XH; falta el paso explícito de verificar con multímetro qué módulos ya traen pull-up I2C antes de poblar pads opcionales.
4. **Confirmado, ya no es DESCONOCIDO:** el OLED sale del bus I2C (la guía lo dice explícitamente, "antes 4 dispositivos, ahora 3"). Sin colisiones de dirección I2C a nivel de PCB.

**Pregunta abierta, no resuelta — posible divergencia de `top.v` entre Santiago y Camila:** ¿contra qué versión exacta de `top.v` escribió Camila esta guía? Si es la variante sin `en_general`, hay que decidir con ella si esa decisión (quitar el corte de emergencia físico) sigue vigente — no es solo un tema de PCB, cambia cuál `top.v` es el autoritativo del proyecto. **Confirmado por Santiago (2026-10-01): Camila SÍ cambió `top.v`, pero todavía no se lo ha enviado.** Sigue DESCONOCIDO hasta que llegue ese archivo — no asumir ni que `en_general` se queda ni que se va.

## 7. BOM — estado de compra

| Componente | Estado |
|---|---|
| Tang Nano 9K, L298N, ADS1115, joystick, JGA25-370 ×2, buzzer | en mano |
| HC-06 | documentado por Camila, no confirmado por Santiago directamente |
| AS5600 + imán diametral | **no se consigue** — evaluando MT6701 / AS5048B (§4) |
| VL53L0X ×2 | pendiente comprar |
| OLED SSD1306 (I²C) | pendiente comprar |

## 8. División de trabajo (confirmada en conversación, 2026-09-06)

- **Camila:** código de los dos lazos de control (velocidad y posición), drivers I²C de capa 2, `logica_auto.v`, comunicación/protocolo de la app.
- **Santiago:** maestro I²C genérico (colaborativo con Camila), PCB/netlist, mecánica, integración.

## 9. Pendientes reales, sin resolver todavía

- ~~Trocha, batalla y demás cotas del chasis nuevo~~ **resuelto 2026-09-30**: envolvente 250×200mm, vía 160mm, batalla 190mm, rueda 65mm (ver §4). Siguen faltando: cotas de EST-01/02/03 (chasis, deck, soporte eje trasero) y de los 4 montajes (AS5600, sensor distancia, batería, panel).
- Confirmar disponibilidad física de HC-06.
- Elegir AS5600 / MT6701 / AS5048B según lo que se consiga, y escribir su driver una vez haya datasheet — además confirmar si ya se consiguió el imán diametral (el chat de SolidWorks ya da por hecho un "soporte AS5600 con imán").
- Probar `vl53l0x_driver.v` contra el sensor real apenas llegue — validar si la falta de inicialización oficial le impide rangear. Sensor de distancia confirmado como **VL53L0X** (no TCRT5000, que era la otra opción en evaluación).
- Terminar el ruteo de la PCB a 1 capa (en curso).
- **Tracción: decidir si se mantienen los engranajes z12/z24 del v1 o motor directo al eje** — define el soporte de motor de tracción (TRA-01) y si hace falta modelar los engranajes.
- **Ruedas nuevas:** definir diámetro del eje y tipo de acople rueda-eje del motor.
- **Medidas con calibrador pendientes** de: L298N, Tang Nano 9K, HC-06, AS5600 (o su sustituto), OLED, joystick, batería, interruptor; y tamaño máximo real de la PCB propia — son la base de los 14 modelos envolventes y de EST-01/02/03.
- Ejecutar `pieza_dir_02_cremallera.py` en SolidWorks y confirmar el volumen (13 376.8 mm³); seguir con piñón, mangueta-biela y soporte de motor de dirección, que ya tienen cotas.

## 9b. Respuestas de Camila del 2026-10-06 (REPORTADAS, sin verificar)

> Origen: texto que Santiago pegó con las respuestas de la sesión de Camila (escritas leyendo SU carpeta de archivos, no probadas físicamente por mí). El zip `carrito_para_santiago.zip` que menciona NO está en el repo todavía: hasta que llegue y se compare, todo lo de abajo es INTERPRETACIÓN. Varias cosas de este documento (LEDs 11/13, driver VL53L0X, `en_general`) vienen de una copia anterior de su `top.v`/`.cst` y quedan desactualizadas si se confirman.

- **Firmware de Camila vigente (según ella):** `debug_joy_atras` sí existe en su `.cst` (pin 41). `en_general` sigue eliminado (carro siempre habilitado). Propone reemplazar esa señal por `paro_n` en pin 41 (pull-up interno, pulsado a GND corta): `ena_trasero = paro_n & pwm_traccion`, `enb_delantero = paro_n & pwm_direccion`.
- **Ojo, semántica de seguridad invertida respecto al diseño original:** el original (CLAUDE.md) habilita solo cuando el switch conecta a GND (cable suelto = deshabilitado). `paro_n` de Camila habilita por defecto (cable suelto = habilitado). Hay que elegir una conscientemente y documentarlo.
- **Pull-downs de 10 kΩ en ENA y ENB (propuesta de Camila):** mientras la FPGA carga el bitstream no maneja nada y los enables del L298N podrían flotar. La PCB final NO los tiene. Son componentes en paralelo (a GND), se pueden agregar como pads o soldar entre J1.1–J1.4 y J2.1–J2.4. Falta confirmar el comportamiento real de los pines durante la carga (DESCONOCIDO).
- **LEDs direccionales:** 55/56 (externos) es lo correcto según ella; 11/13 son los LEDs de a bordo de la Tang. Dice que 55/56 están declarados `LVCMOS33` y los LEDs encienden (bitstream actual). Esto reemplaza lo que dicen los `.cst` del repo.
- **SSPI:** su cadena de compilación es Yosys → nextpnr-himbaechel → gowin_pack → openFPGALoader; la casilla "Use SSPI as regular IO" es de Gowin EDA, no aplica ahí. Dice que 54, 55 y 56 compilan juntos. Si Santiago compila en Gowin EDA, la casilla sí hace falta.
- **Pines 68/69:** confirma que son el par TMDS de reloj del HDMI y que hay que sacarlos de J12. Propone J12 = paro (41 + GND) y repuesto = 38 + GND. El pin 57 no se pudo verificar.
- **VL53L0X:** el `vl53l0x_driver.v` de su zip (585 líneas, secuencia completa de ST transcrita de Pololu) reemplaza al que tenía el repo (sin calibración oficial). "Midiendo" verificado solo en un bitstream de prueba aislado; inestable en el build completo. El bug de XSHUT (pulso de 37 ns) se corrigió el 27-sep.
- **ADS1115 y OLED:** según ella ya están desconectados del árbitro (`quiere(1'b0)`) y no generan NACK; `joystick_decoder` y `selector_fuente` siguen instanciados pero no tocan el I2C. Recomienda limpiar después de mandar la placa.
- **Buzzer:** dice pasivo, módulo de 3 pines con orden VCC · I/O · GND (la PCB de Santiago tiene GND · I/O · VCC; CONTRADICCIÓN a resolver mirando la serigrafía del módulo). Un pasivo necesita 2–5 kHz; hoy recibe 1.6 y 3 Hz (chasquidos). Pendiente: probar si suena en reposo (si suena, es activo en bajo y hay que invertir la señal).
- **AS5600:** Camila SÍ lo tiene (cambia ESTADO_ACTUAL §7), sin montar. Pads: izquierda VCC · OUT · GND; derecha DIR · SCL · SDA · GPO. El tipo de imán sigue sin confirmar: debe ser DIAMETRAL (axial no funciona). Su `LEEME.txt` de la app describe que la dirección "se mueve sola" por temblor/descentrado del imán o cero mal calibrado.
- **App:** Jetpack Compose + Bluetooth clásico SPP, 9600 baudios, escrita y probada contra un modelo del protocolo, nunca contra el hardware. Muestra ángulo, velocidad (pulsos del encoder), modo, 3 indicadores de sensores, sliders y botón PARAR. Sin gráficas (C4 Excelente las pide).
- **Siguen sin hacerse:** probar el encoder a 3.3 V, medir pull-ups I2C por módulo, orden de etiquetas del HC-06.

### Carpeta `0610_programacion/` (recibida 2026-10-06, VERIFICADO leyendo los archivos)
- Solo trae 7 archivos (`top.v`, `control_direccion.v`, `logica_auto.v`, `telemetria_tx.v`, `vl53l0x_bringup.v`, `vl53l0x_driver.v`, `tangnano9k.cst`). El `top.v` instancia 22 módulos y faltan 17 (todos existen en `v2_ACTUALIZADO/codigo/` pero en versión vieja). No compila con lo que hay: el árbitro nuevo usa puertos `*_quiere` que el viejo no tiene. Falta el zip completo de Camila.
- Confirmado en código: LEDs direccionales en 55/56 (`LVCMOS33`), `en = 1'b1` (sin `en_general`), pin 41 es una SALIDA `debug_joy_atras` (aún NO existe `paro_n`), ADS1115 y OLED con `quiere(1'b0)`, UART 9600, driver VL53L0X de 585 líneas.
- **ALERTA C1 (22% de la nota):** `top.v` tiene `LAZO_ABIERTO = 1'b1` (línea 401): la dirección va directo de la app al motor con duty fijo, NO por el lazo cerrado con el AS5600. Con eso el criterio de posición queda en "lazo abierto" (≤3.0).
- **`MODO_DIAGNOSTICO = 1'b1`** (línea 523): los LEDs reportan los VL53L0X y el buzzer indica "app pidió Auto"; ya no son direccionales ni alarma de reversa. Ambos flags deben volver a 0 para la entrega.
- Con `MODO_DIAGNOSTICO=1` el buzzer en reposo vale 0 (`modo_auto & tono`); con 0, `parpadeo.v` también lo deja en 0. Sigue pendiente saber si el módulo suena con el pin en 0.

## 10. Por qué no confiar ciegamente en los documentos viejos

- `CLAUDE.md` original: la sección "NÚCLEO DEL PROYECTO" decía límite mecánico ±45° — dato sin origen claro, contradicho por el propio código de Corte 1 (comentario en `top.v` decía ±18°) y superado por la decisión de rediseñar el mecanismo a ±20°.
- `Cableado_General_Proyecto.pdf` y `Guia_PCB_EasyEDA_Ackermann.pdf` (v1): describen el cableado y el pinout del mecanismo viejo (finales de carrera, sin AS5600, sin bus I²C compartido de 5 dispositivos). Siguen sirviendo como referencia de buenas prácticas generales (tierra común, desacople, orden de armado por etapas), pero **no** como fuente de pines o de arquitectura de control para v2.
- Cualquier mención a "HC-05" en comentarios de código viejo es un residuo — la decisión vigente es HC-06.
