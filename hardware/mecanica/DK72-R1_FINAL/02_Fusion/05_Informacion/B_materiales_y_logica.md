# Informe Agente B - Materiales y logica de control/electronica - DK72-R1 rev3

Rotulos: RV verificado (medido en CAD/script o fuente citada), I interpretacion, S supuesto, D desconocido. Solo lectura sobre el CAD. Scripts y salidas en `informes/scripts_materiales/` (b1_electrico.py, b2_control_verilog.py, b3_geometria_materiales.py y sus `_salida.txt`; cada calculo se corrio y se contrasto con una replica independiente o a mano).

## 1. Resumen ejecutivo y semaforo

**Semaforo global: ROJO** (no congelar rev3 ni comprar la electronica sin corregir los criticos).

- Materiales/mecanica: AMARILLO. El concepto es fabricable; hay 3 geometrias que no se pueden imprimir/armar tal cual (paredes de inserto de 0.45 mm, cola del encoder contra la caja azul, canal del clip cortando el inserto).
- Logica/electronica: ROJO. El Verilog v2 (Drive > Carro DIGITALES) no cierra ningun lazo de forma util: la traccion usa el error solo para elegir un duty entre 50 y ~63 (de 255) y con realimentacion positiva; la direccion usa un duty fijo de 60/255; el limite de 20 grados se aplica al piñon (equivale a 9.9 grados de rueda interior, el CAD pide 35-40). Falla del AS5600 => angulo -128.
- Electrico: L298N con 3S pierde 1.8-3.2 V; a duty 20-23 % el motor ve ~2 V (arranca apenas o no arranca). Corriente de bloqueo de traccion (3.0 A [S]) supera el limite de 2 A por canal.
- Dato de contexto (memoria del usuario): el profesor prohibe HC-SR04/servo en el proyecto; el CAD y R1-09L/M/10M/N/P los incluyen. Confirmar con el profesor antes de fabricar el radar.

## 2. Hallazgos

### CRITICO

**C1. Lazo de traccion no es proporcional ni estable.** `control_traccion.v`: `duty_prop = error_abs >> KP_SHIFT`, saturado a [DUTY_MIN=50, DUTY_MAX=255]; `fuera_de_tolerancia` no se usa. Evidencia [RV, b2]: con v_real=0 y sp<=127 el duty maximo es 63/255; con v_real >> sp el duty sube (error absoluto => realimentacion positiva); con v_real==sp el duty sigue en 50. Correccion: en `control_traccion.v` usar error con signo (`sp - v_real`), duty = `DUTY_FF + (err >>> KP_SHIFT)` con feedforward proporcional al setpoint (p. ej. DUTY_FF = |sp|*2), saturar a [0,255] y poner duty=0 si `|sp|<TOL`; aplicar `fuera_de_tolerancia` como habilitador. Agregar integrador con anti-windup (PI) si se quiere error nulo.

**C2. Direccion con duty fijo 60/255 y limite en el eje equivocado.** `control_direccion.v` (KP_SHIFT=2, DUTY_MIN=60, DUTY_MAX=180): para error <=240 grados duty=60 siempre [RV, b2]. `LIMITE_GRADOS=20` (eje_delantero_posicion.v) y `ANGULO_MAX_GRADOS=20` (logica_auto) se aplican a grados del piñon; con la relacion del CAD (carrera = 2.79 mm) eso es 9.9 grados de rueda interior [RV, b2], contra 35 nominal / 40 max del CAD. Correccion: mapa pinon->rueda de la tabla (b2): rueda 35 = piñon 52 grados; fijar `LIMITE_GRADOS=52` (con tope blando a 50) o redefinir en grados de rueda con tabla lookup. Duty de direccion proporcional al error (duty = 60 + err*3, tope 180) y rampa.

**C3. Falla del AS5600 genera angulo -128 y empuja contra el tope.** `as5600_a_grados`: crudo=0 (sin respuesta/reset) => -128 grados [RV, b2]; `as5600_ack_error` existe pero no se usa en top.v. Ademas la envoltura en crudo 4095->0 da -128 si el centro mecanico no esta en 2048. Correccion: (a) si `ack_error` o lectura sin refrescar >50 ms, forzar `en_direccion=0` (motor a 0) y LED de falla; (b) calibrar offset del centro (restar `crudo_centro` en modulo 4096 antes de convertir a signo); (c) montar el iman para que el centro mecanico quede en 2048.

