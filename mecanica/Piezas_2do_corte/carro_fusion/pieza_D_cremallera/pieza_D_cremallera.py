# -*- coding: utf-8 -*-
# Pieza D (rev. 2) - Cremallera con correderas para las varillas guia. Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba,
# cara superior del chasis en Z = 4.
#
# CAMBIO rev. 2: el motor de direccion va ACOSTADO (eje a lo largo de Y, paralelo al chasis). El piñon (Pieza E)
# gira alrededor de un eje horizontal y la cremallera queda DEBAJO de el con los dientes hacia ARRIBA.
# Cremallera recta modulo 1.5, angulo de presion 20 grados, 28 dientes (datos del proyecto, a verificar).
# Se mueve a lo largo de X. Linea primitiva en Z = 16.5 (= 27 - 10.5, el eje del piñon esta a Z = 27 y su radio
# primitivo es 10.5). Puntas de los dientes en Z = 18, raices en Z = 14.625, fondo del cuerpo en Z = 8.125.
# Ancho en Y: 8 mm (igual al del piñon), de Y = 83.25 a 91.25, centrada en Y = 87.25 (como antes, asi que las
# bielas y las varillas no cambian).
# Extremos (|X| = 67.5..79) macizos hasta la altura de las puntas; llevan un pasador VERTICAL D3 a
# X = +-71.45 (142.9 mm entre pasadores) para las bielas.
# Dos correderas (X = +-35..47) pegadas a la cara trasera (Y = 91.25) con 2 agujeros deslizantes de D6 + 0.25
# sobre las varillas de la Pieza C (Y = 100, Z = 10 y 18). Carrera de la cremallera: +-8 mm.
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import poligono_y, caja_agujeros, agujero_x_simetrico, corte_vertical

# ---------------- PARAMETROS (mm) ----------------
MODULO = 1.5
ANG_PRES = 20.0
N_DIENTES = 28
Z_PRIMITIVA = 16.5        # eje del piñon (Z = 27) - radio primitivo 10.5
LARGO = 158.0
Y0, Y1 = P.Y_RACK0, P.Y_RACK1     # ancho de 8 mm (centrado en el pasador, Y = 88.98)
Y_CENTRO = (Y0 + Y1) / 2.0
CUERPO_BAJO = 6.5         # espesor del cuerpo por debajo de las raices
D_PASADOR = 3.0
HOL_PRESS = 0.075         # pasador fijo en la cremallera
X_PASADOR = P.X_PASADOR    # 142.9 / 2
HOL_MOVIL = 0.25          # correderas sobre varillas
D_VARILLA = 6.0
Y_VARILLA = P.Y_VARILLA          # varillas 7.5 mm DETRAS de la cara trasera de la cremallera (Y = 118.02)
Z_VARILLAS = (10.0, 18.0)
X_CORR_0, X_CORR_1 = 35.0, 47.0     # corredera derecha (la izquierda es simetrica)
PROF_CORR = 15.0                    # espesor de las correderas en Y, hacia atras de la cremallera
Z_CORR_0, Z_CORR_1 = 5.5, 22.5
X_EXT = 67.5                          # inicio de los extremos macizos


def perfil_cremallera():
    """Contorno (X, Z) de la seccion de la cremallera (dientes hacia +Z), en sentido antihorario."""
    paso = math.pi * MODULO
    tan = math.tan(math.radians(ANG_PRES))
    add, ded = MODULO, 1.25 * MODULO
    z_punta, z_raiz = Z_PRIMITIVA + add, Z_PRIMITIVA - ded
    z_fondo = z_raiz - CUERPO_BAJO
    t_prim = paso / 2.0
    t_punta = t_prim - 2 * add * tan
    t_raiz = t_prim + 2 * ded * tan
    pts = [(-LARGO / 2, z_fondo), (-LARGO / 2, z_punta), (-X_EXT, z_punta), (-X_EXT, z_raiz)]
    for i in range(N_DIENTES):
        xc = (i - (N_DIENTES - 1) / 2.0) * paso
        pts += [(xc - t_raiz / 2, z_raiz), (xc - t_punta / 2, z_punta),
                (xc + t_punta / 2, z_punta), (xc + t_raiz / 2, z_raiz)]
    pts += [(X_EXT, z_raiz), (X_EXT, z_punta), (LARGO / 2, z_punta), (LARGO / 2, z_fondo)]
    return pts, z_punta, z_raiz, z_fondo


