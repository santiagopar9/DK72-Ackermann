# -*- coding: utf-8 -*-
"""
sw_base.py - Libreria comun para generar piezas del carro Ackermann en
SolidWorks desde Python (pywin32).

Convenciones del proyecto:
    - Todas las medidas de los scripts se dan en MILIMETROS. Esta libreria
      las convierte a metros, que es lo que exige la API de SolidWorks.
    - Cada pieza se guarda como archivo .SLDPRT independiente dentro de la
      subcarpeta "piezas" (junto a los scripts). El ensamble lo hace
      Santiago manualmente en SolidWorks.
    - Los bocetos se dibujan en el plano Alzado (Front): X horizontal,
      Y vertical. La extrusion crece en +Z (hacia atras del plano Alzado).
"""

import os
import sys
import math
import pywintypes      # Para capturar errores COM
import win32com.client # Puente hacia la API COM de SolidWorks


def mm(valor):
    """Convierte milimetros a metros (unidad interna de la API)."""
    return valor / 1000.0


def obtener(objeto, nombre):
    """
    Lee un miembro de la API sin argumentos, sin importar si pywin32 lo
    trata como metodo (con parentesis) o como propiedad (sin parentesis).
    """
    try:
        return getattr(objeto, nombre)()
    except (pywintypes.com_error, TypeError):
        return getattr(objeto, nombre)


def conectar():
    """Conecta con SolidWorks (debe estar abierto) y lo hace visible."""
    sw = win32com.client.Dispatch("SldWorks.Application")
    sw.Visible = True
    return sw


def nueva_pieza(sw):
    """Crea una pieza nueva con la plantilla por defecto y la devuelve."""
    plantilla = sw.GetUserPreferenceStringValue(8)  # 8 = plantilla de pieza
    if not plantilla:
        print("No se encontro la plantilla de pieza por defecto.")
        sys.exit(1)
    sw.NewDocument(plantilla, 0, 0.0, 0.0)
    modelo = sw.ActiveDoc
    if modelo is None:
        print("No se pudo crear o recuperar el documento nuevo.")
        sys.exit(1)
    return modelo


def buscar_plano(modelo, indice):
    """
    Devuelve el plano de referencia numero 'indice'
    (0 = Alzado/Front, 1 = Planta/Top, 2 = Vista lateral/Right).
    Busca por tipo de operacion, asi funciona en cualquier idioma.
    """
    operacion = obtener(modelo, "FirstFeature")
    contador = 0
    limite = 100  # Proteccion contra bucles infinitos
    while operacion is not None and limite > 0:
        limite -= 1
        if obtener(operacion, "GetTypeName2") == "RefPlane":
            if contador == indice:
                return operacion
            contador += 1
        operacion = obtener(operacion, "GetNextFeature")
    return None


def abrir_boceto(modelo, indice_plano=0):
    """
    Abre un boceto nuevo sobre un plano base y devuelve el SketchManager.

    Se desactiva "AddToDB" (la inferencia automatica de relaciones de
    SolidWorks: fusionar puntos cercanos, detectar coincidencias,
    horizontal/vertical, etc.) mientras se crea geometria por API. Con
    contornos de muchos puntos (como el perfil involuta de un engranaje)
    esa inferencia automatica puede fusionar vertices que NO deberian
    fusionarse, partiendo un unico contorno cerrado en varios contornos
    chicos sueltos -- se confirmo esto con GetSketchContours() antes de
    aplicar este fix (un contorno de 140 puntos aparecia como 26
    contornos distintos). Se reactiva al cerrar el boceto.
    """
    plano = buscar_plano(modelo, indice_plano)
    if plano is None:
        print("No se encontro el plano de referencia.")
        sys.exit(1)
    modelo.ClearSelection2(True)
    plano.Select2(False, 0)
    gestor = modelo.SketchManager
    gestor.InsertSketch(True)
    gestor.AddToDB = True
    gestor.DisplayWhenAdded = False
    return gestor


def poligono(gestor, puntos_mm):
    """
    Dibuja un contorno CERRADO uniendo los puntos (x, y) en orden y
    cerrando del ultimo al primero. Puntos en milimetros.
    """
    n = len(puntos_mm)
    for i in range(n):
        xa, ya = puntos_mm[i]
        xb, yb = puntos_mm[(i + 1) % n]
        gestor.CreateLine(mm(xa), mm(ya), 0.0, mm(xb), mm(yb), 0.0)


