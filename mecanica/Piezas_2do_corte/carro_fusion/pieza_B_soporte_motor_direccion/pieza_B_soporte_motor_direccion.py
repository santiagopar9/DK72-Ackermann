# -*- coding: utf-8 -*-
# Pieza B (rev. 2) - Soporte del motor de direccion (JGA25-370 ACOSTADO, eje a lo largo de Y). Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba,
# cara superior del chasis en Z = 4.
#
# CAMBIO rev. 2: el motor ya no va vertical: va acostado (paralelo al chasis), con el eje de salida hacia el
# frente (+Y) y el piñon (Pieza E) en la punta del eje, que engrana con la cremallera (Pieza D) situada DEBAJO.
# Es el mismo tipo de soporte que el del motor de traccion (Pieza J): dos abrazaderas partidas (una sobre el
# reductor y otra sobre el cuerpo del motor) con ranura de 1.5 mm y un tornillo M3 VERTICAL, un riel y 4 pestañas
# con agujeros M3 para fijarlo al chasis. Se modela con el eje del motor a lo largo de X local y se coloca con una
# transformacion del componente (rotacion de +90 grados sobre Z: X local -> +Y del carro, Y local -> -X del carro)
# y una traslacion en Y. Orejas y tornillos de las abrazaderas quedan del lado -X del carro.
#   Motor (hoja de datos): reductor D25 x 21, boss D7 x 2.5, eje D4 en D (12 mm desde la cara), motor 31 mm, encoder
#   hasta 40 mm desde la parte trasera del reductor. Cara del reductor en Y = 79.25; eje del motor a X = 0, Z = 27.
#   Abrazadera del reductor: 10..22 mm detras de la cara (la del cuerpo del motor: X local 14..26).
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
ESP_CHASIS = 4.0
Y_CARA = P.Y_CARA_MOTOR_DIR            # cara del reductor (Y del carro)
X_CARA_LOCAL = 64.0                   # X local de la cara (igual que en la Pieza J)
DESPLAZAMIENTO_Y = Y_CARA - X_CARA_LOCAL   # traslacion en Y del componente
Y_M = 0.0                             # eje del motor en el sistema local (Y local = 0 -> X del carro = 0)
Z_M = 27.0
D_MOTOR = 25.0                        # reductor / cuerpo del motor (a verificar el cuerpo)
HOL_ROD = 0.175                       # alojamiento del motor (tabla de la skill)
D_INT = D_MOTOR + HOL_ROD
D_EXT = 33.0
X_ABRAZADERAS = ((42.0, 54.0), (14.0, 26.0))     # (reductor), (cuerpo del motor), en X local (la del reductor 6 mm mas atras)
X_RIEL = (26.0, 42.0)
ANCHO_RANURA = 1.5
EAR_Y0, EAR_Y1 = Y_M + 14.0, Y_M + 22.0
EAR_Z0, EAR_Z1 = Z_M - 6.0, Z_M + 6.0
Y_TORNILLO = Y_M + 19.0
Z_PEDESTAL_TOPE = 14.0                # debajo del fondo del hueco del motor (14.41)
PED_Y = 10.0
FLANGE_Y = 6.0
Z_PEST = ESP_CHASIS + 3.0
D_M3_PASA = 3.2
D_M3_ROSCA = 2.85
RIEL_Y = 8.0


def area_seccion_abrazadera():
    """Area de la seccion (anillo + orejas + pedestal - ranura) por integracion en malla, coordenadas relativas
    al eje del motor."""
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
    """Rotacion de +90 grados sobre Z (X local -> +Y del carro) y traslacion en Y."""
    m = adsk.core.Matrix3D.create()
    m.setToRotation(math.pi / 2.0, adsk.core.Vector3D.create(0, 0, 1), adsk.core.Point3D.create(0, 0, 0))
    m.translation = adsk.core.Vector3D.create(0, DESPLAZAMIENTO_Y * MM, 0)
    return m


