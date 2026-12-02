# -*- coding: utf-8 -*-
# Pieza M - Eje trasero completo (varilla/tubo D4 con plano) que une el engrane central y las dos llantas traseras.
# Medidas en mm. Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba.
#
# Es el "tubo" que comunica los engranes con las ruedas: una varilla de acero D4 con un plano de 3.5 mm de lado a
# lado a todo lo largo (el mismo plano de los agujeros en D del engrane de la Pieza K y de las llantas de la Pieza L).
# Gira en los 4 rodamientos 624ZZ de los soportes de la Pieza I. Eje a Y = -80.75, Z = 27. Va de la cara exterior de
# la llanta izquierda a la de la derecha (X = -124.55..124.55, 249.1 mm). El plano queda hacia -Z (hacia abajo).
# Se modela con su eje en Z local (Z local = 0..249.1) y se coloca con una rotacion de +90 grados sobre Y
# (Z local -> +X del carro; X local -> -Z del carro) y una traslacion. Nota: se dibuja como solido D4 (varilla); si se
# quiere un tubo hueco real, el diametro exterior debe ser 4 mm para entrar en los rodamientos 624ZZ.
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import poligono_agujeros

D_EJE = 4.0
LADO_A_LADO = 3.5          # plano: 3.5 mm de lado a lado
LARGO = 2.0 * (P.X_LLANTA_INT + P.ANCHO_LLANTA)       # 249.1


def perfil_d():
    """Contorno (x, y) local del eje D4 con plano del lado +X local (sin holgura)."""
    r = D_EJE / 2.0
    x_plano = LADO_A_LADO - r
    a0 = math.acos(x_plano / r)
    n = 60
    return [(r * math.cos(a0 + (2 * math.pi - 2 * a0) * k / n), r * math.sin(a0 + (2 * math.pi - 2 * a0) * k / n))
            for k in range(n + 1)]


def area_shoelace(pts):
    s = 0.0
    for k in range(len(pts)):
        x0, y0 = pts[k]
        x1, y1 = pts[(k + 1) % len(pts)]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def matriz():
    m = adsk.core.Matrix3D.create()
    m.setToRotation(math.pi / 2.0, adsk.core.Vector3D.create(0, 1, 0), adsk.core.Point3D.create(0, 0, 0))
    m.translation = adsk.core.Vector3D.create(-LARGO / 2.0 * MM, P.Y_TRAS * MM, P.Z_EJE * MM)
    return m


def construir(root):
    occ = root.occurrences.addNewComponent(matriz())
    comp = occ.component
    comp.name = "M_Eje_Trasero"
    pts = perfil_d()
    poligono_agujeros(comp, pts, 0.0, LARGO)
    esperado = area_shoelace(pts) * LARGO
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = "M_Eje_Trasero"
    vol = body.physicalProperties.volume * 1000.0
    bb = occ.bRepBodies.item(0).boundingBox
    caja = [bb.minPoint.x / MM, bb.maxPoint.x / MM, bb.minPoint.y / MM, bb.maxPoint.y / MM,
            bb.minPoint.z / MM, bb.maxPoint.z / MM]
    esp = [-LARGO / 2.0, LARGO / 2.0, P.Y_TRAS - D_EJE / 2.0, P.Y_TRAS + D_EJE / 2.0,
           P.Z_EJE - (LADO_A_LADO - D_EJE / 2.0), P.Z_EJE + D_EJE / 2.0]     # el plano queda hacia -Z
    ok = n == 1 and abs(vol - esperado) < 0.002 * esperado and all(abs(a - b) < 0.05 for a, b in zip(caja, esp))
    return comp, n, vol, esperado, caja, esp, ok


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        comp, n, vol, esperado, caja, esp, ok = construir(root)
        carpeta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "piezas")
        os.makedirs(carpeta, exist_ok=True)
        em = design.exportManager
        em.execute(em.createSTEPExportOptions(os.path.join(carpeta, "M_Eje_Trasero.step"), comp))
        ui.messageBox("Pieza M - Eje trasero\nCuerpos: %d (esperado 1)\nVolumen: %.2f mm3 (esperado %.2f)\n"
                      "En el carro X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f\n"
                      "(esperado X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f)\n%s"
                      % ((n, vol, esperado) + tuple(caja) + tuple(esp) + ("OK" if ok else "NO COINCIDE",)))
    except Exception:
        ui.messageBox("Fallo en Pieza M:\n%s" % traceback.format_exc())
