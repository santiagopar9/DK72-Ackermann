# AGENTE A - Evaluación de física mecánica del DK72-R1 (rev3)

Fecha: 2026-11-05. Solo lectura sobre el CAD; todo lo que escribí está en `informes/` (scripts y salidas numéricas en `informes/scripts_fisica/`).
Rótulos: **RV** = medido en el CAD o calculado solo con parámetros del CAD · **I** = interpretación · **S** = supuesto (rango dado) · **D** = desconocido (fórmula y rango dados).
Convención de ángulos: ángulo = giro de la rueda **interior**; **+ = derecha, - = izquierda**. Unidades mm, grados, g, N. Sistema del carro: origen en el centro del eje trasero al piso, +X derecha, +Y frente, +Z arriba. Para SolidWorks (`ensamble_r1_cq --sw`): `(X_sw, Y_sw, Z_sw) = (-x, z, y)`.

---

## 0. Resumen ejecutivo y semáforo

**Semáforo: ROJO. No congelar todavía.** Con la corrección C1 (3 parámetros de `r1_params.py`, ya validada en una copia) pasa a AMARILLO; queda AMARILLO hasta decidir A1 (eje trasero rígido).

1. **El diseño no tiene margen en el giro máximo (CRÍTICO C1).** El punto de diseño (rueda interior 40°, carrera 7.584 mm) está a 0.012 mm de que la cabeza del perno del brazo toque la placa superior (40.28°), a 0.081 mm de que la biela toque el separador (42.59°) y a 0.103 mm del punto muerto del mecanismo (44.79°, el lazo ya no cierra). El juego del engrane (0.1 mm) es mayor que todo ese margen. `CARRERA_MAX = 8.0` mm es inalcanzable (el punto muerto está en 7.687 mm).
2. La causa es geométrica: brazo `ARM_ALFA = 30°`. Con `ARM_R = 18`, `ARM_ALFA = 25°`, `CARRERA_MAX = 8.1` (validado en copia: 0 interferencias de -40 a +40, punto muerto a 50.8°, primer contacto del CAD a 42.98°, palanca de la biela x1.9, error Ackermann 2.98° -> 0.05° a 40°).
3. **Eje trasero rígido sin diferencial (ALTO A1):** a 40° las dos ruedas traseras tendrían que recorrer radios de 236 y 440 mm (relación 1.86:1) con el mismo giro; el arrastre resultante consume ~71 % de la capacidad de giro de las ruedas delanteras (S): el carro subvira.
4. **Las herramientas del CAD no soportan giro a la izquierda ni mueven las ruedas (ALTO A2, A3):** `ensamble_r1.colocaciones(angulo<0)` no mueve nada y `aplicar_angulo` (macro de SolidWorks) solo mueve 6 de las 36 instancias que deben moverse (las ruedas delanteras se quedan atrás).
5. Todo lo demás verifica bien: 0 interferencias (umbral 0.05 mm³, más estricto que el 0.5 del verificador) en la línea base, en 17 posiciones de dirección, en el barrido del radar ±90°, en el giro propio de eje/ruedas/engranes (24 fases) y en el engrane piñón-cremallera de -12 a +12 mm; las piezas fijas no se mueven en ningún ángulo; resistencia de materiales con factores de seguridad > 10 en todo salvo la biela (compresión fuera del plano, ver M1). Faltan datos del motor [D]: tensión, par, corriente (sin ellos no se puede predecir aceleración ni pendiente, solo dar fórmula y rango).

---

## 1. HALLAZGOS

### CRÍTICO

#### C1. Giro máximo sin margen: tres límites duros dentro de 0.1 mm de carrera, y el mecanismo cae en punto muerto

**Qué ocurre.** A 40° (carrera de cremallera 7.584 mm) la palanca de la biela de la rueda interior es 2.38 mm (a 0° son 17.32 mm): la fuerza en la biela se multiplica x7.3 y el ángulo de transmisión cae a 6.8°. Más allá de 40° aparecen, en este orden:

| Límite | Ángulo interior | Carrera s (mm) | Margen sobre el diseño (40°, 7.584 mm) |
|---|---|---|---|
| Diseño (ANG_MAX) | 40.00° | 7.584 | - |
| Cabeza del perno M3 del brazo derecho contra el borde y=193 de `placa_dir_sup` | 40.28° | 7.596 | **0.012 mm** (0.28°) |
| Biela derecha contra el separador `sep25_1_194` | 42.59° | 7.665 | 0.081 mm |
| Punto muerto (brazo y biela alineados; el lazo deja de cerrar, se traba) | 44.79° | 7.687 | **0.103 mm** (4.8°) |
| `CARRERA_MAX` declarada en `r1_params.py` | - | 8.000 | inalcanzable |

La sensibilidad a 40° es 24.2 grados de rueda por mm de cremallera (a 0° son 3.3). El juego de dientes piñón-cremallera es 0.1 mm (holgura del perfil), es decir 2.4° de rueda a 40°, más que todo el margen. El motor de dirección no tiene tope, ni realimentación en el CAD, ni paro mecánico antes del punto muerto. En SolidWorks (movimiento con ruedas a 40° y el piñón accionado por un motor) esto se verá como contacto/penetración a 40.3° o como mate que no se resuelve a 44.8°.

**Evidencia.**
- `python -I s1b_toggle.py` -> punto muerto s = 7.6867 mm, interior 44.79°; comprobación algebraica independiente: `s = sqrt((BIELA_L+ARM_R)^2 - (ARM_R cos ARM_ALFA)^2) - (X_PIV - E_RACK) = sqrt(66^2 - 17.32^2) - 56 = 7.6867 mm` (coinciden a 4 decimales). Palanca interior: 17.32 (0°), 7.12 (30°), 4.80 (35°), 2.38 (40°) mm.
- `python -I s4b_limite_fino.py` (biseccion con interseccion booleana, umbral 0.0005 mm³): primer contacto `perno_ARMD x placa_dir_sup` en 40.282° (s = 7.5958 mm); `biela_der x sep25_1_194` en 42.592° (s = 7.6650 mm).
- `python -I s4_barrido.py limites`: confirma contactos en 40.5, 41, 42, 43, 44, 44.7° (el perno penetra 9.9 mm³ a 44.7°).
- Holgura a 40° (s4_barrido_claros_salida.txt): `perno_ARMD`-`placa_dir_sup` 0.09 mm. Holgura piñón-cremallera 0.047 mm por flanco.
- Rótulo: **RV** (medido en el CAD; la masa y los μ no intervienen).

