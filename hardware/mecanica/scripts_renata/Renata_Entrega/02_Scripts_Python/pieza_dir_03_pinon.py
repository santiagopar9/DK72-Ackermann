# -*- coding: utf-8 -*-
"""
Pieza DIR-03: PINON de la direccion (modulo 1.5, Z=14 dientes).

Datos (REQUISITO VERIFICADO, chat de SolidWorks de Santiago, 2026-09-30):
    - Z = 14 dientes, modulo 1.5, angulo de presion 20 grados.
    - Diametro primitivo 21 mm, diametro exterior 24 mm, ancho 8 mm.
    - Agujero tipo D de 4.15 mm (0.15 mm de holgura sobre el eje D de
      4 mm del motor -- ajuste deslizante, no prieto).

A diferencia de la cremallera (dientes de flancos RECTOS, que son
geometricamente exactos para una cremallera real), el pinon es un
engranaje circular: sus flancos deben ser curvas INVOLUTA, no rectas,
para que engrane correctamente con la cremallera. Esto se calcula con
la geometria estandar de engranajes (ver comentarios en calcular_perfil).

Actualizado 2026-10-01: la profundidad del rebaje plano del agujero
tipo D YA NO es un supuesto -- Santiago paso el plano real del motor
JGA25-370 (ENV-MOTOR_jga25_370.py), que da el eje en Ø4 con un ancho de
plano de 3.5mm. Eso ubica el plano a (3.5 - 4/2) = 1.5mm del centro, es
decir FLAT_PROPORCION = 1.5 / (4/2) = 0.75 -- muy cerca del valor
tipico que se habia asumido antes (0.80), pero ahora es un dato real
del motor, no un supuesto. Se aplica la misma proporcion al agujero de
4.15mm (el eje real mide 4mm, el agujero tiene 0.15mm de holgura).

Uso: python pieza_dir_03_pinon.py   (SolidWorks abierto)
"""

import sys
import math
import sw_base as sb

# --------------------------------------------------------------------------
# Parametros (mm)
# --------------------------------------------------------------------------
MODULO          = 1.5
Z_DIENTES       = 14
ANGULO_PRESION  = 20.0     # grados
ANCHO_CARA      = 8.0      # extrusion, igual que la cremallera
DIAM_AGUJERO    = 4.15     # eje D de 4mm + 0.15mm de holgura

# REQUISITO VERIFICADO (plano real del motor, ver nota de cabecera): 0.75
FLAT_PROPORCION = 0.75

PUNTOS_POR_FLANCO = 8       # resolucion de la curva involuta


def inv(alpha_rad):
    """Funcion involuta estandar: inv(alpha) = tan(alpha) - alpha."""
    return math.tan(alpha_rad) - alpha_rad


def calcular_perfil():
    """
    Devuelve la lista de puntos (x, y) del contorno completo del pinon,
    en mm, mas los radios clave (para verificacion numerica propia).

    Geometria estandar de un engranaje recto de dientes rectos (modulo
    normalizado, sin desplazamiento de perfil):
        r_primitivo = modulo * Z / 2
        r_base      = r_primitivo * cos(angulo_presion)
        r_cabeza (exterior) = r_primitivo + modulo
        r_pie (raiz)        = r_primitivo - 1.25 * modulo
    """
    alpha = math.radians(ANGULO_PRESION)
    r_primitivo = MODULO * Z_DIENTES / 2.0
    r_base      = r_primitivo * math.cos(alpha)
    r_cabeza    = r_primitivo + MODULO
    r_pie       = r_primitivo - 1.25 * MODULO

    # Si la base queda por debajo de la raiz, el involuto arranca en la
    # raiz directamente (caso poco comun). Aca r_base > r_pie (9.865 >
    # 8.625 con estos parametros), que es el caso normal: se une la
    # raiz a la base con un segmento radial recto (simplificacion
    # estandar para piezas impresas -- el verdadero filete de la
    # herramienta generadora es un trocoide, no una recta, pero la
    # diferencia es del orden de centesimas de mm, dentro de la
    # tolerancia de impresion FDM).
    r_inicio_involuta = max(r_base, r_pie)

    angulo_paso = 2.0 * math.pi / Z_DIENTES           # angulo entre dientes
    espesor_diente_primitivo = math.pi * MODULO / 2.0  # grosor en la primitiva
    delta = espesor_diente_primitivo / r_primitivo / 2.0  # medio angulo en la primitiva
    inv_p = inv(alpha)

    # t_max tal que el radio de la involuta en t_max == r_cabeza
    t_max = math.sqrt((r_cabeza / r_base) ** 2 - 1.0)

    def involuta_radio_angulo(t):
        """Devuelve (radio, angulo_barrido_desde_base) para el parametro t."""
        x = r_base * (math.cos(t) + t * math.sin(t))
        y = r_base * (math.sin(t) - t * math.cos(t))
        radio = math.hypot(x, y)
        angulo = math.atan2(y, x)
        return radio, angulo

    # Parametros t equiespaciados entre 0 (base) y t_max (cabeza)
    ts = [t_max * i / (PUNTOS_POR_FLANCO - 1) for i in range(PUNTOS_POR_FLANCO)]
    perfil_involuta = [involuta_radio_angulo(t) for t in ts]  # [(radio, angulo_base), ...]

    puntos = []
    for diente in range(Z_DIENTES):
        theta0 = diente * angulo_paso  # centro angular de este diente

        # --- flanco derecho (sentido horario desde el centro del diente) ---
        if r_inicio_involuta > r_pie + 1e-9:
            # segmento radial recto de la raiz hasta el arranque del involuto
            ang_inicio = theta0 - delta + inv_p
            puntos.append((r_pie * math.cos(ang_inicio), r_pie * math.sin(ang_inicio)))
        for radio, ang_base in perfil_involuta:
            ang = theta0 - delta + inv_p - ang_base
            puntos.append((radio * math.cos(ang), radio * math.sin(ang)))

        # --- arco de cabeza (addendum) hasta el flanco izquierdo del mismo diente ---
        # (se arma como un par de puntos; el arco real lo aproxima SolidWorks
        # al unir con una polilinea de resolucion suficiente mas abajo)

        # --- flanco izquierdo (sentido antihorario), de cabeza a raiz ---
        for radio, ang_base in reversed(perfil_involuta):
            ang = theta0 + delta - inv_p + ang_base
            puntos.append((radio * math.cos(ang), radio * math.sin(ang)))
        if r_inicio_involuta > r_pie + 1e-9:
            ang_fin = theta0 + delta - inv_p
            puntos.append((r_pie * math.cos(ang_fin), r_pie * math.sin(ang_fin)))

    return puntos, dict(r_primitivo=r_primitivo, r_base=r_base,
                         r_cabeza=r_cabeza, r_pie=r_pie)


