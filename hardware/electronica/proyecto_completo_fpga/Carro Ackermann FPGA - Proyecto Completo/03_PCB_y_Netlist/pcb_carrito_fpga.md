# PCB del carrito — lista de componentes y esquema de conexiones

**Proyecto:** Carrito Ackermann con Tang Nano 9K · **Corte 2**
**Estado:** joystick físico y ADS1115 **retirados** del diseño (control solo por app)
**Fecha:** 27 de septiembre de 2026 · **versión 3** — sin pantalla OLED (la telemetría
Bluetooth la reemplaza), alimentación desde batería portátil, **10 borneras** todas de 3.5 mm

---

## 0. Qué se quitó en esta versión

La **pantalla OLED salió del diseño**. Toda la información que mostraba (velocidad, ángulo real,
setpoint y modo) pasa ahora por la **telemetría Bluetooth**, que además agrega tres banderas de
estado que la pantalla no daba: si el AS5600 está listo, y si cada VL53L0X está midiendo.

Lo que eso quita de la placa:

| | Antes | Ahora |
|---|---|---|
| Borneras | 11 | **10** |
| Dispositivos en el bus I2C | 4 | **3** |
| Consumo del riel de 3.3 V | ~110 mA | **~90 mA** |
| Tamaño de placa | 90 × 70 mm | **85 × 70 mm** |

Menos consumo también significa menos caída en la tierra, que es exactamente la falla que
persiguió todo el montaje en protoboard.

---

## 1. Antes de empezar: tres decisiones que la PCB congela

Lo que sigue pendiente del firmware (inicialización del VL53L0X, telemetría, modo Auto) **no
afecta el diseño de la placa**. Pero estas tres cosas sí quedan grabadas en el cobre:

### 1.1 — La alimentación sale de una batería portátil, no del computador

Durante las pruebas el USB del computador entregó **4.6 V**, y en un momento el riel de 3.3 V
llegó a caer a **0.8 V**. Eso provocó fallas que parecían de software: la pantalla se apagaba,
los sensores dejaban de contestar, el bus I2C moría entero. Horas de depuración persiguiendo un
problema eléctrico.

**La solución no es ponerle una etapa de alimentación a la PCB, sino alimentar la Tang Nano con
una batería portátil (power bank) por su propio USB.** Un power bank entrega 5 V firmes a 1 o
2 A, que es justo lo que faltaba.

Eso simplifica muchísimo la placa:

| Lo que se quita | Por qué |
|---|---|
| Buck LM2596 | ya no hay que bajar de 12 V a 5 V |
| AMS1117-3.3 | el 3.3 V sale del pin de la Tang Nano |
| Bornera de entrada de 12 V | el 12 V va directo de la batería al L298N |
| Bornera de salida de 12 V | igual |
| Pistas de 2 mm y plano de potencia | ya no circula corriente alta por la placa |

**La PCB queda como una placa puramente lógica.** Sin corriente alta, sin calor, sin el riesgo de
meter el ruido de los motores al lado lógico. Más barata, más rápida de armar y más segura.

### 1.2 — Los encoders deben ir a 3.3 V, no a 5 V

Las salidas A/B del encoder siguen su propio Vcc. Si lo alimentas con 5 V, esas salidas
entregan 5 V a pines de la FPGA que son de **3.3 V** — y eso los daña.

> Esto además es un sospechoso de por qué la velocidad se reporta siempre en 0. Verifica antes de
> fabricar que el encoder dé pulsos alimentado a 3.3 V. Si no funcionara a ese voltaje, la
> alternativa es alimentarlo a 5 V y bajar cada señal con un divisor (10 kΩ arriba, 20 kΩ
> abajo) — deja el espacio previsto por si acaso.

### 1.3 — Los pines se quedan como están

Los pines **54, 55 y 56** pertenecen al grupo SSPI y obligan a marcar *"Use SSPI as regular
IO"* en cada proyecto de Gowin — lo que ya costó varios errores `PR2017` durante el desarrollo.

