# Guía para quien va a imprimir

Respuesta corta: **sí, se puede enviar tal cual**. El formato universal es **STL**, y también van los mismos modelos en **3MF**. Todo está en milímetros y a escala 1:1 — no hay que reescalar nada.

---

## 1. Qué mandarle a la persona

Mandale la carpeta `fabricacion/` completa. Contiene:

| Carpeta | Qué es | Para qué sirve |
|---|---|---|
| `stl/` | STL binario en mm | **El formato universal.** Lo abre Cura, PrusaSlicer, Bambu Studio, Orca, Simplify3D, Slic3r, ideaMaker, Chitubox y cualquier servicio de impresión online |
| `3mf/` | 3MF | Mismo modelo pero con la unidad "milímetro" escrita dentro del archivo. Si el laminador lo soporta, es más seguro que el STL porque no puede haber confusión de escala |
| `corte_laser/` | DXF R12 y SVG | Solo para las dos placas planas, si en vez de imprimirlas las mandás a cortar en acrílico o MDF |
| `INFORME_mallas.txt` | Informe de validación | Por si el impresor quiere verificar |

Si te pide "un solo archivo", mandale la carpeta `stl/`. Si te pregunta "¿en qué escala?", la respuesta es **1:1, milímetros**.

---

## 2. Qué se verificó antes de exportar

Cada malla se revisó automáticamente. Las tres cosas que hacen fallar un STL:

| Verificación | Resultado |
|---|---|
| Malla cerrada (sin agujeros en la superficie) | 0 aristas de borde en las 15 piezas |
| Normales hacia afuera (el laminador sabe qué es sólido) | volumen positivo en todas |
| Triángulos degenerados | 0 |

También se comprobó que **ningún agujero se solape con otro ni se salga del contorno** — ese es el error que más rompe archivos y no se ve en un render.

Los agujeros funcionales ya están hechos en el modelo. No hay que taladrar nada después.

---

## 3. Tolerancias que ya están aplicadas

Los agujeros **no** están al diámetro nominal: llevan la holgura de impresión ya incorporada. No los modifiques.

| Para qué | Nominal | En el archivo |
|---|---|---|
| Tornillo M3 pasante | 3,0 | **3,4** |
| M3 que rosca en el plástico | 3,0 | **2,8** |
| Perno maestro Ø5 (tiene que girar) | 5,0 | **5,2** |
| Perno de rótula Ø3 | 3,0 | **3,2** |
| Eje del motor Ø4 con plano | 4,0 | **4,1 con plano a 3,6** |
| Rodamiento 688ZZ | 16,0 | **16,2** (ajuste a presión) |

Si la impresora del que lo va a hacer imprime "gordo" (los agujeros salen chicos), que compense con *horizontal expansion* de −0,05 mm en el laminador, no cambiando el archivo.

---

## 4. Ajustes de impresión recomendados

Sirve cualquier impresora FDM con boquilla de 0,4 mm.

| Parámetro | Valor |
|---|---|
| Material | **PETG** (recomendado) o PLA+ |
| Altura de capa | 0,2 mm |
| Perímetros | **4** (importante en bielas, manguetas y engranajes) |
| Relleno | 40 % giroide |
| Soportes | **no hacen falta** en ninguna pieza si se orientan como abajo |
| Balsa / brim | brim de 5 mm en las placas grandes, para que no se levanten |

### Orientación pieza por pieza

| Pieza | Cant. | Cómo apoyarla |
|---|---|---|
| Placa de chasis | 1 | plana sobre la cama |
| Deck de electrónica | 1 | plano |
| Piñón z12 | 1 | plano, dientes hacia arriba |
| Corona z24 | 1 | plano, dientes hacia arriba |
| Chumacera | 2 | apoyada sobre la base, el agujero del rodamiento queda horizontal |
| Viga delantera | 1 | acostada, la cara de 116 × 16 sobre la cama |
| Soporte de viga | 2 | plano |
| Mangueta izquierda | 1 | brazo abajo, columna hacia arriba |
| Mangueta derecha | 1 | ídem, es la imagen en espejo |
| Biela de dirección | 2 | plana |
| Palanca central | 1 | plana, cubo hacia arriba |
| Soporte de motor | 1 | apoyado sobre el pie |

Los engranajes son la única pieza donde la orientación importa de verdad: **planos**, nunca de canto, porque de canto los dientes se rompen entre capas.

---

## 5. El chasis y el tamaño de cama

La placa de chasis mide **275 × 92 mm** y **no entra** en una cama de 220 × 220 (ni en diagonal). Hay tres salidas:

1. **Cortarla en láser** en acrílico o MDF de 4 mm — es la mejor opción y sale más rígida. Usá `corte_laser/01_placa_chasis.dxf`.
2. **Imprimirla partida**: usá `01a_placa_chasis_trasera` + `01b_placa_chasis_delantera` + `01c_placa_union`. Las dos mitades se topan y la cubrejunta se atornilla por debajo con 6 tornillos M3. Ninguna pasa de 140 mm.
3. Si la cama es de 250 × 250 o más grande, imprimí `01_placa_chasis` entera.

**No mandes las dos versiones a imprimir**: o la entera, o las tres partidas.

---

## 6. Lo que NO se imprime

Estas piezas hay que comprarlas, no están en los STL:

| Componente | Cant. | Detalle |
|---|---|---|
| Motorreductor JGA25-370 12 V con encoder | 2 | tracción y dirección |
| Rueda Ø65 × 27 con cubo para eje Ø8 | 4 | las amarillas típicas de kit |
| Eje de acero Ø8 × 164 mm | 1 | rectificado |
| Rodamiento 688ZZ (8 × 16 × 5) | 2 | |
| Perno maestro: varilla Ø5 × 46 mm | 2 | acero |
| Tornillo M3 × 10 | ~16 | |
| Tornillo M3 × 16 | ~8 | |
| Tornillo M3 × 25 | 2 | pernos de rótula |
| Tuerca M3 autoblocante | ~20 | |
| Arandela M3 | ~24 | |
| Separador hexagonal M3 × 36 mm | 4 | deck |
| Brida plástica (zip tie) 3 × 150 | 2 | sujeción del motor de tracción |
| Batería 12 V | 1 | LiPo 3S o pack de pilas |
| Puente H doble 12 V | 1 | L298N / TB6612 / BTS7960 |
| Convertidor 12 V → 5 V | 1 | |
| Tang Nano 9K + protoboard 190 mm | 1 | |
| ADC SPI o I²C para el joystick | 1 | MCP3008 / ADS1115 |

---

## 7. Detalles de montaje que conviene avisar

- **El motor de dirección se atornilla directo a la placa de chasis**, sin soporte: su eje baja por el agujero de Ø9 y los dos tornillos M3 entran en la cara del reductor (agujeros a 17 mm). Por eso el chasis tiene ese trío de agujeros junto al morro.
- **El motor de tracción** va con la escuadra (pieza 12) atornillada a la cara del reductor, más una brida plástica alrededor del cuerpo que pasa por las dos ranuras del chasis.
- **La palanca central y el piñón** tienen agujero con plano: entran a presión en el eje del motor y quedan arrastrados por la chaveta. Si te queda flojo, un punto de pegamento o taladrá un M3 radial para prisionero.
- **Las bielas se ajustan al final**: con la palanca en cero, las ruedas deben quedar rectas y paralelas. Ese es el reglaje de convergencia.
- Antes de energizar, **girá la palanca a mano de tope a tope** y confirmá que ninguna rueda roza el chasis. La holgura calculada es de 6,2 mm.
