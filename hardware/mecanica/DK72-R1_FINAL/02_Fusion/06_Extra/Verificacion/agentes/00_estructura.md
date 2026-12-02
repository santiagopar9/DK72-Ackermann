# Estructura de agentes - DK72-R1 rev3 (verificacion antes de congelar el diseno)

Objetivo de Santiago: que todo el carro se mueva como debe al simularlo (SolidWorks) y al construirlo. Rev3 es la ultima revision.

| Rol | Quien | Que hace | Entrega | Escribe en el CAD? |
|---|---|---|---|---|
| Coordinador / corrector | Claude (sesion principal) | Reparte, recibe hallazgos, aplica correcciones en r1_params.py / r1_piezas.py / ensamble, regenera STEP, SLDASM, vistas y planos | CAD corregido + resumen | SI (unico) |
| Agente A - Fisica mecanica | subagente | EVALUA primero (cinematica Ackermann, traccion, estabilidad, rigidez, barrido de movimientos) y luego EXPLICA | informes/A_fisica_evaluacion.md | NO (solo lee y calcula) |
| Agente B - Materiales y logica | subagente | Verifica materiales/ajustes de cada pieza y la logica electronica/de control (niveles de voltaje, corrientes, I2C, PWM, realimentacion de la direccion) | informes/B_materiales_y_logica.md | NO |

Flujo: A y B trabajan en paralelo y de solo lectura -> entregan hallazgos ordenados por gravedad con la correccion exacta propuesta (archivo + parametro) -> el coordinador corrige -> A repite el barrido de movimientos sobre el CAD corregido -> se regenera todo.
Regla comun: nunca inventar datos; todo valor lleva rotulo RV (verificado), I (interpretacion), S (supuesto), D (desconocido). Espanol, sin emojis.