**Corrección propuesta** (archivo `/home/claude/cad_r3/r1_params.py`; todo lo demás se deriva solo):

| Línea | Parámetro | Actual | Nuevo |
|---|---|---|---|
| 139 | `ARM_R` | `20.0` | `18.0` |
| 140 | `ARM_ALFA` | `math.radians(30.0)` | `math.radians(25.0)` |
| 147 | `CARRERA_MAX` | `8.0` | `8.1` (el punto muerto queda en 8.36 mm; no subir de 8.2) |

Derivados automáticos: `BIELA_L` 46.00 -> 48.39; `Y_RACK_CENTRO` 179.68 -> 180.69 (cremallera, piñón, motor y soporte de dirección se adelantan 1.0 mm; ya sin riesgo con la caja azul: la holgura del motor de dirección sube de 0.68 a 1.69 mm). Actualizar además los textos de notas: `r1_piezas.py` línea 192 ("Carrera nominal ±7.3 mm (35 grados), máxima ±7.6 mm (40 grados)") -> "±7.4 mm (35°), ±7.9 mm (40°)"; línea 207-208 ("35 grados interiores = 52 grados de giro del piñon") -> 53°.

Resultado validado en copia (`.../scratchpad/cad_fix1`, solo esos 3 cambios; scripts con `CAD_DIR=<copia>`):

| Magnitud | Actual | Con la corrección |
|---|---|---|
| Carrera a 40° | 7.584 mm | 7.917 mm (piñón 56.7°) |
| Punto muerto | 7.687 mm / 44.79° | 8.358 mm / 50.78° |
| Primer contacto del CAD | 40.28° | 42.98° (s = 8.125 mm) |
| Palanca interior a 40° | 2.38 mm | 4.55 mm |
| Error Ackermann a 40° / máximo 0..40° | -2.98° / 2.98° | +0.05° / 1.30° |
| Interferencias base y barrido -40..+40 | 0 | 0 |
| Distancia mínima piñón-cremallera (-12..+12 mm) | 0.0463 mm | 0.0463 mm |
| Carrera máxima por dentado (piñón aún engrana) | ±11.62 mm | ±11.62 mm (margen 3.7 mm) |

La opción con `ARM_R = 20`, `ARM_ALFA = 25°` (copia `cad_alfa25`) NO sirve: choca (perno de cremallera contra `placa_dir_inf` y arandela contra la guía a ±40°) y la caja azul interfiere con el motor de dirección (4.2 mm³). La búsqueda con las restricciones reales del CAD (`s1c_busqueda_restringida.py`) dio 28 combinaciones válidas; la elegida (18 / 25° / E_RACK 30) equilibra margen, error de Ackermann y mínimo cambio.
**Plan B** (si no se quiere tocar la geometría): bajar `ANG_MAX` a 35° con límite de software en s = 7.30 mm; deja 5.3° de margen al primer contacto y 3° al punto muerto, palanca 4.8 mm. Y en cualquier caso: **limitar el recorrido por control (no por colisión)** a ±7.95 mm de cremallera con la corrección (40° + 0.03 mm) y no usar el punto muerto como tope.

---

### ALTO

#### A1. Eje trasero rígido, sin diferencial

**Qué ocurre.** Las dos ruedas traseras van clavadas al mismo eje (plano D + prisionero M3x5 en cada buje; ver `ensamble_r1.py` líneas 105-115 y `R1-10B`). En una curva la rueda interior debería recorrer menos que la exterior. Con el centro de giro sobre la recta del eje trasero (x0 = 338.5 mm a 40°, el que minimiza la deriva de las ruedas delanteras: ±2.04°), los radios de las ruedas traseras son 236.5 (interior) y 440.5 mm (exterior): relación 1.86:1, desajuste de velocidad ±30 % a 40° (±27 % a 35°, ±16 % a 20°). Como el eje las obliga a girar igual, una arrastra (fuerza hacia adelante) y la otra frena. Si las dos saturan su fricción (μ = 0.6 [S]) el momento que se opone al giro es 2·μ·N·(vía/2) = 0.575 N·m, frente a 0.811 N·m que pueden dar las dos ruedas delanteras (μ·N_del·L): **~71 %** de la capacidad de giro (S). El carro subvira (radio real > 338 mm) y las llantas rayan el piso.

**Evidencia.** `s2_traccion.py` sección 4 (usa las intersecciones de ejes del CAD; el ±39 % que imprime es cota superior, con el centro real son los ±30 % de arriba, ver `s1d_radio_giro.py`); N por rueda trasera 4.70 N (reparto 57.8 %). Rótulo: geometría **RV**; μ y saturación **S** (rango 0.4-1.0: la conclusión no cambia, el cociente va de 47 % a 118 % de la capacidad delantera).

**Corrección propuesta (elegir una).**
- **Opción 1 (recomendada): rueda trasera izquierda libre.** `R1-10B_buje_exterior_trasero_Al` izquierdo: sustituir el agujero D por agujero redondo Ø8.15 con casquillo de bronce/PTFE (o un 608ZZ en el cubo), quitar `prisionero_buje_tras_izq` en `ensamble_r1.py` línea 115 (solo para `lado == "izq"`), añadir un collarín/anillo de retención axial en la punta del eje. Se pierde la mitad de la tracción (una sola rueda motriz: N = 4.70 N, F_max = μ·4.70 N = 2.8 N a μ = 0.6, sigue alcanzando para 0.33-0.81 N de rodadura). La simulación en SW mostrará el giro correcto.
- **Opción 2:** dejar el eje rígido y aceptar subviraje; reducir μ de llantas (TPU duro) y no pedirle al carro radios < 450 mm. Dejar documentado.

#### A2. `ensamble_r1.py` y `r1_params.py` no soportan giro a la izquierda (falla silenciosa)

**Qué ocurre.** `ensamble_r1.colocaciones(angulo<0)` devuelve exactamente la posición de 0° (0 de 238 instancias cambian). Causas: `carrera_para_interior` solo busca s en [-40, 0] (con un ángulo negativo `di > di_deg` siempre es verdadero y converge a 0), y `_resolver` busca la raíz en [-0.2, 1.2] rad: en un giro a la izquierda las guiñadas son negativas y pasan de -0.2 rad (-11.5°), por lo que `_resolver(+5.0)` devuelve (68.755, 68.755) (el borde del intervalo) en vez de (-15.4, -19.5).

