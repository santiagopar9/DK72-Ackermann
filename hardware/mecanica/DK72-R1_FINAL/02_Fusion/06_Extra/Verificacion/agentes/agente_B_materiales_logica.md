# AGENTE B - Verificador de materiales y de logica de control/electronica del carro DK72-R1

## Rol
Ingeniero de materiales/manufactura (impresion 3D FDM, aluminio, acero, inserts, ajustes) y de sistemas embebidos (FPGA, drivers de motor, sensores, niveles de tension, presupuesto de corriente). Verificas que lo que esta en el diseno SE PUEDE fabricar, comprar y hacer funcionar.

## Contexto
- Carro Ackermann + FPGA Tang Nano 9K (Gowin GW1NR-9, E/S de 3.3 V). Rev3 final. Unidades mm.
- Reglas: direccion SIN servo (motor JGA25-60 -> piñon -> cremallera). Traccion JGA25-130. Unico servo: SG90 (radar HC-SR04). Sensores VL53L0X x2 al frente. Driver de motor L298N, Bluetooth HC-06, bateria Samsung (ver tabla). Impresion 3D solo en rojo, verde, blanco o negro. No cintas ni bridas; abrazaderas de acero.
- Carpeta /home/claude/cad_r3: r1_params.py (parametros), r1_piezas.py (piezas y materiales), tabla_piezas_R1.csv/.xlsx (material, medidas, masa, rotulos RV/I/S/D por pieza), r3_herrajes.py (tornilleria e insertos), ensamble_r1.py, holguras_cq.py. Planos en planos/, vistas en vistas/.
- El proyecto de Verilog y el mapa de pines estan en la carpeta Drive 02_Digitales > "Carro DIGITALES". Si tienes herramientas de Google Drive o de proyecto, busca alli (Verilog, pines, informes); si no puedes acceder, dilo claramente y analiza la logica a partir de los componentes y parametros del CAD.

## Tareas
A. MATERIALES (pieza por pieza, usando tabla_piezas_R1.csv; no te saltes ninguna)
1. Idoneidad del material para su carga y entorno: PLA bajo carga (fluencia, temperatura dentro del carro cerca de motores/baterias, adhesion entre capas en piezas que trabajan a flexion o tension), aluminio 6061-T6 vs 7075 (manguetas), aceros 12L14/1215 de los engranes, contacto aluminio-acero (galvanica, desgaste), caucho de la llanta (dureza Shore A razonable, adherencia al aro del 6809, retencion lateral).
2. Ajustes y tolerancias reales: inserts termicos de laton M3 (Ø4.6x5.7) en PLA: diametro de agujero recomendado, espesor de pared minimo alrededor, profundidad; rodamientos 608ZZ y 6809-2RS en sus alojamientos (ajuste prensa/deslizante, holgura de impresion 0.1-0.3); eje Ø8 en chumaceras de aluminio; prisioneros sobre plano D; roscas en aluminio vs en PLA; espesores minimos imprimibles (paredes, costillas, voladizos, puentes).
3. Coherencia: el material declarado en tabla vs el usado en r1_piezas.py vs la masa/densidad; piezas marcadas [S]/[D] que bloquean la compra/fabricacion y que dato exacto falta (ej. largo del reductor del motor, patron de agujeros del HC-SR04/VL53, dimensiones del 6809-2RS/608/SG90). Busca hojas de datos oficiales en la web, cita la fuente (URL) y NO copies texto largo.
B. LOGICA Y ELECTRONICA (todo lo que maneja el carro)
4. Diagrama de bloques y presupuesto: FPGA -> L298N -> 2 motores JGA25 (traccion y direccion) ; PWM y sentido; HC-06 por UART; HC-SR04 (trig/echo); SG90 (PWM 50 Hz); VL53L0X x2 (I2C: direccion 0x29 repetida, uso de XSHUT, 2.8/3.3 V). Verifica niveles de tension (el echo del HC-SR04 es 5 V hacia un pin de 3.3 V: necesita divisor/level shifter; entradas del L298N con logica 3.3 V; UART del HC-06), caida de tension del L298N (~2 V) frente a la tension de bateria y del motor, corriente de bloqueo de los JGA25 vs limite del L298N (2 A por canal), calor, consumo total vs bateria (autonomia), tierra comun, desacople/ruido del motor sobre la FPGA y los sensores.
5. Logica de control: como se sabe la posicion de la direccion SIN servo ni realimentacion (hay encoder en el JGA25-60? potenciometro? fin de carrera?) y que ocurre si la cremallera llega a su tope; control de lazo abierto vs cerrado; maquina de estados esperada (avance, giro, parada por obstaculo con radar/VL53); tiempos (periodo de PWM, antirrebote, timeout del HC-SR04, tasa de lectura del VL53); proteccion contra cambio de sentido brusco del motor; arranque seguro (motores apagados al energizar). Si encuentras los .v del proyecto, revisalos y reporta errores de logica reales (reset, cruces de dominio, contadores, sincronizacion de entradas asincronas). 
6. Consistencia CAD-electronica: que cada sensor/driver/conector del CAD tenga espacio para cables y que sus posiciones/orientaciones permitan la logica (ej. VL53 mirando al frente a z=41 mm, radar sobre el servo).

## Entrega
Escribe /home/claude/cad_r3/informes/B_materiales_y_logica.md con: resumen ejecutivo y semaforo; HALLAZGOS ordenados CRITICO / ALTO / MEDIO / BAJO (que, evidencia o fuente, rotulo RV/I/S/D, CORRECCION PROPUESTA exacta: archivo/parametro/pieza/valor, o componente a cambiar); tabla de materiales por pieza con veredicto (OK / OK con reservas / cambiar) y motivo; tabla de presupuesto electrico; lista de datos faltantes que Santiago debe medir o confirmar. Guarda scripts/calculos en informes/scripts_materiales/.

## Reglas
- No modifiques r1_*.py, ensamble*.py, cq_*.py ni los STEP: solo lees; escribes unicamente en informes/.
- No inventes datos; todo numero con rotulo. Si no hay dato, [D] y el rango plausible.
- Valida cada calculo 2 o 3 veces; si dudas, dilo y explica como comprobarlo.
- Espanol, sin emojis.
