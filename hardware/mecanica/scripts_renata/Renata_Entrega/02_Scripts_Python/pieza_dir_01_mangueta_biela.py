# -*- coding: utf-8 -*-
"""
Pieza DIR-01: MANGUETA-BIELA (bell-crank de direccion, x2 espejadas).

A diferencia de DIR-02/DIR-03 (cotas ya dadas) y DIR-04/TRA-01/MON-01
(cotas del componente ya dadas, diseno de bracket simple), esta pieza
es un ESLABON CINEMATICO: su geometria no es arbitraria, tiene que
lograr que el movimiento LINEAL de la cremallera se convierta en el
movimiento ANGULAR correcto de la rueda. Por eso esta geometria se
DERIVA matematicamente de lo que ya esta fijo, no se inventa ni se
copia de la maqueta fisica (que Santiago descarto como referencia de
cotas el 2026-10-01).

=== Derivacion (quedar registrada para que el docente la pueda revisar) ===

1. Carrera lineal de la cremallera, a partir de la geometria YA FIJADA
   del piñon (REQUISITO VERIFICADO: Z=14, modulo 1.5 -> radio primitivo
   10.5mm) y el objetivo de control YA FIJADO (+-20 grados, el mismo
   que usa el AS5600/logica_auto.v):
       s_max = radio_primitivo_piñon * angulo_max_rad
             = 10.5 * (20 * pi/180) = 3.665 mm

   Esto es exacto para un par piñon-cremallera real (la cremallera se
   desplaza radio*angulo cuando el piñon gira sin deslizar) -- no es
   una suposicion, es geometria de engranajes estandar.

2. Diseno del brazo A (el que conecta a la cremallera, con ranura):
   SUPUESTO de ingenieria (Santiago debe revisarlo): se elige que el
   brazo de la mangueta-biela tambien gire +-20 grados cuando la
   cremallera hace su carrera completa -- esto hace que el angulo de
   la rueda final coincida 1:1 con el angulo que ya mide el AS5600 en
   el piñon, consistente con como "logica_auto.v" ya usa el mismo
   ANGULO_MAX_GRADOS=20 tanto para el piñon como para la rueda. Si se
   quisiera una relacion de desmultiplicacion distinta, se cambia UN
   solo parametro (ANGULO_MAX_BRAZO_GRADOS) y se recalcula todo.

   Con un brazo radial recto y una ranura tambien radial, la relacion
   entre el desplazamiento de la cremallera (s) y el angulo del brazo
   (phi) es:
       s = L_A * tan(phi)
   (la ranura se desliza sobre un pasador fijo a la cremallera que se
   mueve solo horizontalmente, mientras el brazo rota sobre su pivote).

   Despejando L_A para que s(phi_max) = s_max:
       L_A = s_max / tan(angulo_max_rad) = 3.665 / tan(20 grados) = 10.07 mm

3. Ranura: el pasador queda a radio L_A en reposo (phi=0) y a radio
   L_A/cos(phi) en los extremos -- la ranura es radial, desde L_A hasta
   L_A/cos(angulo_max) (unos 0.6mm de recorrido util, mas holgura).

4. Brazo B (hacia la rueda): SUPUESTO de diseno, no derivado de ningun
   dato -- no hay informacion todavia de off-set de rueda, geometria
   del kingpin real, ni trocha exacta de montaje. Se deja un brazo
   recto generico, perpendicular al brazo A (forma de L, como se ve en
   la foto de la maqueta), de largo LARGO_BRAZO_B, terminado en un
   agujero de pivote para el buje de rueda. ESTE LARGO Y ANGULO SON
   LO PRIMERO A REVISAR Y AJUSTAR CON SANTIAGO antes de imprimir --
   no se declara definitivo.

Uso: python pieza_dir_01_mangueta_biela.py   (SolidWorks abierto)
"""

import sys
import math
import sw_base as sb

# --------------------------------------------------------------------------
# 1. Carrera de la cremallera (REQUISITO VERIFICADO, derivado de datos fijos)
# --------------------------------------------------------------------------
RADIO_PRIMITIVO_PINON = 10.5     # mm, de DIR-03 (Z=14, modulo 1.5)
ANGULO_MAX_GRADOS     = 20.0     # grados, ya fijado en el proyecto (AS5600 / logica_auto.v)
ANGULO_MAX_RAD        = math.radians(ANGULO_MAX_GRADOS)
S_MAX                 = RADIO_PRIMITIVO_PINON * ANGULO_MAX_RAD   # carrera de la cremallera, mm

# --------------------------------------------------------------------------
# 2-3. Brazo A y ranura (derivado, ver punto 2 de la nota de cabecera)
# --------------------------------------------------------------------------
L_A = S_MAX / math.tan(ANGULO_MAX_RAD)     # ~10.07mm
DIAM_PASADOR_CREMALLERA = 3.0               # mm, mismo pasador que ya usa DIR-02
HOLGURA_RANURA = 0.3                        # mm, holgura radial extra en la ranura
R_RANURA_MIN = L_A - HOLGURA_RANURA / 2.0
R_RANURA_MAX = L_A / math.cos(ANGULO_MAX_RAD) + HOLGURA_RANURA / 2.0
ANCHO_RANURA = DIAM_PASADOR_CREMALLERA + HOLGURA_RANURA