**Evidencia.** `python -I s6_giro_izquierda_ensamble.py`: `colocaciones(-5/-20/-40)`: 0 piezas cambian; `carrera_para_interior(-20) = 0.0000`; `colocaciones(+20)`: 36 piezas cambian. Rótulo: **RV**.

**Corrección propuesta.** Reemplazar `_aplicar_giro_direccion` por la versión con signo `giro_signed` de `informes/scripts_fisica/common.py` (ya validada: reproduce el giro a la derecha con error 0.00e+00 en 6 ángulos; a la izquierda cierra el lazo con 0.0000 mm de desajuste de pasadores y 0 interferencias de -5 a -40). Es una copia de la función original con `s_sig = -s` (derecha) o `+s` (izquierda) y el par (derecha, izquierda) por simetría especular: `d_der, d_izq = -d_o, -d_i`. Alternativa mínima en `r1_params._resolver`: bracket `(-0.2, 1.2)` para s <= 0 y `(-1.2, 0.2)` para s > 0, y hacer que `carrera_para_interior` acepte signo.

#### A3. La macro de SolidWorks `aplicar_angulo` solo mueve 6 de las 36 instancias que cambian con la dirección

**Qué ocurre.** `ensamble_r1.aplicar_angulo` (línea 370) mueve una instancia solo si su nombre contiene `cremallera`, `pinon_dir`, `biela`, `mangueta`, `semieje` o `rueda_del`. Los nombres actuales son `dd_rueda`, `dd_llanta`, `dd_buje_*`, `dd_tornillo_buje_*`, `dd_prisionero` (y `di_*`), `eje_motor_dir`, `prisionero_pinon`, `perno_/arandela_/tuerca_{RACKD,ARMD,RACKI,ARMI}`. Resultado: al aplicar 35° giran las manguetas, la cremallera, el piñón y las bielas, pero **las ruedas delanteras, bujes, llantas y tornillos de pasadores se quedan donde estaban** (30 instancias).

**Evidencia.** `s6_giro_izquierda_ensamble.py`: "instancias que cambian = 36; las que el filtro mueve = 6; NO movidas = 30" (lista en `s6_giro_izquierda_ensamble_salida.txt`). Rótulo: **RV**. No afecta si Santiago arma la simulación con relaciones de posición (sección 3), solo a los poses generados por macro.

**Corrección propuesta.** En `ensamble_r1.py` línea 374 reemplazar el filtro por "mueve toda instancia cuya transformación difiere de la de 0°":
`if nombre in comps and nombre in CAMBIAN` con `CAMBIAN = {n for (_, n, R, t, o) in colocaciones(angulo) if (R, t) != tupla de colocaciones(0.0) de ese nombre}`; o por prefijos: `nombre.startswith(("dd_", "di_", "cremallera", "pinon_dir", "eje_motor_dir", "prisionero_pinon", "biela"))` o `nombre.endswith(("_RACKD", "_ARMD", "_RACKI", "_ARMI"))`.

---

### MEDIO

#### M1. Biela de 8 x 3 mm: pandeo fuera del plano al volver de tope

**Qué ocurre.** Al girar hacia el tope la biela interior trabaja a tracción; al **regresar** al centro empuja (compresión) con F = T_arrastre / palanca. El par de arrastre de la huella con 16 mm de scrub (positivo, caster 0) es μ·N·SCRUB = 0.022-0.055 N·m por rueda (μ = 0.4-1.0, N = 3.43 N). A 40°, con palanca 2.38 mm: F = 9.2-23.0 N. Euler fuera del plano (espesor 3 mm, L = 46 mm): P_cr = **17.6 N** articulada, 36 N con K = 0.7 [S]. Para μ >= ~0.77 la biela pandea (o queda marginal) justo en la zona del punto muerto. Dentro del plano P_cr = 125 kN (no limita). Tracción: A_neta 14.4 mm² soporta 3.6 kN [S, acero 250 MPa].

**Evidencia.** `s2_traccion.py` secciones 5 y 6f. Rótulo: palancas **RV**; μ, K, σ_y **S**.

**Corrección.** C1 reduce el problema solo: con la palanca 4.55 mm la fuerza a 40° queda en 4.8-12.1 N (< 17.6 N en todo el rango de μ). Si además se quiere holgura, cambiar la biela a 8 x 4 mm (`Z_BIELA1 - Z_BIELA0` de 3 a 4; P_cr x2.4 = 41.8 N) o añadir una nervadura. Comprobar con `s2_traccion.py` sección 6f.

#### M2. Error de Ackermann (resuelto por C1)

**Qué ocurre.** Con la geometría actual la rueda exterior gira de menos a ángulos altos: error = exterior medido - ideal (cot(ext) - cot(int) = K_PIV/L, K_PIV = 172 mm entre pivotes) = +0.06, +0.19, +0.29, +0.25, -0.01, -0.58, -1.55, **-2.98°** para interior 5, 10, 15, 20, 25, 30, 35, 40°. El punto de intersección de los ejes de las ruedas delanteras cae 51 mm delante del eje trasero a 40° (y 34 mm a 35°); con el mejor centro de giro sobre el eje trasero (x0 = 338.5 mm) las ruedas delanteras quedan con deriva ±2.04° a 40° (±1.04° a 35°).
(Con VIA = 204 en vez de K_PIV el error sería -1.32° a 40°; K_PIV es el correcto porque los ejes de las ruedas pasan por los pivotes, no por los centros de contacto: se muestran ambos en `s1_cinematica_salida.txt`.)

**Evidencia.** `s1_cinematica.py` sección 3 (ángulos medidos de las transformaciones de manguetas y ruedas; coinciden con la fórmula `_resolver` al 0.001°). Rótulo: **RV**. Efecto práctico bajo (a 0.44 m/s la aceleración lateral es < 0.1 g) pero es el desgaste de llantas y la deriva que ve SW con fricción.
**Corrección.** C1 (error a 40° -> +0.05°, máximo 1.30°).

#### M3. Torque del motor de dirección y de tracción: datos [D] sin los que no se cierra la simulación

