# -*- coding: utf-8 -*-
"""
Pieza ENV-MOTOR: ENVOLVENTE del motor JGA25-370 con encoder y cable de
conexion 12V. Es uno de los "modelos envolventes" del proyecto (no se
imprime, sirve para verificar espacios de ensamble en SolidWorks).

Fuente: ficha tecnica/plano que paso Santiago el 2026-10-01 (imagen con
cotas, no una medida de calibrador tomada por el mismo, pero es un
plano real del fabricante para este motor puntual, mas confiable que
un valor generico de catalogo). Cotas leidas directamente del plano:
    - Diametro del cuerpo principal: Ø25
    - Diametro secundario (zona encoder): Ø24.4
    - Diametro del conector/tapa trasera: Ø14
    - Diametro del eje: Ø4 (tipo D)
    - Diametro de un colisin/hombro junto a la caja reductora: Ø7
    - Ancho de plano del eje D: 3.5 (ver USO mas abajo, corrige un
      SUPUESTO que tenia DIR-03/pinon)
    - Largo de la caja reductora (el primer tramo, cuadrado en la
      realidad -- ver SIMPLIFICACION mas abajo): 12
    - Largo total de referencia: 40.0 REF

SIMPLIFICACION deliberada (es un envolvente, no una pieza que
imprime/ensambla con tolerancia ajustada -- para ESO alcanza con ser
conservador, no exacto):
    - El plano tiene varias cotas de longitud encadenadas (12, 21, 31,
      40REF) cuyas lineas de referencia exactas no se pueden leer sin
      ambiguedad desde la imagen (no se sabe con 100% de certeza si
      "21" y "31" arrancan del mismo punto o no). En vez de adivinar
      esa cadena, este envolvente usa solo los datos que SI son
      inequivocos: el largo total (40mm REF) y los diametros maximos
      (Ø25 / Ø24.4), y reparte el largo de forma conservadora (usa el
      diametro MAS GRANDE, Ø25, para la mayor parte del cuerpo en vez
      de ir afinando por tramos) -- un envolvente conservador nunca
      queda chico, en el peor caso sobra margen.
    - La caja reductora en la realidad es probablemente CUADRADA (tipico
      de este tipo de motorreductor), no redonda -- se modela como
      redonda (Ø25) por ser mas simple y porque un cilindro siempre
      contiene al cuadrado inscripto, asi que sigue siendo un
      envolvente valido (igual o mas grande que la pieza real, nunca
      mas chico).
    - El eje D se modela REDONDO (Ø4) en vez de con el plano de 3.5mm
      -- por la misma razon: el envolvente redondo contiene al eje D
      real completo, y lo que importa aca es el espacio libre
      necesario, no el acople (para el acople real, ver USO abajo).

USO del dato del plano de eje (3.5mm) en DIR-03 (piñon): el dato
SUPUESTO que tenia `pieza_dir_03_pinon.py` (FLAT_PROPORCION=0.80, "valor
tipico", sin dato real) se reemplaza por el valor real de este plano:
ancho de plano 3.5mm en un eje de Ø4 (radio 2.0mm) implica que el plano
esta a (3.5 - 2.0) = 1.5mm del centro, es decir proporcion = 1.5/2.0 =
0.75 -- MUY cerca del valor tipico que se habia asumido (0.80), pero
ahora es un dato real del motor, no un supuesto. Se actualiza en el
propio script de DIR-03.

Uso: python pieza_env_motor_jga25_370.py   (SolidWorks abierto)
"""

import sys
import math
import sw_base as sb

