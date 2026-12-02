# PCB del carrito — lista de componentes y esquema de conexiones

**Proyecto:** Carrito Ackermann con Tang Nano 9K · **Corte 2**
**Estado:** joystick físico y ADS1115 **retirados** del diseño (control solo por app)
**Fecha:** 27 de septiembre de 2026 · *incluye el plano físico de borneras (sección 4ter) y los
dos encoders cableados*

---

## 1. Antes de empezar: tres decisiones que la PCB congela

Lo que sigue pendiente del firmware (inicialización del VL53L0X, telemetría, modo Auto) **no
afecta el diseño de la placa**. Pero estas tres cosas sí quedan grabadas en el cobre:

### 1.1 — La alimentación deja de ser opcional

Durante las pruebas el USB entregó **4.6 V** y el riel de 3.3 V se cayó hasta 2.7 V cuando los
sensores trabajaban. Eso provocó fallas que parecían de software. La PCB tiene que llevar su
propia etapa de alimentación desde la batería.

### 1.2 — Los encoders deben ir a 3.3 V, no a 5 V

Las salidas A/B del encoder siguen su propio Vcc. Si lo alimentas con 5 V, esas salidas
entregan 5 V a pines de la FPGA que son de **3.3 V** — y eso los daña.

> Esto además es un sospechoso de por qué la pantalla muestra `VEL: 000`. Verifica antes de
> fabricar que el encoder dé pulsos alimentado a 3.3 V. Si no funcionara a ese voltaje, la
> alternativa es alimentarlo a 5 V y bajar cada señal con un divisor (10 kΩ arriba, 20 kΩ
> abajo) — deja el espacio previsto por si acaso.

### 1.3 — Reasignar pines para eliminar el problema del SSPI

Los pines **54, 55 y 56** pertenecen al grupo SSPI y obligan a activar *"Use SSPI as regular
IO"* en cada proyecto de Gowin — que ya te costó varios errores `PR2017`. Al quitar el
joystick quedan pines libres, así que **se puede evitar el SSPI por completo**:

| Señal | Pin viejo | Pin nuevo | Motivo |
|---|---|---|---|
| `led_direccional_izq` | 55 | **38** | sale del grupo SSPI (38 era `switch_fuente`) |
| `led_direccional_der` | 56 | **41** | sale del grupo SSPI (41 era `debug_joy_atras`) |
| `encoder_a_delantero` | 53 | **53** | se conserva |
| `encoder_b_delantero` | 54 | **57** *(verificar)* | intenta salir del SSPI — ver abajo |
| `switch_fuente` | 38 | *eliminado* | ya no hay joystick que seleccionar |
| `debug_joy_atras` | 41 | *eliminado* | señal temporal de depuración |

### El encoder delantero sí se conecta

El firmware actual no lo usa — el AS5600 da el ángulo absoluto de la dirección, que es lo que
ese eje necesita. Pero **la PCB sí lo lleva cableado**, porque una bornera y dos pistas cuestan
casi nada y, si no van en el cobre, nunca se podrán agregar después.

Sirve como respaldo si el AS5600 llegara a fallar (haciendo *homing* contra el tope al arrancar),
y como dato extra de telemetría.

### Decidir el segundo pin antes de fabricar

El pin 53 está confirmado libre. Para el segundo hay dos caminos:

| Opción | Pines | Consecuencia |
|---|---|---|
| **A** *(preferida)* | 53 + **57** | Si 57 no es SSPI, **ningún pin del diseño lo es** y desaparece esa categoría de error para siempre |
| **B** *(respaldo seguro)* | 53 + **54** | Ya está probado y funciona, pero obliga a marcar *"Use SSPI as regular IO"* en cada proyecto de Gowin |

> **Verifícalo en cinco minutos antes de mandar a fabricar.** En un proyecto de prueba, pon
> `IO_LOC "encoder_b_delantero" 57;` en el `.cst` y corre Place & Route. Si no aparece ningún
> error `PR2017`, usa la opción A. Si aparece, usa la B. Está en el checklist final.

De los pines confirmados como SSPI (54, 55 y 56), con la opción A **ninguno queda en uso**.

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
| 57 | `encoder_b_delantero` | entrada | encoder motor dirección, canal B *(ver 1.3)* |
| 35 | `uart_rx` | entrada | HC-06 **TXD** |
| 40 | `uart_tx` | salida | HC-06 **RXD** |
| 36 | `xshut_izquierdo` | salida | VL53L0X izquierdo — XSHUT |
| 37 | `xshut_derecho` | salida | VL53L0X derecho — XSHUT |
| 38 | `led_direccional_izq` | salida | LED externo + 330 Ω |
| 41 | `led_direccional_der` | salida | LED externo + 330 Ω |
| 39 | `buzzer` | salida | buzzer (ver nota de transistor) |