Se evaluó reasignarlos para evitar el SSPI por completo: mover los LEDs de 55 y 56 a 38 y 41
(libres al quitar el joystick) y el encoder de 54 a 57. **Se descartó.**

El motivo: los pines 38 y 41 están ocupados por `switch_fuente` y `debug_joy_atras`, que aunque
ya no cumplen ninguna función **siguen declarados como puertos en `top.v` y en el `.cst`**.
Habría que sacarlos de ambos archivos y resintetizar todo. Es mucho movimiento sobre un diseño
que ya funciona, a cambio de ahorrarse marcar una casilla.

> **La PCB usa exactamente el mismo pinout que el montaje actual.** Ninguna señal se mueve. Esa
> configuración está probada y funcionando, y la casilla *"Use SSPI as regular IO"* se marca una
> vez por proyecto (sección 6).

### El encoder delantero sí se conecta

El firmware actual no lo usa — el AS5600 da el ángulo absoluto de la dirección, que es lo que
ese eje necesita. Pero **la PCB sí lo lleva cableado**, porque una bornera y dos pistas cuestan
casi nada y, si no van en el cobre, nunca se podrán agregar después.

Sirve como respaldo si el AS5600 llegara a fallar (haciendo *homing* contra el tope al arrancar),
y como dato extra de telemetría.

---

## 2. Asignación de pines definitiva

| Pin | Señal | Dirección | Va a |
|---|---|---|---|
| 52 | `clk` | entrada | oscilador de la placa (interno) |
| 3 | `rst_n` | entrada | botón S2 (banco de 1.8 V — `LVCMOS18`) |
| 27 | `scl` | salida | bus I2C compartido |
| 28 | `sda` | bidireccional | bus I2C compartido |
| 25 | `ena_trasero` | salida | L298N — ENA (PWM tracción) |
| 29 | `in1_trasero` | salida | L298N — IN1 |
| 30 | `in2_trasero` | salida | L298N — IN2 |
| 34 | `enb_delantero` | salida | L298N — ENB (PWM dirección) |
| 26 | `in3_delantero` | salida | L298N — IN3 |
| 33 | `in4_delantero` | salida | L298N — IN4 |
| 42 | `encoder_a_trasero` | entrada | encoder motor tracción, canal A |
| 51 | `encoder_b_trasero` | entrada | encoder motor tracción, canal B |
| 53 | `encoder_a_delantero` | entrada | encoder motor dirección, canal A |
| 54 | `encoder_b_delantero` | entrada | encoder motor dirección, canal B |
| 35 | `uart_rx` | entrada | HC-06 **TXD** |
| 40 | `uart_tx` | salida | HC-06 **RXD** |
| 36 | `xshut_izquierdo` | salida | VL53L0X izquierdo — XSHUT |
| 37 | `xshut_derecho` | salida | VL53L0X derecho — XSHUT |
| 55 | `led_direccional_izq` | salida | LED externo + 330 Ω |
| 56 | `led_direccional_der` | salida | LED externo + 330 Ω |
| 39 | `buzzer` | salida | buzzer (ver nota de transistor) |
| 38 | `switch_fuente` | entrada | *sin uso* — quedó del joystick, pero sigue declarado |
| 41 | `debug_joy_atras` | salida | *sin uso* — quedó de depuración, pero sigue declarado |

**Libres para el header de repuesto:** 57, 68 y 69.

> **Dato útil para el trazado:** los **19 pines de señal de este diseño están todos en el mismo
> header de la Tang Nano** (el que lleva 25–42, 51, 53, 57). El otro header queda sin usar. Eso
> define la orientación de la placa y lo aprovecha la sección 4ter.

> El cruce de UART es fácil de equivocar: el **TX del HC-06 va al RX de la FPGA** y viceversa.
> Rotúlalo en la serigrafía.