**Qué ocurre.** Ni `r1_params.py` ni la tabla traen tensión, par de arranque, corriente de bloqueo ni rpm reales de los JGA25-130 y JGA25-60 (solo el "130" y el "60" del nombre, que interpreto como rpm nominales a la tensión del vendedor [I]). Lo que sí se puede decir:
- Dirección parada, μ 0.4-1.0 [S]: par en el piñón a 40° con la geometría actual 0.8-2.1 kg·cm (fuerza en cremallera 10-25 N); con C1 aproximadamente 0.5-1.2 kg·cm. Tracción de 16T/16T: el motor de dirección pide ese par solo en el extremo; en el centro es ~1/7.
- Tracción: relación 1:1; velocidad v = 2π·n/60·0.032 m = 0.436 m/s a 130 rpm (1.57 km/h); F en el piso = 0.95·T/r (r = 32 mm): 3 kg·cm -> 8.7 N; 5 kg·cm -> 14.6 N [D]; resistencia de rodadura 0.33-0.81 N (Crr 0.02-0.05 [S]).
- Límite de adherencia del eje trasero (57.8 % del peso, μ = 0.4-1.0 [S]): F_max 3.8-9.4 N; aceleración máxima 2.5-7.2 m/s²; pendiente máxima 14-36°; vuelco hacia atrás a 62.9° (no limita).
**Dato que más cambia el resultado:** el par de bloqueo y la tensión de alimentación (ver sección 4).
**Corrección.** No hay corrección de CAD: pedir al vendedor la hoja de datos (o medir con el multímetro la corriente de bloqueo con la tensión real) y escribirla en `r1_params.py` como `MOT_TR_PAR_KGCM`, `MOT_TR_V`, `MOT_DIR_PAR_KGCM` para que la simulación use el motor real.

---

### BAJO

- **B1. Engranes de 16T con ángulo de presión 20°** (mínimo teórico sin socavado: 17T): socavado leve en la raíz; sin consecuencia de resistencia (Lewis: piñón de dirección admite 222 N = 18 kg·cm; engranes de tracción 333-533 N = 41-65 kg·cm). Si se fabrican por mecanizado, usar corrección de perfil +0.2 m. Relación de contacto: piñón-cremallera 1.74, tracción 1.50 (ambas > 1.2) [RV, fórmula].
- **B2. Holgura radial de los pivotes:** `dd_mangueta`/`di_mangueta` frente a `pivote_perno_*` 0.050 mm (taladro Ø4.1 sobre vástago Ø4): el giro es posible pero estrecho; si el perno M4x35 comercial tiene rosca en el tramo que atraviesa la mangueta (rosca ~14 mm de 35), usar vástago liso o casquillos de bronce. Rótulo: RV (CAD) / S (tolerancia real).
- **B3. `centro_de_masa_R1.txt` desactualizado 0.4 mm en x:** da x = 4.5, y = 82.9, z = 42.6; recalculado con el HC-06 reubicado (-47, 74.5): x = 4.10, y = 83.12, z = 42.56, masa 1656.8 g. La diferencia se explica al 100 % por el HC-06 (con su posición antigua el recálculo da 4.49 / 82.85 / 42.56). Efecto: la rueda derecha lleva +4 % más carga. Regenerar con `python tabla_piezas.py` usando `ensamble_r1_cq` (no el `E.colocaciones` directo).
- **B4. Masas [D] de baterías:** Samsung 200 g (la nota de la tabla dice que podría pesar 34 o 60 g) y caja azul 150 g. Con Samsung a 0.3x y azul a 0.5x: masa 1442 g, CG z 43.2 mm, reparto trasero 57.5 % (cambio de < 0.4 puntos). No cambia ninguna conclusión; pesar de todos modos.
- **B5. Altura libre real = 18.5 mm, no 18 + 3:** el punto más bajo del chasis es la punta de los dientes del `engrane_eje` (z = 18.51), luego la chumacera (19.0) y la bandeja (21.0). Las cabezas de los tornillos del buje trasero (z = 9.55) están dentro de la rueda, no cuentan. Rótulo: RV.
- **B6. Servo:** el único servo del CAD es el SG90 del radar (`servo_radar`); la dirección usa motor DC + piñón + cremallera + bielas, como exige la regla. Pendiente la confirmación escrita del profesor (no es de física).
- **B7. Rodamiento 6809-2RS como rueda trasera/delantera:** carga vertical 4.70 N (trasera) / 3.43 N (delantera) frente a C ~ 4 kN [D, catálogo]: sobrado. Lo único a vigilar es el empuje lateral: Fy·r = 90 N·mm sobre un aro de 7 mm de ancho -> inclinación 0.2-0.5° con holgura interna de 10-25 µm [D]: efecto de caída (camber) elástico, bajo.
- **B8. La dirección no se autocentra:** caster 0 (pivote en y = L) y scrub positivo de 16 mm -> no hay momento restaurador; el 0° solo se sabe por conteo/sensor (es tema del Agente B; aquí solo se deja constancia física).

---

## 2. Tabla de movimientos verificados

Método: colocaciones reales de `ensamble_r1` (+ `common.giro_signed` para la izquierda), intersección booleana CadQuery/OCP, umbral 0.05 mm³ (el `verificar_cq.py` usa 0.5). Se prueban los pares (móvil, otro) cuya transformación relativa cambió respecto a 0°; los demás quedan cubiertos por la línea base. Línea base a 0°: 238 componentes, **0 pares** con interferencia.

