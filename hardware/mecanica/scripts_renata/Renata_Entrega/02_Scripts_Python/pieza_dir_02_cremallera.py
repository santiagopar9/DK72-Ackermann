# -*- coding: utf-8 -*-
"""
Pieza DIR-02: CREMALLERA de la direccion (modulo 1.5, 28 dientes).

Datos tomados del rediseno mecanico del proyecto (REQUISITO VERIFICADO,
chat de SolidWorks de Santiago, 2026-09-30):
    - Largo 158 mm, alto 12 mm (incluye dientes), ancho de cara 8 mm.
    - 28 dientes, modulo 1.5, angulo de presion 20 grados.
    - Dos pasadores de 3 mm separados 142.9 mm entre ejes (se modelan
      como agujeros pasantes de 3 mm donde entra un pasador/tornillo M3).

Orientacion en el boceto (plano Alzado):
    - X = largo de la cremallera (0 a 158).
    - Y = alto (0 = cara plana inferior, 12 = punta de los dientes).
    - La extrusion de 8 mm es el ancho de cara; los agujeros de pasador
      quedan a lo largo de ese espesor.
    - Origen en la esquina inferior izquierda de la pieza.

Uso: python pieza_dir_02_cremallera.py   (SolidWorks abierto)
"""

import sys
import math
import sw_base as sb

# --------------------------------------------------------------------------
# Parametros (mm)
# --------------------------------------------------------------------------
LARGO            = 158.0   # Largo total
ALTO             = 12.0    # Alto total (hasta la punta del diente)
ANCHO_CARA       = 8.0     # Espesor de la extrusion
MODULO           = 1.5     # Modulo del dentado
N_DIENTES        = 28      # Cantidad de dientes
ANGULO_PRESION   = 20.0    # Angulo de presion en grados
DIAM_PASADOR     = 3.0     # Diametro de los agujeros de pasador
DIST_PASADORES   = 142.9   # Distancia entre ejes de los pasadores


def calcular_perfil():
    """Devuelve (puntos del contorno, lista de centros de agujeros) en mm."""
    paso = math.pi * MODULO                    # Paso circular
    addendum = MODULO                           # Altura de cabeza = 1 m
    dedendum = 1.25 * MODULO                     # Altura de pie = 1.25 m
    tan_a = math.tan(math.radians(ANGULO_PRESION))

    y_punta = ALTO                               # Punta del diente
    y_primitiva = ALTO - addendum                # Linea primitiva
    y_raiz = y_primitiva - dedendum              # Fondo entre dientes

    # Semiancho del diente en la punta y en la raiz (flancos rectos)
    semi_primitiva = paso / 4.0                  # Paso/2 en la primitiva
    semi_punta = semi_primitiva - addendum * tan_a
    semi_raiz = semi_primitiva + dedendum * tan_a

    # Zona dentada centrada en el largo total
    x_ini = (LARGO - N_DIENTES * paso) / 2.0
    x_fin = x_ini + N_DIENTES * paso

    puntos = [
        (0.0, 0.0),             # Esquina inferior izquierda
        (0.0, ALTO),             # Sube por el extremo izquierdo
        (x_ini, ALTO),           # Hasta el inicio de la zona dentada
        (x_ini, y_raiz),         # Baja al fondo del primer espacio
    ]
    for i in range(N_DIENTES):
        xc = x_ini + paso / 2.0 + i * paso    # Centro del diente i
        puntos.append((xc - semi_raiz, y_raiz))    # Base izquierda
        puntos.append((xc - semi_punta, y_punta))  # Punta izquierda
        puntos.append((xc + semi_punta, y_punta))  # Punta derecha
        puntos.append((xc + semi_raiz, y_raiz))    # Base derecha
    puntos.append((x_fin, y_raiz))      # Fondo del ultimo espacio
    puntos.append((x_fin, ALTO))        # Sube al final de la zona dentada
    puntos.append((LARGO, ALTO))        # Extremo derecho, arriba
    puntos.append((LARGO, 0.0))         # Esquina inferior derecha

    # Agujeros de pasador: simetricos respecto al centro de la cremallera
    y_agujero = y_raiz / 2.0                       # Centrados bajo el fondo dentado
    x_a = (LARGO - DIST_PASADORES) / 2.0
    x_b = x_a + DIST_PASADORES
    agujeros = [(x_a, y_agujero), (x_b, y_agujero)]
    return puntos, agujeros


def volumen_esperado(puntos, agujeros):
    """Volumen esperado en mm^3 = (area del perfil - agujeros) * espesor."""
    area = sb.area_poligono(puntos)
    area -= len(agujeros) * math.pi * (DIAM_PASADOR / 2.0) ** 2
    return area * ANCHO_CARA


def main():
    puntos, agujeros = calcular_perfil()
    print("Puntos del perfil: {}".format(len(puntos)))
    print("Volumen esperado: {:.1f} mm^3".format(
        volumen_esperado(puntos, agujeros)))

    sw = sb.conectar()
    modelo = sb.nueva_pieza(sw)

    # Boceto: contorno con dientes + dos circulos (agujeros de pasador)
    gestor = sb.abrir_boceto(modelo, 0)
    sb.poligono(gestor, puntos)
    for cx, cy in agujeros:
        sb.circulo(gestor, cx, cy, DIAM_PASADOR / 2.0)
    sb.cerrar_boceto(modelo)

    # Extrusion del espesor (ancho de cara)
    sb.extruir(modelo, ANCHO_CARA)

    sb.terminar(modelo)

    ok = sb.verificar_volumen(modelo, volumen_esperado(puntos, agujeros))
    if not ok:
        print("VERIFICACION FALLIDA: el volumen real no coincide con el esperado. No se guarda como valida.")
        sys.exit(1)

    ruta = sb.guardar(modelo, "DIR-02_cremallera")
    sb.capturar_imagen(modelo, ruta.replace(".SLDPRT", ".png"))
    print("Listo y VERIFICADO (volumen real confirmado por SolidWorks).")


if __name__ == "__main__":
    main()
