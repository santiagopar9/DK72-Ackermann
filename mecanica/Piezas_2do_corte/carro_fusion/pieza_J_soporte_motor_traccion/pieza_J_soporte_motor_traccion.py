# -*- coding: utf-8 -*-
# Pieza J (rev. 2) - Soporte del motor de traccion (JGA25-370 horizontal, INVERTIDO, junto al eje trasero). Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba,
# cara superior del chasis en Z = 4.
#
# CAMBIO rev. 2: el motor va "invertido": su eje de salida apunta hacia -X (hacia el centro del carro) para que los
# dos engranes (Pieza K) queden en el CENTRO (X = -4..4). Cuerpo del motor hacia +X:
#   cara del reductor X = 8; reductor X = 8..29; motor X = 29..60; encoder hasta X = 69; eje hasta X = -4.
#   Eje del motor a Y = -56.75 (24 mm delante del eje trasero), Z = 27.
# Mismo tipo de soporte que el del motor de direccion (Pieza B): dos abrazaderas partidas (reductor: X = 12..24;
# cuerpo del motor: X = 46..58) con ranura de 1.5 mm y un tornillo M3 VERTICAL, un riel entre ellas (X = 24..46) y
# 4 pestañas con agujeros M3 para fijarlo al chasis. Orejas y tornillos del lado +Y (alejados del eje trasero).
# Se modela con el eje del motor a lo largo de X local (orejas hacia -Y local) y se coloca con una rotacion de
# 180 grados sobre Z (X local -> -X del carro, Y local -> -Y del carro) y una traslacion.
# El diametro del cuerpo del motor (25 / 24.4) esta por verificar.
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import caja_agujeros, corte_caja, corte_vertical, anillo_x

# ---------------- PARAMETROS (mm) ----------------
ESP_CHASIS = P.ESP_CHASIS
X_CARA_LOCAL = 64.0                         # X local de la cara del reductor (el eje apunta a +X local)
TRASLACION_X = P.X_CARA_MOTOR_TRAC + X_CARA_LOCAL      # X carro = TRASLACION_X - X local  (cara -> X = 8)
TRASLACION_Y = P.Y_MOTOR_TRAC                           # Y carro = TRASLACION_Y - Y local
Y_M = 0.0                                   # eje del motor en el sistema local
Z_M = P.Z_EJE
D_MOTOR = 25.0
HOL_ROD = 0.175
D_INT = D_MOTOR + HOL_ROD
D_EXT = 33.0
X_ABRAZADERAS = ((48.0, 60.0), (14.0, 26.0))     # (reductor), (cuerpo del motor), en X local
X_RIEL = (26.0, 48.0)
ANCHO_RANURA = 1.5
LADO = -1.0                                  # orejas hacia -Y local (= +Y del carro tras girar 180 grados)
EAR_Y0, EAR_Y1 = Y_M + LADO * 22.0, Y_M + LADO * 14.0     # (ordenados mas abajo)
EAR_Z0, EAR_Z1 = Z_M - 6.0, Z_M + 6.0
Y_TORNILLO = Y_M + LADO * 19.0
Z_PEDESTAL_TOPE = 14.0
PED_Y = 10.0
FLANGE_Y = 6.0
Z_PEST = ESP_CHASIS + 3.0
D_M3_PASA = 3.2
D_M3_ROSCA = 2.85
RIEL_Y = 8.0


def area_seccion_abrazadera():
    """Area de la seccion (anillo + orejas + pedestal - ranura) por integracion en malla; coordenadas relativas al
    eje del motor, con las orejas hacia +y (la seccion es simetrica respecto a su lado)."""
    r_e, r_i = D_EXT / 2.0, D_INT / 2.0
    paso = 0.05
    celdas = 0
    y = -17.0
    while y < 23.0:
        z = -24.0
        while z < 17.0:
            r2 = y * y + z * z
            en_anillo = r_i * r_i <= r2 <= r_e * r_e
            en_oreja = 14.0 <= y <= 22.0 and -6.0 <= z <= 6.0
            en_pedestal = abs(y) <= PED_Y and (ESP_CHASIS - Z_M) <= z <= (Z_PEDESTAL_TOPE - Z_M)
            en_ranura = y >= 10.0 and abs(z) <= ANCHO_RANURA / 2.0
            if (en_anillo or en_oreja or en_pedestal) and not en_ranura:
                celdas += 1
            z += paso
        y += paso
    return celdas * paso * paso


def matriz():
    """Rotacion de 180 grados sobre Z y traslacion (X carro = TRASLACION_X - X local; Y carro = TRASLACION_Y - Y local)."""
    m = adsk.core.Matrix3D.create()
    m.setToRotation(math.pi, adsk.core.Vector3D.create(0, 0, 1), adsk.core.Point3D.create(0, 0, 0))
    m.translation = adsk.core.Vector3D.create(TRASLACION_X * MM, TRASLACION_Y * MM, 0)
    return m