| # | Movimiento | GDL / eje | Rango probado | Resultado | Interferencias |
|---|---|---|---|---|---|
| 1 | Cremallera | traslación X | -7.584 .. +7.584 mm (±40°), 17 posiciones | rack dx = ∓s; nunca sale de su zona dentada (±11.62 mm disponibles) | 0 |
| 2 | Piñón + eje del motor de dirección + prisionero | rotación sobre Y (0, y, 53) | ±54.32° (= s/8 mm exacto: 0.13963 mm por grado) | mm de cremallera por grado de piñón constante = 0.1396 en todos los ángulos | 0 |
| 3 | Engrane piñón-cremallera (fase) | - | s = -12 .. +12 mm paso 0.25 | volumen de intersección 0.0000 mm³ en los 97 puntos; separación mínima 0.0463 mm por flanco (= 0.1·cos20/2 = 0.047, fórmula y CAD concuerdan) | 0 |
| 4 | 4 bielas/pasadores (lazo de 4 barras) | rotación Z en 4 pasadores | ±40°, 10 ángulos | largo de biela 46.000 en todos; desajuste extremo-agujero 0.0000 mm (rack y brazo, ambos lados) | 0 |
| 5 | Manguetas + todo su grupo `dd_*`/`di_*` | rotación Z en pivotes (±86, 197) | derecha -22.86 .. +40.00°, izquierda -40.00 .. +22.86° | signo correcto: +20 -> ambas ruedas horarias (der 20.00, izq 15.69), cremallera hacia -X; -20 -> ambas antihorarias, cremallera hacia +X; 0° exactamente recto (guiñada -0.000000) | 0 (holgura mín. llanta-bandeja 4.15 mm a ±40°) |
| 6 | Ruedas delanteras (giro propio) | rotación sobre su espigón | libre (aro exterior del 6809) | sólidos axisimétricos: no cambian las interferencias al girar | 0 |
| 7 | Eje trasero + engrane de eje + bujes + 2 ruedas + tornillos | rotación sobre X (0, 0, 32) | 0 .. 345° paso 15 | 19 piezas giran juntas sin tocar nada | 0 |
| 8 | Eje del motor de tracción + engrane de motor + prisionero | rotación sobre X (x, 20.785, 44) | 0 .. 345° paso 15 en sentido contrario al eje | sin contacto con eje/engrane de eje/placas en las 24 fases | 0 |
| 9 | Engranes de tracción 16T m1.5 | fase 0..22.5° (un paso) | 31 fases, sentidos opuestos | volumen 0.0000 mm³; separación mínima 0.0945 mm (0.2·cos20/2: fórmula y CAD concuerdan); distancia entre centros 24.000 = d primitivo; con el mismo sentido interfieren 28.8 mm³ (el modelo solo engrana con sentidos opuestos) | 0 |
| 10 | Radar SG90 (bocina + soporte + HC-SR04 + 2 tornillos) | rotación Z en (0, 209) | -90 .. +90 paso 15 con dirección en 0°; ±90 y 0 con dirección en ±40° | 5 piezas giran, 233 fijas no se mueven; holgura mínima 0.05 mm bocina-servo (de diseño) y 1.02 mm soporte-servo | 0 |
| 11 | Piezas fijas | - | en los 17 ángulos de dirección y 18 posiciones de radar | **ninguna pieza fija cambia de posición** (36 cambian con la dirección: las del grupo esperado; 5 con el radar) | - |
| 12 | Giro a izquierda en el CAD | - | -5 .. -40 | solo con `common.giro_signed` (ver A2); con `ensamble_r1` original: 0 piezas se mueven | 0 con la versión con signo |

Archivos: `s4_barrido_dir_salida.txt`, `s4_barrido_claros_salida.txt`, `s4_barrido_mov_salida.txt`, `s4_barrido_giro_salida.txt`, `s4_barrido_limites_salida.txt`, `s4b_limite_fino_salida.txt`.

---

## 3. Lista de relaciones de posición para SolidWorks

Sugerencia de estructura: un subensamblaje fijo **CHASIS** (todas las piezas estáticas: bandeja, deck, placas, chumaceras, rodamientos 608, separadores, placa inferior/superior de dirección, soporte del motor, guía, cunas/abrazaderas, motores (cuerpos), baterías, electrónica, soporte del servo, servo, VL53, pernos y casquillos de pivote) y subensamblajes rígidos que se mueven. Todas las coordenadas están en el sistema del carro [RV de `r1_params`/`s5_varios.py`]; en SolidWorks (con `--sw`) conviértalas con `(x, y, z) -> (-x, z, y)`. Los valores con la corrección C1 están entre paréntesis.

| # | Movimiento | Relaciones (entre qué) | Valores |
|---|---|---|---|
| 0 | Piso y gravedad | Plano `piso` en z = 0 (SW: plano Planta). Contacto llanta-piso con fricción, gravedad -Z (SW: -Y) | μ = 0.6-0.8 [S]. Las 4 llantas tocan z = 0 |
| 1 | **Tren trasero (eje)**: eje_trasero + engrane_eje + prisionero_engrane_eje + buje_int/ext_tras_(der,izq) + rueda_tras + llanta_tras + tornillo/prisionero_buje | Dentro del grupo: **Fijas/rígidas** (concéntrica con el eje + coincidente de cara + paralela del plano D). Con el chasis: **Concéntrica** eje (Ø8) con el agujero de `rodamiento_608_der` y de `rodamiento_608_izq`; sin coincidente axial (el eje flota ±1.0 mm entre buje y chumacera) | Eje: recta por (0, 0, 32) dirección X. Apoyos en x = ±90.5. Ruedas en x = ±102 |
| 2 | **Rodamientos 608 fijos al chasis** | Concéntrica + coincidente de cara entre `rodamiento_608_*` y `chumacera_*` | Asiento Ø22; x = ±87..±94 |
| 3 | **Motor de tracción: eje de salida**: eje_motor_tr + engrane_motor + prisionero_engrane_motor (rígidos) | Concéntrica `eje_motor_tr` con el hombro Ø7 (o el cilindro Ø25) de `motor_traccion`; coincidente cara del eje con la cara del hombro | Eje por (x, 20.785, 44) dirección X, 30° sobre la línea eje-frente. Punta del eje en x = 81.5 |
| 4 | **Engranes de tracción** | Relación mecánica **Engranaje (Gear)** entre `engrane_eje` y `engrane_motor` (Reverse activado). Razón a teclear a mano: 16 : 16 (diámetros primitivos 24 : 24). Distancia entre centros 24.000. Motor: movimiento > Motor giratorio sobre `eje_motor_tr` | 130 rpm nominal [I/D]; sentidos opuestos (si se pone el mismo sentido interfieren 28.8 mm³) |
| 5 | **Piñón de dirección**: pinon_dir + eje_motor_dir + prisionero_pinon (rígidos) | Concéntrica `eje_motor_dir` con el hombro Ø7/cuerpo Ø25 de `motor_direccion`; coincidente con la cara del hombro; pinon_dir sobre su eje: concéntrica + coincidente + paralela del plano D | Eje por (0, y, 53) dirección Y. Cara del piñón y = 178.68 .. 183.68 (con C1 +1.0 mm). Motor giratorio sobre `eje_motor_dir` |
| 6 | **Cremallera (traslación X)** | **Piñón-cremallera** (Mecánica): cremallera = una arista recta paralela a X de la barra, piñón = arista circular del piñón. Diámetro primitivo del piñón 16 mm (**carrera por vuelta = 50.265 mm**). Guía: **Distancia 0.3** entre cara inferior de la cremallera (z = 36.75) y cara superior de `guia_cremallera`; **Distancia 0.5** entre cara trasera de la cremallera (y = 175.68) y `soporte_motor_dir`. Sin fijar la posición x | Rango ±7.584 mm (±7.917 con C1); piñón ±54.32° (±56.70°). Posición inicial: diente de la cremallera centrado en x = 0 (así queda el CAD a 0°). Zona dentada ±17.28 mm; contacto activo ±5.66 mm alrededor de x = 0 |
| 7 | **Bielas (4 articulaciones)** | Cada biela: **Concéntrica** agujero Ø3.2 del extremo con el agujero de la cremallera (x = ±30) y **Concéntrica** del otro extremo con el agujero del brazo de la mangueta; **Coincidente** de la cara inferior con el plano z = 53 (cara de la cremallera / brazo) en un solo extremo. No repetir el coincidente en el segundo extremo (sobredefine el lazo plano) | Largo 46.000 (con C1: 48.39). Pasadores de cremallera (±30, 179.68); de brazo (±76.00, 179.68) a 0° (con C1: (±77.53, 178.83) y (±30, 180.69)) |
| 8 | **Manguetas (pivote)**: dd_mangueta/di_mangueta + dd_*/di_* de buje, tornillos y prisionero (rígidos) | **Concéntrica** de la mangueta (Ø4.1) con `pivote_perno_*` (Ø4); **Coincidente** de la cara inferior de la mangueta (z = 35) con la cara superior de `casquillo_abajo_*`. El giro lo define el lazo; opcional **Límite de ángulo** mayor que el rango del mecanismo para no sobredefinir | Pivote: eje vertical por (±86, 197). Guiñada (horaria +): derecha -22.86° .. +40.00° (con C1 -25.89 .. +40.00); izquierda -40.00 .. +22.86 (-40.00 .. +25.89) |
| 9 | **Rueda delantera (giro propio)**: dd_rueda + dd_llanta (rígidas entre sí) | **Concéntrica** del agujero Ø45 de `dd_rueda` con el anillo Ø44.9 de `dd_buje_int`; **Coincidente** de la cara de la rueda (x = 98.5) con la cara de la placa del buje. Sin otra restricción | Eje por el pivote, z = 32, dirección X girada la guiñada; llanta Ø64 x 7 |
| 10 | **Radar**: rad_bocina + rad_soporte + rad_hc_sr04 + 2 tornillos (rígidos) | **Concéntrica** del agujero de la bocina con el estriado del `servo_radar` (Ø4.8); **Distancia 0.3** entre cara de la bocina (z = 88.1) y la tapa del servo; **Límite de ángulo** -90 .. +90 | Eje vertical por (0, 209). Positivo = antihorario visto desde arriba (el sensor gira de +Y hacia -X). Servo fijo al `soporte_servo` |
| 11 | **Motores del movimiento (estudio de movimiento)** | Motor giratorio en `eje_motor_dir` con ley de posición ±54.32° (±56.70°) suave (rampa) para recorrer -40 .. +40° de rueda interior; Motor giratorio en `eje_motor_tr` | Para ver la diferencia de ruedas traseras ver A1 |
| 12 | **Chasis** | Fijo: `bandeja_base` (origen), el resto con relaciones coincidentes o **Fijas** | - |

