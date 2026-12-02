# fusion_base.py - libreria comun de las piezas del muneco (Fusion 360, API Python).
# Medidas en mm en los scripts; Fusion trabaja internamente en cm (MM = 0.1).
# Sistema de coordenadas comun (todas las piezas se guardan YA en su posicion final):
#   origen = centro de la base del muneco, Z hacia arriba (altura 50), X = ancho (20), Y = largo (25).
import adsk.core, adsk.fusion, os, math, traceback

MM = 0.1  # 1 mm = 0.1 cm


def _plano(root, z0):
    """Plano XY a la altura z0 (mm)."""
    if abs(z0) < 1e-9:
        return root.xYConstructionPlane
    pl = root.constructionPlanes
    inp = pl.createInput()
    inp.setByOffset(root.xYConstructionPlane, adsk.core.ValueInput.createByReal(z0 * MM))
    return pl.add(inp)


def _extruir(root, sk, z0, z1):
    prof = sk.profiles.item(0)
    ext = root.features.extrudeFeatures
    inp = ext.createInput(prof, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal((z1 - z0) * MM))
    return ext.add(inp)


def caja(root, x0, y0, x1, y1, z0, z1):
    """Prisma rectangular entre (x0,y0,z0) y (x1,y1,z1), en mm."""
    sk = root.sketches.add(_plano(root, z0))
    p = adsk.core.Point3D.create
    sk.sketchCurves.sketchLines.addTwoPointRectangle(p(x0 * MM, y0 * MM, 0), p(x1 * MM, y1 * MM, 0))
    return _extruir(root, sk, z0, z1)


def cilindro(root, cx, cy, r, z0, z1):
    """Cilindro vertical de radio r (mm) centrado en (cx,cy)."""
    sk = root.sketches.add(_plano(root, z0))
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(cx * MM, cy * MM, 0), r * MM)
    return _extruir(root, sk, z0, z1)


def correr_pieza(nombre, constructor, volumen_mm3, bbox_mm):
    """Crea un documento nuevo, construye la pieza, valida volumen/bbox y exporta .f3d y .step
    a la carpeta piezas/ junto a esta libreria."""
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        constructor(root)
        body = root.bRepBodies.item(0)
        vol = body.physicalProperties.volume * 1000.0  # cm3 -> mm3
        bb = body.boundingBox
        dim = ((bb.maxPoint.x - bb.minPoint.x) / MM, (bb.maxPoint.y - bb.minPoint.y) / MM,
               (bb.maxPoint.z - bb.minPoint.z) / MM)
        ok_v = abs(vol - volumen_mm3) < 0.5
        ok_b = all(abs(a - b) < 0.01 for a, b in zip(dim, bbox_mm))
        carpeta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "piezas")
        os.makedirs(carpeta, exist_ok=True)
        em = design.exportManager
        em.execute(em.createFusionArchiveExportOptions(os.path.join(carpeta, nombre + ".f3d")))
        em.execute(em.createSTEPExportOptions(os.path.join(carpeta, nombre + ".step"), root))
        ui.messageBox("%s\nVolumen Fusion: %.2f mm3 (esperado %.2f) -> %s\n"
                      "Caja X,Y,Z: %.2f x %.2f x %.2f mm (esperado %s) -> %s\nExportado en: %s"
                      % (nombre, vol, volumen_mm3, "OK" if ok_v else "NO COINCIDE",
                         dim[0], dim[1], dim[2], bbox_mm, "OK" if ok_b else "NO COINCIDE", carpeta))
    except Exception:
        ui.messageBox("Fallo en %s:\n%s" % (nombre, traceback.format_exc()))