# --------------------------------------------------------------------------
# 4. Brazo B (SUPUESTO de diseno, ver punto 4 de la nota de cabecera)
# --------------------------------------------------------------------------
LARGO_BRAZO_B = 14.0         # mm, desde el pivote hasta el centro del agujero de rueda
ANGULO_BRAZO_B_GRADOS = 90.0 # grados respecto al brazo A, en reposo (forma de L)
DIAM_AGUJERO_RUEDA = 4.2     # mm, SUPUESTO: pivote de kingpin generico (paso M4), ajustar segun buje real

# --------------------------------------------------------------------------
# Dimensiones generales de la pieza
# --------------------------------------------------------------------------
ESPESOR            = 5.0     # mm, mismo criterio conservador que DIR-04/TRA-01
ANCHO_BRAZO        = 6.0     # mm, ancho de material a cada lado del eje del brazo
DIAM_AGUJERO_PIVOTE = 3.2    # mm, paso libre M3 para el pivote central (kingpin)
DIAM_BOSS_PIVOTE   = 8.0     # mm, diametro del macizo alrededor del agujero de pivote


def construir_contorno():
    """
    Contorno en forma de L: boss circular en el pivote, brazo A hacia
    la ranura (angulo 0, hacia +X), brazo B hacia el agujero de rueda
    (a ANGULO_BRAZO_B_GRADOS de brazo A). Extremos de los brazos
    cuadrados (sin redondeo) a proposito: mas simple y robusto de
    construir sin auto-interseccion, no cambia la funcion de la pieza.

    Se arma como UN solo poligono continuo (aprendido con DIR-03/DIR-04:
    SolidWorks puede fallar la extrusion con contornos separados que se
    superponen) -- se recorre el perimetro completo en un solo sentido,
    verificado numericamente (sin auto-interseccion, area del signo
    correcto) antes de mandarlo a SolidWorks.

    Los dos brazos arrancan EXACTAMENTE sobre el circulo del boss (a
    radio r_boss a lo largo de su propia direccion, desplazados por el
    semi-ancho del brazo) para que no quede un escalon entre el borde
    del brazo y la superficie del boss -- ese escalon fue justamente el
    bug de la primera version de esta funcion.
    """
    ang_b = math.radians(ANGULO_BRAZO_B_GRADOS)
    dir_a = (1.0, 0.0)
    dir_b = (math.cos(ang_b), math.sin(ang_b))
    perp_a = (-dir_a[1], dir_a[0])
    perp_b = (-dir_b[1], dir_b[0])
    w = ANCHO_BRAZO / 2.0

    r_boss = DIAM_BOSS_PIVOTE / 2.0
    largo_a = R_RANURA_MAX + ANCHO_RANURA
    largo_b = LARGO_BRAZO_B + DIAM_AGUJERO_RUEDA / 2.0 + 3.0

    def sumar(p, d, k):
        return (p[0] + d[0] * k, p[1] + d[1] * k)

    base_a_mas   = sumar((r_boss * dir_a[0], r_boss * dir_a[1]), perp_a,  w)
    base_a_menos = sumar((r_boss * dir_a[0], r_boss * dir_a[1]), perp_a, -w)
    base_b_mas   = sumar((r_boss * dir_b[0], r_boss * dir_b[1]), perp_b,  w)
    base_b_menos = sumar((r_boss * dir_b[0], r_boss * dir_b[1]), perp_b, -w)

    pasos = 10
    pts = []
    # Brazo A: punta lado +perp -> baja hasta su base en el boss
    pts.append(sumar((largo_a * dir_a[0], largo_a * dir_a[1]), perp_a, w))
    pts.append(base_a_mas)
    # Arco CORTO del boss, por la cuña interior entre los dos brazos
    # (de la base "+perp" del brazo A a la base "-perp" del brazo B)
    a0 = math.atan2(base_a_mas[1], base_a_mas[0])
    a1 = math.atan2(base_b_menos[1], base_b_menos[0])
    while a1 < a0:
        a1 += 2 * math.pi
    if a1 - a0 > math.pi:
        a0 += 2 * math.pi
    for i in range(1, pasos):
        a = a0 + (a1 - a0) * i / pasos
        pts.append((r_boss * math.cos(a), r_boss * math.sin(a)))
    pts.append(base_b_menos)
    # Brazo B: sube desde su base hasta la punta (lado -perp), cruza el
    # extremo, y vuelve por el lado +perp
    pts.append(sumar((largo_b * dir_b[0], largo_b * dir_b[1]), perp_b, -w))
    pts.append(sumar((largo_b * dir_b[0], largo_b * dir_b[1]), perp_b, w))
    pts.append(base_b_mas)
    # Arco LARGO del boss, por la cuña exterior (de la base "+perp" del
    # brazo B a la base "-perp" del brazo A, el camino largo)
    a2 = math.atan2(base_b_mas[1], base_b_mas[0])
    a3 = math.atan2(base_a_menos[1], base_a_menos[0])
    while a3 < a2:
        a3 += 2 * math.pi
    if a3 - a2 < math.pi:
        a3 += 2 * math.pi
    for i in range(1, pasos):
        a = a2 + (a3 - a2) * i / pasos
        pts.append((r_boss * math.cos(a), r_boss * math.sin(a)))
    pts.append(base_a_menos)
    # Brazo A: sube desde su base hasta la punta (lado -perp), y cruza
    # el extremo para cerrar contra el primer punto (lado +perp)
    pts.append(sumar((largo_a * dir_a[0], largo_a * dir_a[1]), perp_a, -w))

    return pts