Notas para que la simulación funcione:
- El lazo de 4 barras (bielas + manguetas + cremallera + piñón) tiene **1 GDL** una vez fijado el piñón; si SW avisa de sobredefinición, es por los coincidentes repetidos de las bielas o por el límite de ángulo de las manguetas: quítelos.
- No simular más allá de ±40° con la geometría actual: a 40.3° hay contacto y a 44.8° el mate no se resuelve (C1).
- En el mate engranaje de los 16T: los dientes engranan en fase solo con la posición inicial del CAD (`FASE_ENG_MOTOR = 15°`); no gire una pieza a mano antes de crear el mate.
- Si el contacto llanta-piso con fricción se activa, el eje trasero rígido (A1) hará que las ruedas traseras patinen en curva: es el comportamiento físico real.

---

## 4. Datos de soporte (cálculos con su validación)

### 4.1 Cinemática de la dirección (tarea 1)

Medido en las transformaciones reales de `ensamble_r1.colocaciones` (RV; `s1_cinematica_salida.txt`):

| Interior | Exterior CAD | Ideal (K_PIV) | Error | Carrera (mm) | Piñón (°) | ICR_y delante del eje trasero (mm) |
|---|---|---|---|---|---|---|
| 5 | 4.709 | 4.647 | +0.062 | 1.462 | 10.47 | -45.2 |
| 10 | 8.878 | 8.688 | +0.190 | 2.812 | 20.14 | -38.4 |
| 15 | 12.538 | 12.251 | +0.287 | 4.032 | 28.88 | -28.0 |
| 20 | 15.693 | 15.440 | +0.253 | 5.104 | 36.55 | -14.9 |
| 25 | 18.328 | 18.335 | -0.007 | 6.010 | 43.04 | +0.3 |
| 30 | 20.420 | 21.000 | -0.579 | 6.734 | 48.23 | +16.7 |
| 35 | 21.941 | 23.487 | -1.546 | 7.263 | 52.02 | +33.9 |
| 40 | 22.862 | 25.841 | -2.979 | 7.584 | 54.32 | +51.2 |

- Relación piñón-cremallera: R primitivo 8 mm (m = 1, 16T) -> **0.13963 mm de cremallera por grado de piñón** (50.265 mm por vuelta). Medido: 0.1396 en todos los ángulos (la rotación del piñón en el CAD es exactamente s/8).
- Recorrido de cremallera: barra 76 mm; zona dentada 11 dientes x 3.1416 = 34.56 mm (±17.28); contacto activo ±5.66 mm -> **carrera máxima por dentado ±11.62 mm**; la que exige 40° es **±7.584 mm** (±54.32° de piñón); el punto muerto está en ±7.687 mm; no hay tope duro en el CAD.
- Coincidencia de pasadores medida: 0.0000 mm (peor caso) en 10 ángulos, ambos lados.
- Radio de giro mínimo: **338.5 mm** (centro del eje trasero, a 40°; el modelo de bicicleta de `r1_params` da 336.8 mm: validación cruzada), 378.5 mm a 35°. Círculo barrido: exterior 499.0 mm (`di_mangueta`), interior 221.5 mm (punta del eje), pasillo 277.5 mm, diámetro de giro (calle a calle) ~998 mm (`s1d_radio_giro.py`).
- Punto muerto y palanca: ver C1.

### 4.2 Tracción y dinámica (tarea 2)