> **AVISO (2026-10-15):** los pines 68 y 69 son HDMI y están prohibidos como GPIO; no deben ir
> en el header de repuesto. Además, el `.cst` de `v2_ACTUALIZADO` pone los LEDs direccionales en
> 11 y 13, no en 55 y 56, y el pin 41 era `en_general` en ese archivo. Ver contradicciones 11.1,
> 11.2 y 11.3 de `MEMORIA_PROYECTO_CARRO_ACKERMANN.md`.

---

## 3. Alimentación

Dos fuentes independientes, unidas solo por la tierra.

```
Batería portátil (power bank) ── USB ──> Tang Nano
                                            │
                                            ├── pin 5 V ──> HC-06
                                            │
                                            └── pin 3.3 V ──┬── AS5600
                                                            ├── VL53L0X izq
                                                            ├── VL53L0X der
                                                            └── encoders (A/B)

Batería 12 V ──> L298N (por sus propias borneras) ──> motores
```

**El 12 V nunca toca la PCB.** Va de la batería a las borneras del propio L298N, que ya las
trae. La placa solo le manda las seis señales de control.

### Consumo estimado del riel de 3.3 V

| Dispositivo | Corriente |
|---|---|
| AS5600 | ~7 mA |
| VL53L0X × 2 | ~40 mA (picos al disparar el láser) |
| Encoders × 2 | ~40 mA |
| **Subtotal módulos** | **~90 mA** |
| FPGA (el diseño a 27 MHz) | ~50 a 80 mA |
| **Total por el regulador de la Tang** | **~170 mA** |

El regulador de 3.3 V de la Tang Nano 9K aguanta ese consumo con margen. Aun así, **mídelo**:
está en el checklist.

### La regla que no se puede romper

> **Las dos tierras van unidas.** El GND de la batería portátil (que llega por el USB de la
> Tang) y el GND de la batería de 12 V **tienen que estar conectados**.

Esa unión ocurre por el pin de GND de las borneras de control del L298N, que ya están en el
diseño. Si esa conexión falla, el L298N no interpreta bien las señales de la FPGA y los motores
hacen cosas raras.

### Cuidado con el power bank

Muchas baterías portátiles **se apagan solas** cuando el consumo es bajo: creen que ya no hay
nada conectado. Con ~170 mA la mayoría se quedan despiertas, pero no todas.

**Pruébala antes de comprometerte:** déjala corriendo diez minutos con todo conectado y mira si
se apaga. Si se apaga, busca una que tenga *"modo low current"* o *"modo audífonos"*.

### Alimentar la Tang por USB, nunca por los dos lados

La Tang Nano se alimenta **o** por su conector USB **o** por su pin de 5 V, jamás por los dos a
la vez. Con este esquema siempre es por USB: el power bank cuando el carro anda, el computador
cuando la estás programando. **El pin de 5 V de la Tang se usa solo como SALIDA**, para
alimentar el HC-06.

### Condensadores

| Dónde | Valor |
|---|---|
| Riel de 3.3 V, junto a los módulos | 100 µF electrolítico + 100 nF cerámico |
| Junto a cada conector de sensor (AS5600 y los dos VL53L0X) | 100 nF |
| Junto al zócalo de la Tang Nano | 10 µF + 100 nF |

Los del lado de 12 V ya no aplican: esa etapa vive fuera de la placa. Si quieres, ponle un
**470 µF** al L298N en su propio montaje, cerca de VMS — ayuda con los picos de arranque de los
motores, pero va allá, no aquí.

---

## 4. Lista de componentes

### Módulos (van en conectores, no soldados)

| Cantidad | Componente | Nota |
|---|---|---|
| 1 | Tang Nano 9K | en zócalos hembra, para poder retirarla |
| 1 | Módulo L298N | quitar los jumpers de ENA y ENB |
| 1 | HC-06 | alimentar a **5 V** desde el pin de la Tang, no a 3.3 V |
| 1 | Batería portátil (power bank) | 5 V, 1 A o más, con cable USB corto |
| 1 | AS5600 + imán diametral 6 × 2.5 mm | el imán en la punta del eje de dirección |
| 2 | VL53L0X | al frente del carro, mirando adelante |
| 2 | Motor JGA25-370 12 V 60 RPM con encoder | 6 cables cada uno |