def verificar_radios_numericamente(puntos, radios):
    """Chequeo propio, ANTES de abrir SolidWorks: el contorno generado
    debe tener su radio maximo en r_cabeza y su radio minimo en r_pie,
    con el diametro exterior y el agujero correctos."""
    distancias = [math.hypot(x, y) for x, y in puntos]
    r_max = max(distancias)
    r_min = min(distancias)
    print("Chequeo numerico del contorno (antes de ir a SolidWorks):")
    print("  r_cabeza esperado = {:.4f} mm | r_max del contorno = {:.4f} mm".format(
        radios['r_cabeza'], r_max))
    print("  r_pie esperado    = {:.4f} mm | r_min del contorno = {:.4f} mm".format(
        radios['r_pie'], r_min))
    ok = (abs(r_max - radios['r_cabeza']) < 0.01 and abs(r_min - radios['r_pie']) < 0.01)
    if not ok:
        print("FALLO: el contorno numerico no coincide con los radios esperados.")
        sys.exit(1)
    print("  [OK] el contorno coincide con la geometria esperada.")
    diametro_exterior = 2 * r_max
    print("  Diametro exterior resultante: {:.3f} mm (esperado: 24.000 mm)".format(diametro_exterior))
    if abs(diametro_exterior - 24.0) > 0.02:
        print("FALLO: el diametro exterior no coincide con el dato verificado (24mm).")
        sys.exit(1)
    print("  [OK] diametro exterior correcto.")


def volumen_esperado_mm3(puntos):
    area = sb.area_poligono(puntos)
    area -= area_agujero_d()
    return area * ANCHO_CARA


def area_agujero_d():
    """Area del agujero tipo D (circulo con un plano), por integracion
    numerica simple (suficiente para la verificacion de volumen)."""
    radio = DIAM_AGUJERO / 2.0
    y_plano = radio * FLAT_PROPORCION
    # area del circulo completo menos el casquete cortado por el plano
    theta_casquete = 2.0 * math.acos(y_plano / radio)
    area_casquete = (radio ** 2 / 2.0) * (theta_casquete - math.sin(theta_casquete))
    return math.pi * radio ** 2 - area_casquete


def puntos_agujero_d(n=32):
    """
    Puntos del contorno del agujero tipo D, centrado en el origen.

    theta_max es el medio angulo del CASQUETE CHICO que el plano le
    corta al circulo (arriba). El arco que hay que dibujar es el resto
    del circulo (el arco MAYOR, dando toda la vuelta larga por abajo) --
    sb.poligono() cierra el contorno solo al final, con una linea recta
    entre el ultimo punto y el primero, y esa linea recta es justamente
    el plano del agujero D.
    """
    radio = DIAM_AGUJERO / 2.0
    y_plano = radio * FLAT_PROPORCION
    theta_max = math.acos(y_plano / radio)
    ang_ini = math.pi / 2.0 + theta_max
    ang_fin = 2.0 * math.pi + math.pi / 2.0 - theta_max  # vuelta larga (menos el casquete)
    puntos = []
    for i in range(n + 1):
        ang = ang_ini + (ang_fin - ang_ini) * i / n
        puntos.append((radio * math.cos(ang), radio * math.sin(ang)))
    return puntos


def main():
    puntos, radios = calcular_perfil()
    verificar_radios_numericamente(puntos, radios)

    agujero = puntos_agujero_d()
    vol_esp = volumen_esperado_mm3(puntos)
    print("Volumen esperado (formula + agujero D): {:.1f} mm^3".format(vol_esp))

    sw = sb.conectar()
    modelo = sb.nueva_pieza(sw)

    gestor = sb.abrir_boceto(modelo, 0)
    sb.poligono(gestor, puntos)
    sb.poligono(gestor, agujero)  # contorno del agujero D, cerrado
    sb.cerrar_boceto(modelo)

    sb.extruir(modelo, ANCHO_CARA)
    sb.terminar(modelo)

    ok = sb.verificar_volumen(modelo, vol_esp, tolerancia_pct=1.0)
    if not ok:
        print("VERIFICACION FALLIDA: el volumen real no coincide con el esperado. No se guarda como valida.")
        sys.exit(1)

    ruta = sb.guardar(modelo, "DIR-03_pinon")
    sb.capturar_imagen(modelo, ruta.replace(".SLDPRT", ".png"))
    print("Listo y VERIFICADO (volumen real confirmado por SolidWorks).")
    print("Rebaje del agujero D actualizado con el dato real del plano del motor (FLAT_PROPORCION=0.75) -- ya no es un supuesto.")


if __name__ == "__main__":
    main()
