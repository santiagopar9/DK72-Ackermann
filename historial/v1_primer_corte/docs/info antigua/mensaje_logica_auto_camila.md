# Mensaje para Camila — logica_auto.v

Hola, confirmado del lado de Santiago: la cita que te pasamos es textual, no es paráfrasis ni invención de la IA. Te mando el `CLAUDE.md` completo aparte para que tu Claude lo lea de la fuente directamente, en vez de depender de lo que te resumimos nosotros — así nos ahorramos esta vuelta la próxima vez que salga una duda de este tipo.

La sección exacta es **"MODO AUTOMÁTICO — FRENA Y GIRA SIMULTÁNEAMENTE"**:

> Ante obstáculo el carro reduce velocidad y gira para rodearlo. Genera ambas referencias, alimentando los dos lazos a la vez:
>
> ```
> v_ref     = v_max × saturar( (d_min - d_freno) / (d_lento - d_freno) )
> θ_ref     = k × (d_derecha - d_izquierda),  saturado a ±45°
> ```
>
> donde `d_min` es la menor de las dos lecturas VL53L0X.
>
> Prohibido el umbral binario en ambas: la respuesta debe ser proporcional a la distancia, coherente con la prohibición de control ON/OFF. No introduce lazos nuevos: entra al MUX como fuente de referencia doble.

Con esto confirmado de los dos lados: tu análisis técnico de `logica_auto.v` era correcto, y sí hace falta rediseñarlo — los umbrales fijos (`DISTANCIA_MINIMA_MM`, `DISTANCIA_CRITICA_MM`) y las constantes fijas (`VELOCIDAD_AVANCE`, `VELOCIDAD_GIRO`, `ANGULO_GIRO`) tienen que reemplazarse por las dos fórmulas de arriba, calculadas en cada ciclo a partir de `distancia_izq_mm`/`distancia_der_mm` en vez de una máquina de estados por umbrales.

Dos cosas que sí se salvan del diseño actual y no hace falta tocar:
- La restricción cinemática (reversa cuando ambos lados están críticamente cerca antes de girar) — esa parte ya resuelve algo que el `CLAUDE.md` dejaba como decisión pendiente, y la fórmula continua no la reemplaza, conviven.
- La interfaz del módulo hacia `modo_selector.v` (`angulo_auto`/`velocidad_auto` como setpoints con signo) — eso no cambia, solo cambia cómo se calculan esos dos valores.

**Pregunta para ustedes:** ¿lo reescribís vos con las fórmulas continuas, o preferís que Santiago te mande una versión de referencia ya armada en Verilog para que la revisen juntas? Cualquiera de las dos nos sirve — solo necesitamos saber quién lo hace para no duplicar el trabajo.