### Componentes discretos

| Cantidad | Componente | Función |
|---|---|---|
| 2 | Resistencia 4.7 kΩ | pull-up de SDA y SCL a 3.3 V |
| 2 | Resistencia 330 Ω | LEDs direccionales |
| 2 | LED 5 mm | direccionales |
| 1 | Buzzer | ver nota abajo |
| 1 | Transistor 2N2222 o BC547 | para el buzzer |
| 1 | Resistencia 1 kΩ | base del transistor |
| 1 | Diodo 1N4148 | antiparalelo al buzzer si es electromagnético |
| 1 | Switch ON/OFF | corta el 12 V de la batería al L298N — **va fuera de la placa** |
| varios | Condensadores | ver tabla de la sección anterior |

> **Pull-ups I2C:** una sola pareja para **todo** el bus. Varios módulos breakout traen las
> suyas soldadas; si dejas más de una en paralelo, la resistencia total baja demasiado y las
> señales se degradan. Deja las de la PCB como pads opcionales y decide al montar.

> **Buzzer:** si es activo y consume más de 20 mA, no lo conectes directo al pin de la FPGA.
> Pin → 1 kΩ → base del transistor; emisor a GND; colector al buzzer; el otro terminal del
> buzzer a 5 V, con el diodo en antiparalelo.
>
> Nota 2026-10-15: el buzzer físico entregado es un módulo activo FC-07 de 3 pines, que no usa
> este transistor.

---

## 4bis. Conectores: cuál va en cada punto y por qué

Esta es la decisión que más se paga cara si se hace a la ligera. Un carro vibra, y los cables
dupont sobre header pelado se aflojan solos: el síntoma es un fallo intermitente que parece de
software y no lo es.

### La regla

> **Todo lo que sale de la placa va en bornera. Solo lo que se monta encima va en header.**

Una bornera de tornillo agarra el cable mecánicamente, se aprieta con un destornillador común
y no se suelta con la vibración. Un header con dupont se sale.

### Tabla completa

| Cantidad | Conector | Paso | Para | Señales |
|---|---|---|---|---|
| 2 | Bornera 4 pines | 3.5 mm | Control del L298N | ENA/IN1/IN2/GND y ENB/IN3/IN4/GND |
| 1 | Bornera 4 pines | 3.5 mm | Encoder trasero | 3.3 V, GND, A, B |
| 1 | Bornera 4 pines | 3.5 mm | Encoder delantero | 3.3 V, GND, A, B |
| 1 | Bornera 4 pines | 3.5 mm | AS5600 | VCC, GND, SDA, SCL |
| 2 | Bornera 5 pines | 3.5 mm | VL53L0X izq. y der. | VIN, GND, SDA, SCL, XSHUT |
| 2 | Bornera 2 pines | 3.5 mm | LEDs direccionales | ánodo, cátodo |
| 1 | Bornera 2 pines | 3.5 mm | Buzzer | +, − |
| 2 | Zócalo hembra | 2.54 mm | Tang Nano 9K | dos tiras, para poder retirarla |
| 1 | Header hembra 4 pines | 2.54 mm | HC-06 (se monta en la placa) | VCC, GND, TXD, RXD |
| 1 | Header macho 4 pines | 2.54 mm | GPIO de repuesto | pines 68, 69 y uno más, + GND |
| 4 | Test points | — | SDA, SCL, 3.3 V, GND | medición con multímetro |

**Total de borneras: 10**, todas de paso 3.5 mm. Ya no hay ninguna de 5.08 mm porque el 12 V
no pasa por la placa (sección 1.1). Las dos del encoder van pobladas: ver la sección 1.3 sobre
por qué el delantero se conecta aunque el firmware actual todavía no lo lea.

### Los motores NO llevan bornera en la PCB

Esto corrige lo que estaba en la primera versión. El módulo L298N **ya trae sus propias
borneras de tornillo** para las dos salidas de motor y para la entrada de 12 V. Los motores se
conectan ahí directamente.