def circulo(gestor, cx_mm, cy_mm, radio_mm):
    """Dibuja un circulo (agujero si queda dentro de otro contorno)."""
    gestor.CreateCircleByRadius(mm(cx_mm), mm(cy_mm), 0.0, mm(radio_mm))


def cerrar_boceto(modelo):
    """Cierra el boceto abierto (y reactiva AddToDB, ver abrir_boceto)."""
    gestor = modelo.SketchManager
    gestor.AddToDB = False
    gestor.DisplayWhenAdded = True
    gestor.InsertSketch(True)


def extruir(modelo, profundidad_mm):
    """
    Extruye el ultimo boceto (profundidad en mm) con FeatureExtrusion2.

    Esta funcion tiene muchos argumentos y no se sabe la cantidad exacta
    que pide SolidWorks 2025, asi que se prueban varias (23 primero, que
    es la forma de la grabadora de macros). Imprime cual funciono.
    """
    base = [
        True, False, False,       # Sd (un solo sentido), Flip, Dir
        0, 0,                      # T1, T2 (0 = ciega / blind)
        mm(profundidad_mm), 0.0,   # D1 (profundidad), D2
        False, False, False, False, # Dchk1, Dchk2, Ddir1, Ddir2
        0.0, 0.0,                  # Dang1, Dang2 (sin angulo de salida)
        False, False,              # OffsetReverse1, OffsetReverse2
        False, False,              # TranslateSurface1, TranslateSurface2
        True, True, True,          # Merge y banderas de seleccion
        0, 0.0, False              # T0 (plano del boceto), StartOffset, Flip
    ]
    for cantidad in (23, 22, 24, 21):
        argumentos = base[:cantidad]
        while len(argumentos) < cantidad:
            argumentos.append(False)

        # Volver a seleccionar el boceto (ultima operacion del arbol) en cada intento
        modelo.ClearSelection2(True)
        boceto = modelo.FeatureByPositionReverse(0)
        boceto.Select2(False, 0)

        try:
            resultado = modelo.FeatureManager.FeatureExtrusion2(*argumentos)
        except pywintypes.com_error as error:
            print("  extrusion con {} argumentos: error COM {}".format(
                cantidad, error.args[0]))
            continue
        if resultado is not None:
            print("  extrusion con {} argumentos: funciono".format(cantidad))
            return resultado
        else:
            print("  extrusion con {} argumentos: devolvio None (sin error COM, pero no genero nada)".format(cantidad))
    print("La extrusion fallo con todas las cantidades de argumentos.")
    sys.exit(1)


def revolucionar(modelo, angulo_rad=2.0 * 3.14159265358979):
    """
    Revoluciona el ultimo boceto (un perfil + una linea de centro,
    creada con gestor.CreateCenterLine) con FeatureRevolve2. Mismo
    patron que extruir(): se prueban varias cantidades de argumentos
    porque la cantidad exacta que pide cada version de SolidWorks no
    esta documentada de forma confiable.
    """
    base = [
        True,                      # SingleDir: un solo sentido
        True,                      # IsSolid
        False,                     # IsThin
        False,                     # IsCut
        False,                     # ReverseDir
        False,                     # BothDirectionUpToSameEntity
        0, 0,                      # Dir1Type, Dir2Type (0 = angulo dado)
        angulo_rad, 0.0,           # Dir1Angle, Dir2Angle
        False, False,              # OffsetReverse1, OffsetReverse2
        0.0, 0.0,                  # OffsetDistance1, OffsetDistance2
        0,                         # ThinType
        0.0, 0.0,                  # ThinThickness1, ThinThickness2
        True, True, True           # Merge, UseFeatScope, UseAutoSelect
    ]
    for cantidad in (20, 19, 21, 18):
        argumentos = base[:cantidad]
        while len(argumentos) < cantidad:
            argumentos.append(False)

        modelo.ClearSelection2(True)
        boceto = modelo.FeatureByPositionReverse(0)
        boceto.Select2(False, 0)

        try:
            resultado = modelo.FeatureManager.FeatureRevolve2(*argumentos)
        except pywintypes.com_error as error:
            print("  revolucion con {} argumentos: error COM {}".format(
                cantidad, error.args[0]))
            continue
        if resultado is not None:
            print("  revolucion con {} argumentos: funciono".format(cantidad))
            return resultado
        else:
            print("  revolucion con {} argumentos: devolvio None (sin error COM, pero no genero nada)".format(cantidad))
    print("La revolucion fallo con todas las cantidades de argumentos.")
    sys.exit(1)