**Libres para el header de repuesto:** 68, 69 y 54/55/56 (estos tres son SSPI, úsalos solo si
activas esa opción). Si al verificar resulta que el 57 *sí* es SSPI, entonces `encoder_b_delantero`
se queda en el 54 y el header de repuesto pierde ese pin.

> **Dato útil para el trazado:** los **19 pines de señal de este diseño están todos en el mismo
> header de la Tang Nano** (el que lleva 25–42, 51, 53, 57). El otro header queda sin usar. Eso
> define la orientación de la placa y lo aprovecha la sección 4ter.

> El cruce de UART es fácil de equivocar: el **TX del HC-06 va al RX de la FPGA** y viceversa.
> Rotúlalo en la serigrafía.

---

## 3. Alimentación

```
Batería 12 V ──┬── L298N (VMS, alimentación de motores)
               │
               └── Buck LM2596 (12 V → 5 V) ──┬── Tang Nano (pin 5 V)
                                              ├── HC-06 (VCC)
                                              │
                                              └── AMS1117-3.3 ──┬── AS5600
                                                  (5 V → 3.3 V) ├── VL53L0X izq
                                                                ├── VL53L0X der
                                                                ├── OLED
                                                                └── encoders (A/B)
```

### Consumo estimado del riel de 3.3 V

| Dispositivo | Corriente |
|---|---|
| AS5600 | ~7 mA |
| VL53L0X × 2 | ~40 mA (picos al disparar el láser) |
| OLED SSD1306 | ~20 mA |
| Encoders × 2 | ~40 mA |
| **Total** | **~110 mA** |

El AMS1117-3.3 entrega hasta 800 mA, así que sobra margen. Con 5 V de entrada disipa poco;
aun así, ponle un plano de cobre debajo.

### Reglas importantes

- **Todas las tierras unidas en un solo punto** (topología en estrella), cerca del negativo de
  la batería: batería, buck, regulador, FPGA y L298N. Una tierra suelta entre etapas produce
  fallas erráticas muy parecidas a las que ya perseguiste.
- **Separa el retorno de los motores** del retorno lógico y únelos solo en ese punto estrella.
  Los motores meten mucho ruido en la tierra.
- **Nunca alimentes la Tang Nano por el pin de 5 V y por USB al mismo tiempo.** Pon un jumper
  de dos posiciones o un switch para elegir la fuente.

### Condensadores

| Dónde | Valor |
|---|---|
| Entrada de 12 V | 100 µF electrolítico + 100 nF cerámico |
| Junto al L298N (VMS) | 470 µF electrolítico + 100 nF |
| Salida del buck (5 V) | 10 µF + 100 nF |
| Salida del AMS1117 (3.3 V) | 10 µF + 100 nF |
| Junto a cada conector de sensor | 100 nF |

---

## 4. Lista de componentes

### Módulos (van en conectores, no soldados)

| Cantidad | Componente | Nota |
|---|---|---|
| 1 | Tang Nano 9K | en zócalos hembra, para poder retirarla |
| 1 | Módulo L298N | quitar los jumpers de ENA y ENB |
| 1 | Buck LM2596 (12→5 V) | ajustar a 5.0 V **antes** de conectar nada |
| 1 | AMS1117-3.3 (módulo o SMD) | 5 V → 3.3 V |
| 1 | HC-06 | alimentar a **5 V**, no a 3.3 V |
| 1 | AS5600 + imán diametral 6 × 2.5 mm | el imán en la punta del eje de dirección |
| 2 | VL53L0X | al frente del carro, mirando adelante |
| 1 | OLED SSD1306 128×64 I2C | dirección 0x3C |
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
| 1 | Switch ON/OFF | corte general de la batería |
| varios | Condensadores | ver tabla de la sección anterior |

> **Pull-ups I2C:** una sola pareja para **todo** el bus. Varios módulos breakout traen las
> suyas soldadas; si dejas más de una en paralelo, la resistencia total baja demasiado y las
> señales se degradan. Deja las de la PCB como pads opcionales y decide al montar.

