# -*- coding: utf-8 -*-
# Pieza I - Soportes de rodamiento del eje trasero (2 piezas simetricas: izquierda y derecha). Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba,
# cara superior del chasis en Z = 4.
#
# Eje trasero: horizontal (eje X), a Y = 109.25 - 190 = -80.75 (wheelbase de 190 mm medido desde el eje de la
# llanta delantera) y a Z = 27 (mismo diametro de llanta D65 y misma altura al suelo que adelante).
# Eje de acero de D4 mm (PROPUESTO, por confirmar): gira en dos rodamientos 624ZZ (D13 x d4 x 5) por soporte.
# Cada soporte es un bloque de 12 mm de espesor en X con un agujero central de D5 para el eje y un
# alojamiento de rodamiento (D13 + 0.175) en cada cara, de 5 mm de profundidad (queda un alma de 2 mm).
# Dos pestañas (una por lado en Y) con un agujero M3 cada una fijan el bloque al chasis.
# Los soportes quedan en |X| = 78..90; la llanta trasera (Pieza K) empezara en |X| = 96, dejando 6 mm
# para collares/arandelas del eje.
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import caja_agujeros, agujero_x_simetrico, corte_circulo_x

# ---------------- PARAMETROS (mm), lado derecho (+X); el izquierdo se refleja ----------------
ESP_CHASIS = 4.0
Y_EJE_DEL = 109.25               # eje de la llanta delantera (Piezas F, G, H)
WHEELBASE = 190.0
Y_EJE = Y_EJE_DEL - WHEELBASE    # -80.75
Z_EJE = 27.0
X_BLOQUE_0, X_BLOQUE_1 = 78.0, 90.0
ANCHO_Y = 20.0                   # bloque: Y = eje +- 10
Z_TOPE = 37.0                    # eje + 10 (pared de 3.4 mm sobre el alojamiento)
FLANGE_Y = 6.0                   # pestaña de 6 mm hacia cada lado en Y
Z_PEST = ESP_CHASIS + 3.0
RODAMIENTO_D = 13.0
RODAMIENTO_ANCHO = 5.0
HOL_ROD = 0.175                  # alojamiento de rodamiento (tabla de la skill)
D_AGUJERO_EJE = 5.0              # eje D4 con holgura; no toca el bloque
D_M3_PASA = 3.2


def construir_lado(root, signo):
    nombre = "I_Soporte_Rodamiento_" + ("Der" if signo > 0 else "Izq")
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = nombre
    xa, xb = sorted((signo * X_BLOQUE_0, signo * X_BLOQUE_1))
    x_centro = (xa + xb) / 2.0
    y0, y1 = Y_EJE - ANCHO_Y / 2, Y_EJE + ANCHO_Y / 2
    # 1) bloque principal
    caja_agujeros(comp, xa, y0, xb, y1, ESP_CHASIS, Z_TOPE)
    # 2) pestañas de fijacion (adelante y atras del bloque), un agujero M3 cada una
    caja_agujeros(comp, xa, y1, xb, y1 + FLANGE_Y, ESP_CHASIS, Z_PEST, [(x_centro, y1 + FLANGE_Y / 2, D_M3_PASA)])
    caja_agujeros(comp, xa, y0 - FLANGE_Y, xb, y0, ESP_CHASIS, Z_PEST, [(x_centro, y0 - FLANGE_Y / 2, D_M3_PASA)])
    # 3) agujero central del eje (atraviesa todo el bloque)
    agujero_x_simetrico(comp, x_centro, Y_EJE, Z_EJE, D_AGUJERO_EJE, (X_BLOQUE_1 - X_BLOQUE_0) + 2.0)
    # 4) alojamientos de rodamiento en las dos caras
    d_rod = RODAMIENTO_D + HOL_ROD
    corte_circulo_x(comp, xb, Y_EJE, Z_EJE, d_rod, RODAMIENTO_ANCHO, hacia_menos_x=True)    # cara en +X del bloque
    corte_circulo_x(comp, xa, Y_EJE, Z_EJE, d_rod, RODAMIENTO_ANCHO, hacia_menos_x=False)   # cara en -X del bloque
    # NOTA: para el lado izquierdo (signo -1) xb es la cara -X (a -78) y xa la cara -X (a -90): se invierten
    # los sentidos con xa/xb ordenados, por lo que las dos llamadas siguen yendo "hacia adentro" del bloque.

    # ---- verificacion: volumen esperado por formula + caja ----
    espesor = X_BLOQUE_1 - X_BLOQUE_0
    v_bloque = espesor * ANCHO_Y * (Z_TOPE - ESP_CHASIS)
    v_pest = 2 * (espesor * FLANGE_Y * (Z_PEST - ESP_CHASIS) - math.pi * (D_M3_PASA / 2) ** 2 * (Z_PEST - ESP_CHASIS))
    v_rod = 2 * math.pi * (d_rod / 2) ** 2 * RODAMIENTO_ANCHO
    v_eje = math.pi * (D_AGUJERO_EJE / 2) ** 2 * (espesor - 2 * RODAMIENTO_ANCHO)
    esperado = v_bloque + v_pest - v_rod - v_eje
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = nombre
    vol = body.physicalProperties.volume * 1000.0
    bb = body.boundingBox
    dim = [(bb.maxPoint.x - bb.minPoint.x) / MM, (bb.maxPoint.y - bb.minPoint.y) / MM,
           (bb.maxPoint.z - bb.minPoint.z) / MM]
    esp_dim = (espesor, ANCHO_Y + 2 * FLANGE_Y, Z_TOPE - ESP_CHASIS)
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
        ui.messageBox("Pieza I - Soportes de rodamiento trasero\n" + texto + ("TODO OK" if todo_ok else "REVISAR"))
    except Exception:
        ui.messageBox("Fallo en Pieza I:\n%s" % traceback.format_exc())