def construir(root):
    """Construye el soporte en 'root' ya colocado. Devuelve (componente, n, vol, esperado, caja, esp_caja, ok)."""
    occ = root.occurrences.addNewComponent(matriz())
    comp = occ.component
    comp.name = "J_Soporte_Motor_Traccion"
    ey0, ey1 = sorted((EAR_Y0, EAR_Y1))

    def construir_abrazadera(xa, xb):
        xc = (xa + xb) / 2.0
        caja_agujeros(comp, xa, Y_M - PED_Y, xb, Y_M + PED_Y, ESP_CHASIS, Z_PEDESTAL_TOPE)
        caja_agujeros(comp, xa, Y_M + PED_Y, xb, Y_M + PED_Y + FLANGE_Y, ESP_CHASIS, Z_PEST,
                      [(xc, Y_M + PED_Y + FLANGE_Y / 2, D_M3_PASA)])
        caja_agujeros(comp, xa, Y_M - PED_Y - FLANGE_Y, xb, Y_M - PED_Y, ESP_CHASIS, Z_PEST,
                      [(xc, Y_M - PED_Y - FLANGE_Y / 2, D_M3_PASA)])
        anillo_x(comp, xa, xb, Y_M, Z_M, D_EXT, D_INT)
        caja_agujeros(comp, xa, ey0, xb, ey1, EAR_Z0, EAR_Z1)
        y_a, y_b = sorted((Y_M + LADO * 10.0, Y_M + LADO * 23.0))       # ranura desde la pared hasta el borde de las orejas
        corte_caja(comp, xa - 1.0, y_a, xb + 1.0, y_b, Z_M - ANCHO_RANURA / 2.0, Z_M + ANCHO_RANURA / 2.0)
        corte_vertical(comp, Z_M + ANCHO_RANURA / 2.0, EAR_Z1, circulos=[(xc, Y_TORNILLO, D_M3_PASA)])
        corte_vertical(comp, EAR_Z0, Z_M - ANCHO_RANURA / 2.0, circulos=[(xc, Y_TORNILLO, D_M3_ROSCA)])

    # orden: abrazadera del reductor -> riel (toca su pedestal) -> abrazadera del cuerpo del motor
    construir_abrazadera(*X_ABRAZADERAS[0])
    caja_agujeros(comp, X_RIEL[0], Y_M - RIEL_Y, X_RIEL[1], Y_M + RIEL_Y, ESP_CHASIS, Z_PEST)
    construir_abrazadera(*X_ABRAZADERAS[1])

    # ---- verificacion ----
    ancho = X_ABRAZADERAS[0][1] - X_ABRAZADERAS[0][0]
    a_sec = area_seccion_abrazadera()
    h_ear_sup = EAR_Z1 - (Z_M + ANCHO_RANURA / 2.0)
    h_ear_inf = (Z_M - ANCHO_RANURA / 2.0) - EAR_Z0
    v_tornillo = (math.pi * (D_M3_PASA / 2) ** 2 * h_ear_sup + math.pi * (D_M3_ROSCA / 2) ** 2 * h_ear_inf)
    v_abraz = a_sec * ancho - v_tornillo
    h_pest = Z_PEST - ESP_CHASIS
    v_pest = 2 * (ancho * FLANGE_Y * h_pest - math.pi * (D_M3_PASA / 2) ** 2 * h_pest)
    v_riel = (X_RIEL[1] - X_RIEL[0]) * 2 * RIEL_Y * h_pest
    esperado = 2 * (v_abraz + v_pest) + v_riel
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = "J_Soporte_Motor_Traccion"
    vol = body.physicalProperties.volume * 1000.0
    bb = occ.bRepBodies.item(0).boundingBox          # caja en coordenadas del carro
    caja = [bb.minPoint.x / MM, bb.maxPoint.x / MM, bb.minPoint.y / MM, bb.maxPoint.y / MM,
            bb.minPoint.z / MM, bb.maxPoint.z / MM]
    y_loc_ext = (min(-max(PED_Y + FLANGE_Y, D_EXT / 2.0), ey0), max(max(PED_Y + FLANGE_Y, D_EXT / 2.0), ey1))
    esp = [TRASLACION_X - X_ABRAZADERAS[0][1], TRASLACION_X - X_ABRAZADERAS[1][0],
           TRASLACION_Y - y_loc_ext[1], TRASLACION_Y - y_loc_ext[0],
           ESP_CHASIS, Z_M + D_EXT / 2.0]
    ok = (n == 1 and abs(vol - esperado) < 0.003 * esperado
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
        em.execute(em.createSTEPExportOptions(os.path.join(carpeta, "J_Soporte_Motor_Traccion.step"), comp))
        ui.messageBox("Pieza J (rev. 2) - Soporte motor traccion\nCuerpos: %d (esperado 1)\nVolumen: %.2f mm3 (esperado %.2f)\n"
                      "En el carro X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f\n"
                      "(esperado X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f)\n%s"
                      % ((n, vol, esperado) + tuple(caja) + tuple(esp) + ("OK" if ok else "NO COINCIDE",)))
    except Exception:
        ui.messageBox("Fallo en Pieza J:\n%s" % traceback.format_exc())