> **Buzzer:** si es activo y consume más de 20 mA, no lo conectes directo al pin de la FPGA.
> Pin → 1 kΩ → base del transistor; emisor a GND; colector al buzzer; el otro terminal del
> buzzer a 5 V, con el diodo en antiparalelo.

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
| 1 | Bornera 2 pines | 5.08 mm | Batería 12 V (entrada) | +12 V, GND |
| 1 | Bornera 2 pines | 5.08 mm | 12 V de salida al L298N | +12 V, GND |
| 2 | Bornera 4 pines | 3.5 mm | Control del L298N | ENA/IN1/IN2/GND y ENB/IN3/IN4/GND |
| 1 | Bornera 4 pines | 3.5 mm | Encoder trasero | 3.3 V, GND, A, B |
| 1 | Bornera 4 pines | 3.5 mm | Encoder delantero | 3.3 V, GND, A, B |
| 1 | Bornera 4 pines | 3.5 mm | AS5600 | VCC, GND, SDA, SCL |
| 2 | Bornera 5 pines | 3.5 mm | VL53L0X izq. y der. | VIN, GND, SDA, SCL, XSHUT |
| 1 | Bornera 4 pines | 3.5 mm | OLED | VCC, GND, SDA, SCL |
| 2 | Bornera 2 pines | 3.5 mm | LEDs direccionales | ánodo, cátodo |
| 1 | Bornera 2 pines | 3.5 mm | Buzzer | +, − |
| 1 | Bornera 2 pines | 3.5 mm | Switch ON/OFF general | 2 hilos |
| 2 | Zócalo hembra | 2.54 mm | Tang Nano 9K | dos tiras, para poder retirarla |
| 1 | Header hembra 4 pines | 2.54 mm | HC-06 (se monta en la placa) | VCC, GND, TXD, RXD |
| 2 | Header hembra 2 pines | 2.54 mm | Módulos buck y AMS1117 | entrada y salida de cada uno |
| 1 | Header macho 4 pines | 2.54 mm | GPIO de repuesto | 3 pines libres + GND |
| 6 | Test points | — | SDA, SCL, 3.3 V, 5 V, 12 V, GND | medición con multímetro |

**Total de borneras: 14** (2 de paso 5.08 mm, 12 de paso 3.5 mm). Las dos del encoder van
pobladas: ver la sección 1.3 sobre por qué el delantero se conecta aunque el firmware actual
todavía no lo lea.

### Los motores NO llevan bornera en la PCB

Esto corrige lo que estaba en la primera versión. El módulo L298N **ya trae sus propias
borneras de tornillo** para las dos salidas de motor y para la entrada de 12 V. Los motores se
conectan ahí directamente.

Hacerlos pasar por la PCB significaría meter 2 A de corriente de motor por pistas que no
necesitan verlos, y traer todo ese ruido al lado lógico. El L298N va montado aparte, atornillado
al chasis, y la PCB solo le manda las seis señales de control.

### Por qué el paso 5.08 mm en la batería

Las borneras de 3.5 mm aceptan hasta calibre 20 AWG cómodamente. Para la batería y el tramo de
12 V al L298N se usa cable más grueso (18 AWG o más), y ahí el paso 5.08 mm es el que tiene el
hueco y el tornillo del tamaño correcto.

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
carro**, porque de ahí vienen 4 de las 14 borneras (los dos VL53L0X, el AS5600 y el encoder
delantero) y son justamente las señales más delicadas.

Eso deja el cuerpo de la Tang Nano como **muro divisorio natural**: sensores al norte, potencia y
motores al sur. El conector USB queda apuntando al oeste, hacia afuera.

### El plano

Placa de referencia: **100 × 80 mm**, doble capa.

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
     |  ██      |   (dos zocalos de 2.54)      |           LED-DER  |
     |  LED-IZQ +------------------------------+                2p  |
     |  2p                                                          |
     |                            +---------+                 ████  |
     |  +-------------------+     |  HC-06  |                 OLED  |
     |  |  ZONA DE POTENCIA |     +---------+                   4p  |
     |  |   buck   AMS1117  |                                       |
     |  | ███   ██    ███   |  ████     ████     ████   ██          |
     |  | BAT   SW   12V->  |  CTRL-A   CTRL-B   ENC-TR  BUZZ       |
     |  | 5.08  2p   5.08   |  4p       4p       4p      2p         |
     |  +-------------------+                                       |
     +--------------------------------------------------------------+
                     v   PARTE TRASERA (hacia el L298N)   v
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
| OLED | **Este**, centro | se monta donde se pueda leer, en un costado |
| Batería 12 V | **Suroeste**, dentro de la zona de potencia | la corriente fuerte entra por una esquina y no cruza nada |
| Switch ON/OFF | **Suroeste**, junto a la batería | va en serie con la batería: los dos hilos son cortos |
| Salida 12 V → L298N | **Suroeste**, junto a las dos anteriores | cierra el lazo de potencia en una esquina |
| Control L298N A y B | **Sur**, centro | el L298N está atornillado al chasis, atrás |
| Encoder trasero | **Sur**, esquina SE | su motor es el de tracción, atrás |
| Buzzer | **Sur**, esquina SE | señal simple, lejos del I2C |