**C4. Modo Auto en bucle de reversa.** `logica_auto` con distancias (0,0) (VL53 nunca listo) => RETROCEDER 500 ms y repite indefinidamente [RV, b2]. Causa raiz: `vl53l0x_driver.v` S_POLL_ESPERA hace `estado <= data_out[0] ? S_LEER_DIST : S_POLL_STATUS;`; el registro RESULT_INTERRUPT_STATUS debe enmascararse con `& 0x07` (!=0) [RV, foro Pololu, ver fuentes]. Correccion: `data_out[2:0] != 3'b000`. Ademas tratar distancia 0 o >=8190 como "dato invalido", no como obstaculo; si ambos sensores invalidos => parar, no retroceder.

**C5. Insert del taco de placa con pared 0.45 mm.** `r1_params.py`: PAD_Z0/Z1 = 21..26.5, centro z=23.75, insert Ø4.6x5.7 => pared superior e inferior 0.45 mm [RV, b3]. Una pared <1.2 mm revienta al fundir el insert. Correccion: `PAD_Z1 = 29.0` (pared 2.95 mm; con agujero Ø4.2: 3.15 mm) o 30.0 si se prefiere; verificar que no choque con la chumacera/engrane.

**C6. Cola del encoder del JGA25-60 contra la caja azul.** Motor de direccion termina en y=104.68, caja azul y 46..104 (holgura 0.68 mm). Con encoder de 2.5-17.5 mm la cola penetra 1.8-16.8 mm [RV, b3; largo del encoder S/D, 70-85 mm segun REQUISITOS_DISENO_R1.md]. Correccion: mover `BAT_AZUL`/`Y_AZUL_C` +20 mm hacia atras o el motor hacia adelante; o recortar la caja con una muesca de Ø8 x 18 mm en z=50; medir el motor real.

### ALTO

**A1. Caida del L298N y arranque.** Con duty 50-60/255 el voltaje medio al motor es 1.4-2.5 V [RV, b1] (drop 1.8-3.2 V, tabla ST [fuente]); los JGA25 con reductor no arrancan bajo carga a ese voltaje [I]. Correccion: DUTY_MIN >= 110 (arranque) o usar driver MOSFET (TB6612FNG/DRV8871/DRV8833) en rev3.1; si se queda el L298N, alimentar a 3S y elevar DUTY_MIN con prueba en banco.

**A2. Frecuencia PWM 105.5 kHz sobre L298N (fc 25 kHz).** `pwm.v` contador de 8 bits a 27 MHz => 105.47 kHz, t_on a duty 20 % = 1.85 us, menor que los retardos del L298 (~3.5 us) [RV, b1]. Correccion: prescaler en `pwm.v` /4 (26.4 kHz) o /8 (13.2 kHz, recomendado, inaudible >20 kHz con /4).

**A3. Corriente de bloqueo vs 2 A.** Traccion 3.0 A [S, motor 12 V 1.4-3 A tipico, D] vs 2 A DC por canal: margen -1.0 A; direccion 1.4 A, margen 0.6 A [RV calculo, dato motor S]. Correccion: limite por software (watchdog de corriente con ADS1115 + shunt) o cambiar a driver >=3 A; nunca mantener bloqueo >1 s. Disipador del L298N y ventilacion; calor ~ 2 V x 1 A = 2 W por canal [I].

**A4. Sin tope duro en la cremallera ni proteccion de limites.** Carrera +-7.6 mm. El lazo empuja contra el tope mientras `puede_der/izq` esta verdadero. Correccion: tope blando a 90 % de carrera (+-6.8 mm), timeout de estancamiento (si el angulo no cambia en 300 ms con duty>0, parar) y lectura del limite desde el AS5600.

**A5. Carrera real vs encoder.** El AS5600 mide el piñon, el volante del CAD es 3.2 vueltas? No: carrera 7.6 mm => 0.45 vuelta de piñon (2*pi*8/ ... modulo 1, z16: 50.3 mm/vuelta) [RV, b2]. Resolucion 0.088 grados/cuenta es mas que suficiente; el problema es solo el offset (C3).

**A6. Integrador de contraste: el CAD no contiene el AS5600, ADS1115, joystick, OLED, ni el buck.** El firmware los usa [RV, Verilog]. Correccion: agregar al CAD (o a la lista de materiales) AS5600 con iman Ø6x2.5 en el eje del piñon, y definir donde van; sin el AS5600 el lazo de direccion no cierra (la direccion no tiene encoder: JGA25-60 con Hall? D, a confirmar).

