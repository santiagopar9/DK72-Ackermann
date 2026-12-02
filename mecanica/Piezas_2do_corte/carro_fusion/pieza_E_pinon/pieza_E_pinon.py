# -*- coding: utf-8 -*-
# Pieza E (rev. 2) - Piñon de la direccion (engrana con la cremallera de la Pieza D). Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba.
#
# CAMBIO rev. 2: el motor de direccion va ACOSTADO (eje a lo largo de Y). El piñon se modela con su eje en Z local
# (centro en el origen, Z local = 0..8) y se coloca con una transformacion del componente:
#   rotacion de -90 grados sobre X (Z local -> +Y del carro; Y local -> -Z del carro) + traslacion a (0, 83.25, 27).
# Queda con su eje en X = 0, Z = 27 y ocupa Y = 83.25..91.25 (la punta del eje del motor: la cara del reductor esta
# en Y = 79.25 y el plano del eje de 8 mm de largo ocupa los ultimos 8 mm de los 12 mm de eje).
# Piñon recto de evolvente: modulo 1.5, angulo de presion 20 grados, Z = 14 dientes (datos del proyecto, a verificar).
# Diametro primitivo 21, exterior 24, de raiz 17.25. Cada diente es 0.1 mm mas delgado (holgura de engrane).
# Agujero en D de D4.15 con plano a 3.5 mm de lado a lado (dato del proyecto); el plano queda hacia +X.
# Fase de los dientes: la cremallera esta DEBAJO (direccion -Z del carro = +Y local); con la cremallera centrada
# (X = 0) tiene un hueco ahi, asi que un DIENTE del piñon queda centrado en esa direccion (y no choca).
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import poligono_agujeros, disco, corte_vertical

# ---------------- PARAMETROS (mm) ----------------
MODULO = 1.5
ANG_PRES = 20.0
N_Z = 14
ANCHO = 8.0
Z0, Z1 = 0.0, 8.0                 # Z local
CX, CY = 0.0, 0.0                 # centro local
D_EJE = 4.0
LADO_A_LADO = 3.5          # eje en D: de la parte redonda al plano
HOL_EJE = 0.15             # holgura diametral del agujero del eje (dato del proyecto: D4.15)
PASOS_FLANCO = 8
PASOS_BASE = 2             # puntos intermedios del arco de raiz entre dientes
HOL_DIENTE = 0.1           # cada diente 0.1 mm mas delgado en la primitiva (holgura de engrane para FDM)
# cubo frontal para el iman del encoder AS5600 (iman diametral 6 x 2.5 mm, bolsillo con holgura 0.1)
D_CUBO = P.D_CUBO_PINON
H_CUBO = P.H_CUBO_PINON
D_BOLSILLO_IMAN = P.D_IMAN + 0.1
PROF_IMAN = P.H_IMAN + 0.1
# posicion en el carro
Y_CARA_REDUCTOR = P.Y_CARA_MOTOR_DIR
Y_PINON = Y_CARA_REDUCTOR + 4.0   # el plano de 8 mm ocupa los ultimos 8 de los 12 mm de eje
Z_EJE = P.Z_EJE


def inv(a):
    return math.tan(a) - a


def perfil_pinon():
    """Contorno (X, Y) local del piñon con flancos de evolvente, en sentido antihorario, centrado en (CX, CY)."""
    r_p = MODULO * N_Z / 2.0
    r_b = r_p * math.cos(math.radians(ANG_PRES))
    r_a = r_p + MODULO
    r_r = r_p - 1.25 * MODULO
    med = ((math.pi * MODULO / 2.0) - HOL_DIENTE) / (2.0 * r_p)   # semiespesor angular en la primitiva (con holgura)
    th_b = med + inv(math.radians(ANG_PRES))                # semiespesor angular en el circulo base

    def theta(r):
        if r <= r_b:
            return th_b
        return med + inv(math.radians(ANG_PRES)) - inv(math.acos(r_b / r))

    paso_ang = 2.0 * math.pi / N_Z
    fase = math.radians(90.0)                               # un DIENTE centrado en +Y local (= debajo, hacia la cremallera)
    pts = []

    def polar(r, ang):
        return (CX + r * math.cos(ang), CY + r * math.sin(ang))

    for i in range(N_Z):
        phi = fase + i * paso_ang
        radios = [r_b + (r_a - r_b) * k / PASOS_FLANCO for k in range(PASOS_FLANCO + 1)]
        pts.append(polar(r_r, phi - th_b))                  # raiz izquierda
        for r in radios:                                    # flanco izquierdo, de la base a la punta
            pts.append(polar(r, phi - theta(r)))
        pts.append(polar(r_a, phi))                         # centro de la punta
        for r in reversed(radios):                          # flanco derecho, de la punta a la base
            pts.append(polar(r, phi + theta(r)))
        pts.append(polar(r_r, phi + th_b))                  # raiz derecha
        a0, a1 = phi + th_b, phi + paso_ang - th_b
        for k in range(1, PASOS_BASE + 1):                  # arco de raiz hasta el siguiente diente
            pts.append(polar(r_r, a0 + (a1 - a0) * k / (PASOS_BASE + 1)))
    return pts


