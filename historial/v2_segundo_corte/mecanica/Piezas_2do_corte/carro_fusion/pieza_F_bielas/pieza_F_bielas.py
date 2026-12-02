# -*- coding: utf-8 -*-
# Pieza F (rev. 2) - Bielas bell-crank de la direccion, geometria ACKERMANN (2 piezas simetricas). Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba.
#
# CAMBIO rev. 2: el pivote (kingpin) esta a X = +-80 y el pasador de la cremallera a X = +-71.45, con el brazo de
# 22 mm INCLINADO hacia adentro 22.87 grados (datos del proyecto) y apuntando hacia ADELANTE: el pasador esta delante
# del pivote (la cremallera va delante del eje de las ruedas). Asi, con la cremallera a +-7.5 mm la rueda interior gira
# 19.9 grados y la exterior 15.5 grados (los angulos ideales de Ackermann para wheelbase 190 y via 160). Con el pasador
# DETRAS del pivote saldria anti-Ackermann (la exterior gira mas).
# Cada biela gira alrededor de un pivote vertical (tornillo M3 sobre un separador fijo al chasis) y la mueve el
# pasador de la cremallera metido en su ranura de 3.3 x 11.5 mm (la ranura va a lo largo del brazo).
# Va por ENCIMA de los bloques de la Pieza C: Z = 25..29. Lleva una almohadilla hacia afuera con 2 agujeros M3
# (X = pivote +- 11, Y = pivote +- 3.5) para atornillar la mangueta (Pieza G).
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import disco, caja_agujeros, poligono_agujeros, corte_vertical

# ---------------- PARAMETROS (mm) ----------------
Z0, Z1 = 25.0, 29.0
D_PIVOTE_EXT = 12.0
ANCHO_BRAZO = 9.0
HOL_MOVIL = 0.25          # pivote: tornillo M3 girando en el agujero (ajuste movil)
D_M3 = 3.0
D_M3_PASA = 3.2
D_PASADOR = 3.0
HOL_RANURA = 0.3          # dato del proyecto: ranura de 3.3 para el pasador D3
L_RANURA = 11.5
PAD_LARGO = 16.0          # almohadilla hacia afuera
PAD_ALTO = 12.0           # en Y, centrada en el pivote
PAD_AGUJEROS_X = 11.0
PAD_AGUJEROS_DY = 3.5
L_BRAZO = P.R_BIELA + L_RANURA / 2.0 + 2.85       # del pivote al extremo del brazo (30.6)


def geometria_lado(signo):
    """Puntos de la biela del lado 'signo' (+1 derecha, -1 izquierda), en mm."""
    px, py = signo * P.X_PIVOTE, P.Y_PIVOTE
    u = (-signo * P.SEN_ALFA, P.COS_ALFA)              # direccion pivote -> pasador (unitaria): ADELANTE-adentro
    n = (-u[1], u[0])                                   # normal al brazo
    brazo = [(px + n[0] * ANCHO_BRAZO / 2, py + n[1] * ANCHO_BRAZO / 2),
             (px + n[0] * ANCHO_BRAZO / 2 + u[0] * L_BRAZO, py + n[1] * ANCHO_BRAZO / 2 + u[1] * L_BRAZO),
             (px - n[0] * ANCHO_BRAZO / 2 + u[0] * L_BRAZO, py - n[1] * ANCHO_BRAZO / 2 + u[1] * L_BRAZO),
             (px - n[0] * ANCHO_BRAZO / 2, py - n[1] * ANCHO_BRAZO / 2)]
    qx, qy = px + u[0] * P.R_BIELA, py + u[1] * P.R_BIELA   # centro de la ranura (= pasador, 71.45 / 88.98)
    return px, py, u, n, brazo, (qx, qy)


def ranura_poligono(cx, cy, u, ancho, largo, n_arco=12):
    """Ranura (estadio) con su eje a lo largo de u (unitario), centrada en (cx, cy)."""
    r = ancho / 2.0
    n = (-u[1], u[0])
    c1 = (cx + u[0] * (largo / 2.0 - r), cy + u[1] * (largo / 2.0 - r))
    c2 = (cx - u[0] * (largo / 2.0 - r), cy - u[1] * (largo / 2.0 - r))
    base = math.atan2(u[1], u[0])
    pts = []
    for k in range(n_arco + 1):                       # semicircunferencia del extremo +u
        a = base - math.pi / 2 + math.pi * k / n_arco
        pts.append((c1[0] + r * math.cos(a), c1[1] + r * math.sin(a)))
    for k in range(n_arco + 1):                       # semicircunferencia del extremo -u
        a = base + math.pi / 2 + math.pi * k / n_arco
        pts.append((c2[0] + r * math.cos(a), c2[1] + r * math.sin(a)))
    return pts