**A7. Niveles de tension.** ECHO del HC-SR04 5 V a pin de 3.3 V: divisor 2.2k/3.3k => 3.00 V [RV, b1]. Bank 3 de la Tang es 1.8 V (pines 10/11/13-16; rst_n LVCMOS18): no usarlo para señales 3.3 V. XSHUT del VL53 abs max 3.6 V. Entradas del L298N con 3.3 V: aceptables (VIH min 2.3 V [fuente ST]). UART HC-06: TX del HC-06 3.3 V lógica OK; RX del HC-06 tolera 3.3 V.

### MEDIO

- **M1. Pared de insert en cuna de traccion 0.78 mm** (insert y=3.38, borde 0.3) y agujero que atraviesa el fondo de la oreja (quedan 0.8 mm bajo el insert, y<5 sin plastico) [RV, b3]. Correccion: ensanchar la oreja a >=3.4 mm del insert y subir el fondo a z=33.
- **M2. Puente de baterias**: insert en x=73.75, paredes 0.95 mm [RV, b3]. Correccion: pata a 6 mm de ancho minimo => x 69..78.5 (pared >=1.6) o insert M2.5.
- **M3. Clip de cable**: canal Ø5 (z 3.0..8.0) corta el insert (z 0..5.7) [RV, b3]. Correccion: subir canal a z=9 (canal 6.5..11.5) o inserto desde arriba.
- **M4. Deck con avellanado M3**: cono h=1.5, quedan 0.90 mm (2.3 perimetros) [RV, b3]. Correccion: DECK 3.0 mm, o tornillo de cabeza cilindrica con alojamiento, o cabeza troncoconica h=1.2.
- **M5. Rodamiento 6809-2RS**: ancho 7.0 con tolerancia 0/-0.12 mm; `HUB_ANILLO_L=6.9` => si un aro es mas angosto que el otro >0.1 mm queda sin apretar [RV, b3]. Correccion: HUB_ANILLO_L = 6.8 y aro de apriete comun; usar una arandela de 0.1.
- **M6. Par de la rueda trasera por banda de ~1 mm** [I, analisis]: la transmision de par rueda->eje pasa por tornillos M3 y el cubo con prisionero (aluminio). Correccion: dos prisioneros a 90 grados con plano D en cubo.
- **M7. Arbitro I2C**: carrera critica entre peticiones simultaneas del driver VL53 y AS5600 [I]. Correccion: arbitraje round-robin con maquina de estados y timeout.
- **M8. Sincronizacion de entradas asincronas**: ECHO, UART RX, botones, ENC A/B Hall deben pasar por doble flip-flop antes de usarse [I, Verilog sin sincronizador en ECHO].
- **M9. Pull-ups I2C**: 3 x 10k + 2 x 4.7k => 1.38 k efectivo, I_sink 2.39 mA (<3 mA) [RV, b1]. Si se agregan mas modulos con pull-up propio bajar el numero o quitar resistencias.
- **M10. VL53L0X a z=44.1: el borde inferior del cono (25 grados) toca el piso a 199 mm** [RV, b1]; objetos bajos (<20 mm) no se detectan. Aceptable; documentar.
- **M11. Autonomia**: ~0.93 A promedio => 2.1-3.2 h con 3S 2.0-3.0 Ah [S, orden de magnitud; formula con terminos sueltos].
- **M12. Aluminio 7075 en manguetas (7075 = 2.81 vs 2.70 g/cm3, +1.5 g total)**: no aporta; esfuerzo del espigon Ø5 2-6 MPa [RV, b3]. 6061-T6 basta.

### BAJO

- B1. Masa de PLA: 1.24 x 0.60 = 0.744 g/cm3 (relleno 60 % supuesto) [S].
- B2. Chumacera: punto bajo z=19 mm, piso a z=18 con llanta 3 => holgura 1 mm [RV, b3]; confirmar ante irregularidades.
- B3. Dilatacion diferencial Al-acero por 40 K en asiento Ø22: 0.0102 mm [RV, b3], irrelevante.
- B4. Contacto Al-acero (galvanico): en interior seco irrelevante; aplicar grasa/loctite en roscas.
- B5. Piñon Lewis sigma=46 MPa a par de bloqueo 0.86 N*m [S par]; 6061 cremallera fatiga ~95 MPa: OK pero margen 2x; considerar cremallera de acero si se estanca seguido.
- B6. Brújula de los 'LED' y buzzer sin firmware (no revisado).

## 3. Presupuesto electrico [S salvo indicacion]

