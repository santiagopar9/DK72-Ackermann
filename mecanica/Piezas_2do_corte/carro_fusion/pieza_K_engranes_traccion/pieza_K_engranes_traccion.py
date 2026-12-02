# -*- coding: utf-8 -*-
# Pieza K (rev. 2) - Engranes de la traccion (par 1:1): engrane del motor y engrane del eje trasero, EN EL CENTRO. Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba.
#
# Dos engranes rectos de evolvente, modulo 1.5, angulo de presion 20 grados, Z = 16 dientes (D primitivo 24,
# exterior 27, de raiz 20.25), ancho 8. Distancia entre ejes 24 mm (= la de la Pieza J). Cada engrane se
# modela con su eje en Z local (centro en el origen, Z local = 0..8) y se coloca con una transformacion
# (rotacion de 90 grados sobre Y + traslacion): Z local -> X del carro, de X = 68 a X = 76.
#   Engrane del motor: eje a (Y = -56.75, Z = 27), sobre el eje en D del JGA25 (plano de 8 mm de largo desde
#                      la punta del eje: X = 68..76).
#   Engrane del eje trasero: eje a (Y = -80.75, Z = 27), sobre el eje trasero, que debe tener el mismo
#                      plano en D (eje D4, 3.5 mm de lado a lado) -- PROPUESTO, por confirmar con la Pieza L.
# Fase de los dientes: el engrane del eje tiene un hueco centrado hacia +Y (hacia el motor) y el engrane del
# motor tiene un diente centrado hacia -Y (hacia el eje): asi engranan sin chocar.
# Holgura entre dientes (backlash): cada diente es 0.1 mm mas delgado en la primitiva (0.2 mm en el par).
# El agujero en D lleva 0.15 mm de holgura en diametro (ajuste a presion sobre el eje, dato del proyecto: 4.15).
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import poligono_agujeros

# ---------------- PARAMETROS (mm) ----------------
MODULO = 1.5
ANG_PRES = 20.0
N_Z = 16
ANCHO = 8.0
HOL_DIENTE = 0.1                 # adelgazamiento de cada diente en la primitiva (holgura de engrane)
D_EJE = 4.0
LADO_A_LADO = 3.5                # eje en D
HOL_EJE = 0.15
PASOS_FLANCO = 8
PASOS_BASE = 2
X_ENGRANE = P.X_ENGRANE          # inicio del engrane en X (ancho 8: X = -4..4, en el CENTRO del carro)
Z_EJE = P.Z_EJE
Y_MOTOR = P.Y_MOTOR_TRAC
Y_EJE = P.Y_TRAS


def inv(a):
    return math.tan(a) - a


def perfil_engrane(fase_deg):
    """Contorno (x, y) del engrane centrado en el origen, antihorario. fase_deg: angulo del centro del primer diente."""
    r_p = MODULO * N_Z / 2.0
    r_b = r_p * math.cos(math.radians(ANG_PRES))
    r_a = r_p + MODULO
    r_r = r_p - 1.25 * MODULO
    med = ((math.pi * MODULO / 2.0) - HOL_DIENTE) / (2.0 * r_p)   # semiespesor angular en la primitiva
    th_b = med + inv(math.radians(ANG_PRES))

    def theta(r):
        if r <= r_b:
            return th_b
        return med + inv(math.radians(ANG_PRES)) - inv(math.acos(r_b / r))

    paso_ang = 2.0 * math.pi / N_Z
    pts = []

    def polar(r, ang):
        return (r * math.cos(ang), r * math.sin(ang))

    for i in range(N_Z):
        phi = math.radians(fase_deg) + i * paso_ang
        radios = [r_b + (r_a - r_b) * k / PASOS_FLANCO for k in range(PASOS_FLANCO + 1)]
        pts.append(polar(r_r, phi - th_b))
        for r in radios:
            pts.append(polar(r, phi - theta(r)))
        pts.append(polar(r_a, phi))
        for r in reversed(radios):
            pts.append(polar(r, phi + theta(r)))
        pts.append(polar(r_r, phi + th_b))
        a0, a1 = phi + th_b, phi + paso_ang - th_b
        for k in range(1, PASOS_BASE + 1):
            pts.append(polar(r_r, a0 + (a1 - a0) * k / (PASOS_BASE + 1)))
    return pts


