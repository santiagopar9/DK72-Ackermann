# Entrega de Renata — Carro Ackermann, piezas mecánicas

> Generado la noche del 2026-10-01. Pipeline real: Python (pywin32) controlando
> SolidWorks 2025 instalado en esta máquina — no son mockups ni renders
> aproximados, son piezas generadas y verificadas contra el SolidWorks real.

## Estado: 6 de 16 piezas + 1 envolvente adicional, completas y VERIFICADAS por dos métodos independientes

| Pieza | Script | Imagen | Volumen esperado (fórmula) | Volumen real (SolidWorks) | Diferencia |
|---|---|---|---|---|---|
| DIR-01 Mangueta-biela (bell-crank) | `pieza_dir_01_mangueta_biela.py` | `DIR-01_mangueta_biela.png` | 864.5 mm³ | 864.5 mm³ | 0.000% |
| DIR-02 Cremallera | `pieza_dir_02_cremallera.py` | `DIR-02_cremallera.png` | 13 376.8 mm³ | 13 376.8 mm³ | 0.000% |
| DIR-03 Piñón | `pieza_dir_03_pinon.py` | `DIR-03_pinon.png` | 2 645.1 mm³ | 2 645.4 mm³ | 0.012% |
| DIR-04 Soporte motor dirección | `pieza_dir_04_soporte_motor_direccion.py` | `DIR-04_soporte_motor_direccion.png` | 5 334.8 mm³ | 5 334.8 mm³ | 0.000% |
| TRA-01 Soporte motor tracción | `pieza_tra_01_soporte_motor_traccion.py` | `TRA-01_soporte_motor_traccion.png` | 5 334.8 mm³ | 5 334.8 mm³ | 0.000% |
| MON-01 Panel buzzer | `pieza_mon_01_panel_buzzer.py` | `MON-01_panel_buzzer.png` | 2 241.2 mm³ | 2 241.2 mm³ | 0.000% |
| ENV-MOTOR Envolvente motor JGA25-370 | `pieza_env_motor_jga25_370.py` | `ENV-MOTOR_jga25_370.png` | 13 851.7 mm³ | 13 851.7 mm³ | 0.000% |

(rutas de script relativas a `02_Scripts_Python/`, de imagen a `01_Imagenes/piezas/`. ENV-MOTOR es uno de los 14 "modelos envolventes" de verificación, no se imprime — ver nota propia más abajo.)

DIR-03 se regeneró con un dato real del plano del motor (ver nota de ENV-MOTOR abajo): el rebaje del agujero D ya no es un supuesto.

### ENV-MOTOR — del plano real del motor que mandó Santiago
Es un modelo envolvente (para verificar espacios de ensamble, no se imprime), construido por revolución a partir de la ficha técnica del JGA25-370 con encoder que Santiago pasó. Es conservador a propósito: usa el diámetro más grande del plano (Ø25) para la mayor parte del cuerpo y trata la caja reductora (probablemente cuadrada en la realidad) como redonda — un cilindro siempre contiene al cuadrado real adentro, así que el envolvente nunca queda chico. El plano tenía cotas de largo encadenadas (12 / 21 / 31 / 40REF) cuyo punto de referencia exacto no se podía leer sin ambigüedad desde la imagen; en vez de adivinar esa cadena, se usó el largo total inequívoco (40mm REF) y se repartió de forma conservadora. Dato valioso que SÍ salió inequívoco del plano: el ancho de plano del eje D es 3.5mm — con eso se corrigió el supuesto que tenía DIR-03 (ver fila de arriba).

Cada script, al correr, genera la pieza en SolidWorks, calcula el volumen esperado por fórmula geométrica (en Python, independiente de SolidWorks) y lo compara contra el volumen que el propio SolidWorks calcula sobre el sólido ya construido (`sw_base.verificar_volumen`). Si no coinciden dentro de la tolerancia, el script se detiene con error y **no guarda la pieza** — no hay forma de que una pieza defectuosa llegue a `piezas/` silenciosamente. Además, para DIR-01 (la más compleja geométricamente) se agregó un chequeo previo de auto-intersección del contorno antes de tocar SolidWorks.

### DIR-01 — nota especial, leer antes de imprimir
Esta es la única pieza de las 6 que no es "solo" un bracket: convierte el movimiento lineal de la cremallera en el giro de la rueda. El brazo que conecta con la cremallera (con ranura) está **derivado matemáticamente** de datos ya fijados del proyecto (radio del piñón, objetivo de ±20°) — no inventado. El brazo hacia la rueda (largo, ángulo, posición del agujero de pivote de rueda) es un **SUPUESTO de diseño de esta pieza en particular**, documentado en el propio script, porque todavía no hay dato real de offset de rueda ni geometría de kingpin. La verificación de volumen confirma que la geometría es sólida y consistente — **no confirma que la cinemática sea correcta en la práctica**; eso solo se valida armando el mecanismo real.