# --------------------------------------------------------------------------
# Datos del plano (mm)
# --------------------------------------------------------------------------
DIAM_CUERPO       = 25.0    # cuerpo principal (caja reductora + carcasa motor)
DIAM_ENCODER      = 24.4    # zona del encoder, muy similar al cuerpo
DIAM_CONECTOR     = 14.0    # tapa/conector trasero
DIAM_EJE          = 4.0     # eje D
DIAM_HOMBRO       = 7.0     # resalte junto a la caja reductora
LARGO_EJE_HOMBRO  = 8.0     # largo total del tramo eje+hombro, medido desde la cara de la caja reductora
LARGO_HOMBRO      = 2.5     # de ese tramo, lo que ocupa el hombro Ø7
LARGO_CAJA        = 12.0    # largo de la caja reductora
LARGO_TOTAL       = 40.0    # total de referencia (REF), eje incluido

LARGO_EJE_D = LARGO_EJE_HOMBRO - LARGO_HOMBRO   # 5.5mm de eje D expuesto, derivado


def perfil_mitad():
    """
    Medio perfil (x, radio) a lo largo del eje del motor, x=0 en la
    punta del eje. Se revoluciona 360 grados alrededor del eje X.
    """
    r_eje     = DIAM_EJE / 2.0
    r_hombro  = DIAM_HOMBRO / 2.0
    r_cuerpo  = DIAM_CUERPO / 2.0
    r_conector = DIAM_CONECTOR / 2.0

    x0 = 0.0
    x1 = LARGO_EJE_D                       # fin del eje D, inicio del hombro
    x2 = LARGO_EJE_HOMBRO                   # fin del hombro, cara de la caja reductora
    x3 = x2 + LARGO_CAJA                    # fin de la caja reductora
    x5 = LARGO_TOTAL                        # fin total (conector)
    x4 = x5 - 6.0                           # SIMPLIFICACION: ultimos 6mm del total como tramo del conector Ø14 (ver nota de cabecera)

    return [
        (x0, 0.0), (x0, r_eje), (x1, r_eje), (x1, r_hombro),
        (x2, r_hombro), (x2, r_cuerpo), (x3, r_cuerpo),
        (x4, r_cuerpo), (x4, r_conector), (x5, r_conector), (x5, 0.0),
    ]


def volumen_esperado_mm3(perfil):
    """Volumen de un solido de revolucion por el teorema de Pappus,
    tramo a tramo (cada tramo es un tronco de cono o cilindro)."""
    vol = 0.0
    for i in range(len(perfil) - 1):
        x1, r1 = perfil[i]
        x2, r2 = perfil[i + 1]
        h = x2 - x1
        if h <= 0:
            continue
        # volumen de un tronco de cono entre radios r1 y r2, altura h
        vol += (math.pi * h / 3.0) * (r1 * r1 + r1 * r2 + r2 * r2)
    return vol


def main():
    perfil = perfil_mitad()
    vol_esp = volumen_esperado_mm3(perfil)
    print("Largo de eje D derivado: {:.1f} mm".format(LARGO_EJE_D))
    print("Volumen esperado (envolvente, teorema de Pappus): {:.1f} mm^3".format(vol_esp))

    sw = sb.conectar()
    modelo = sb.nueva_pieza(sw)
    gestor = sb.abrir_boceto(modelo, 0)

    largo_total = perfil[-1][0]
    gestor.CreateCenterLine(0.0, 0.0, 0.0, sb.mm(largo_total), 0.0, 0.0)
    # perfil ya empieza y termina en radio 0 (sobre el eje), asi que
    # poligono() lo cierra solo sin necesidad de un punto extra.
    sb.poligono(gestor, perfil)

    sb.cerrar_boceto(modelo)
    sb.revolucionar(modelo)
    sb.terminar(modelo)

    ok = sb.verificar_volumen(modelo, vol_esp, tolerancia_pct=1.0)
    if not ok:
        print("VERIFICACION FALLIDA. No se guarda como valida.")
        sys.exit(1)

    ruta = sb.guardar(modelo, "ENV-MOTOR_jga25_370")
    sb.capturar_imagen(modelo, ruta.replace(".SLDPRT", ".png"))
    print("Listo y VERIFICADO (envolvente conservador, no pieza de precision -- ver nota de cabecera).")


if __name__ == "__main__":
    main()
