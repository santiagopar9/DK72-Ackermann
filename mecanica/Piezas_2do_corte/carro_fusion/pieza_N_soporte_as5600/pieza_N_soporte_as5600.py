# -*- coding: utf-8 -*-
# Pieza N - Soporte (bolsillo) del encoder magnetico AS5600, perpendicular al chasis y justo EN FRENTE del piñon de la
# direccion. Medidas en mm. Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba,
# cara superior del chasis Z = 4.
#
# Geometria (todo referido al eje del motor de direccion / piñon: X = 0, Z = 27):
#   - El piñon (Pieza E) lleva un cubo frontal con el iman diametral 6 x 2.5 (cara del iman en Y = 137.42).
#   - El modulo AS5600 (PCB 23 x 23 x 1.6, agujeros 17 x 17) se coloca con el chip HACIA el iman: la cara de componentes
#     del PCB queda en Y = 141.17 y el chip (1.75 mm de alto) sobresale hasta Y = 139.42, es decir 2.0 mm del iman.
#     Centro del PCB = centro del chip = (X = 0, Z = 27) = eje del piñon.
#   - Una placa vertical de 6 mm (Y = 142.77..148.77) sostiene el PCB por detras; un marco de 1.6 mm (la profundidad del
#     PCB) forma el bolsillo de 23.4 x 23.4 mm (0.2 mm de holgura por lado). Hay escotaduras arriba y abajo para el
#     conector y los cables.
#   - 4 agujeros de rosca directa D2.85 (17 x 17, profundidad 5) para tornillos M3x6 puestos desde el lado del chip.
#   - Dos patas (delante y detras, 3 mm de espesor) con 2 agujeros M3 cada una atornillan la pieza al chasis; por eso el
#     chasis se alarga hasta Y = 160.
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import caja_agujeros, corte_caja, poligono_y, corte_poligono_y, corte_circulos_y

# ---------------- PARAMETROS (mm) ----------------
ESP_CHASIS = P.ESP_CHASIS
Z_C = P.Z_EJE                                   # altura del eje del piñon
PARED = 1.6                                     # espesor del marco = espesor del PCB
BOLSILLO = P.PCB_LADO + 0.4                     # 23.4
LADO = BOLSILLO + 2 * PARED                     # 26.6
HX = LADO / 2.0
Y_MARCO0 = P.Y_PCB_FRENTE                       # 141.17 (cara de componentes del PCB)
Y_PLACA0 = Y_MARCO0 + PARED                     # 142.77 (cara trasera del PCB)
ESP_PLACA = 6.0
Y_PLACA1 = Y_PLACA0 + ESP_PLACA                 # 148.77
Z_MARCO0 = Z_C - BOLSILLO / 2.0 - PARED         # 13.7
Z_TOPE = Z_C + BOLSILLO / 2.0 + PARED           # 40.3
D_ROSCA = 2.85                                  # M3 de rosca directa
PROF_ROSCA = 5.0
D_M3_PASA = 3.2
ESC_ANCHO = 14.0                                # escotaduras arriba y abajo
ESP_PATA = 3.0
Y_PATA_T0, Y_PATA_F1 = 135.5, 158.0
Y_AGUJERO_T = 139.0                             # agujeros de las patas (tornillos al chasis)
Y_AGUJERO_F = 153.5
X_AGUJERO_PATA = 8.0
HUECOS_CHASIS = [(sx * X_AGUJERO_PATA, y) for sx in (-1, 1) for y in (Y_AGUJERO_T, Y_AGUJERO_F)]