Hacerlos pasar por la PCB significaría meter 2 A de corriente de motor por pistas que no
necesitan verlos, y traer todo ese ruido al lado lógico. El L298N va montado aparte, atornillado
al chasis, y la PCB solo le manda las seis señales de control.

### Un solo paso de bornera: 3.5 mm

Al sacar el 12 V de la placa, **todas las borneras quedan del mismo paso**. Eso evita el error
clásico de comprar el footprint equivocado: ahora solo hay un tipo y no se pueden confundir.

### Riesgo de las borneras y cómo mitigarlo

Una bornera **no tiene llave**: nada impide invertir VIN y GND al conectar un sensor, y eso
mata el módulo. Ya pasó una vez en este proyecto con un VL53L0X soldado al revés.

Mitigación en la propia PCB:

- **Serigrafía grande junto a cada bornera**, con el nombre de cada terminal en orden.
- **Mismo orden en todos los conectores de sensor**: `VIN · GND · SDA · SCL · XSHUT`. Si todos
  siguen el mismo patrón, el error deja de ser fácil.
- **Marca el pin 1** con un triángulo o un cuadrado en la serigrafía.

Si consigues una crimpadora, los conectores **JST-XH** son la mejora real: tienen llave y no
entran al revés. Valen la pena sobre todo en el **AS5600** y los **VL53L0X**, que son los que se
dañan si se invierte la alimentación. El resto puede quedar en bornera sin problema.

---

## 4ter. Plano físico: dónde va cada bornera en la placa

Una bornera bien elegida pero mal ubicada sigue dando problemas: si el cable del sensor delantero
tiene que cruzar por encima de la placa hasta el borde de atrás, vuelve a ser un cable suelto que
se engancha y que pasa justo sobre el bus I2C.

**La regla de ubicación es simple: cada bornera va en el borde que mira hacia donde va su cable.**

### Orientación de la placa

Todo el plano parte de un hecho que ya está en la sección 2: **las 19 señales del diseño salen de
un solo header de la Tang Nano**. Entonces la Tang se monta con **ese header mirando al frente del
carro**, porque de ahí vienen 4 de las 10 borneras (los dos VL53L0X, el AS5600 y el encoder
delantero) y son justamente las señales más delicadas.

Eso deja el cuerpo de la Tang Nano como **muro divisorio natural**: sensores al norte, potencia y
motores al sur. El conector USB queda apuntando al oeste, hacia afuera.

### El plano

Placa de referencia: **85 × 70 mm**, doble capa. Encogió dos veces: primero al salir la etapa
de potencia, y ahora al salir la pantalla, que liberó el borde este.

```
                          ^   FRENTE DEL CARRO   ^
     +--------------------------------------------------------------+
     |  ████         █████        █████        ████                 |
     |  ENC-DEL      VL-IZQ       VL-DER       AS5600               |
     |  4p           5p           5p           4p                   |
     |                                                              |
     |          +------------------------------+                    |
     |          |== header activo (al norte) ==|                    |
  ===|  USB     |       TANG  NANO  9K         |                ██  |
     | power    |   (dos zocalos de 2.54)      |           LED-DER  |
     |  bank    +------------------------------+                2p  |
     |                                                              |
     |  ██              +---------+                                 |
     |LED-IZQ           |  HC-06  |          (borde este libre)     |
     |  2p              +---------+                                 |
     |                                                              |
     |   ████        ████        ████        ██                     |
     |   CTRL-A      CTRL-B      ENC-TRA     BUZZER                 |
     |   4p          4p          4p          2p                     |
     +--------------------------------------------------------------+
                v   PARTE TRASERA (control del L298N)   v
```

`████` = bornera de tornillo, con el número de terminales debajo. `===` a la izquierda es el
conector USB de la Tang Nano asomando por el borde oeste. Las cuatro borneras de arriba y las
cuatro de abajo van pegadas a su borde; las de los costados también.

### Tabla de ubicación