| Bloque | Tension | I tipica | I pico | Rotulo |
|---|---|---|---|---|
| Tang Nano 9K | 5 V (USB/riel) | 60 mA | 100 mA | S |
| HC-06 | 3.3 V | 30 mA | 40 mA | S |
| HC-SR04 | 5 V | 15 mA | 20 mA | S |
| SG90 | 5 V | 100 mA | 650 mA stall | S |
| 2 x VL53L0X | 2.8-3.3 V | 38 mA | 40 mA | S |
| ADS1115 + AS5600 + OLED | 3.3 V | 38 mA | 50 mA | S |
| Riel 5 V total | | 241 mA | 971 mA | RV b1 |
| Riel 3V3 total | | 106 mA | 168 mA | RV b1 |
| JGA25-130 traccion | 12 V (3S) | 0.4-0.9 A | 3.0 A bloqueo | S/D |
| JGA25-60 direccion | 12 V (3S) | 0.2-0.5 A | 1.4 A bloqueo | S/D |
| L298N perdida | 1.8-3.2 V | 2 W/canal a 1 A | | I |
| Autonomia 3S 2.0-3.0 Ah | | 0.93 A prom. | | 2.1-3.2 h [S] |

Tierra comun: unir GND de bateria, L298N, FPGA y sensores en un solo punto estrella; condensadores 100 nF en cada motor y 470 uF en el riel del L298N [I]. Regulador 5 V (buck) no existe en el CAD (A6).

## 4. Logica de control (resumen)

- Posicion de la direccion: AS5600 en el piñon (I2C 0x36) [RV, Verilog]; no hay servo. Lazo cerrado en `control_direccion` pero degenerado (C2).
- Maquina de estados esperada: PARADO -> AVANZAR -> GIRAR -> RETROCEDER; protecciones faltantes: tiempo muerto de 5-10 ms al invertir sentido del motor (inversion brusca con L298N), arranque seguro con `en=0` hasta que el reset y la calibracion terminen, timeout del HC-SR04 de 30 ms, VL53 a 20-30 Hz.
- Tramas HC-06 9600 8N1: 0xFF trama, 0xFE auto, 0xFD manual; falta watchdog (si no llega trama en 500 ms => parar).
- Modulos Verilog no revisados: los .v del OLED, joystick/ADS1115 y arbitro I2C (solo leidos por encima), buzzer/LED.

## 5. Tabla de materiales por pieza (tabla_piezas_R1.csv, 73 filas)

Veredicto: OK / OK con reservas (R) / cambiar (C).

