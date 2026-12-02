# INVENTARIO_CORTE2: qué hay en el disco para mostrar "el carro del Corte 2"

Autora: Renata. Fecha: 2026-10-27. **Solo se listó y se miraron cuatro imágenes; no se modificó ni movió nada fuera de `R1_SolidWorks\`.**
Rutas relativas a `C:\Users\Santiago\Downloads\carro-ackermann\`.

## 1. Lo que hay para mostrar

### 1.1 Fotos del carro REAL del Corte 2 (6 JPEG)
`Tercer_Corte\vistas_carro_2corte\`: `isometrico.jpeg`, `frontal.jpeg`, `lateral.jpeg`, `techo.jpeg`, `debajo.jpeg`, `vista hasta el hc.jpeg` (del 24-oct). Se vieron `isometrico.jpeg`, `debajo.jpeg` y `techo.jpeg`: placa roja de PLA en 4 cuartos, portapilas de 3 celdas 18650, banco Samsung 10000, PCB verde con la Tang Nano, L298N, ruedas rojas impresas con ranuras; por debajo se ve la cremallera pegada al borde frontal, el motor de dirección detrás de ella, el motor de tracción con un engranaje sobre una varilla delgada roja (PLA) y dos bloques de rodamiento. Sirven de imagen "así quedó el Corte 2 físico".

### 1.2 Video del Corte 2
`Motores_datasheet\video_carro_2corte.mp4` (5.5 MB, 24-oct). **No se procesó ni se vio.** El video se usó antes para la estimación de velocidad de 0.097-0.120 m/s (estimación de video, no medición calibrada).

### 1.3 CAD del Corte 2 en Fusion (el que se hizo para el informe)
| Archivo | Qué es |
|---|---|
| `Piezas_2do_corte\carro_fusion\final\ensamble_final.png` | **Render del ensamble en Fusion** (1920 x 1080). Se vio: chasis en 4 cuartos con colas de milano, eje trasero con engranes y soportes, cremallera y bielas adelante, 4 ruedas ranuradas |
| `...\final\carro_completo_chasis_partido.f3d` (3.9 MB) y `.step` (4.9 MB) | Ensamble completo exportado (Fusion nativo y STEP) |
| `...\piezas\carro_completo.f3d` y `.step` | Versión anterior del ensamble completo |
| `Tercer_Corte\Ensamble_final_segundo_corte.FusionDesign` (3.2 MB, 8-oct) | Otro archivo de Fusion del ensamble |
| `...\final\_cad_step\` (50 STEP) | Una pieza por archivo: chasis en 4 cuartos, cremallera, piñón, bielas, manguetas, soportes, engranes, ruedas, eje trasero, **motores** (`Motor_Traccion_JGA25.step`, `Motor_Direccion_JGA25.step`, `Eje_Motor_*`), AS5600, tornillos, rodamientos 624ZZ, etc. |
| `...\final\1_partes_impresas`, `2_partes_compradas`, `3_tornilleria_y_topes` | STL por categoría (+ `lista_de_piezas.txt`) |
| `...\impresion 3d\` | 30 STL orientados para imprimir, con `LEEME_camila.txt` y `lista_de_piezas.txt` |
| `...\final\lista_de_materiales.txt` | Lista de materiales contada del ensamble |
| `...\carro_fusion\*.py` | Scripts de Fusion (`carro_params.py`, `ensamble_completo.py` de 40 KB, un script por pieza) |
| `Piezas_2do_corte\carro_fusion-20261024T175911Z-1-001.zip` (20.6 MB) | Copia comprimida de la carpeta |

Verificado: los STL de los motores miden Ø25 x 63.5 mm desde la cara de montaje (cálculo mío sobre `Motor_Traccion_JGA25.stl`).

### 1.4 CAD del Corte 2 en SolidWorks (Renata, 1-oct)
`Renata_Entrega\02_Scripts_Python\piezas\` y `Renata_Entrega\01_Imagenes\piezas\`: 7 `.SLDPRT` con su PNG (mangueta-biela, cremallera, piñón de 14 dientes, soporte del motor de dirección, soporte del motor de tracción, panel del buzzer, envolvente del motor JGA25-370) y los scripts de `sw_base.py`. Son piezas sueltas verificadas por volumen. **No existe un ensamble del Corte 2 en SolidWorks.** (También hay `MBD-30_guiaResorte` y `MBD-37_spacerRing` del 12-oct: no son del carro; no se usaron.)

## 2. Cómo mostrarlo en SolidWorks (sin probar)

1. **Lo más rápido y seguro:** pegar el render `ensamble_final.png` y las fotos reales en la diapositiva del Corte 2.
2. **Para verlo en SolidWorks con el mismo estilo del R1:** Archivo → Abrir → `carro_completo_chasis_partido.step` → "Importar como ensamblaje". Hay un script de conveniencia, `abrir_corte2_step.py` (**NO PROBADO**: SolidWorks no estaba abierto). Lo que salga se guarda aparte; no se debe sobrescribir el STEP.
3. Después, vista isométrica/superior con la misma cámara que `R1_isometrica.png` y `R1_superior.png`, para poder poner las dos imágenes lado a lado.

## 3. Lo que falta y conviene saber

- **No hay renders del Corte 2 hechos en SolidWorks** (solo el de Fusion y las fotos reales).
- El CAD de Fusion **no incluye** baterías, PCB, L298N, HC-06 ni los VL53L0X (solo mecánica y motores); en la foto real sí están. Para una comparación "carro completo contra carro completo" habría que agregar esos bloques al Corte 2 o aclararlo en la diapositiva.
- El CAD del Corte 2 y el carro real **no coinciden del todo**: el CAD usa rueda Ø65 x 20 mm, batalla 190 mm, vía de pivotes 160 mm y eje a 27 mm sobre la cara inferior del chasis, mientras Santiago midió rueda Ø64, batalla 197 mm, vía 223 mm y despeje de 42 mm **[confirmar con regla]**. En la foto las ruedas parecen impresas (rojas, ranuradas) y no son las de 21 g del R1.
- La dirección del Corte 2 en el CAD es piñón de 14 dientes m1.5 con cremallera **detrás** del eje delantero y pasadores en ranura; el CAD da 19.9 y 15.5 grados a ±7.5 mm [RV: `carro_params.py`], y el informe habla de topes a ±20 grados (el carro físico, según Santiago, giraba menos).
- No hay animación de la dirección del Corte 2.
- La tabla de medidas de chasis del Excel `Motores_datasheet\Informacion carro 2do corte.xlsx` está **vacía**: el 197 mm y el 223 mm vienen de `datos_medidos_carro_DK72.md` (Santiago, 26-oct) y deben confirmarse con regla.