def hueco_en_d():
    """Contorno del agujero en D centrado en el origen; el plano queda del lado +X local."""
    r = (D_EJE + HOL_EJE) / 2.0
    x_plano = (LADO_A_LADO - D_EJE / 2.0) + HOL_EJE / 2.0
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


def matriz(y, z):
    """Rotacion de 90 grados sobre Y (Z local -> +X) y traslacion al punto (X_ENGRANE, y, z)."""
    m = adsk.core.Matrix3D.create()
    m.setToRotation(math.pi / 2.0, adsk.core.Vector3D.create(0, 1, 0), adsk.core.Point3D.create(0, 0, 0))
    m.translation = adsk.core.Vector3D.create(X_ENGRANE * MM, y * MM, z * MM)
    return m


def construir(root, nombre, fase_deg, y, z):
    occ = root.occurrences.addNewComponent(matriz(y, z))
    comp = occ.component
    comp.name = nombre
    pts = perfil_engrane(fase_deg)
    hueco = hueco_en_d()
    poligono_agujeros(comp, pts, 0.0, ANCHO, huecos_poligonales=[hueco])
    esperado = (area_shoelace(pts) - area_shoelace(hueco)) * ANCHO
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = nombre
    vol = body.physicalProperties.volume * 1000.0
    bb = occ.bRepBodies.item(0).boundingBox       # caja en coordenadas del carro
    caja = [bb.minPoint.x / MM, bb.maxPoint.x / MM, bb.minPoint.y / MM, bb.maxPoint.y / MM,
            bb.minPoint.z / MM, bb.maxPoint.z / MM]
    esp = [X_ENGRANE, X_ENGRANE + ANCHO,
           y + min(p[1] for p in pts), y + max(p[1] for p in pts),
           z - max(p[0] for p in pts), z - min(p[0] for p in pts)]
    ok = n == 1 and abs(vol - esperado) < 0.002 * esperado and all(abs(a - b) < 0.02 for a, b in zip(caja, esp))
    return comp, n, vol, esperado, caja, esp, ok


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        paso_deg = 360.0 / N_Z
        # engrane del eje: un hueco centrado en +Y (90 grados) -> centro de diente en 90 - paso/2
        comp_a, n_a, v_a, e_a, c_a, s_a, ok_a = construir(root, "K_Engrane_Eje", 90.0 - paso_deg / 2.0, Y_EJE, Z_EJE)
        # engrane del motor: un diente centrado en -Y (270 grados)
        comp_b, n_b, v_b, e_b, c_b, s_b, ok_b = construir(root, "K_Engrane_Motor", 270.0, Y_MOTOR, Z_EJE)
        carpeta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "piezas")
        os.makedirs(carpeta, exist_ok=True)
        em = design.exportManager
        for comp in (comp_a, comp_b):
            em.execute(em.createSTEPExportOptions(os.path.join(carpeta, comp.name + ".step"), comp))
        texto = ""
        for nombre, n, v, e, c, s, ok in (("K_Engrane_Eje", n_a, v_a, e_a, c_a, s_a, ok_a),
                                          ("K_Engrane_Motor", n_b, v_b, e_b, c_b, s_b, ok_b)):
            texto += ("%s\n  Cuerpos: %d | Volumen: %.2f mm3 (esperado %.2f)\n"
                      "  En el carro X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f\n"
                      "  (esperado X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f) -> %s\n"
                      % ((nombre, n, v, e) + tuple(c) + tuple(s) + ("OK" if ok else "NO COINCIDE",)))
        ui.messageBox("Pieza K - Engranes de traccion\n" + texto + ("TODO OK" if ok_a and ok_b else "REVISAR"))
    except Exception:
        ui.messageBox("Fallo en Pieza K:\n%s" % traceback.format_exc())
