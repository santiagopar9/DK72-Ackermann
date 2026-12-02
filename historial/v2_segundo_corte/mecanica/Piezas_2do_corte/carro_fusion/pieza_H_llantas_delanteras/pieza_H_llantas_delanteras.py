# -*- coding: utf-8 -*-
# Pieza H - Llanta delantera (una sola geometria, usada 2 veces: izquierda y derecha). Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba.
#
# La llanta se modela con su eje a lo largo de Z local (centro en el origen, Z local = 0..20) y se coloca
# en el carro con una transformacion del componente (rotacion de 90 grados sobre Y + traslacion):
#   Z local -> X del carro; el eje de giro queda en Y = 109.25, Z = 27 (el eje M4 de la mangueta, Pieza G).
#   Derecha: ocupa X = 96..116. Izquierda: X = -116..-96. La geometria exportada (STEP) esta en coordenadas locales.
# Diametro 65 (dato del proyecto) x ancho 20. Bandas con tacos (36 tacos, ranura 1.5 mm) para agarre.
# Cubo: dos alojamientos para rodamientos 624ZZ (D13 x d4 x 5 mm, PROPUESTO por confirmar) con holgura 0.175,
# uno por cada cara; el tornillo M4 de la mangueta pasa por un agujero central de 6 mm y aprieta los aros
# interiores contra la mangueta (con una arandela de 1 mm). Aligerado: dos bolsillos anulares D57/D24
# de 7.5 mm de profundidad por cada cara, dejando una pared exterior de 4 mm y un alma central de 5 mm.
# Pila sobre el eje M4 (de adentro hacia afuera): mangueta (X = 95) | arandela 1 mm | llanta (X = 96..116) |
# arandela | cabeza del tornillo. Largo de tornillo recomendado: M4 x 30.
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import poligono_agujeros, corte_vertical, corte_anillo

# ---------------- PARAMETROS (mm) ----------------
D_LLANTA = 65.0                 # dato del proyecto (rueda D65)
ANCHO = 20.0
PROF_TACO = 1.5
N_TACOS = 36
RODAMIENTO_D = 13.0             # 624ZZ (a verificar)
RODAMIENTO_ANCHO = 5.0
HOL_ROD = 0.175                 # alojamiento de rodamiento (tabla de la skill)
D_AGUJERO_EJE = 6.0             # paso del tornillo M4 con holgura amplia (no toca el aro exterior)
D_BOLSILLO_EXT, D_BOLSILLO_INT = 57.0, 24.0
PROF_BOLSILLO = 7.5
X_LLANTA_INTERIOR = P.X_LLANTA_INT   # cara interior: 1 mm de arandela despues del tope de la mangueta
Y_EJE = P.Y_PIVOTE
Z_EJE = 27.0


def perfil_banda():
    """Contorno (x, y) de la banda de rodadura: 36 tacos de 6 grados de ancho separados por ranuras de 4 grados."""
    r_o = D_LLANTA / 2.0
    r_i = r_o - PROF_TACO
    paso = 360.0 / N_TACOS
    pts = []
    for i in range(N_TACOS):
        a = i * paso
        for ang, r in ((a - 3.0, r_o), (a, r_o), (a + 3.0, r_o), (a + 3.0, r_i), (a + 7.0, r_i), (a + 7.0, r_o)):
            pts.append((r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))))
    # los puntos (a + 7, r_o) y (a+10-3, r_o) del siguiente taco coinciden: se elimina el duplicado
    limpio = []
    for p in pts:
        if not limpio or (abs(p[0] - limpio[-1][0]) > 1e-9 or abs(p[1] - limpio[-1][1]) > 1e-9):
            limpio.append(p)
    if abs(limpio[0][0] - limpio[-1][0]) < 1e-9 and abs(limpio[0][1] - limpio[-1][1]) < 1e-9:
        limpio.pop()
    return limpio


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


