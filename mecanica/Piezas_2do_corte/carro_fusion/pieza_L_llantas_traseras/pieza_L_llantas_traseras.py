# -*- coding: utf-8 -*-
# Pieza L - Llantas traseras (2 piezas: izquierda y derecha) fijas al eje trasero con un agujero en D. Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba.
#
# Misma banda de rodadura que la llanta delantera (Pieza H): D65 x 20 de ancho, 36 tacos, aligerado con dos
# bolsillos anulares D57/D24 de 7.5 mm por cara (alma central de 5 mm). Diferencia con la H: sin rodamientos;
# el cubo (D24) es macizo y lleva un agujero en D (D4.15, plano de 3.5 mm de lado a lado) a todo lo ancho
# (20 mm de agarre) para el eje trasero D4 con plano. Estan fijas al eje: el eje las gira (traccion).
# El plano del eje queda hacia -Z (hacia abajo) en el carro, igual que el de los engranes de la Pieza K, asi que
# el agujero de la llanta izquierda va reflejado respecto al de la derecha.
# Posicion: eje a Y = -80.75, Z = 27. Derecha X = 96..116, izquierda X = -116..-96. Las STEP estan en
# coordenadas locales (eje en Z, 0..20). Retencion axial: PROPUESTA, por confirmar (collarin, pasador
# o pegamento en el extremo del eje).
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import poligono_agujeros, corte_anillo

# ---------------- PARAMETROS (mm) ----------------
D_LLANTA = 65.0
ANCHO = 20.0
PROF_TACO = 1.5
N_TACOS = 36
D_BOLSILLO_EXT, D_BOLSILLO_INT = 57.0, 24.0
PROF_BOLSILLO = 7.5
D_EJE = 4.0
LADO_A_LADO = 3.5
HOL_EJE = 0.15
X_LLANTA_INTERIOR = P.X_LLANTA_INT
Y_EJE = P.Y_TRAS               # -80.75
Z_EJE = 27.0


def perfil_banda():
    """Contorno (x, y) de la banda de rodadura: 36 tacos de 6 grados con ranuras de 4 grados."""
    r_o = D_LLANTA / 2.0
    r_i = r_o - PROF_TACO
    paso = 360.0 / N_TACOS
    pts = []
    for i in range(N_TACOS):
        a = i * paso
        for ang, r in ((a - 3.0, r_o), (a, r_o), (a + 3.0, r_o), (a + 3.0, r_i), (a + 7.0, r_i), (a + 7.0, r_o)):
            pts.append((r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))))
    limpio = []
    for p in pts:
        if not limpio or (abs(p[0] - limpio[-1][0]) > 1e-9 or abs(p[1] - limpio[-1][1]) > 1e-9):
            limpio.append(p)
    if abs(limpio[0][0] - limpio[-1][0]) < 1e-9 and abs(limpio[0][1] - limpio[-1][1]) < 1e-9:
        limpio.pop()
    return limpio


def hueco_en_d(plano_hacia_mas_x):
    """Contorno del agujero en D centrado en el origen. El plano queda del lado +X local (o -X si se refleja)."""
    r = (D_EJE + HOL_EJE) / 2.0
    x_plano = (LADO_A_LADO - D_EJE / 2.0) + HOL_EJE / 2.0
    a0 = math.acos(x_plano / r)
    n = 60
    pts = [(r * math.cos(a0 + (2 * math.pi - 2 * a0) * k / n), r * math.sin(a0 + (2 * math.pi - 2 * a0) * k / n))
           for k in range(n + 1)]
    if not plano_hacia_mas_x:
        pts = [(-x, y) for x, y in pts]
    return pts


def area_shoelace(pts):
    s = 0.0
    for k in range(len(pts)):
        x0, y0 = pts[k]
        x1, y1 = pts[(k + 1) % len(pts)]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def matriz(signo):
    """Rotacion sobre Y (Z local -> +-X del carro) y traslacion a la posicion de la llanta."""
    m = adsk.core.Matrix3D.create()
    m.setToRotation(signo * math.pi / 2.0, adsk.core.Vector3D.create(0, 1, 0), adsk.core.Point3D.create(0, 0, 0))
    m.translation = adsk.core.Vector3D.create(signo * X_LLANTA_INTERIOR * MM, Y_EJE * MM, Z_EJE * MM)
    return m


def construir(root, signo):
    nombre = "L_Llanta_Trasera_" + ("Der" if signo > 0 else "Izq")
    occ = root.occurrences.addNewComponent(matriz(signo))
    comp = occ.component
    comp.name = nombre
    pts = perfil_banda()
    # el plano del eje debe apuntar a -Z del carro: derecha (rot +90) = +X local; izquierda (rot -90) = -X local
    hueco = hueco_en_d(plano_hacia_mas_x=(signo > 0))
    poligono_agujeros(comp, pts, 0.0, ANCHO, huecos_poligonales=[hueco])
    corte_anillo(comp, 0.0, PROF_BOLSILLO, D_BOLSILLO_EXT, D_BOLSILLO_INT)
    corte_anillo(comp, ANCHO - PROF_BOLSILLO, ANCHO, D_BOLSILLO_EXT, D_BOLSILLO_INT)

    a_anillo = math.pi * ((D_BOLSILLO_EXT / 2) ** 2 - (D_BOLSILLO_INT / 2) ** 2)
    esperado = (area_shoelace(pts) - area_shoelace(hueco)) * ANCHO - 2 * a_anillo * PROF_BOLSILLO
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = nombre
    vol = body.physicalProperties.volume * 1000.0
    bb = occ.bRepBodies.item(0).boundingBox
    caja = [bb.minPoint.x / MM, bb.maxPoint.x / MM, bb.minPoint.y / MM, bb.maxPoint.y / MM,
            bb.minPoint.z / MM, bb.maxPoint.z / MM]
    r_o = D_LLANTA / 2.0
    x0, x1 = (X_LLANTA_INTERIOR, X_LLANTA_INTERIOR + ANCHO) if signo > 0 else (-X_LLANTA_INTERIOR - ANCHO, -X_LLANTA_INTERIOR)
    esp = [x0, x1, Y_EJE - r_o, Y_EJE + r_o, Z_EJE - r_o, Z_EJE + r_o]
    ok = n == 1 and abs(vol - esperado) < 0.002 * esperado and all(abs(a - b) < 0.05 for a, b in zip(caja, esp))
    return comp, n, vol, esperado, caja, esp, ok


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
        for signo in (1, -1):
            comp, n, vol, esp_v, caja, esp, ok = construir(root, signo)
            em.execute(em.createSTEPExportOptions(os.path.join(carpeta, comp.name + ".step"), comp))
            todo_ok = todo_ok and ok
            texto += ("%s\n  Cuerpos: %d | Volumen: %.2f mm3 (esperado %.2f)\n"
                      "  En el carro X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f\n"
                      "  (esperado X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f) -> %s\n"
                      % ((comp.name, n, vol, esp_v) + tuple(caja) + tuple(esp) + ("OK" if ok else "NO COINCIDE",)))
        ui.messageBox("Pieza L - Llantas traseras\n" + texto + ("TODO OK" if todo_ok else "REVISAR"))
    except Exception:
        ui.messageBox("Fallo en Pieza L:\n%s" % traceback.format_exc())