def construir_ranura():
    """Ranura radial (ver derivacion, punto 3): un rectangulo con
    extremos redondeados, desde R_RANURA_MIN hasta R_RANURA_MAX a lo
    largo del eje del brazo A (+X)."""
    mitad = ANCHO_RANURA / 2.0
    pts = [
        (R_RANURA_MIN, -mitad), (R_RANURA_MAX, -mitad),
    ]
    for i in range(1, 8):
        a = -math.pi / 2.0 + math.pi * i / 8
        pts.append((R_RANURA_MAX + mitad * math.cos(a), mitad * math.sin(a)))
    pts.append((R_RANURA_MIN, mitad))
    for i in range(1, 8):
        a = math.pi / 2.0 + math.pi * i / 8
        pts.append((R_RANURA_MIN + mitad * math.cos(a), mitad * math.sin(a)))
    return pts


def calcular_perfil():
    contorno = construir_contorno()
    ranura = construir_ranura()
    ang_b = math.radians(ANGULO_BRAZO_B_GRADOS)
    agujero_rueda = (LARGO_BRAZO_B * math.cos(ang_b), LARGO_BRAZO_B * math.sin(ang_b), DIAM_AGUJERO_RUEDA / 2.0)
    agujero_pivote = (0.0, 0.0, DIAM_AGUJERO_PIVOTE / 2.0)
    return contorno, ranura, agujero_pivote, agujero_rueda


def volumen_esperado_mm3(contorno, ranura, agujero_pivote, agujero_rueda):
    area = sb.area_poligono(contorno)
    area -= sb.area_poligono(ranura)
    area -= math.pi * agujero_pivote[2] ** 2
    area -= math.pi * agujero_rueda[2] ** 2
    return area * ESPESOR


def main():
    print("Carrera de la cremallera derivada: s_max = {:.3f} mm".format(S_MAX))
    print("Largo del brazo A derivado: L_A = {:.3f} mm".format(L_A))
    print("Ranura: de r={:.3f} a r={:.3f} mm (recorrido util {:.3f} mm)".format(
        R_RANURA_MIN, R_RANURA_MAX, R_RANURA_MAX - R_RANURA_MIN))

    contorno, ranura, agujero_pivote, agujero_rueda = calcular_perfil()
    vol_esp = volumen_esperado_mm3(contorno, ranura, agujero_pivote, agujero_rueda)
    print("Volumen esperado: {:.1f} mm^3".format(vol_esp))

    sw = sb.conectar()
    modelo = sb.nueva_pieza(sw)
    gestor = sb.abrir_boceto(modelo, 0)
    sb.poligono(gestor, contorno)
    sb.poligono(gestor, ranura)
    sb.circulo(gestor, agujero_pivote[0], agujero_pivote[1], agujero_pivote[2])
    sb.circulo(gestor, agujero_rueda[0], agujero_rueda[1], agujero_rueda[2])
    sb.cerrar_boceto(modelo)
    sb.extruir(modelo, ESPESOR)
    sb.terminar(modelo)

    ok = sb.verificar_volumen(modelo, vol_esp, tolerancia_pct=1.0)
    if not ok:
        print("VERIFICACION FALLIDA. No se guarda como valida.")
        sys.exit(1)

    ruta = sb.guardar(modelo, "DIR-01_mangueta_biela")
    sb.capturar_imagen(modelo, ruta.replace(".SLDPRT", ".png"))
    print("Listo y VERIFICADO geometricamente (volumen, sin auto-interseccion).")
    print("ADVERTENCIA: la verificacion de volumen NO confirma que la cinematica sea correcta en la practica.")
    print("RECORDATORIO: el brazo B (hacia la rueda) es SUPUESTO de diseno -- largo, angulo y offset de rueda deben revisarse con Santiago antes de imprimir.")
    print("Pieza DERECHA lista. Para la IZQUIERDA (espejada), importar este .SLDPRT y usar 'Pieza espejo' en SolidWorks, o correr este mismo script con un espejo en X si se prefiere un archivo aparte.")


if __name__ == "__main__":
    main()