Todo con masa 1656.8 g [S], CG (x 4.10, y 83.12, z 42.56 mm) [RV método / S masas], reparto estático 57.8 % trasero / 42.2 % delantero, N por rueda 4.70 N (trasera) y 3.43 N (delantera).
- Reducción 16T/16T = 1.000; distancia entre centros 24.000 mm = diámetro primitivo [RV]. Velocidad 0.168 / 0.268 / 0.335 / 0.436 m/s a 50 / 80 / 100 / 130 rpm (r = 32 mm).
- Fuerza en el piso: 3 kg·cm -> 8.7 N; 5 -> 14.6 N; 8 -> 23.3 N [D del par].
- Adherencia y pendiente para μ = 0.4 / 0.6 / 0.8 / 1.0 [S]: F_max 3.8 / 5.6 / 7.5 / 9.4 N; a_max 2.5 / 3.9 / 5.5 / 7.2 m/s² (con transferencia de carga h/L = 0.216); pendiente 14.2 / 21.7 / 29.2 / 36.4°.
- Curva: factor t/(2h) = 2.40 (vuelco a 2.40 g, derrape a μ g): **derrapa antes de volcar**; a 40° (R_cg 258 mm) v_vuelco 2.46 m/s, v_derrape 1.23-1.59 m/s frente a 0.44 m/s máxima -> a_lat < 0.08 g: sin riesgo.
- Validación del CG por dos caminos: tabla del proyecto (4.5 / 82.9 / 42.6) vs recálculo (4.10 / 83.12 / 42.56); la diferencia se debe al HC-06 reubicado (B3).

### 4.3 Resistencia (tarea 3)

| Elemento | Carga (del CAD) | Resultado | Rótulo |
|---|---|---|---|
| Eje trasero Ø8 (sección D ~40 mm³) | rueda 4.70 N en voladizo 11.5 mm: M = 54 N·mm -> 1.3 MPa; lateral μ = 0.6: 2.2 MPa; engrane con par T de 12 kg·cm: Ft 98 N, M 1259 N·mm -> 31 MPa, torsión 15 MPa, flecha 0.022 mm | factor de seguridad > 10; flecha irrelevante | RV cargas / S par |
| Rodamiento 608ZZ | < 0.15 kN máx. | SKF 608 C = 3.45 kN, C0 = 1.37 kN (de memoria, **confirmar con la hoja de datos**) [S]: P/C0 < 0.11 | S |
| Rodamiento 6809-2RS | 4.70 N | C y C0 del fabricante [D]; sobrado | D |
| Dientes (Lewis, Y = 0.296, σ_adm acero 150 MPa) | piñón dirección b = 5 | 222 N = 18.1 kg·cm; engrane motor 333 N = 40.7 kg·cm; engrane eje 533 N = 65.2 kg·cm | S |
| Diente de cremallera Al 6061 | raíz 2.48 mm, h 2.25 mm, σ_adm 95 MPa | 217 N | S |
| Hertz piñón-cremallera | 20 / 60 / 150 N | 164 / 284 / 450 MPa (admisible estático Al ~770 MPa) | S |
| Biela 8x3 | ver M1 | P_cr fuera del plano 17.6 N (K = 1) | RV/S |
| Espigón Ø5 de la mangueta (Al 6061) | 3.43 N a 6.5 mm | 1.8 MPa, x5 golpe 9.1 MPa, Cs = 10 | S |
| Guía de cremallera (PLA) | 20-150 N en el piñón | 0.02-0.17 MPa de aplastamiento | S |
| Bandeja PLA (viga con placa 3 mm + 2 costillas, apoyos y~19 y y~197) | todo el peso 16.3 N | flecha 0.29 mm, σ = 0.5 MPa; con x3 dinámico 0.86 mm / 1.5 MPa | S |
| Placa del servo/radar (PLA 4 mm) | 0.98 N (5 g) | trivial | S |

Conclusión: el único elemento marginal es la biela (M1); el resto tiene factores de seguridad muy superiores a 10.

---

## 5. Datos [D] que faltan y cuáles mueven más el resultado

| Dato | Rango plausible | Qué cambia |
|---|---|---|
| Par de bloqueo y tensión del JGA25-130 (tracción) | 1-8 kg·cm [D] | aceleración, pendiente, si el carro vence la rodadura con el eje trasero rígido (A1). **Es el que más cambia el resultado de la simulación** |
| Par de bloqueo del JGA25-60 (dirección) | > 2 kg·cm [D] | margen del piñón: la dirección necesita 0.5-2.1 kg·cm a 40°; si el motor es débil, no llega al tope |
| μ llanta-piso | 0.4-1.0 [S] | A1 (subviraje) y M1 (pandeo de biela) |
| Espesor y ancho del caucho de la llanta | 3 mm / 7 mm [D] | radio de rodadura (32 mm) y por tanto velocidad y altura del eje |
| Masa de baterías | 94-350 g [D] | CG y reparto: efecto < 0.4 puntos (B4) |
| Acero de bielas y pasadores | 250 MPa [S] | resistencia a tracción de la biela |
| C y C0 del 6809-2RS | 3-5 kN [D] | irrelevante con 5 N |

---

## 6. Reproducibilidad

Todos los scripts son de solo lectura sobre el CAD (`/home/claude/cad_r3`); se ejecutan con `python -I` desde `informes/scripts_fisica/`.

| Script | Qué hace | Salida |
|---|---|---|
| `common.py` | colocaciones con giro a derecha e izquierda (`giro_signed`), solidos CadQuery | - |
| `s1_cinematica.py` | cinemática medida en el CAD, signos, pasadores, palancas | `s1_cinematica_salida.txt` |
| `s1b_toggle.py` | punto muerto, error de Ackermann, deriva, búsqueda paramétrica | `s1b_toggle_salida*.txt` |
| `s1c_busqueda_restringida.py` | búsqueda con las restricciones del CAD | `s1c_busqueda_restringida_salida.txt` |
| `s1d_radio_giro.py` | radio de giro real y círculo barrido | `s1d_radio_giro_salida.txt` |
| `s2_traccion.py` / `s2b_cg_hc06.py` | masa, CG, tracción, estabilidad, resistencia | `s2_traccion_salida.txt` / `s2b_cg_hc06_salida.txt` |
| `s4_barrido.py [base dir claros radar mesh_dir mesh_tr giro_tras limites]` | barridos con interferencia booleana | `s4_barrido_*_salida.txt` |
| `s4b_limite_fino.py` | ángulo exacto del primer contacto | `s4b_limite_fino_salida*.txt` |
| `s5_varios.py` | holguras de ruedas, altura libre, ejes y puntos para SW | `s5_varios_salida.txt` |
| `s6_giro_izquierda_ensamble.py` | demostración de A2 y A3 | `s6_giro_izquierda_ensamble_salida.txt` |

