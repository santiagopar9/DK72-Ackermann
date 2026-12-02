# DK72-Ackermann

Carro autonomo a escala con direccion Ackermann, controlado por una FPGA Tang Nano 9K (Gowin GW1NR-9).
Proyecto de Digitales y Laboratorio, Ingenieria Mecatronica, Universidad Militar Nueva Granada (2026-II).

El repositorio publica el diseno completo: mecanica (CAD y STL imprimibles), electronica (esquematico y PCB),
firmware en Verilog y documentacion tecnica.

## Versiones

| Version | Corte | Donde esta |
|---|---|---|
| v3 | Tercer corte (actual) | rama `main`, etiqueta `v3.0` |
| v2 | Segundo corte | rama `v2`, etiqueta `v2.0` |
| v1 | Primer corte | rama `v1`, etiqueta `v1.0` |

## Estructura (rama `main`, v3)

```
hardware/
  mecanica/        CAD SolidWorks y Fusion, STL para imprimir, orden de impresion, auditoria, scripts de piezas
  electronica/     esquematico y PCB (Proteus, KiCad), cotizacion de PCB, datasheets
firmware/          pinout de la Tang Nano 9K (.cst) y modulos Verilog
docs/              manuales de armado y referencias F1TENTH
historial/         contenido de v1 y v2 (base de las ramas v1 y v2)
```

## Archivos STEP

Los `.step` (mas de 1 GB) no se versionan en git. Se publican como archivos de la Release de cada version.

## Impresion 3D

Los STL estan en `hardware/mecanica/DK72-R1_FINAL/STL`. El orden y la maquina de cada pieza estan en
`hardware/mecanica/DK72-R1_FINAL/ORDEN PARA IMPRIMIR/00_PLAN_IMPRESION.csv`.

## Estado

- [x] Mecanica v3 (CAD, STL, plan de impresion)
- [x] PCB v3 en Proteus
- [x] Manual de armado y planos de ensamble (`docs/manuales`)
- [ ] Firmware v3 consolidado en `firmware/`

## Licencia

Codigo: MIT (`LICENSE`). Hardware y documentacion: CC BY-SA 4.0 (`LICENSE-HARDWARE.md`).

Autor: santiagopar9.
