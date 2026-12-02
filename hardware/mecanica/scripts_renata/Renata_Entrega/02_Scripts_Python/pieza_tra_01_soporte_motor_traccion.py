# -*- coding: utf-8 -*-
"""
Pieza TRA-01: SOPORTE DEL MOTOR DE TRACCION (bracket para JGA25-370).

Mismo motor y mismo tipo de interfaz de montaje que DIR-04 (soporte del
motor de direccion) -- es el mismo modelo JGA25-370 para los dos ejes.
Esta pieza NO depende de la decision pendiente de tracción (engranajes
z12/z24 vs. motor directo al eje): el motor necesita una base para
montarse sea cual sea la transmision elegida despues. Si se elige el
tren de engranajes z12/z24, esta misma brida sigue sirviendo, solo
cambia donde se posiciona respecto al eje trasero.

Datos del motor (segun lo que paso Santiago 2026-10-01 -- SUPUESTO
sobre su origen, sigue sin confirmar si son medida de calibrador real
o valores tipicos de catalogo; si cambian, son los 5 parametros de
arriba, se ajustan y se corre de nuevo):
    - Diametro de cuerpo: 24.4 a 25.0 mm (se usa el maximo, 25.0, para
      que el hueco de la brida nunca quede chico).
    - Diametro de eje: 4.0 mm, tipo D.
    - 2 agujeros roscados M3 en la cara frontal metalica, a 17.0 mm
      entre centros.

SUPUESTO de diseno (no viene de ningun dato, es una decision de
ingenieria de esta pieza en particular -- Santiago debe revisarla, no
es una medida a confirmar sino un diseno a aprobar):
    - Brida circular, mas grande que el cuerpo del motor para tener
      material alrededor de los 2 tornillos.
    - Espesor de la brida: 5 mm (PLA, carga de torque del motor de
      direccion -- no es un calculo de resistencia, es un espesor
      conservador tipico para este tipo de pieza impresa).
    - 2 orejas de montaje al chasis, en una posicion generica (a 90
      grados del eje de los tornillos del motor) -- la posicion FINAL
      depende del diseno del chasis (EST-01), que todavia no existe.
      Estas orejas se pueden mover despues sin rehacer toda la pieza.

Orientacion: boceto en el plano Alzado, origen en el centro del motor
(coincide con el centro del agujero del eje). Extrusion en +Z.

Uso: python pieza_tra_01_soporte_motor_traccion.py   (SolidWorks abierto)
"""

import sys
import math
import sw_base as sb

# --------------------------------------------------------------------------
# Datos del motor (mm) -- SUPUESTO sobre su origen, ver nota de cabecera
# --------------------------------------------------------------------------
DIAM_CUERPO_MOTOR   = 25.0    # maximo del rango dado (24.4 a 25.0)
DIAM_EJE            = 4.0
DIST_TORNILLOS      = 17.0    # entre centros de los 2 agujeros M3
DIAM_AGUJERO_M3     = 3.2     # paso libre para tornillo M3

# --------------------------------------------------------------------------
# Diseno de la brida (SUPUESTO de ingenieria, ver nota de cabecera)
# --------------------------------------------------------------------------
ESPESOR             = 5.0
DIAM_BRIDA          = DIAM_CUERPO_MOTOR + 10.0   # margen de material alrededor del motor
DIAM_HUECO_EJE      = DIAM_EJE + 2.0             # paso libre generoso para el eje + acople
ANCHO_OREJA         = 10.0
LARGO_OREJA         = 8.0
DIAM_AGUJERO_OREJA  = 3.2


def circulo_puntos(cx, cy, radio, n=48):
    """Aproxima un circulo como poligono de n lados (para poder restar
    su area junto con el resto del contorno en volumen_esperado)."""
    return [(cx + radio * math.cos(2 * math.pi * i / n),
             cy + radio * math.sin(2 * math.pi * i / n)) for i in range(n)]