| Bornera | Borde / zona | Por qué ahí |
|---|---|---|
| VL53L0X izq. y der. | **Norte**, al centro | los sensores van al frente del carro, mirando adelante |
| AS5600 | **Norte**, esquina NE | va sobre el eje de dirección, que está adelante |
| Encoder delantero | **Norte**, esquina NO | su motor es el de dirección, adelante |
| LED direccional izq. | **Oeste** | el LED va en el costado izquierdo del carro |
| LED direccional der. | **Este** | el LED va en el costado derecho |
| Control L298N A y B | **Sur**, centro | el L298N está atornillado al chasis, atrás |
| Encoder trasero | **Sur**, esquina SE | su motor es el de tracción, atrás |
| Buzzer | **Sur**, esquina SE | señal simple, lejos del I2C |

Todo lo que **no** es bornera queda dentro de la placa: la Tang Nano al centro y el HC-06 al
centro-sur. Al salir la pantalla, **todo el borde este queda libre** — eso le deja al HC-06 el
espacio despejado que su antena necesita, que antes competía con el conector del OLED.

La esquina suroeste sigue libre para los condensadores del riel de 3.3 V y las pull-ups.

**El conector USB de la Tang ahora es la entrada de alimentación**, no solo el puerto de
programación. Tiene que quedar asomado por el borde oeste, accesible con el carro armado, y con
espacio para que el cable del power bank entre sin doblarse. Si el cable queda forzado, vuelves
al problema de hoy.

### Las tres consecuencias de trazado que salen de este plano

**1. SDA y SCL salen entre los pines del motor.** En el header activo, el 27 y el 28 (I2C) quedan
físicamente entre el 26 (`in3_delantero`) y el 29 (`in1_trasero`). No se puede evitar: es el
pinout de la Tang Nano. Lo que sí se puede es separarlos de inmediato — **el par I2C gira al norte
en los primeros milímetros y las señales del L298N giran al sur** en cuanto salen del zócalo.
Nunca corren juntas más de ~10 mm.

**2. Guarda de tierra en ese tramo corto.** El pin 25 es `ena_trasero`, el PWM de tracción: es la
señal con los flancos más duros de la placa, y queda a pocos milímetros del SDA. En los ~10 mm
donde son vecinos obligados, mete **una pista de tierra entre medio**, cosida al plano inferior con
vías cada 5 mm. Cuesta nada y es la diferencia entre un bus estable y uno que falla al acelerar.

**3. Ya no hay corriente alta que enrutar.** Esta es la ventaja grande del esquema nuevo: la
placa entera trabaja con menos de 200 mA. No hay lazo de potencia que aislar, ni plano partido,
ni pistas gruesas. Todo el cobre es de señal.

Lo único que queda por cuidar es el **camino del 3.3 V desde el zócalo de la Tang hasta los
módulos**: que sea corto, ancho (0.8 mm) y con el condensador de 100 µF al final, junto a las
borneras de sensores del borde norte.

### Espacio mecánico

| Qué | Cuánto | Por qué |
|---|---|---|
| Bornera al borde de la placa | 2 a 3 mm | que el tornillo no quede volado |
| Despejado **frente** a cada bornera | ≥ 10 mm | para meter el destornillador con el carro armado |
| Entre borneras vecinas | ≥ 5 mm | para que el destornillador no toque la de al lado |
| Alto libre sobre la Tang Nano | ≥ 15 mm | para poder retirarla del zócalo |
| Huecos de montaje | 4 × M3, a 3 mm de las esquinas | **entre** grupos de borneras, no debajo |

Todas las borneras se orientan con la **boca del tornillo hacia afuera** de la placa. Es fácil
equivocarse en el footprint y quedar con la boca hacia adentro: ahí el cable entra apuntando al
centro de la placa y hay que doblarlo sobre los componentes.

### Serigrafía

Junto a cada bornera, con letra grande y **fuera** del área que la bornera tapa al soldarse:

- El nombre del destino: `VL IZQ`, `ENCODER TRAS`, `BATERIA 12V`.
- El nombre de cada terminal, en orden: `VIN GND SDA SCL XSHUT`.
- Un triángulo marcando el pin 1.
- Junto al USB de la Tang: `5V POWER BANK`, para que nadie lo confunda con solo programar.

---

## 5. Detalles de conexión por bloque

### L298N

Va **montado aparte**, atornillado al chasis, no sobre la PCB. La placa solo le manda las
señales de control; la potencia y los motores usan las borneras que el propio módulo ya trae.

| Terminal del L298N | Va a | Por dónde |
|---|---|---|
| VMS / +12V | batería 12 V | bornera del L298N, **directo de la batería** (no pasa por la PCB) |
| GND | tierra común | bornera del L298N a la batería, **y** el GND de las borneras de control a la PCB |
| OUT1 / OUT2 | motor de tracción | bornera del L298N, directo al motor |
| OUT3 / OUT4 | motor de dirección | bornera del L298N, directo al motor |
| ENA | pin 25 (PWM) — **quitar el jumper** | bornera de control nº 1 de la PCB |
| IN1 / IN2 | pines 29 / 30 | bornera de control nº 1 de la PCB |
| ENB | pin 34 (PWM) — **quitar el jumper** | bornera de control nº 2 de la PCB |
| IN3 / IN4 | pines 26 / 33 | bornera de control nº 2 de la PCB |

Las entradas IN aceptan los 3.3 V de la FPGA como nivel alto (el umbral está cerca de 2.3 V).
El L298N cae unos 2 V, así que los motores ven ~10 V en vez de 12 V — es una limitación
conocida del chip, no un error del diseño.

### AS5600

`DIR` va a **GND** en la propia PCB (fija el sentido de giro). `GPO` y `OUT` **sin conectar** —
el ángulo se lee por I2C. Va montado de modo que el chip quede enfrentado a la cara del imán,
con 0.5 a 3 mm de separación, y el imán centrado sobre el eje.

### VL53L0X

Los dos comparten SDA, SCL, 3.3 V y GND, pero **cada uno lleva su propio XSHUT** (pines 36 y
37). Eso es lo que permite encenderlos por turnos para reasignar direcciones: ambos salen de
fábrica en 0x29 y chocarían si arrancan juntos.

Montaje: al frente del carro, mirando hacia adelante, sin nada dentro de su cono de visión de
25°. Quita la película protectora de las ventanitas.

### Encoders

Cada motor trae 6 cables: 2 de potencia (van al L298N) y 4 del encoder (Vcc, GND, A, B).
**El encoder se alimenta del riel de 3.3 V**, no de 5 V (ver sección 1.2).

**Los dos encoders llevan bornera en la PCB**, uno en el borde norte (motor de dirección) y otro
en el sur (motor de tracción):

| Encoder | Bornera | Canal A | Canal B | Lo usa el firmware hoy |
|---|---|---|---|---|
| Trasero (tracción) | borde sur, esquina SE | pin 42 | pin 51 | **sí** — mide la velocidad |
| Delantero (dirección) | borde norte, esquina NO | pin 53 | pin 54 | no — el ángulo lo da el AS5600 |

El delantero se cablea igual, por lo que dice la sección 1.3: la bornera y las dos pistas cuestan
casi nada ahora y son imposibles de agregar después. Queda como respaldo del AS5600 y como dato
extra de telemetría.

Aleja las pistas y cables del encoder de los del motor todo lo que puedas: el ruido eléctrico
del motor produce pulsos falsos. El filtro que ya está en `quad_decoder.v` ayuda, pero un buen
trazado ayuda más.

---

## 6. Reglas de trazado

| Señal | Ancho mínimo |
|---|---|
| 3.3 V y su retorno de tierra | 0.8 mm |
| 5 V hacia el HC-06 | 0.5 mm |
| Señales lógicas | 0.3 mm |

Ni el 12 V ni las salidas a motores aparecen aquí porque **no pasan por la PCB**: van de la
batería al L298N y del L298N a cada motor, por las borneras que el propio módulo ya trae.

