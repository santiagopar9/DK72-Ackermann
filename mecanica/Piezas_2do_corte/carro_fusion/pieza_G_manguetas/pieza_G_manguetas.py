# -*- coding: utf-8 -*-
# Pieza G - Manguetas (soporte del eje de la llanta delantera), 2 piezas simetricas. Medidas en mm.
# Sistema de coordenadas del carro (ver Pieza A): origen centro de la placa, +Y frente, Z arriba.
#
# Funcion: se atornilla DEBAJO de la almohadilla de la biela (Pieza F) con 2 tornillos M3 y sostiene el eje
# de la llanta: un tornillo M4 horizontal (eje X) a la altura Z = 27 (centro del espesor de la biela) y
# Y = 109.25 (el mismo Y del pivote de la biela). El eje de la llanta queda en el plano de la biela.
# Pila hacia afuera: [placa debajo de la almohadilla X = 76..87.45] [tope de la mangueta X = 87.45..95].
# El tornillo M4 entra desde afuera (por la llanta), atraviesa el tope y se cierra con una tuerca M4
# metida desde arriba en un bolsillo (la tuerca queda atrapada, no gira).
# Tornillos de union a la biela: M3 desde arriba, pasan por los agujeros de 3.2 de la biela y roscan directo
# en la placa (agujero 2.85, dato de la skill).
# Interfaces PROPUESTAS, por confirmar: eje M4 (rodamientos 624ZZ de la llanta, Pieza H).
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
from fusion_huecos import caja_agujeros, corte_caja, agujero_x_simetrico

# ---------------- PARAMETROS (mm), lado derecho (+X); el izquierdo se refleja ----------------
X_PIVOTE = P.X_PIVOTE               # pivote de la biela (80)
Y_PIVOTE = P.Y_PIVOTE
ANCHO_Y = 12.0                      # igual que la almohadilla de la biela (Y = pivote +- 6)
Z_PLACA0, Z_PLACA1 = 21.0, 25.0     # justo debajo de la biela (Z = 25..29)
X_PLACA0, X_PLACA1 = X_PIVOTE + 4.55, X_PIVOTE + 16.0     # termina en el extremo de la almohadilla
X_TOPE1 = X_PIVOTE + 23.55          # el tope llega hasta X = pivote + 23.55
Z_TOPE0, Z_TOPE1 = 21.0, 33.0       # centrado en Z = 27 (eje de la llanta)
Z_EJE = P.Z_EJE
D_M3_ROSCA = 2.85                   # rosca directa M3 en plastico
X_M3 = X_PIVOTE + 11.0              # X de los 2 tornillos M3 (igual que la biela)
DY_M3 = 3.5
D_M4_PASA = 4.2                     # tornillo M4 pasante
M4_TUERCA_ESPESOR = 3.2             # tuerca M4 normal
M4_TUERCA_LLAVE = 7.0
HOL_TUERCA = 0.2
X_TUERCA_CENTRO = X_PIVOTE + 19.75


def construir_lado(root, signo):
    nombre = "G_Mangueta_" + ("Der" if signo > 0 else "Izq")
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = nombre
    py = Y_PIVOTE
    xa, xb = sorted((signo * X_PLACA0, signo * X_PLACA1))
    # 1) placa debajo de la almohadilla con 2 agujeros M3 (rosca directa)
    caja_agujeros(comp, xa, py - ANCHO_Y / 2, xb, py + ANCHO_Y / 2, Z_PLACA0, Z_PLACA1,
                  [(signo * X_M3, py + DY_M3, D_M3_ROSCA), (signo * X_M3, py - DY_M3, D_M3_ROSCA)])
    # 2) tope de la mangueta (sube hasta Z = 33, arriba de la biela)
    xa2, xb2 = sorted((signo * X_PLACA1, signo * X_TOPE1))
    caja_agujeros(comp, xa2, py - ANCHO_Y / 2, xb2, py + ANCHO_Y / 2, Z_TOPE0, Z_TOPE1)
    # 3) bolsillo de la tuerca M4, desde arriba
    e_t = M4_TUERCA_ESPESOR + HOL_TUERCA
    w_t = M4_TUERCA_LLAVE + HOL_TUERCA
    z_fondo = Z_EJE - (M4_TUERCA_LLAVE / math.cos(math.radians(30))) / 2.0 - 0.2   # tuerca con vertice hacia abajo
    xt0, xt1 = sorted((signo * (X_TUERCA_CENTRO - e_t / 2), signo * (X_TUERCA_CENTRO + e_t / 2)))
    corte_caja(comp, xt0, py - w_t / 2, xt1, py + w_t / 2, z_fondo, Z_TOPE1)
    # 4) agujero del eje M4 (horizontal, a lo largo de X)
    x_centro_tope = signo * (X_PLACA1 + X_TOPE1) / 2.0
    agujero_x_simetrico(comp, x_centro_tope, py, Z_EJE, D_M4_PASA, (X_TOPE1 - X_PLACA1) + 2.0)

    # ---- verificacion: volumen esperado por formula + caja ----
    v_placa = (X_PLACA1 - X_PLACA0) * ANCHO_Y * (Z_PLACA1 - Z_PLACA0) \
        - 2 * math.pi * (D_M3_ROSCA / 2) ** 2 * (Z_PLACA1 - Z_PLACA0)
    largo_tope = X_TOPE1 - X_PLACA1
    v_tope = largo_tope * ANCHO_Y * (Z_TOPE1 - Z_TOPE0)
    v_tuerca = e_t * w_t * (Z_TOPE1 - z_fondo)
    a_eje = math.pi * (D_M4_PASA / 2) ** 2
    v_eje = a_eje * largo_tope - a_eje * e_t       # el tramo del agujero dentro del bolsillo ya esta quitado
    esperado = v_placa + v_tope - v_tuerca - v_eje
    n = comp.bRepBodies.count
    body = comp.bRepBodies.item(0)
    body.name = nombre
    vol = body.physicalProperties.volume * 1000.0
    bb = body.boundingBox
    dim = [(bb.maxPoint.x - bb.minPoint.x) / MM, (bb.maxPoint.y - bb.minPoint.y) / MM,
           (bb.maxPoint.z - bb.minPoint.z) / MM]
    esp_dim = (X_TOPE1 - X_PLACA0, ANCHO_Y, Z_TOPE1 - Z_TOPE0)
    ok = n == 1 and abs(vol - esperado) < 0.5 and all(abs(a - b) < 0.01 for a, b in zip(dim, esp_dim))
    return nombre, comp, n, vol, esperado, dim, esp_dim, ok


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
        ui.messageBox("Pieza G - Manguetas\n" + texto + ("TODO OK" if todo_ok else "REVISAR"))
    except Exception:
        ui.messageBox("Fallo en Pieza G:\n%s" % traceback.format_exc())