def contorno_brida_con_orejas(r_brida, n_circulo=72):
    """
    Contorno exterior como UN SOLO poligono cerrado: el circulo de la
    brida con 2 "orejas" (tabs rectangulares) salientes, insertadas
    directamente en la secuencia de puntos del circulo (no como formas
    separadas superpuestas).

    Nota tecnica: en la pieza DIR-03 (pinon) se encontro que SolidWorks
    puede fallar la extrusion si el boceto tiene varios contornos
    cerrados que se SUPERPONEN sin estar uno dentro del otro (no son
    agujero-en-solido, son dos regiones solidas que se tocan) -- por
    eso aca la brida y las orejas se arman como un unico contorno
    continuo, nunca como piezas sueltas que se solapan.
    """
    angulo_tab = math.asin(min(1.0, (ANCHO_OREJA / 2.0) / r_brida))
    centros_tab = [math.pi / 2.0, 3.0 * math.pi / 2.0]
    r_out = r_brida + LARGO_OREJA

    def en_ventana(ang):
        for ang0 in centros_tab:
            diff = abs(((ang - ang0 + math.pi) % (2.0 * math.pi)) - math.pi)
            if diff < angulo_tab:
                return ang0
        return None

    pts = []
    i = 0
    while i < n_circulo:
        ang = 2.0 * math.pi * i / n_circulo
        ventana = en_ventana(ang)
        if ventana is None:
            pts.append((r_brida * math.cos(ang), r_brida * math.sin(ang)))
            i += 1
            continue

        # saltar todos los puntos del circulo que caen dentro de esta ventana
        while i < n_circulo and en_ventana(2.0 * math.pi * i / n_circulo) == ventana:
            i += 1

        dir_x, dir_y = math.cos(ventana), math.sin(ventana)
        perp_x, perp_y = -dir_y, dir_x
        pts.append((r_brida * dir_x - perp_x * ANCHO_OREJA / 2.0, r_brida * dir_y - perp_y * ANCHO_OREJA / 2.0))
        pts.append((r_out * dir_x - perp_x * ANCHO_OREJA / 2.0, r_out * dir_y - perp_y * ANCHO_OREJA / 2.0))
        pts.append((r_out * dir_x + perp_x * ANCHO_OREJA / 2.0, r_out * dir_y + perp_y * ANCHO_OREJA / 2.0))
        pts.append((r_brida * dir_x + perp_x * ANCHO_OREJA / 2.0, r_brida * dir_y + perp_y * ANCHO_OREJA / 2.0))

    return pts


def calcular_perfil():
    """Devuelve el contorno exterior unico (brida + orejas fusionadas)
    y la lista de agujeros (centro, radio) a restar."""
    r_brida = DIAM_BRIDA / 2.0
    contorno = contorno_brida_con_orejas(r_brida)

    r_out = r_brida + LARGO_OREJA
    agujeros = [
        (0.0, 0.0, DIAM_HUECO_EJE / 2.0),                          # eje del motor
        (-DIST_TORNILLOS / 2.0, 0.0, DIAM_AGUJERO_M3 / 2.0),       # tornillo motor izq
        (DIST_TORNILLOS / 2.0, 0.0, DIAM_AGUJERO_M3 / 2.0),        # tornillo motor der
        (0.0, r_out - LARGO_OREJA / 2.0, DIAM_AGUJERO_OREJA / 2.0),   # oreja superior
        (0.0, -(r_out - LARGO_OREJA / 2.0), DIAM_AGUJERO_OREJA / 2.0), # oreja inferior
    ]

    return contorno, agujeros, r_brida


def volumen_esperado_mm3(contorno, agujeros):
    area = sb.area_poligono(contorno)
    for cx, cy, r in agujeros:
        area -= math.pi * r * r
    return area * ESPESOR


def main():
    contorno, agujeros, r_brida = calcular_perfil()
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

    ruta = sb.guardar(modelo, "TRA-01_soporte_motor_traccion")
    sb.capturar_imagen(modelo, ruta.replace(".SLDPRT", ".png"))
    print("Listo y VERIFICADO.")
    print("RECORDATORIO: posicion de las orejas de montaje es generica, falta el diseno de EST-01 (chasis) para fijarla.")
    print("RECORDATORIO: confirmar si las medidas del motor son de calibrador real (ver nota de cabecera).")


if __name__ == "__main__":
    main()
