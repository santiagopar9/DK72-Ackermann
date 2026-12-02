# -*- coding: utf-8 -*-
"""
Pieza MON-01: PANEL DE MONTAJE DEL BUZZER.

Datos del buzzer (segun lo que paso Santiago 2026-10-01 -- SUPUESTO
sobre su origen, igual que en DIR-04/TRA-01, sigue sin confirmar si es
medida de calibrador real o valor tipico):
    - Diametro: 12.0 mm.
    - Alto del cuerpo cilindrico: 9.5 mm (sin pines).

SUPUESTO de diseno (decision de esta pieza, no una medida -- Santiago
debe revisarla): panel cuadrado simple con un agujero pasante para el
cuerpo del buzzer (con 0.4mm de holgura) y 4 agujeros de esquina para
atornillar el panel al chasis/deck. No se asume forma de reborde o
clip de retencion del buzzer porque esa informacion no vino dada -- si
el buzzer necesita quedar fijo (no solo apoyado), eso es un dato que
falta y conviene confirmarlo antes de dar la pieza por definitiva.

Uso: python pieza_mon_01_panel_buzzer.py   (SolidWorks abierto)
"""

import sys
import math
import sw_base as sb

# --------------------------------------------------------------------------
DIAM_BUZZER       = 12.0
HOLGURA           = 0.4
DIAM_AGUJERO_BUZZER = DIAM_BUZZER + HOLGURA

LADO_PANEL        = 30.0
ESPESOR           = 3.0
MARGEN_ESQUINA    = 4.0          # distancia del agujero de esquina a cada borde
DIAM_AGUJERO_ESQUINA = 3.2       # paso libre M3


def calcular_perfil():
    mitad = LADO_PANEL / 2.0
    contorno = [
        (-mitad, -mitad), (mitad, -mitad), (mitad, mitad), (-mitad, mitad)
    ]
    e = mitad - MARGEN_ESQUINA
    agujeros = [
        (0.0, 0.0, DIAM_AGUJERO_BUZZER / 2.0),
        (-e, -e, DIAM_AGUJERO_ESQUINA / 2.0),
        (e, -e, DIAM_AGUJERO_ESQUINA / 2.0),
        (e, e, DIAM_AGUJERO_ESQUINA / 2.0),
        (-e, e, DIAM_AGUJERO_ESQUINA / 2.0),
    ]
    return contorno, agujeros


def volumen_esperado_mm3(contorno, agujeros):
    area = sb.area_poligono(contorno)
    for cx, cy, r in agujeros:
        area -= math.pi * r * r
    return area * ESPESOR


def main():
    contorno, agujeros = calcular_perfil()
    vol_esp = volumen_esperado_mm3(contorno, agujeros)
    print("Volumen esperado: {:.1f} mm^3".format(vol_esp))

    sw = sb.conectar()
    modelo = sb.nueva_pieza(sw)
    gestor = sb.abrir_boceto(modelo, 0)
    sb.poligono(gestor, contorno)
    for cx, cy, r in agujeros:
        sb.circulo(gestor, cx, cy, r)
    sb.cerrar_boceto(modelo)
    sb.extruir(modelo, ESPESOR)
    sb.terminar(modelo)

    ok = sb.verificar_volumen(modelo, vol_esp, tolerancia_pct=1.0)
    if not ok:
        print("VERIFICACION FALLIDA. No se guarda como valida.")
        sys.exit(1)

    ruta = sb.guardar(modelo, "MON-01_panel_buzzer")
    sb.capturar_imagen(modelo, ruta.replace(".SLDPRT", ".png"))
    print("Listo y VERIFICADO.")
    print("RECORDATORIO: confirmar si el buzzer necesita retencion fija (clip/reborde), no solo agujero pasante.")


if __name__ == "__main__":
    main()