- **Plano de tierra continuo** en la capa inferior. Al no haber retorno de motores, ya no hace
  falta partirlo ni buscar un punto estrella: es un solo plano y listo.
- **SDA y SCL cortas y juntas**, con la pista de guarda del punto 2 de arriba en el tramo donde
  son vecinas del PWM.
- El **HC-06 con su antena hacia el borde**, sin cobre debajo de esa punta.

---

## 7. Checklist antes de mandar a fabricar

### Nada bloquea el diseño

Las decisiones de pines ya están todas tomadas (secciones 1.3 y 1.4). Lo que queda son cosas
que se resuelven **mientras dibujas o armas**, no antes.

### Mediciones sobre el montaje

- [ ] **Probar el power bank:** con todo conectado, déjalo diez minutos y confirma que no se
      apaga solo por bajo consumo
- [ ] **Medir el pin de 3.3 V de la Tang** con todos los módulos conectados y alimentando desde
      el power bank: debe mantenerse en **3.2 V o más**
- [ ] Confirmar el pinout real de los 6 cables del JGA25-370 (cuál es A y cuál es B). Si quedan
      al revés se invierten los dos tornillos de la bornera, no es riesgo de diseño
- [ ] Medir el imán y el AS5600 montados, para dejar el hueco mecánico correcto (0.5 a 3 mm)

### Al dibujar la placa

- [ ] Revisar que ninguna señal caiga en los pines 54, 55 o 56 (o activar *"Use SSPI as
      regular IO"* y dejarlo documentado)
- [ ] Contar dos veces el cruce TX/RX del HC-06
- [ ] Confirmar el orden físico del header activo contra la serigrafía de la Tang Nano antes de
      colocar las borneras — el plano de la sección 4ter supone que el orden empieza por el
      extremo del USB
- [ ] **Dejar el conector USB de la Tang accesible y con espacio para el cable**, que ahora es la
      entrada de alimentación y no solo el puerto de programación
- [ ] Comprobar que **cada bornera tiene 10 mm despejados al frente** con el carro armado, y que
      todas abren hacia afuera de la placa
- [ ] Verificar que los huecos M3 no quedan debajo de ninguna bornera ni del zócalo
- [ ] Dejar los test points accesibles con el carro armado — vas a usarlos
- [ ] Verificar que la serigrafía nombra cada terminal de cada bornera, en orden y legible con
      la bornera ya soldada
- [ ] Confirmar que **las 11 borneras son de paso 3.5 mm** y que el footprint coincide con las
      que vas a comprar

---

## 8. Estado del firmware (no afecta la PCB)

Validado el 27 de septiembre, cada uno con su bitstream de prueba aislado:

| Bloque | Estado | Cómo se comprobó |
|---|---|---|
| Motores + L298N | ✅ | `top_prueba_motores.v` |
| Bus I2C | ✅ | el AS5600 contestó en 0x36 |
| VL53L0X | ✅ | inicialización completa (paso 157) y midiendo distancia |
| App → los dos motores | ✅ | tracción y dirección con control proporcional |
| FPGA, bitstream y pines | ✅ | `top_parpadeo_vida.v` |

Queda abierto:

- **Montaje del imán del AS5600**: la lectura de ángulo se mueve raro. Es mecánico (centrado
  sobre el eje, 0.5 a 3 mm de separación), no afecta el cobre. Se diagnostica con
  `top_prueba_iman.v`, que lee los bits MD/ML/MH que el propio chip reporta.
- **Telemetría**: al salir la pantalla, esta es la **única ventana** que queda al sistema. Hay
  que verificarla con un terminal Bluetooth antes que nada. El cableado del HC-06 no cambia.
- **Encoder**: nunca se confirmó que produzca pulsos. La PCB lo lleva cableado de todas formas.
- **Limpieza de código**: retirar `ads1115_driver`, `joystick_decoder` y `selector_fuente`, que
  quedaron sin uso al eliminar el joystick físico.

> Ninguno de estos puntos impide mandar la placa a fabricar. Todos son de firmware o de montaje
> mecánico.