| ID | Material declarado | Veredicto | Motivo |
|---|---|---|---|
| R1-01D/01I chumacera Al | 6061-T6 | R | Asiento 608ZZ Ø22 H7 por mecanizado; 8 mm de espesor ok; verificar holgura al piso (B2). |
| R1-01R rodamiento 608ZZ | comprado | OK | 8x22x7 estandar [RV]. |
| R1-02 eje trasero Ø8 | acero Ø8 h6 | R | Esfuerzo 1.1 MPa; plano D fabricable; confirmar h6 [D]. |
| R1-03A/03B engranes 16T m1.5 | 12L14/1215 | R | Maquinable, no para torque alto; sigma bajo [S par]; ok al par del JGA25-130. |
| R1-04D/04I placas Al | 6061-T6 | OK | Roscas M3 en Al ok. |
| R1-04S sep_hex 5/13/14/25/43 | acero a confirmar | OK | Estandar M3; confirmar disponibilidad de 14 y 43. |
| R1-05A cremallera m1 | 6061-T6 | R | Lewis 46 MPa, ok; considerar acero. |
| R1-05B piñon 16T m1 | 12L14/1215 | OK | Prisionero M3 sobre plano D. |
| R1-05C biela | acero | OK | Esfuerzo bajo. |
| R1-05D casquillos pivote Ø8x3/x4 | acero | OK | |
| R1-06D/06I manguetas | 7075/6061 | R | Declarar solo 6061-T6 (M12). |
| R1-07A/07B placas dir Al 3 mm | 6061-T6 | OK | |
| R1-07C soporte motor dir | 6061-T6 | OK | |
| R1-08A bandeja base | PLA rojo | C | Paredes de taco 0.45 mm (C5); cunas con paredes finas (M1); ver temperatura cerca de motores [I]: PETG recomendado. |
| R1-08B deck | PLA blanco | C | Avellanado deja 0.9 mm (M4). |
| R1-09A/09B envolventes motor | envolvente | R | Largo del reductor 32.7 [D] y cola del encoder [D] (C6). |
| R1-09C rodamiento 6809-2RS | comprado | R | Tolerancia de ancho (M5). |
| R1-09E bateria Samsung | envolvente | R | Masa 350 g [D]. |
| R1-09F caja azul | envolvente | C | Choque con encoder (C6). |
| R1-09G L298N | envolvente | R | Disipador; cambiar por driver MOSFET (A1). |
| R1-09H Tang Nano | envolvente | OK | |
| R1-09I PCB | envolvente | R | Verificar buck 5 V ausente (A6). |
| R1-09J HC-06 | envolvente | OK | |
| R1-09K VL53L0X | envolvente | R | Patron de agujeros [D]. |
| R1-09L servo | envolvente | R | Prohibicion del profesor [memoria]. |
| R1-09M HC-SR04 | envolvente | R | Idem; agujeros [D]. |
| R1-09N eje salida D4 | parte del motor | R | Plano D medir. |
| R1-09R llanta | caucho [D] | R | Shore A 60-70; adherir al aro del 6809 con cianoacrilato/epoxi; retencion lateral [I]. |
| R1-10A/10B bujes traseros Al | 6061-T6 | R | Un solo prisionero (M6). |
| R1-10C/10D bujes delanteros PLA | PLA negro | C | Prisionero M3 en PLA se afloja y fluye; cambiar a latón/Al o PETG con inserto. |
| R1-10E guia cremallera | PLA verde | R | Desgaste del PLA sobre Al; lubricar. |
| R1-10F abrazadera | inox 1.5 mm | OK | |
| R1-10G puente baterias | PLA verde | C | Paredes 0.95 mm (M2). |
| R1-10H clip cable | PLA negro | C | Canal corta insert (M3). |
| R1-10J buzzer | envolvente | OK | |
| R1-10K/10L LED | envolvente | OK | |
| R1-10M soporte servo | PLA negro | R | Ver prohibicion. |
| R1-10N soporte HC-SR04 | PLA negro | R | Idem. |
| R1-10P bocina servo | del servo | OK | |
| R1-10Q soporte VL53 | PLA negro | OK | |
| R1-H-M2x4 / M2x8 autorroscantes | acero zincado | OK | |
| R1-H-M3 arandela / tuerca | acero zincado | OK | |
| R1-H-M3 inserto (20) | laton Ø4.6x5.7 | R | Agujero de impresion Ø4.0-4.2 [I], pared >=1.6 mm; ver C5, M1-M3. |
| R1-H-M3x10 avell/cil, M3x14 avell/cil, M3x25, M3x6 avell/cil, M3x8 avell/cil | acero zincado | OK | |
| R1-H-M3x3 / M3x5 prisionero | acero zincado | R | Punta plana sobre plano D; Loctite. |
| R1-H-M4 arandela / tuerca / M4x35 | acero zincado | OK | |

(Las 73 filas de la tabla estan cubiertas: 54 piezas y 19 tipos de herraje agrupados por familia.)

## 6. Datos faltantes (Santiago debe medir o confirmar)

1. Largo real del reductor y del encoder de ambos JGA25 (hoy 32.7 y 70-85 mm) [D].
2. Tension real de la bateria, tipo y capacidad (3S?), masa real de 350 g [D].
3. Corriente de bloqueo medida de ambos motores [D].
4. Si el JGA25-60 de direccion tiene encoder Hall y como se monta el iman del AS5600 [D].
5. Patron de agujeros del HC-SR04, VL53L0X (GY-530), SG90 [D].
6. Ancho real del 6809-2RS y del 608ZZ (calibre) [D].
7. Dureza Shore A de la llanta y material [D].
8. Permiso del profesor para HC-SR04/servo [memoria].
9. Convencion de signo del giro del AS5600 y de la direccion.
10. Existencia del buck 5 V y del GND comun en la PCB.

## 7. Fuentes

- L298N: hoja de datos ST (via PDF de electrokit) para Vcesat, fc 25 kHz, 2 A por canal.
- VL53L0X mascara de estado `& 0x07`: foro Pololu (hilo del VL53L0X).
- Insercion de insertos: pagina Ruthex (no dio dimension del agujero; la recomendacion es [I]).
- No se pudo acceder a: raw.githubusercontent.com, github.com, alldatasheet, manualmachine, cse.unl.edu (HC-SR04): datos del HC-SR04 quedan [S].
- Verilog v2: Drive > 02_Digitales > Carro DIGITALES > carpeta v2 (no hay copia local).
