# -*- coding: utf-8 -*-
# Pieza C2 - Soportes INTERIORES de las varillas guia de la cremallera (2 piezas simetricas). Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba, cara superior Z = 4.
#
# Las varillas guia ya no cruzan el centro (alli estan el motor de direccion y su abrazadera). Cada lado tiene dos
# varillas de D6 de 47 mm (X = 19.5..66.5 y su simetrica) apoyadas en dos bloques: el EXTERIOR es la Pieza C
# (X = 56..68) y el INTERIOR es esta pieza (X = 17.5..25.5). Las correderas de la cremallera (X = 35..47, carrera
# +-7.5 mm -> 27.5..54.5) quedan 2 mm del bloque interior y 1.5 mm del exterior.
# Cada bloque tiene 2 agujeros de varilla (Z = 10 y 18, D6 + 0.075 press-fit) y una pestaña hacia -Y (detras)
# con un agujero M3 (hacia +Y iria bajo la cremallera, donde la cabeza del tornillo no cabe).
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import caja_agujeros, agujero_x_simetrico

ESP_CHASIS = P.ESP_CHASIS
D_VARILLA = 6.0
HOL_PRESS = 0.075
D_M3_PASA = 3.2
# rev. 3: la cara exterior (X = 27) es el TOPE DURO de la corredera de la cremallera a -+8.0 mm (carrera util 7.5 mm)
X_BLOQUE_I, X_BLOQUE_O = P.X_TOPE_INT - 8.0, P.X_TOPE_INT          # bloque interior (lado +X): 19..27
Y_BLOQUE_0, Y_BLOQUE_1 = P.Y_VARILLA - 5.5, P.Y_VARILLA + 5.5     # 11 mm: deja pasar la abrazadera del motor
Z_BLOQUE = 24.0
Z_VARILLAS = (10.0, 18.0)
Y_PEST = 6.0                                  # pestaña de 6 mm hacia -Y
Z_PEST = ESP_CHASIS + 3.0


def construir_lado(root, signo):
    nombre = "C2_Soporte_Interior_" + ("Der" if signo > 0 else "Izq")
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = nombre
    d_agujero = D_VARILLA + HOL_PRESS
    xa, xb = sorted((signo * X_BLOQUE_I, signo * X_BLOQUE_O))
    xc = (xa + xb) / 2.0
    caja_agujeros(comp, xa, Y_BLOQUE_0, xb, Y_BLOQUE_1, ESP_CHASIS, Z_BLOQUE)
    caja_agujeros(comp, xa, Y_BLOQUE_0 - Y_PEST, xb, Y_BLOQUE_0, ESP_CHASIS, Z_PEST,
                  [(xc, Y_BLOQUE_0 - Y_PEST / 2.0, D_M3_PASA)])
    for z in Z_VARILLAS:
        agujero_x_simetrico(comp, xc, P.Y_VARILLA, z, d_agujero, (X_BLOQUE_O - X_BLOQUE_I) + 2.0)

    a_var = math.pi * (d_agujero / 2) ** 2
    ancho = X_BLOQUE_O - X_BLOQUE_I
    v_bloque = ancho * (Y_BLOQUE_1 - Y_BLOQUE_0) * (Z_BLOQUE - ESP_CHASIS) - len(Z_VARILLAS) * a_var * ancho
    v_pest = ancho * Y_PEST * (Z_PEST - ESP_CHASIS) - math.pi * (D_M3_PASA / 2) ** 2 * (Z_PEST - ESP_CHASIS)
    esperado = v_bloque + v_pest
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = nombre
    vol = body.physicalProperties.volume * 1000.0
    bb = body.boundingBox
    dim = [(bb.maxPoint.x - bb.minPoint.x) / MM, (bb.maxPoint.y - bb.minPoint.y) / MM,
           (bb.maxPoint.z - bb.minPoint.z) / MM]
    esp_dim = (ancho, (Y_BLOQUE_1 - Y_BLOQUE_0) + Y_PEST, Z_BLOQUE - ESP_CHASIS)
    ok = n == 1 and abs(vol - esperado) < 0.5 and all(abs(a - b) < 0.01 for a, b in zip(dim, esp_dim))
    return nombre, comp, n, vol, esperado, dim, esp_dim, ok


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        carpeta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "piezas")
        os.makedirs(carpeta, exist_ok=True)
        em = design.exportManager
        texto = ""
        for signo in (-1, 1):
            nombre, comp, n, vol, esp, dim, esp_dim, ok = construir_lado(root, signo)
            em.execute(em.createSTEPExportOptions(os.path.join(carpeta, nombre + ".step"), comp))
            texto += ("%s\n  Cuerpos: %d | Volumen: %.2f mm3 (esperado %.2f)\n  Caja: %.2f x %.2f x %.2f mm "
                      "(esperado %.2f x %.2f x %.2f) -> %s\n" % (nombre, n, vol, esp, dim[0], dim[1], dim[2],
                                                                esp_dim[0], esp_dim[1], esp_dim[2], "OK" if ok else "NO COINCIDE"))
        ui.messageBox("Pieza C2 - Soportes interiores de varillas\n" + texto)
    except Exception:
        ui.messageBox("Fallo en Pieza C2:\n%s" % traceback.format_exc())
