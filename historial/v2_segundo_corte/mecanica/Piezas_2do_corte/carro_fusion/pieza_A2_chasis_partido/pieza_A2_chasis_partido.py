# -*- coding: utf-8 -*-
# Pieza A2 - Chasis PARTIDO en 4 cuadrantes para imprimir en camas pequeñas. Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba, espesor 4 mm (Z = 0..4).
# El chasis completo (A, 200 x 310) se corta en X = 0 y en Y = 0:
#   Q_DelDer (X 0..100, Y 0..160) | Q_DelIzq (X -100..0, Y 0..160) | Q_TrasDer (X 0..100, Y -150..0) | Q_TrasIzq
# Cada cuadrante mide como maximo 100 x 160 mm (cabe en camas de 180 x 180).
# Union: cola de milano (dovetail) de cuello 8 mm, cabeza 12 mm y 6 mm de largo; las lenguetas son de los cuadrantes
# +X (costura X = 0) y +Y (costura Y = 0) y los huecos de los -X / -Y, con holgura de 0.25 mm (ajuste deslizante). Se pegan
# con pegamento (cianoacrilato / epoxi) y la pieza B, la N y los motores puentean las costuras con tornillos.
# Los agujeros M3 y el recorte de las ruedas salen de ensamble_completo (una sola fuente de verdad).
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import importlib.util
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import caja_agujeros, poligono_agujeros, corte_vertical, corte_caja

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESP = P.ESP_CHASIS
D_M3 = 3.2
CUELLO, CABEZA, LARGO_KEY, HOLG = 8.0, 12.0, 6.0, 0.25
X_COSTURA, Y_COSTURA = 0.0, 0.0
LIMITE = {(1, 1): (0.0, 0.0, 100.0, 160.0), (-1, 1): (-100.0, 0.0, 0.0, 160.0),
          (1, -1): (0.0, -150.0, 100.0, 0.0), (-1, -1): (-100.0, -150.0, 0.0, 0.0)}
NOMBRE = {(1, 1): "A2_Chasis_Q1_Del_Der", (-1, 1): "A2_Chasis_Q2_Del_Izq",
          (1, -1): "A2_Chasis_Q3_Tras_Der", (-1, -1): "A2_Chasis_Q4_Tras_Izq"}
# posiciones de las colas de milano a lo largo de cada costura
KEYS_X = {1: (40.0, 120.0), -1: (-40.0, -110.0)}          # costura X = 0 (Y de cada llave), por signo de Y
KEYS_Y = {1: (30.0, 70.0), -1: (-30.0, -70.0)}            # costura Y = 0 (X de cada llave), por signo de X


def cargar_ensamble():
    ruta = os.path.join(RAIZ, "ensamble_completo", "ensamble_completo.py")
    sp = importlib.util.spec_from_file_location("ensamble_para_a2", ruta)
    md = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(md)
    return md


def trapecio(u, c, tipo):
    """Puntos (u, v) de una cola de milano centrada en u. v = profundidad hacia el vecino (v < 0 = dentro de la propia
    placa, solape de 1 mm para que se una). tipo 'lengueta' (sin holgura) o 'hueco' (con holgura c)."""
    if tipo == "lengueta":
        wn, wh, d = CUELLO / 2.0, CABEZA / 2.0, LARGO_KEY
        return [(u - wn, -1.0), (u - wn, 0.0), (u - wh, d), (u + wh, d), (u + wn, 0.0), (u + wn, -1.0)]
    wn, wh, d = CUELLO / 2.0 + c, CABEZA / 2.0 + c, LARGO_KEY + c
    return [(u - wn, -1.0), (u - wn, 0.0), (u - wh, d), (u + wh, d), (u + wn, 0.0), (u + wn, -1.0)]


def a_xy(costura, pts_uv):
    """Costura 'x' (en X = 0, la profundidad va hacia -X) o 'y' (en Y = 0, hacia -Y)."""
    if costura == "x":
        return [(-v, u) for (u, v) in pts_uv]
    return [(u, -v) for (u, v) in pts_uv]


def area_trapecio(c):
    wn, wh, d = CUELLO / 2.0 + c, CABEZA / 2.0 + c, LARGO_KEY + c
    return d * (2 * wn + 2 * wh) / 2.0


