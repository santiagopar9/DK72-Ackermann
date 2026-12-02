# -*- coding: utf-8 -*-
# Pieza C - Soportes de las varillas guia de la cremallera (2 piezas simetricas: izquierda y derecha).
# Medidas en mm. Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente,
# Z arriba, cara superior del chasis en Z = 4.
#
# Funcion: cada soporte es un bloque que sujeta los extremos de DOS varillas de acero de 6 mm
# (paralelas al eje X) y se atornilla al chasis con 2 tornillos M3 en una pestaña exterior.
# La cremallera (Pieza D) lleva dos correderas que deslizan sobre las varillas (ajuste movil).
# Varillas: ejes a Y = 100 mm (delante de la cremallera), Z = 10 y Z = 18 mm. Corte de cada varilla
# propuesto: 132 mm (X = -66 a +66), a verificar.
# Los bloques estan en |X| = 56..68: libres de la Pieza B (que llega a |X| = 37) y de los extremos de
# la cremallera (que pasa por Y = 79..91, mientras el bloque ocupa Y = 94..106).
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import caja_agujeros, agujero_x_simetrico

# ---------------- PARAMETROS (mm) ----------------
ESP_CHASIS = 4.0
D_VARILLA = 6.0          # dato del usuario
HOL_PRESS = 0.075        # varilla fija en el soporte: ajuste a presion (tabla de la skill)
D_M3_PASA = 3.2
# rev. 3: la cara interior (X = 55) es el TOPE DURO de la corredera de la cremallera a +-8.0 mm (carrera util 7.5 mm)
X_BLOQUE_I, X_BLOQUE_O = P.X_TOPE_EXT, P.X_TOPE_EXT + 12.0     # cara interior y exterior del bloque (lado +X): 55..67
Y_BLOQUE_0, Y_BLOQUE_1 = P.Y_VARILLA - 6.0, P.Y_VARILLA + 6.0     # centrado en las varillas (Y = 118.02)
Z_BLOQUE = 24.0                          # altura superior del bloque
Y_VARILLA = P.Y_VARILLA
Z_VARILLAS = (10.0, 18.0)
X_PEST_O = X_BLOQUE_O + 8.0              # la pestaña llega a X = 75
Z_PEST = ESP_CHASIS + 3.0


def construir_lado(root, signo):
    """Crea el soporte del lado signo (+1 derecho, -1 izquierdo) como componente propio y lo verifica."""
    nombre = "C_Soporte_Varillas_" + ("Der" if signo > 0 else "Izq")
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = nombre
    d_agujero = D_VARILLA + HOL_PRESS
    xa, xb = sorted((signo * X_BLOQUE_I, signo * X_BLOQUE_O))
    x_centro = (xa + xb) / 2.0
    # bloque principal
    caja_agujeros(comp, xa, Y_BLOQUE_0, xb, Y_BLOQUE_1, ESP_CHASIS, Z_BLOQUE)
    # pestaña exterior de fijacion con 2 agujeros M3
    xp0, xp1 = sorted((signo * X_BLOQUE_O, signo * X_PEST_O))
    x_tornillo = signo * (X_BLOQUE_O + X_PEST_O) / 2.0
    caja_agujeros(comp, xp0, Y_BLOQUE_0, xp1, Y_BLOQUE_1, ESP_CHASIS, Z_PEST,
                  [(x_tornillo, Y_BLOQUE_0 + 3.0, D_M3_PASA), (x_tornillo, Y_BLOQUE_1 - 3.0, D_M3_PASA)])
    # dos agujeros para las varillas (eje X, atraviesan todo el bloque)
    for z in Z_VARILLAS:
        agujero_x_simetrico(comp, x_centro, Y_VARILLA, z, d_agujero, (X_BLOQUE_O - X_BLOQUE_I) + 2.0)

    # ---- verificacion: volumen esperado por formula + caja ----
    a_var = math.pi * (d_agujero / 2) ** 2
    ancho = X_BLOQUE_O - X_BLOQUE_I
    v_bloque = ancho * (Y_BLOQUE_1 - Y_BLOQUE_0) * (Z_BLOQUE - ESP_CHASIS) - len(Z_VARILLAS) * a_var * ancho
    v_pest = (X_PEST_O - X_BLOQUE_O) * (Y_BLOQUE_1 - Y_BLOQUE_0) * (Z_PEST - ESP_CHASIS) \
        - 2 * math.pi * (D_M3_PASA / 2) ** 2 * (Z_PEST - ESP_CHASIS)
    esperado = v_bloque + v_pest
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = nombre
    vol = body.physicalProperties.volume * 1000.0
    bb = body.boundingBox
    dim = [(bb.maxPoint.x - bb.minPoint.x) / MM, (bb.maxPoint.y - bb.minPoint.y) / MM,
           (bb.maxPoint.z - bb.minPoint.z) / MM]
    esp_dim = (X_PEST_O - X_BLOQUE_I, Y_BLOQUE_1 - Y_BLOQUE_0, Z_BLOQUE - ESP_CHASIS)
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
        todo_ok = True
        for signo in (-1, 1):
            nombre, comp, n, vol, esp, dim, esp_dim, ok = construir_lado(root, signo)
            em.execute(em.createSTEPExportOptions(os.path.join(carpeta, nombre + ".step"), comp))
            todo_ok = todo_ok and ok
            texto += ("%s\n  Cuerpos: %d | Volumen: %.2f mm3 (esperado %.2f)\n  Caja: %.2f x %.2f x %.2f mm "
                      "(esperado %.2f x %.2f x %.2f) -> %s\n"
                      % (nombre, n, vol, esp, dim[0], dim[1], dim[2], esp_dim[0], esp_dim[1], esp_dim[2],
                         "OK" if ok else "NO COINCIDE"))
        ui.messageBox("Pieza C - Soportes de varillas\n" + texto + ("TODO OK" if todo_ok else "REVISAR"))
    except Exception:
        ui.messageBox("Fallo en Pieza C:\n%s" % traceback.format_exc())