def area_shoelace(pts):
    s = 0.0
    for k in range(len(pts)):
        x0, y0 = pts[k]
        x1, y1 = pts[(k + 1) % len(pts)]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def en_poligono(pt, poly):
    x, y = pt
    c = False
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def area_union_malla(signo, paso=0.05):
    """Area de la silueta (disco + brazo inclinado + almohadilla) por integracion numerica en malla."""
    px, py, u, n, brazo, q = geometria_lado(signo)
    x0, x1 = (px - 20.0, px + PAD_LARGO + 2.0) if signo > 0 else (px - PAD_LARGO - 2.0, px + 20.0)
    xs_pad = (px, px + signo * PAD_LARGO)
    celdas = 0
    x = x0
    while x < x1:
        y = py - 8.0
        while y < py + 36.0:
            en_disco = (x - px) ** 2 + (y - py) ** 2 <= (D_PIVOTE_EXT / 2.0) ** 2
            en_brazo = en_poligono((x, y), brazo)
            en_pad = min(xs_pad) <= x <= max(xs_pad) and abs(y - py) <= PAD_ALTO / 2.0
            if en_disco or en_brazo or en_pad:
                celdas += 1
            y += paso
        x += paso
    return celdas * paso * paso


def construir_lado(root, signo):
    nombre = "F_Biela_" + ("Der" if signo > 0 else "Izq")
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = nombre
    px, py, u, n, brazo, (qx, qy) = geometria_lado(signo)

    # 1) silueta: disco del pivote + brazo inclinado + almohadilla (un solo cuerpo)
    disco(comp, px, py, D_PIVOTE_EXT, Z0, Z1)
    poligono_agujeros(comp, brazo, Z0, Z1)
    xp0, xp1 = sorted((px, px + signo * PAD_LARGO))
    caja_agujeros(comp, xp0, py - PAD_ALTO / 2.0, xp1, py + PAD_ALTO / 2.0, Z0, Z1)
    # 2) agujero del pivote, ranura del pasador (inclinada) y 2 agujeros M3 de la almohadilla
    ranura = ranura_poligono(qx, qy, u, D_PASADOR + HOL_RANURA, L_RANURA)
    corte_vertical(comp, Z0, Z1,
                   circulos=[(px, py, D_M3 + HOL_MOVIL),
                             (px + signo * PAD_AGUJEROS_X, py + PAD_AGUJEROS_DY, D_M3_PASA),
                             (px + signo * PAD_AGUJEROS_X, py - PAD_AGUJEROS_DY, D_M3_PASA)],
                   poligonos=[ranura])

    # ---- verificacion: volumen esperado (malla + Gauss) + caja ----
    alto = Z1 - Z0
    esperado = (area_union_malla(signo)
                - math.pi * ((D_M3 + HOL_MOVIL) / 2) ** 2
                - 2 * math.pi * (D_M3_PASA / 2) ** 2
                - area_shoelace(ranura)) * alto
    n_cuerpos = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = nombre
    vol = body.physicalProperties.volume * 1000.0
    bb = body.boundingBox
    dim = [(bb.maxPoint.x - bb.minPoint.x) / MM, (bb.maxPoint.y - bb.minPoint.y) / MM,
           (bb.maxPoint.z - bb.minPoint.z) / MM]
    xs = [px - D_PIVOTE_EXT / 2, px + D_PIVOTE_EXT / 2, px + signo * PAD_LARGO] + [p[0] for p in brazo]
    ys = [py - D_PIVOTE_EXT / 2, py + D_PIVOTE_EXT / 2, py - PAD_ALTO / 2, py + PAD_ALTO / 2] + [p[1] for p in brazo]
    esp_dim = (max(xs) - min(xs), max(ys) - min(ys), alto)
    ok = (n_cuerpos == 1 and abs(vol - esperado) < 0.004 * esperado
          and all(abs(a - b) < 0.05 for a, b in zip(dim, esp_dim)))
    return nombre, comp, n_cuerpos, vol, esperado, dim, esp_dim, ok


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
        for signo in (-1, 1):
            nombre, comp, n, vol, esp, dim, esp_dim, ok = construir_lado(root, signo)
            em.execute(em.createSTEPExportOptions(os.path.join(carpeta, nombre + ".step"), comp))
            todo_ok = todo_ok and ok
            texto += ("%s\n  Cuerpos: %d | Volumen: %.2f mm3 (esperado %.2f)\n  Caja: %.2f x %.2f x %.2f mm "
                      "(esperado %.2f x %.2f x %.2f) -> %s\n"
                      % (nombre, n, vol, esp, dim[0], dim[1], dim[2], esp_dim[0], esp_dim[1], esp_dim[2],
                         "OK" if ok else "NO COINCIDE"))
        ui.messageBox("Pieza F (rev. 2, Ackermann) - Bielas bell-crank\n" + texto + ("TODO OK" if todo_ok else "REVISAR"))
    except Exception:
        ui.messageBox("Fallo en Pieza F:\n%s" % traceback.format_exc())