def construir(root):
    """Construye la pieza N en 'root' ya colocada. Devuelve (componente, n, vol, esperado, caja, esp_caja, ok)."""
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = "N_Soporte_AS5600"
    # 1) placa vertical
    poligono_y(comp, [(-HX, ESP_CHASIS), (HX, ESP_CHASIS), (HX, Z_TOPE), (-HX, Z_TOPE)], Y_PLACA0, Y_PLACA1, (0.0, 20.0))
    # 2) marco del bolsillo (por delante de la placa)
    poligono_y(comp, [(-HX, Z_MARCO0), (HX, Z_MARCO0), (HX, Z_TOPE), (-HX, Z_TOPE)], Y_MARCO0, Y_PLACA0, (HX - 0.5, Z_C))
    # 3) hueco del bolsillo (23.4 x 23.4, profundidad = grosor del PCB)
    hb = BOLSILLO / 2.0
    corte_poligono_y(comp, [(-hb, Z_C - hb), (hb, Z_C - hb), (hb, Z_C + hb), (-hb, Z_C + hb)], Y_MARCO0, PARED, False, (0.0, Z_C))
    # 4) escotaduras para conector y cables (arriba y abajo)
    corte_caja(comp, -ESC_ANCHO / 2, Y_MARCO0 - 0.5, ESC_ANCHO / 2, Y_PLACA0, Z_C + hb, Z_TOPE + 1.0)
    corte_caja(comp, -ESC_ANCHO / 2, Y_MARCO0 - 0.5, ESC_ANCHO / 2, Y_PLACA0, Z_MARCO0 - 1.0, Z_C - hb)
    # 5) patas con agujeros M3 al chasis
    caja_agujeros(comp, -HX, Y_PATA_T0, HX, Y_PLACA0, ESP_CHASIS, ESP_CHASIS + ESP_PATA,
                  [(sx * X_AGUJERO_PATA, Y_AGUJERO_T, D_M3_PASA) for sx in (-1, 1)])
    caja_agujeros(comp, -HX, Y_PLACA1, HX, Y_PATA_F1, ESP_CHASIS, ESP_CHASIS + ESP_PATA,
                  [(sx * X_AGUJERO_PATA, Y_AGUJERO_F, D_M3_PASA) for sx in (-1, 1)])
    # 6) 4 agujeros de rosca directa 17 x 17 centrados en el eje
    m = P.PCB_SEP / 2.0
    corte_circulos_y(comp, Y_PLACA0, [(sx * m, Z_C + sz * m, D_ROSCA) for sx in (-1, 1) for sz in (-1, 1)], PROF_ROSCA, False)

    # ---- verificacion: volumen por formula + caja ----
    v_placa = LADO * ESP_PLACA * (Z_TOPE - ESP_CHASIS)
    v_marco = (LADO * PARED * (Z_TOPE - Z_MARCO0) - BOLSILLO * PARED * BOLSILLO - 2 * ESC_ANCHO * PARED * PARED)
    v_patas = (LADO * (Y_PLACA0 - Y_PATA_T0) + LADO * (Y_PATA_F1 - Y_PLACA1)) * ESP_PATA \
        - 4 * math.pi * (D_M3_PASA / 2) ** 2 * ESP_PATA
    v_roscas = 4 * math.pi * (D_ROSCA / 2) ** 2 * PROF_ROSCA
    esperado = v_placa + v_marco + v_patas - v_roscas
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = "N_Soporte_AS5600"
    vol = body.physicalProperties.volume * 1000.0
    bb = body.boundingBox
    caja = [bb.minPoint.x / MM, bb.maxPoint.x / MM, bb.minPoint.y / MM, bb.maxPoint.y / MM,
            bb.minPoint.z / MM, bb.maxPoint.z / MM]
    esp = [-HX, HX, Y_PATA_T0, Y_PATA_F1, ESP_CHASIS, Z_TOPE]
    ok = n == 1 and abs(vol - esperado) < 0.5 and all(abs(a - b) < 0.02 for a, b in zip(caja, esp))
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
        em.execute(em.createSTEPExportOptions(os.path.join(carpeta, "N_Soporte_AS5600.step"), comp))
        ui.messageBox("Pieza N - Soporte AS5600\nCuerpos: %d (esperado 1)\nVolumen: %.2f mm3 (esperado %.2f)\n"
                      "Caja X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f\n(esperado X %.2f..%.2f, Y %.2f..%.2f, Z %.2f..%.2f)\n%s"
                      % ((n, vol, esperado) + tuple(caja) + tuple(esp) + ("OK" if ok else "NO COINCIDE",)))
    except Exception:
        ui.messageBox("Fallo en Pieza N:\n%s" % traceback.format_exc())
