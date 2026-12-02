# -*- coding: utf-8 -*-
# Pieza A - Chasis (placa base) del carro Ackermann. Escala real, medidas en mm.
# Sistema de coordenadas del carro (comun a TODAS las piezas):
#   origen = centro de la placa en planta, cara inferior en Z=0; X = ancho, Y = largo (+Y = frente), Z arriba.
#   Placa: X de -100 a +100, Y de -150 a +150, Z de 0 a ESPESOR.
# Eje delantero en Y = +EJE_DEL_Y y eje trasero en Y = -(EJE_DEL_Y - WHEELBASE).
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fusion_base import *

# ---------------- PARAMETROS (mm) ----------------
ANCHO = 200.0          # confirmado por el usuario (20 cm)
LARGO = 300.0          # confirmado por el usuario (30 cm)
ESPESOR = 4.0          # PROPUESTO, por confirmar
WHEELBASE = 190.0      # PROPUESTO (dato del proyecto), por confirmar
TRACK = 160.0          # dato del render
EJE_DEL_Y = 110.0      # PROPUESTO: eje delantero a 40 mm del borde frontal


def crear_param(design, nombre, valor_mm, comentario):
    """Parametro de usuario en mm (editable despues sin reescribir el script)."""
    p = design.userParameters
    if p.itemByName(nombre):
        p.itemByName(nombre).expression = "%s mm" % valor_mm
    else:
        p.add(nombre, adsk.core.ValueInput.createByString("%s mm" % valor_mm), "mm", comentario)


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent

        for n, v, c in (("ch_ancho", ANCHO, "Ancho chasis"), ("ch_largo", LARGO, "Largo chasis"),
                        ("ch_espesor", ESPESOR, "Espesor chasis"), ("wheelbase", WHEELBASE, "Distancia entre ejes"),
                        ("track", TRACK, "Via"), ("eje_del_y", EJE_DEL_Y, "Posicion Y eje delantero"),
                        ("hol_press", 0.075, "Holgura press-fit"), ("hol_movil", 0.25, "Holgura deslizante"),
                        ("hol_rodam", 0.175, "Holgura rodamiento"), ("d_M3_pasa", 3.2, "M3 pasante")):
            crear_param(design, n, v, c)

        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        comp = occ.component
        comp.name = "A_Chasis"
        caja(comp, -ANCHO / 2, -LARGO / 2, ANCHO / 2, LARGO / 2, 0, ESPESOR)

        body = comp.bRepBodies.item(0)
        body.name = "A_Chasis"
        vol = body.physicalProperties.volume * 1000.0
        esperado = ANCHO * LARGO * ESPESOR
        bb = body.boundingBox
        dim = [(bb.maxPoint.x - bb.minPoint.x) / MM, (bb.maxPoint.y - bb.minPoint.y) / MM,
               (bb.maxPoint.z - bb.minPoint.z) / MM]
        ok = abs(vol - esperado) < 0.5 and all(abs(a - b) < 0.01 for a, b in zip(dim, (ANCHO, LARGO, ESPESOR)))
        carpeta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "piezas")
        os.makedirs(carpeta, exist_ok=True)
        em = design.exportManager
        em.execute(em.createSTEPExportOptions(os.path.join(carpeta, "A_Chasis.step"), comp))
        ui.messageBox("Pieza A - Chasis\nVolumen: %.1f mm3 (esperado %.1f)\nCaja: %.2f x %.2f x %.2f mm\n%s"
                      % (vol, esperado, dim[0], dim[1], dim[2], "OK" if ok else "NO COINCIDE"))
    except Exception:
        ui.messageBox("Fallo en Pieza A:\n%s" % traceback.format_exc())