def area_shoelace(pts):
    """Area del poligono por la formula de Gauss (independiente de Fusion)."""
    s = 0.0
    for k in range(len(pts)):
        x0, y0 = pts[k]
        x1, y1 = pts[(k + 1) % len(pts)]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def construir(root):
    """Construye la cremallera en 'root' (ya en posicion). Devuelve (componente, n, vol, esperado, dim, esp_dim, ok)."""
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = "D_Cremallera"
    pts, z_punta, z_raiz, z_fondo = perfil_cremallera()
    d_pas = D_PASADOR + HOL_PRESS
    # 1) cuerpo de la cremallera (dientes hacia arriba), extruido en Y
    poligono_y(comp, pts, Y0, Y1, probe_xz=(0.0, z_fondo + 1.0))
    # 2) agujeros verticales de los pasadores
    corte_vertical(comp, z_fondo, z_punta, circulos=[(-X_PASADOR, Y_CENTRO, d_pas), (X_PASADOR, Y_CENTRO, d_pas)])
    # 3) dos correderas pegadas a la cara trasera, con 2 agujeros deslizantes cada una
    d_corr = D_VARILLA + HOL_MOVIL
    for s in (-1, 1):
        xa, xb = sorted((s * X_CORR_0, s * X_CORR_1))
        caja_agujeros(comp, xa, Y0 - PROF_CORR, xb, Y0, Z_CORR_0, Z_CORR_1)
        for z in Z_VARILLAS:
            agujero_x_simetrico(comp, (xa + xb) / 2.0, Y_VARILLA, z, d_corr, (xb - xa) + 2.0)

    # ---- verificacion: volumen esperado (formula de Gauss) + caja ----
    ancho_y = Y1 - Y0
    v_cremallera = area_shoelace(pts) * ancho_y - 2 * math.pi * (d_pas / 2) ** 2 * (z_punta - z_fondo)
    ancho_c = X_CORR_1 - X_CORR_0
    v_corr = (ancho_c * PROF_CORR * (Z_CORR_1 - Z_CORR_0)
              - len(Z_VARILLAS) * math.pi * (d_corr / 2) ** 2 * ancho_c)
    esperado = v_cremallera + 2 * v_corr
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = "D_Cremallera"
    vol = body.physicalProperties.volume * 1000.0
    bb = body.boundingBox
    dim = [(bb.maxPoint.x - bb.minPoint.x) / MM, (bb.maxPoint.y - bb.minPoint.y) / MM,
           (bb.maxPoint.z - bb.minPoint.z) / MM]
    esp_dim = (LARGO, Y1 - (Y0 - PROF_CORR), Z_CORR_1 - min(Z_CORR_0, z_fondo))
    ok = n == 1 and abs(vol - esperado) < 0.002 * esperado and all(abs(a - b) < 0.01 for a, b in zip(dim, esp_dim))
    return comp, n, vol, esperado, dim, esp_dim, ok


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        comp, n, vol, esperado, dim, esp_dim, ok = construir(root)
        carpeta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "piezas")
        os.makedirs(carpeta, exist_ok=True)
        em = design.exportManager
        em.execute(em.createSTEPExportOptions(os.path.join(carpeta, "D_Cremallera.step"), comp))
        ui.messageBox("Pieza D (rev. 2) - Cremallera\nCuerpos: %d (esperado 1)\nVolumen: %.2f mm3 (esperado %.2f)\n"
                      "Caja: %.2f x %.2f x %.2f mm (esperado %.2f x %.2f x %.2f)\n%s"
                      % (n, vol, esperado, dim[0], dim[1], dim[2], esp_dim[0], esp_dim[1], esp_dim[2],
                         "OK" if ok else "NO COINCIDE"))
    except Exception:
        ui.messageBox("Fallo en Pieza D:\n%s" % traceback.format_exc())