def construir(root):
    """Construye el soporte en 'root' ya colocado. Devuelve (componente, n, vol, esperado, caja, esp_caja, ok)."""
    occ = root.occurrences.addNewComponent(matriz())
    comp = occ.component
    comp.name = "B_Soporte_Motor_Direccion"

    def construir_abrazadera(xa, xb):
        xc = (xa + xb) / 2.0
        caja_agujeros(comp, xa, Y_M - PED_Y, xb, Y_M + PED_Y, ESP_CHASIS, Z_PEDESTAL_TOPE)
        caja_agujeros(comp, xa, Y_M + PED_Y, xb, Y_M + PED_Y + FLANGE_Y, ESP_CHASIS, Z_PEST,
                      [(xc, Y_M + PED_Y + FLANGE_Y / 2, D_M3_PASA)])
        caja_agujeros(comp, xa, Y_M - PED_Y - FLANGE_Y, xb, Y_M - PED_Y, ESP_CHASIS, Z_PEST,
                      [(xc, Y_M - PED_Y - FLANGE_Y / 2, D_M3_PASA)])
        anillo_x(comp, xa, xb, Y_M, Z_M, D_EXT, D_INT)
        caja_agujeros(comp, xa, EAR_Y0, xb, EAR_Y1, EAR_Z0, EAR_Z1)
        corte_caja(comp, xa - 1.0, Y_M + 10.0, xb + 1.0, EAR_Y1 + 1.0,
                   Z_M - ANCHO_RANURA / 2.0, Z_M + ANCHO_RANURA / 2.0)
        corte_vertical(comp, Z_M + ANCHO_RANURA / 2.0, EAR_Z1, circulos=[(xc, Y_TORNILLO, D_M3_PASA)])
        corte_vertical(comp, EAR_Z0, Z_M - ANCHO_RANURA / 2.0, circulos=[(xc, Y_TORNILLO, D_M3_ROSCA)])

    # orden: abrazadera del reductor -> riel (toca su pedestal) -> abrazadera del cuerpo del motor
    construir_abrazadera(*X_ABRAZADERAS[0])
    caja_agujeros(comp, X_RIEL[0], Y_M - RIEL_Y, X_RIEL[1], Y_M + RIEL_Y, ESP_CHASIS, Z_PEST)
    construir_abrazadera(*X_ABRAZADERAS[1])

    # ---- verificacion: volumen esperado (malla + formulas) + caja en el carro ----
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
    body.name = "B_Soporte_Motor_Direccion"
    vol = body.physicalProperties.volume * 1000.0
    bb = occ.bRepBodies.item(0).boundingBox          # caja en coordenadas del carro
    caja = [bb.minPoint.x / MM, bb.maxPoint.x / MM, bb.minPoint.y / MM, bb.maxPoint.y / MM,
            bb.minPoint.z / MM, bb.maxPoint.z / MM]
    y_loc_min = -max(PED_Y + FLANGE_Y, D_EXT / 2.0)       # local Y: el anillo sobresale de las pestañas
    esp = [-EAR_Y1, -y_loc_min,                                                # X carro = -Y local
           X_ABRAZADERAS[1][0] + DESPLAZAMIENTO_Y, X_ABRAZADERAS[0][1] + DESPLAZAMIENTO_Y,   # Y carro = X local + desplaz.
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
        em.execute(em.createSTEPExportOptions(os.path.join(carpeta, "B_Soporte_Motor_Direccion.step"), comp))
        ui.messageBox("Pieza B (rev. 2) - Soporte motor direccion\nCuerpos: %d (esperado 1)\n"
                      "Volumen: %.2f mm3 (esperado %.2f)\n"
                      "En el carro X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f\n"
                      "(esperado X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f)\n%s"
                      % ((n, vol, esperado) + tuple(caja) + tuple(esp) + ("OK" if ok else "NO COINCIDE",)))
    except Exception:
        ui.messageBox("Fallo en Pieza B:\n%s" % traceback.format_exc())
