# -*- coding: utf-8 -*-
# Sonda temporal 3: reproduce los primeros pasos de tornilleria del ensamble y vigila el volumen de la tuerca M3.
import os, sys, math, traceback, importlib.util
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import adsk.core, adsk.fusion
import herrajes as H
importlib.reload(H)


def vol(comp):
    b = comp.bRepBodies.item(0) if comp.bRepBodies.count else None
    return "%.4f/%d" % (b.physicalProperties.volume, b.faces.count) if b else "sin cuerpo"


def run(context):
    app = adsk.core.Application.get()
    out = []
    try:
        ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ensamble_completo", "ensamble_completo.py")
        sp = importlib.util.spec_from_file_location("ens_sonda", ruta)
        md = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(md)
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        h = H.Herrajes(root)
        for i, (x, y) in enumerate(md.HUECOS_PESTANAS):
            h.tornillo("Tornillo_M3x10", 3.0, 10.0, 5.5, 3.0, "-z", (x, y, 7.0))
            z_t = -3.0 if (round(x, 2), round(y, 2)) in md.HUECOS_BAJO_PLACA else -2.4
            h.tuerca("Tuerca_M3", 5.5, 2.4, 3.0, "+z", (x, y, z_t))
            if i in (0, 1, 5, 20):
                out.append("tras %d: nuca M3 %s | tornillo %s" % (i, vol(h.tipos["Tuerca_M3"]), vol(h.tipos["Tornillo_M3x10"])))
        for (x, y) in md.HUECOS_UNION:
            h.tornillo("Tornillo_M3x8", 3.0, 8.0, 5.5, 3.0, "-z", (x, y, 4.0))
            h.tuerca("Tuerca_M3", 5.5, 2.4, 3.0, "+z", (x, y, -3.0))
        out.append("tras union: tuerca M3 %s" % vol(h.tipos["Tuerca_M3"]))
        out.append("primera ocurrencia nombre: " + h.ocurrencias["Tuerca_M3"][0].name)
    except Exception:
        out.append(traceback.format_exc())
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sonda_tuerca.txt"), "w", encoding="utf-8").write("\n".join(out))