Validar una corrección: copiar los `.py` del CAD a una carpeta, aplicar el cambio y correr `CAD_DIR=<carpeta> python -I s4_barrido.py base dir claros` y `CAD_DIR=<carpeta> python -I s4b_limite_fino.py`. Las copias que usé están en `/tmp/claude-0/-home-claude/f03bd2ef-aa36-5e17-9c30-c7c4cdbb911d/scratchpad/cad_fix1` (corrección C1 recomendada) y `.../cad_alfa25` (variante descartada). Salida de la corrección: `s4_barrido_fix1_salida.txt`, `s4_barrido_fix1_claros_salida.txt`, `s4b_limite_fino_salida_fix1.txt`.

Validaciones cruzadas hechas: (1) `giro_signed` vs `ensamble_r1` -> diferencia 0.00e+00; (2) ángulos de rueda de las transformaciones vs fórmula `_resolver` -> coinciden a 0.001°; (3) punto muerto con el solver numérico vs fórmula algebraica -> 7.6867 mm en ambos; (4) holgura de flancos medida vs fórmula (0.047 y 0.0945 mm) -> coinciden; (5) CG de la tabla vs recálculo -> 0.4 mm, explicado por el HC-06; (6) radio mínimo: ICR medido en el CAD con mejor centro (338.5) vs modelo de bicicleta del proyecto (336.8) -> 0.5 %; (7) el verificador original da 0 pares a 0° y yo 0 pares a 0.05 mm³.

Limitaciones: el CAD es rígido y de superficies idealizadas (sin tolerancias ni deformaciones elásticas); no se modeló el contacto con el piso ni la dinámica con fricción (solo estática y modelos de cuerpo rígido); no pude verificar datos de catálogo de los rodamientos (rotulados S/D).

---

## EXPLICACIÓN PARA SANTIAGO

### Cómo funciona físicamente el carro

**Tracción.** El motor JGA25-130 gira un engrane de 16 dientes. Ese engrane engrana con otro de 16 dientes en el eje trasero: relación 1:1, así que el eje gira a las mismas rpm que el motor (unos 130 si se alimenta a la tensión nominal), pero en sentido contrario. Con llantas de 64 mm de diámetro, el carro avanza a unos 0.44 m/s (1.6 km/h). Es lento pero tiene fuerza: la fuerza que empuja al carro depende del par del motor (todavía sin dato), y el límite de lo que el piso permite es μ por el peso que carga el eje trasero: unos 5.6 N con μ = 0.6, suficiente para subir una pendiente de unos 20°.

**Dirección.** Es un mecanismo de piñón y cremallera. El motor de 60 rpm gira un piñón de 16 mm de diámetro primitivo; cada grado que gira el piñón mueve la cremallera 0.14 mm. La cremallera tiene dos bielas (varillas de acero de 46 mm) que empujan los brazos de las manguetas; las manguetas giran sobre pernos M4 verticales y llevan las ruedas delanteras. Para que la rueda interior gire 40° la cremallera solo se mueve 7.6 mm (el piñón gira 54°). Es un mecanismo de 4 barras: cuando la cremallera se mueve, las dos ruedas giran distinto (la interior más que la exterior) porque los brazos están inclinados 30° hacia atrás y adentro: eso es lo que se llama geometría Ackermann.

**Por qué el carro "gira bien" o no.** En una curva cerrada las ruedas del lado interior recorren un círculo más pequeño que las del lado exterior. Las dos ruedas delanteras lo hacen porque cada una se orienta distinto. Las dos traseras no pueden: van clavadas al mismo eje. Una tiene que arrastrar y la otra deslizar. Con la fricción de caucho, eso hace que el carro tienda a seguir derecho (subviraje) y gaste llantas.

### Por qué importan los hallazgos

- **C1 (el más importante).** El mecanismo de dirección tiene un "punto muerto" parecido al de una rodilla estirada: cuando el brazo y la biela quedan alineados, ya no pueden transmitir giro, solo se atascan. En este diseño ese punto está a solo 0.1 mm de recorrido de donde queremos llegar (los 40°). Ya antes, en 0.012 mm, el tornillo del brazo toca la placa de arriba. Como el motor de dirección no tiene tope ni sensor, un pequeño exceso de giro (el juego del engrane solo ya vale 0.1 mm) lo choca contra algo. La corrección cambia el ángulo del brazo (de 30° a 25°) y acorta el brazo (de 20 a 18 mm): el punto muerto sube de 44.8° a 50.8° y el primer contacto de 40.3° a 43°. De paso el error de Ackermann baja de 3° a 0.05° a 40°.
- **A1 (eje trasero rígido).** En SolidWorks, si activas el contacto con el piso y la fricción, verás que las ruedas traseras patinan en las curvas y que el carro no sigue el radio teórico de 338 mm. Es físico, no un error de modelado. La solución simple es dejar una rueda trasera libre.
- **A2 y A3 (macros).** Si usabas `aplicar_angulo` para generar poses, las ruedas delanteras no giran con el resto y no hay giro a la izquierda. Con relaciones de posición (sección 3) no tienes ese problema.
- **M1 (biela).** La biela es una tira de acero de 3 mm de espesor. Al empujar (no al jalar) con una fuerza de 17 N se dobla como una regla. Con la corrección C1 la fuerza baja a menos de 12 N.

### Qué esperar en la simulación

1. **Giro de dirección:** con las relaciones de la sección 3 deberías ver las dos ruedas girar con el signo correcto (+ derecha: rueda derecha 40°, izquierda 22.9°; con la corrección 40° y 25.9°). A 0° deben quedar paralelas y rectas. La cremallera se mueve ±7.6 mm (±7.9 con la corrección).
2. **Tren trasero:** el eje y las dos ruedas giran juntas; el engrane del motor gira al revés que el del eje. Sin contactos.
3. **Radar:** barre ±90° sin tocar nada (la holgura bocina-servo es de 0.05 mm, de diseño).
4. **Lo que no verás sin datos del motor:** la velocidad real y la aceleración dependen de la tensión y del par (D). Si le pones 130 rpm al motor de tracción vas a ver 0.44 m/s.
5. **Con contacto y fricción:** las ruedas traseras patinarán en curva (A1); si pones μ muy alto (> 1.0) el carro puede quedarse "clavado" al girar.
6. **No fuerces el giro más allá de ±40°** hasta aplicar C1: verás un mate sin resolver o penetraciones.

Si quieres entender un número, todos los cálculos están en `informes/scripts_fisica/` y cada salida dice con qué rótulo se obtuvo (RV, I, S, D).