def construir_par(root):
    """Construye en 'root' las dos llantas delanteras (derecha e izquierda) ya colocadas en el carro.
    Devuelve (ocurrencia_derecha, ocurrencia_izquierda, componente)."""
    occ = root.occurrences.addNewComponent(matriz(1))
    comp = occ.component
    comp.name = "H_Llanta_Delantera"
    pts = perfil_banda()
    poligono_agujeros(comp, pts, 0.0, ANCHO)
    corte_anillo(comp, 0.0, PROF_BOLSILLO, D_BOLSILLO_EXT, D_BOLSILLO_INT)
    corte_anillo(comp, ANCHO - PROF_BOLSILLO, ANCHO, D_BOLSILLO_EXT, D_BOLSILLO_INT)
    d_rod = RODAMIENTO_D + HOL_ROD
    corte_vertical(comp, 0.0, RODAMIENTO_ANCHO, circulos=[(0.0, 0.0, d_rod)])
    corte_vertical(comp, ANCHO - RODAMIENTO_ANCHO, ANCHO, circulos=[(0.0, 0.0, d_rod)])
    corte_vertical(comp, 0.0, ANCHO, circulos=[(0.0, 0.0, D_AGUJERO_EJE)])
    occ2 = root.occurrences.addExistingComponent(comp, matriz(-1))
    return occ, occ2, comp


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        occ = root.occurrences.addNewComponent(matriz(1))
        comp = occ.component
        comp.name = "H_Llanta_Delantera"

        pts = perfil_banda()
        # 1) banda + disco central (un solo cuerpo)
        poligono_agujeros(comp, pts, 0.0, ANCHO)
        # 2) bolsillos anulares de aligerado en cada cara
        corte_anillo(comp, 0.0, PROF_BOLSILLO, D_BOLSILLO_EXT, D_BOLSILLO_INT)
        corte_anillo(comp, ANCHO - PROF_BOLSILLO, ANCHO, D_BOLSILLO_EXT, D_BOLSILLO_INT)
        # 3) alojamientos de rodamiento 624ZZ en cada cara
        d_rod = RODAMIENTO_D + HOL_ROD
        corte_vertical(comp, 0.0, RODAMIENTO_ANCHO, circulos=[(0.0, 0.0, d_rod)])
        corte_vertical(comp, ANCHO - RODAMIENTO_ANCHO, ANCHO, circulos=[(0.0, 0.0, d_rod)])
        # 4) agujero central para el tornillo M4
        corte_vertical(comp, 0.0, ANCHO, circulos=[(0.0, 0.0, D_AGUJERO_EJE)])
        # 5) segunda llanta (izquierda): misma geometria, otra transformacion
        occ2 = root.occurrences.addExistingComponent(comp, matriz(-1))

        # ---- verificacion: volumen por formula + posicion en el carro ----
        a_anillo = math.pi * ((D_BOLSILLO_EXT / 2) ** 2 - (D_BOLSILLO_INT / 2) ** 2)
        esperado = (area_shoelace(pts) * ANCHO
                    - 2 * a_anillo * PROF_BOLSILLO
                    - 2 * math.pi * (d_rod / 2) ** 2 * RODAMIENTO_ANCHO
                    - math.pi * (D_AGUJERO_EJE / 2) ** 2 * (ANCHO - 2 * RODAMIENTO_ANCHO))
        n = comp.bRepBodies.count
        body = comp.bRepBodies.item(0)
        body.name = "H_Llanta_Delantera"
        vol = body.physicalProperties.volume * 1000.0
        # caja en coordenadas del carro (cuerpo de la ocurrencia derecha)
        b_der = occ.bRepBodies.item(0).boundingBox
        b_izq = occ2.bRepBodies.item(0).boundingBox
        caja_der = [b_der.minPoint.x / MM, b_der.maxPoint.x / MM, b_der.minPoint.y / MM, b_der.maxPoint.y / MM,
                    b_der.minPoint.z / MM, b_der.maxPoint.z / MM]
        r_o = D_LLANTA / 2.0
        esp_der = [X_LLANTA_INTERIOR, X_LLANTA_INTERIOR + ANCHO, Y_EJE - r_o, Y_EJE + r_o, Z_EJE - r_o, Z_EJE + r_o]
        ok_pos = all(abs(a - b) < 0.05 for a, b in zip(caja_der, esp_der))
        x_izq = (b_izq.minPoint.x / MM, b_izq.maxPoint.x / MM)
        ok_izq = abs(x_izq[0] + X_LLANTA_INTERIOR + ANCHO) < 0.05 and abs(x_izq[1] + X_LLANTA_INTERIOR) < 0.05
        ok = n == 1 and abs(vol - esperado) < 0.002 * esperado and ok_pos and ok_izq
        carpeta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "piezas")
        os.makedirs(carpeta, exist_ok=True)
        em = design.exportManager
        em.execute(em.createSTEPExportOptions(os.path.join(carpeta, "H_Llanta_Delantera.step"), comp))
        ui.messageBox("Pieza H - Llanta delantera\nCuerpos: %d (esperado 1)\nVolumen: %.2f mm3 (esperado %.2f)\n"
                      "Llanta derecha en el carro: X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f\n"
                      "(esperado X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f)\n"
                      "Llanta izquierda: X %.2f..%.2f\n%s"
                      % ((n, vol, esperado) + tuple(caja_der) + tuple(esp_der) + x_izq + ("OK" if ok else "NO COINCIDE",)))
    except Exception:
        ui.messageBox("Fallo en Pieza H:\n%s" % traceback.format_exc())