### Bugs reales encontrados y corregidos en el camino
1. **Piñón (DIR-03):** SolidWorks interpretaba el contorno de 140 puntos (necesario para la curva involuta de un diente real, no aproximada) como **26 contornos separados** en vez de 1 solo — inferencia automática de relaciones de SolidWorks (`AddToDB`) que fusiona vértices sin que se le pida, y que rompe contornos con muchos puntos. Corregido desactivando esa inferencia durante la creación de geometría por API (`sw_base.py`, funciones `abrir_boceto`/`cerrar_boceto`) — aplica a todas las piezas siguientes.
2. **Soportes de motor (DIR-04/TRA-01):** el primer diseño ponía la brida circular y las 2 orejas de montaje como 3 contornos cerrados **separados que se superponían** (no uno adentro del otro) — SolidWorks no resuelve eso como una sola pieza sólida. Corregido fusionando brida+orejas en un único contorno continuo (`contorno_brida_con_orejas`).
3. **Mangueta-biela (DIR-01):** el primer intento de la forma en L tenía un escalón entre el borde de cada brazo y la superficie del macizo central (el brazo arrancaba a un radio menor que el macizo), lo que generaba auto-intersección real (confirmado con un chequeo geométrico propio antes de ir a SolidWorks: área con signo casi cero, cruces de segmentos detectados). Corregido haciendo que ambos brazos arranquen exactamente sobre la circunferencia del macizo.

Los tres bugs son del mismo tipo de familia (construcción de contornos para `FeatureExtrusion2`), y las correcciones quedan reutilizables en `sw_base.py` para el resto de las piezas.

### Supuesto marcado explícitamente, pendiente de tu confirmación
El agujero tipo D del piñón (4.15mm, para el eje del motor) usa una proporción típica para el rebaje plano porque esa medida puntual no estaba especificada. Es un solo parámetro (`FLAT_PROPORCION` en `pieza_dir_03_pinon.py`) — si no coincide con el eje real del motor, se ajusta y se vuelve a correr en segundos.

## Las 10 piezas que faltan: bloqueadas por datos que solo Santiago tiene, no por falta de trabajo

No se modelaron porque hacerlo habría significado inventar medidas o decisiones que son explícitamente suyas (el docente exige que las justifique él) — exactamente lo que se pidió que nunca se haga en este proyecto. Lista exacta de lo que falta por pieza:

| Pieza | Qué falta |
|---|---|
| DIR-05 Guía de cremallera | Sin geometría definida en ningún documento |
| DIR-06 Buje de pivote | Sin geometría definida, pieza opcional |
| EST-01 Chasis | Depende de que el resto del ensamble esté cerrado primero (se modela último a propósito) |
| EST-02 Deck de electrónica | Depende de confirmar las medidas de Tang Nano/L298N (ver abajo) |
| EST-03 Soporte eje trasero | Depende de la decisión de tracción (ver abajo) |
| Engranajes z12/z24 | Depende de la decisión de tracción |
| Soporte AS5600 | Sensor/imán sin confirmar si ya se consiguió — cero datos |
| Soporte sensor de distancia | VL53L0X pendiente de compra — cero datos |
| Soporte de batería | Modelo de batería sin confirmar — cero datos |
| Eje trasero / diferencial | Sin ninguna decisión tomada todavía (ni diferencial mecánico vs. eje rígido) |

### Lo mínimo que destraba la mayoría de lo anterior
1. **Confirmar si las medidas de motor/L298N/Tang Nano/buzzer son de calibrador real sobre tus piezas, o valores típicos de catálogo** — ya se usaron (marcadas SUPUESTO en cada script) para destrabar DIR-04/TRA-01/MON-01, pero confirmarlo evita tener que reimprimir si no coinciden. Con esto se termina de cerrar EST-02.
2. **Decisión de tracción** (engranajes z12/z24 vs. motor directo): es tuya, no mía — desbloquea EST-03 y los engranajes (TRA-01, el soporte del motor, ya no depende de esto, se hizo esta noche).
3. **AS5600, sensor de distancia y batería:** no hay ninguna medida, ni siquiera típica, de estos tres — son compras pendientes. No hay nada que yo pueda derivar ni asumir razonablemente acá.

## Estructura de esta carpeta

```
Renata_Entrega/
├── README.md                          (este archivo)
├── 01_Imagenes/
│   ├── piezas/                        (1 imagen real por pieza terminada)
│   └── ensamble/                      (vacío todavía — necesita las 16 piezas)
└── 02_Scripts_Python/
    ├── sw_base.py                     (librería común, con la corrección de AddToDB)
    ├── pieza_dir_02_cremallera.py
    ├── pieza_dir_03_pinon.py
    └── piezas/                        (.SLDPRT generados, salida de los scripts)
```

Para correr cualquier script: SolidWorks abierto, `cd 02_Scripts_Python`, `python nombre_del_script.py`.
