# -*- coding: utf-8 -*-
# Pieza O - Placas de union del chasis partido (5 placas bajo el chasis). Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba, chasis Z = 0..4.
#
# Cada placa va PEGADA y ATORNILLADA por debajo del chasis (Z = -3..0) y puentea una costura entre cuadrantes:
#   O1_Union_Y        costura Y = 0, X -96..96, 12 tornillos M3x8 (X = +-12, +-50, +-90; Y = +-5)
#   O2_Union_X_Del    costura X = 0 delante, Y 11..68, 4 tornillos (X = +-5; Y = 15 y 60)
#   O3_Union_B        costura X = 0 bajo la Pieza B, Y 71..112, usa los 4 agujeros M3 de las abrazaderas de B
#   O4_Union_N        costura X = 0 bajo la Pieza N, Y 132..158, usa los 4 agujeros M3 de las patas de N
#   O5_Union_X_Tras   costura X = 0 detras, Y -140..-11, 6 tornillos (X = +-5; Y = -15, -65, -130)
# Los tornillos M3x8 entran por arriba (cabeza sobre el chasis, Z = 4..7) y la tuerca M3 queda ATRAPADA en un bolsillo
# hexagonal (5.8 mm entre caras, 2.6 de profundidad) en la cara inferior de la placa. Los de B y N (M3x10 desde la
# abrazadera/pata) usan el mismo bolsillo. Altura libre: la placa baja el chasis hasta Z = -3 y las ruedas llegan a -5.5.
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import caja_agujeros, corte_vertical

ESP_PLACA = 3.0
D_M3_PASA = 3.2
AF_BOLSILLO = 5.8                 # tuerca M3 de 5.5 mm entre caras + 0.3 mm de holgura
PROF_BOLSILLO = 2.6               # tuerca de 2.4 mm de alto + 0.2 mm
Y_B = (P.Y_CARA_MOTOR_DIR - 64.0 + 20.0, P.Y_CARA_MOTOR_DIR - 64.0 + 48.0)    # agujeros de las abrazaderas de B: 77.52 y 105.52
Y_N = (139.0, 153.5)                                                          # agujeros de las patas de N

# agujeros NUEVOS del chasis (tornillo M3x8 desde arriba) y los EXISTENTES que ahora llevan placa debajo
HUECOS_Y = [(sx * x, sy * 5.0) for x in (12.0, 50.0, 90.0) for sx in (-1, 1) for sy in (-1, 1)]
HUECOS_X_DEL = [(sx * 5.0, y) for y in (15.0, 60.0) for sx in (-1, 1)]
HUECOS_X_TRAS = [(sx * 5.0, y) for y in (-15.0, -65.0, -130.0) for sx in (-1, 1)]
HUECOS_NUEVOS = HUECOS_Y + HUECOS_X_DEL + HUECOS_X_TRAS
HUECOS_B = [(sx * 13.0, y) for y in Y_B for sx in (-1, 1)]
HUECOS_N = [(sx * 8.0, y) for y in Y_N for sx in (-1, 1)]
HUECOS_EXISTENTES = HUECOS_B + HUECOS_N

PLACAS = [
    ("O1_Union_Y", -96.0, -9.0, 96.0, 9.0, HUECOS_Y),
    ("O2_Union_X_Del", -12.0, 11.0, 12.0, 68.0, HUECOS_X_DEL),
    ("O3_Union_B", -19.0, 71.0, 19.0, 112.0, HUECOS_B),
    ("O4_Union_N", -14.0, 132.0, 14.0, 158.0, HUECOS_N),
    ("O5_Union_X_Tras", -12.0, -140.0, 12.0, -11.0, HUECOS_X_TRAS),
]


def hexagono_en(cx, cy, af):
    """Vertices de un hexagono de 'af' mm entre caras centrado en (cx, cy)."""
    r = af / math.sqrt(3.0)
    return [(cx + r * math.cos(math.radians(60 * k)), cy + r * math.sin(math.radians(60 * k))) for k in range(6)]


def construir_placa(root, nombre, x0, y0, x1, y1, huecos):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = nombre
    caja_agujeros(comp, x0, y0, x1, y1, -ESP_PLACA, 0.0, [(x, y, D_M3_PASA) for (x, y) in huecos])
    # bolsillos hexagonales de las tuercas en la cara inferior (Z = -3 hacia arriba)
    corte_vertical(comp, -ESP_PLACA, -ESP_PLACA + PROF_BOLSILLO, poligonos=[hexagono_en(x, y, AF_BOLSILLO) for (x, y) in huecos])
    area_hex = math.sqrt(3.0) / 2.0 * AF_BOLSILLO ** 2
    a_hueco = math.pi * (D_M3_PASA / 2) ** 2
    esperado = ((x1 - x0) * (y1 - y0) * ESP_PLACA - len(huecos) * (area_hex * PROF_BOLSILLO + a_hueco * (ESP_PLACA - PROF_BOLSILLO)))
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = nombre
    vol = body.physicalProperties.volume * 1000.0
    bb = body.boundingBox
    caja = [bb.minPoint.x / MM, bb.maxPoint.x / MM, bb.minPoint.y / MM, bb.maxPoint.y / MM, bb.minPoint.z / MM, bb.maxPoint.z / MM]
    esp = [x0, x1, y0, y1, -ESP_PLACA, 0.0]
    ok = n == 1 and abs(vol - esperado) < 0.5 and all(abs(a - b) < 0.02 for a, b in zip(caja, esp))
    return comp, n, vol, esperado, caja, esp, ok


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        texto = ""
        for (nombre, x0, y0, x1, y1, huecos) in PLACAS:
            comp, n, vol, esp_v, caja, esp, ok = construir_placa(root, nombre, x0, y0, x1, y1, huecos)
            texto += "%s: %.2f mm3 (esperado %.2f) %s\
" % (nombre, vol, esp_v, "OK" if ok else "NO COINCIDE")
        ui.messageBox("Pieza O - placas de union\
" + texto)
    except Exception:
        ui.messageBox("Fallo en Pieza O:\
%s" % traceback.format_exc())