def area_poligono(puntos_mm):
    """Area de un poligono simple por la formula del cordon (mm^2)."""
    suma = 0.0
    n = len(puntos_mm)
    for i in range(n):
        x1, y1 = puntos_mm[i]
        x2, y2 = puntos_mm[(i + 1) % n]
        suma += x1 * y2 - x2 * y1
    return abs(suma) / 2.0


def guardar(modelo, nombre_archivo):
    """
    Guarda la pieza como .SLDPRT en la subcarpeta "piezas" que esta junto
    a los scripts. Si el guardado automatico falla, la pieza queda abierta
    en SolidWorks y se puede guardar con Ctrl+S.
    """
    carpeta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "piezas")
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, nombre_archivo + ".SLDPRT")
    try:
        # SaveAs3(nombre, version, opciones): 0 = version actual, 2 = silencioso
        codigo = modelo.SaveAs3(ruta, 0, 2)
        print("Guardado en: {} (codigo {})".format(ruta, codigo))
    except pywintypes.com_error as error:
        print("No se pudo guardar automaticamente (error COM {}).".format(
            error.args[0]))
        print("La pieza sigue abierta: guardala con Ctrl+S en:", ruta)
    return ruta


def terminar(modelo):
    """Reconstruye el modelo y ajusta la vista."""
    modelo.ForceRebuild3(True)
    modelo.ViewZoomtofit2()


def volumen_real_mm3(modelo):
    """
    Lee el volumen REAL de la pieza activa, calculado por el propio
    SolidWorks (segundo metodo independiente, no el mismo calculo que
    ya hizo el script que genero la geometria). Formato de
    GetMassProperties() confirmado numericamente en esta instalacion:
    datos[3] = Volumen en m^3.
    """
    datos = obtener(modelo, "GetMassProperties")
    volumen_m3 = datos[3]
    return volumen_m3 * 1000.0 ** 3


def verificar_volumen(modelo, volumen_esperado_mm3, tolerancia_pct=0.5):
    """
    Compara el volumen esperado (calculado por formula, en el script)
    contra el volumen real que reporta SolidWorks. Imprime el resultado
    y devuelve True/False -- no se declara una pieza "verificada" sin
    que esto pase.
    """
    real = volumen_real_mm3(modelo)
    diferencia_pct = abs(real - volumen_esperado_mm3) / volumen_esperado_mm3 * 100.0
    ok = diferencia_pct <= tolerancia_pct
    estado = "OK" if ok else "FALLO"
    print("[{}] Volumen esperado (formula): {:.1f} mm^3 | Volumen real (SolidWorks): {:.1f} mm^3 | diferencia: {:.3f}%".format(
        estado, volumen_esperado_mm3, real, diferencia_pct))
    return ok


def capturar_imagen(modelo, ruta_png, ancho=1200, alto=900):
    """
    Guarda una imagen PNG real de la vista actual del modelo (para la
    carpeta 01_Imagenes/piezas). SaveBMP de la API siempre escribe un
    BMP real sin importar la extension que se le pida -- por eso se
    guarda primero como .bmp y se convierte a .png de verdad con
    Pillow, en vez de simplemente renombrar el archivo (eso dejaria un
    .png que en realidad es un BMP, como paso en el primer intento).
    """
    ruta_bmp = ruta_png[:-4] + ".bmp" if ruta_png.lower().endswith(".png") else ruta_png + ".bmp"
    try:
        modelo.ViewZoomtofit2()
        ok = modelo.SaveBMP(ruta_bmp, ancho, alto)
        if not ok:
            print("SaveBMP devolvio False, no se genero la imagen:", ruta_bmp)
            return False
    except pywintypes.com_error as error:
        print("No se pudo capturar la imagen (error COM {}): {}".format(
            error.args[0], ruta_bmp))
        return False

    try:
        from PIL import Image
        Image.open(ruta_bmp).save(ruta_png)
        os.remove(ruta_bmp)
        print("Imagen guardada en:", ruta_png)
        return True
    except Exception as error:
        print("Se genero el BMP pero no se pudo convertir a PNG ({}): {}".format(
            error, ruta_bmp))
        return False