def construir_cuadrante(root, qx, qy, agujeros, recortes):
    x0, y0, x1, y1 = LIMITE[(qx, qy)]
    nombre = NOMBRE[(qx, qy)]
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = nombre
    propios = [(x, y) for (x, y) in agujeros if x0 < x < x1 and y0 < y < y1]
    caja_agujeros(comp, x0, y0, x1, y1, 0.0, ESP, [(x, y, D_M3) for (x, y) in propios])
    area = (x1 - x0) * (y1 - y0) - len(propios) * math.pi * (D_M3 / 2) ** 2
    # recortes de las ruedas (solo cuadrantes delanteros), espejados
    if qy > 0:
        for (a0, b0, a1, b1) in recortes:
            xa, xb = sorted((qx * a0, qx * a1))
            xa, xb = max(xa, x0), min(xb, x1)
            ya, yb = max(b0, y0), min(b1, y1)
            if xb > xa and yb > ya:
                corte_caja(comp, xa, ya, xb, yb, 0.0, ESP)
                area -= (xb - xa) * (yb - ya)
    # colas de milano: lenguetas en los cuadrantes +X (costura X = 0) y +Y (costura Y = 0); huecos en los -X / -Y
    for u in KEYS_X[qy]:
        if qx > 0:
            poligono_agujeros(comp, a_xy("x", trapecio(u, HOLG, "lengueta")), 0.0, ESP)
            area += area_trapecio(0.0)
        else:
            corte_vertical(comp, 0.0, ESP, poligonos=[a_xy("x", trapecio(u, HOLG, "hueco"))])
            area -= area_trapecio(HOLG)
    for u in KEYS_Y[qx]:
        if qy > 0:
            poligono_agujeros(comp, a_xy("y", trapecio(u, HOLG, "lengueta")), 0.0, ESP)
            area += area_trapecio(0.0)
        else:
            corte_vertical(comp, 0.0, ESP, poligonos=[a_xy("y", trapecio(u, HOLG, "hueco"))])
            area -= area_trapecio(HOLG)
    esperado = area * ESP
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = nombre
    vol = body.physicalProperties.volume * 1000.0
    bb = body.boundingBox
    caja = [bb.minPoint.x / MM, bb.maxPoint.x / MM, bb.minPoint.y / MM, bb.maxPoint.y / MM]
    ok = n == 1 and abs(vol - esperado) < 1.0
    return comp, n, vol, esperado, caja, ok


def comprobar_distancias(agujeros):
    """Ningun agujero a menos de 2 mm (borde a borde) de una cola de milano ni de la costura."""
    malos = []
    for (x, y) in agujeros:
        if abs(x) < D_M3 / 2 + 2.0 and any(abs(y - u) < CABEZA / 2 + HOLG + D_M3 / 2 + 2.0 for u in KEYS_X[1] + KEYS_X[-1]):
            malos.append((x, y))
        if abs(y) < D_M3 / 2 + 2.0 and any(abs(x - u) < CABEZA / 2 + HOLG + D_M3 / 2 + 2.0 for u in KEYS_Y[1] + KEYS_Y[-1]):
            malos.append((x, y))
        if abs(x) < D_M3 / 2 + 2.0 or abs(y) < D_M3 / 2 + 2.0:
            malos.append((x, y))
    return malos


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    prefs = app.preferences.generalPreferences
    previa = prefs.defaultModelingOrientation
    log = []
    try:
        prefs.defaultModelingOrientation = adsk.core.DefaultModelingOrientations.ZUpModelingOrientation
        md = cargar_ensamble()
        agujeros = list(md.AGUJEROS)
        recortes = list(md.RECORTES)
        malos = comprobar_distancias(agujeros)
        log.append("Agujeros: %d | demasiado cerca de una costura o cola de milano: %d %s" % (len(agujeros), len(malos), malos))
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        carpeta = os.path.join(RAIZ, "piezas")
        carpeta_stl = os.path.join(RAIZ, "impresion 3d", "stl_crudo")
        os.makedirs(carpeta_stl, exist_ok=True)
        em = design.exportManager
        total_vol = 0.0
        for (qx, qy) in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            comp, n, vol, esp, caja, ok = construir_cuadrante(root, qx, qy, agujeros, recortes)
            total_vol += vol
            log.append("%s: %.2f mm3 (esperado %.2f) %s | X %.1f..%.1f, Y %.1f..%.1f"
                       % (comp.name, vol, esp, "OK" if ok else "NO COINCIDE", caja[0], caja[1], caja[2], caja[3]))
            em.execute(em.createSTEPExportOptions(os.path.join(carpeta, comp.name + ".step"), comp))
            op = em.createSTLExportOptions(comp, os.path.join(carpeta_stl, comp.name + ".stl"))
            op.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            em.execute(op)
        # interferencia entre cuadrantes (no debe haber: las colas de milano llevan holgura)
        col = adsk.core.ObjectCollection.create()
        for i in range(root.occurrences.count):
            col.add(root.occurrences.item(i).bRepBodies.item(0))
        entrada = design.createInterferenceInput(col)
        entrada.areCoincidentFacesIncluded = False
        res = design.analyzeInterference(entrada)
        log.append("Interferencias entre cuadrantes: %d (esperado 0)" % res.count)
        log.append("Volumen total de los 4 cuadrantes: %.2f mm3" % total_vol)
        texto = "Chasis partido en 4 cuadrantes\n" + "\n".join(log)
        with open(os.path.join(carpeta, "reporte_chasis_partido.txt"), "w", encoding="utf-8") as f:
            f.write(texto + "\n")
        ui.messageBox(texto[:3500])
    except Exception:
        ui.messageBox("Fallo en Pieza A2:\n%s\n%s" % (traceback.format_exc(), "\n".join(log)))
    finally:
        prefs.defaultModelingOrientation = previa