Todo lo que **no** es bornera queda dentro de la placa: la Tang Nano al centro, el HC-06 al
centro-sur (con su antena hacia el borde este, despejada), y el buck con el AMS1117 encerrados en
la zona de potencia del suroeste.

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

**3. El lazo de 12 V nunca sale de la esquina suroeste.** Batería → switch → salida al L298N son
tres borneras contiguas. Con eso, el único camino de corriente alta de la placa mide menos de
**30 mm** y no pasa por debajo de la Tang Nano ni del bus I2C. Los 2 mm de ancho de pista solo se
necesitan en ese tramo.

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
- En las dos de 5.08 mm, además: `12V` bien visible, para no confundirlas con las de señal.

---

## 5. Detalles de conexión por bloque

### L298N

Va **montado aparte**, atornillado al chasis, no sobre la PCB. La placa solo le manda las
señales de control; la potencia y los motores usan las borneras que el propio módulo ya trae.

| Terminal del L298N | Va a | Por dónde |
|---|---|---|
| VMS / +12V | batería 12 V | bornera del L298N, desde la bornera de salida de la PCB |
| GND | tierra común | igual |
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
| Delantero (dirección) | borde norte, esquina NO | pin 53 | pin 57 *(o 54)* | no — el ángulo lo da el AS5600 |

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
| 12 V (entrada y salida al L298N) | 2 mm (hasta 2 A) |
| Tierra del tramo de 12 V | 2 mm |
| 5 V y 3.3 V | 0.8 mm |
| Señales lógicas | 0.3 mm |

Las salidas a motores no aparecen aquí porque **no pasan por la PCB**: van del L298N
directamente a cada motor.

- **Plano de tierra** en la capa inferior, con el corte que separa el retorno de motores del
  lógico, unidos en el punto estrella.
- **SDA y SCL cortas y juntas**, lejos de las pistas de motor. El bus I2C es lo más sensible
  al ruido de todo el montaje.
- El **oscilador y la Tang Nano** lo más lejos posible del L298N.

---

## 7. Checklist antes de mandar a fabricar

- [ ] Verificar que el encoder da pulsos alimentado a **3.3 V** (con el diagnóstico que ya
      tienes: girar la rueda y oír el buzzer)
- [ ] Confirmar el pinout real de los 6 cables del JGA25-370 (cuál es A y cuál es B)
- [ ] Medir el imán y el AS5600 montados, para dejar el hueco mecánico correcto
- [ ] Ajustar el buck a **5.0 V exactos** con el multímetro, sin carga, antes de soldarlo
- [ ] **Verificar el pin 57 con una síntesis de prueba** (`IO_LOC "encoder_b_delantero" 57;` en el
      `.cst` + Place & Route). Sin error `PR2017` → opción A. Con error → opción B, el 54. Esto
      decide una pista de la PCB, así que va antes de fabricar (sección 1.3)
- [ ] Revisar que ninguna señal caiga en los pines 54, 55 o 56
- [ ] Contar dos veces el cruce TX/RX del HC-06
- [ ] Confirmar el orden físico del header activo contra la serigrafía de la Tang Nano antes de
      colocar las borneras — el plano de la sección 4ter supone que el orden empieza por el
      extremo del USB
- [ ] Comprobar que **cada bornera tiene 10 mm despejados al frente** con el carro armado, y que
      todas abren hacia afuera de la placa
- [ ] Verificar que los huecos M3 no quedan debajo de ninguna bornera ni del zócalo
- [ ] Dejar los test points accesibles con el carro armado — vas a usarlos
- [ ] Verificar que la serigrafía nombra cada terminal de cada bornera, en orden y legible con
      la bornera ya soldada
- [ ] Comprobar que el paso de bornera del footprint (3.5 mm o 5.08 mm) coincide con las que
      vas a comprar — son incompatibles entre sí

---

## 8. Qué queda pendiente del firmware (no afecta la PCB)

- Inicialización del VL53L0X: el sensor que se está probando no contesta en 0x29 (NACK en la
  dirección de escritura). Falta revisar VIN y XSHUT en el módulo.
- Telemetría en la app: verificar con un terminal Bluetooth que llegan las líneas de texto.
- Modo Auto: bloqueado hasta que ambos sensores midan.
- Limpieza de código: retirar `ads1115_driver`, `joystick_decoder` y `selector_fuente` cuando
  el resto esté estable.
