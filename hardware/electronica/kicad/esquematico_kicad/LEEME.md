# Esquemático KiCad — carrito Ackermann (PCB lógica, cotizacion_3)

Generado el 2026-10-06 a partir de `netlist_carrito.json` de `cotizacion_3`. No se tocó ningún archivo de la PCB.

## Qué hay aquí
| Archivo | Para qué |
|---|---|
| `PCB_carrito_final.kicad_sch` | El esquemático (hoja A3). Ábrelo con KiCad 10. |
| `esquematico.pdf` / `esquematico.png` | Vista para imprimir o revisar sin abrir KiCad. |
| `Carrito.kicad_sym` | Símbolos propios (U1 de la Tang y los conectores con nombre de pin). Opcional: el esquemático los lleva embebidos. |
| `erc.rpt` | Reporte de ERC de KiCad. |
| `generar_esquematico.py` | Regenera el esquemático desde el JSON (si cambia la netlist de la placa). |
| `verificar_paridad.py` | Compara esquemático contra `netlist_carrito.json`. |

## Cómo usarlo con tu placa
1. Copia `PCB_carrito_final.kicad_sch` (y opcionalmente `Carrito.kicad_sym`) a la carpeta de la placa, junto a `PCB_carrito_final.kicad_pcb` y su `.kicad_pro`. No copies el `.kicad_pro` ni el `sym-lib-table` de esta carpeta: son mínimos, solo para que el ERC resuelva la biblioteca.
2. Ábrelo desde el proyecto de la PCB.
3. Si agregas `Carrito.kicad_sym`, regístrala en *Preferencias > Gestionar bibliotecas de símbolos*. Sin eso funciona igual y solo muestra un aviso.

## Qué se verificó (con `kicad-cli` 10.0.2)
- **Paridad esquemático = PCB:** 26 redes, 85 pads conectados, 27 componentes y los 27 footprints coinciden exactamente. Los nombres de red son iguales (etiquetas globales), así que no se renombra nada.
- **ERC:** 0 errores. Un solo aviso: la biblioteca de footprints `Custom` (el zócalo de la Tang) no está en la configuración, porque ese footprint vive dentro de tu PCB.

## Qué NO prueba
- Que el diseño sea correcto en intención: el esquemático **refleja la placa tal como está**, no la corrige. Los pendientes que ya conoces siguen ahí (anotados en la hoja): serigrafía de J12 invertida, IO41 sin conector, sin pull-downs de 10k en ENA/ENB, zócalo de la Tang sin llave.
- El mapeo pad→IO de U1 (fila B) está deducido de la imagen oficial y es consistente con `tangnano9k.cst`. Los pads de la fila A que la placa no usa no tienen nombre confirmado: se dejaron como `NC`.
- No se probó "Actualizar PCB desde esquemático" en la interfaz gráfica de KiCad (no hay línea de comandos para eso). Como la paridad es completa, no debería cambiar nada; si cambia algo, no lo aceptes sin revisarlo.