def hueco_en_d():
    """Contorno del agujero en D (X, Y) local: arco de radio (D4+holgura)/2 y plano del lado +X."""
    r = (D_EJE + HOL_EJE) / 2.0
    x_plano = (LADO_A_LADO - D_EJE / 2.0) + HOL_EJE / 2.0
    a0 = math.acos(x_plano / r)
    n = 60
    pts = []
    for k in range(n + 1):
        a = a0 + (2 * math.pi - 2 * a0) * k / n
        pts.append((CX + r * math.cos(a), CY + r * math.sin(a)))
    return pts


def area_shoelace(pts):
    """Area del poligono (formula de Gauss), independiente de Fusion."""
    s = 0.0
    for k in range(len(pts)):
        x0, y0 = pts[k]
        x1, y1 = pts[(k + 1) % len(pts)]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def matriz():
    """Rotacion de -90 grados sobre X (Z local -> +Y del carro) y traslacion a (0, Y_PINON, Z_EJE)."""
    m = adsk.core.Matrix3D.create()
    m.setToRotation(-math.pi / 2.0, adsk.core.Vector3D.create(1, 0, 0), adsk.core.Point3D.create(0, 0, 0))
    m.translation = adsk.core.Vector3D.create(0, Y_PINON * MM, Z_EJE * MM)
    return m


def construir(root):
    """Construye el piñon en 'root' ya colocado. Devuelve (componente, n, vol, esperado, caja, esp_caja, ok)."""
    occ = root.occurrences.addNewComponent(matriz())
    comp = occ.component
    comp.name = "E_Pinon"
    pts = perfil_pinon()
    hueco = hueco_en_d()
    poligono_agujeros(comp, pts, Z0, Z1, huecos_poligonales=[hueco])
    # cubo frontal integral con el bolsillo del iman del AS5600 (concentrico con el eje)
    disco(comp, CX, CY, D_CUBO, Z1, Z1 + H_CUBO)
    corte_vertical(comp, Z1 + H_CUBO - PROF_IMAN, Z1 + H_CUBO + 1.0, circulos=[(CX, CY, D_BOLSILLO_IMAN)])
    v_cubo = math.pi * (D_CUBO / 2) ** 2 * H_CUBO - math.pi * (D_BOLSILLO_IMAN / 2) ** 2 * PROF_IMAN
    esperado = (area_shoelace(pts) - area_shoelace(hueco)) * ANCHO + v_cubo
    r_p = MODULO * N_Z / 2.0
    a_min = math.pi * (r_p - 1.25 * MODULO) ** 2 - area_shoelace(hueco)
    a_max = math.pi * (r_p + MODULO) ** 2
    cordura = a_min * ANCHO < esperado < a_max * ANCHO
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = "E_Pinon"
    vol = body.physicalProperties.volume * 1000.0
    bb = occ.bRepBodies.item(0).boundingBox          # caja en coordenadas del carro
    caja = [bb.minPoint.x / MM, bb.maxPoint.x / MM, bb.minPoint.y / MM, bb.maxPoint.y / MM,
            bb.minPoint.z / MM, bb.maxPoint.z / MM]
    esp = [min(p[0] for p in pts), max(p[0] for p in pts), Y_PINON, Y_PINON + ANCHO + H_CUBO,
           Z_EJE - max(p[1] for p in pts), Z_EJE - min(p[1] for p in pts)]
    ok = (n == 1 and cordura and abs(vol - esperado) < 0.002 * esperado
          and all(abs(a - b) < 0.02 for a, b in zip(caja, esp)))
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
        em.execute(em.createSTEPExportOptions(os.path.join(carpeta, "E_Pinon.step"), comp))
        ui.messageBox("Pieza E (rev. 2) - Piñon\nCuerpos: %d (esperado 1)\nVolumen: %.2f mm3 (esperado %.2f)\n"
                      "En el carro X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f\n"
                      "(esperado X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f)\n%s"
                      % ((n, vol, esperado) + tuple(caja) + tuple(esp) + ("OK" if ok else "NO COINCIDE",)))
    except Exception:
        ui.messageBox("Fallo en Pieza E:\n%s" % traceback.format_exc())
