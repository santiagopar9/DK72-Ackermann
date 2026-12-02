# -*- coding: utf-8 -*-
# Ensamble completo del carro Ackermann en un solo diseno de Fusion (rev. 7, chasis partido). Medidas en mm.
# Incluye: chasis rev. 3, todas las piezas, los dos motores como volumen (direccion acostado y traccion invertido),
# toda la tornilleria / rodamientos / varillas / eje trasero, grupos rigidos, articulaciones (joints) y vinculos de
# movimiento (motion links) para poder MOVER en Fusion el piñon de la direccion (cremallera + Ackermann) y el piñon
# de la traccion (engranes + eje + llantas traseras).
# Sistema de coordenadas: origen centro de la placa, +Y frente, Z arriba, cara superior del chasis Z = 4.
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import importlib.util
import carro_params as P
importlib.reload(P)
from fusion_base import *
import fusion_huecos
importlib.reload(fusion_huecos)   # Fusion conserva los modulos entre ejecuciones
import herrajes as H
importlib.reload(H)
from fusion_base import _plano
from fusion_huecos import caja_agujeros, corte_caja, disco, poligono_agujeros, _a_boceto

CARPETA_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANCHO, LARGO, ESPESOR = P.ANCHO_CHASIS, P.LARGO_CHASIS, P.ESP_CHASIS
D_M3_PASA = 3.2

# ---------------- agujeros del chasis (todos M3 pasantes) ----------------
DESP_B = P.Y_CARA_MOTOR_DIR - 64.0          # traslacion en Y del soporte del motor de direccion
HUECOS_PESTANAS = []                         # agujeros de las pestañas (tornillo + tuerca bajo el chasis)
for xc in (48.0, 20.0):                      # Pieza B rev. 2: abrazaderas del motor de direccion (centros X local 48 y 20; X = -+13)
    HUECOS_PESTANAS += [(-13.0, xc + DESP_B), (13.0, xc + DESP_B)]
for s in (-1, 1):                            # Pieza C: soportes de varillas
    HUECOS_PESTANAS += [(s * (P.X_TOPE_EXT + 16.0), P.Y_VARILLA - 3.0), (s * (P.X_TOPE_EXT + 16.0), P.Y_VARILLA + 3.0)]   # X = 71
for s in (-1, 1):                            # Pieza C2: soportes interiores de varillas
    HUECOS_PESTANAS += [(s * (P.X_TOPE_INT - 4.0), P.Y_VARILLA - 5.5 - 3.0)]   # X = 23
for s in (-1, 1):                            # Pieza I: soportes de rodamiento trasero
    HUECOS_PESTANAS += [(s * 84.0, P.Y_TRAS + 13.0), (s * 84.0, P.Y_TRAS - 13.0)]
TX_J = P.X_CARA_MOTOR_TRAC + 64.0
for xc in (54.0, 20.0):                      # Pieza J rev. 2: abrazaderas del motor de traccion
    HUECOS_PESTANAS += [(TX_J - xc, P.Y_MOTOR_TRAC + 13.0), (TX_J - xc, P.Y_MOTOR_TRAC - 13.0)]
# Pieza N (soporte del AS5600): 2 patas con 2 agujeros cada una (X = +-8; Y = 139.0 y 153.5)
HUECOS_PESTANAS += [(sx * 8.0, y) for sx in (-1, 1) for y in (139.0, 153.5)]
HUECOS_POSTES = [(s * P.X_PIVOTE, P.Y_PIVOTE) for s in (-1, 1)]    # postes de pivote de las bielas
# Pieza O: placas de union del chasis partido (5 placas bajo el chasis, tornillos M3x8 desde arriba)
_sp = importlib.util.spec_from_file_location("pieza_O_mod", os.path.join(CARPETA_RAIZ, "pieza_O_placas_union", "pieza_O_placas_union.py"))
MD_O = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(MD_O)
HUECOS_UNION = list(MD_O.HUECOS_NUEVOS)                  # 22 agujeros nuevos del chasis
HUECOS_BAJO_PLACA = set((round(x, 2), round(y, 2)) for (x, y) in MD_O.HUECOS_EXISTENTES)   # B y N: su tuerca va en el bolsillo de la placa
AGUJEROS = HUECOS_PESTANAS + HUECOS_UNION + HUECOS_POSTES
# recortes de las esquinas delanteras para el giro de las llantas (barrido de +-20 grados alrededor del pivote)
# rev. 5: paso fijo de la rueda. Barrido de la llanta (a +-8 mm de cremallera: 21.3 grados) + 3 mm de margen: x >= 90.4, y 73.4..144.6
RECORTES = [(89.0, 70.5, 101.0, 147.5)]      # rev. 6: +0.5 mm en X (la llanta Der a -8 mm quedaba a 2.98 mm)


def cargar(carpeta_pieza, archivo, alias):
    ruta = os.path.join(CARPETA_RAIZ, carpeta_pieza, archivo)
    sp = importlib.util.spec_from_file_location(alias, ruta)
    md = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(md)
    return md


def ultimo(root):
    return root.occurrences.item(root.occurrences.count - 1)


def perfil_d_eje(plano_en_mas_x=True):
    """Contorno del eje D4 con plano a 3.5 mm de lado a lado (sin holgura), plano del lado +X (o -X) local."""
    r = 2.0
    a0 = math.acos((3.5 - r) / r)
    pts = [(r * math.cos(a0 + (2 * math.pi - 2 * a0) * k / 40), r * math.sin(a0 + (2 * math.pi - 2 * a0) * k / 40))
           for k in range(41)]
    return pts if plano_en_mas_x else [(-x, y) for x, y in pts]


def construir_motor(root, nombre, matriz, plano_en_mas_x):
    """JGA25-370 como volumen de referencia, con su eje en Z local (cara del reductor en Z = 0, cuerpo hacia -Z, eje
    de salida hacia +Z). Medidas de la hoja de datos."""
    occ = root.occurrences.addNewComponent(matriz)
    comp = occ.component
    comp.name = nombre
    cilindro(comp, 0.0, 0.0, 12.5, -21.0, 0.0)          # reductor D25 x 21
    disco(comp, 0.0, 0.0, 24.4, -52.0, -21.0)           # cuerpo del motor 31 mm
    disco(comp, 0.0, 0.0, 14.0, -61.0, -52.0)           # encoder hasta 40 mm desde la parte trasera del reductor
    disco(comp, 0.0, 0.0, 7.0, 0.0, 2.5)                # boss D7 x 2.5
    comp.bRepBodies.item(0).name = nombre
    # el eje D4 de 12 mm es un cuerpo APARTE (sale del boss en Z = 2.5): asi puede girar junto con el piñon/engrane
    occ_eje = root.occurrences.addNewComponent(matriz)
    comp_eje = occ_eje.component
    comp_eje.name = "Eje_" + nombre
    poligono_agujeros(comp_eje, perfil_d_eje(plano_en_mas_x), 2.5, 12.0)
    comp_eje.bRepBodies.item(0).name = "Eje_" + nombre
    return occ, occ_eje


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    prefs = app.preferences.generalPreferences
    orientacion_previa = prefs.defaultModelingOrientation
    log = []          # lineas del reporte
    try:
        prefs.defaultModelingOrientation = adsk.core.DefaultModelingOrientations.ZUpModelingOrientation
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        carpeta = os.path.join(CARPETA_RAIZ, "piezas")
        os.makedirs(carpeta, exist_ok=True)
        em = design.exportManager
        occs = {}     # nombre -> ocurrencia

        carpeta_stl = os.path.join(CARPETA_RAIZ, "impresion 3d", "stl_crudo")
        os.makedirs(carpeta_stl, exist_ok=True)

        def exportar(comp, imprimir=True):
            em.execute(em.createSTEPExportOptions(os.path.join(carpeta, comp.name + ".step"), comp))
            if imprimir and comp.name not in ("M_Eje_Trasero", "A_Chasis_rev3"):      # el eje trasero es varilla de acero, no se imprime
                try:
                    op = em.createSTLExportOptions(comp, os.path.join(carpeta_stl, comp.name + ".stl"))
                    op.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
                    em.execute(op)
                except Exception:
                    log.append("No se pudo exportar STL de " + comp.name)

        # ---------- 1) chasis ----------
        # chasis PARTIDO en 4 cuadrantes con colas de milano (Pieza A2), como se imprime
        md_a2 = cargar("pieza_A2_chasis_partido", "pieza_A2_chasis_partido.py", "pieza_A2_mod")
        cuadrantes = []
        for (qx, qy) in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            comp_q, n_q, v_q, e_q, c_q, ok_q = md_a2.construir_cuadrante(root, qx, qy, AGUJEROS, RECORTES)
            cuadrantes.append(ultimo(root))
            log.append("%s: %.2f mm3 (esperado %.2f) %s | %d agujeros M3 en el total, recorte de rueda %s"
                       % (comp_q.name, v_q, e_q, "OK" if ok_q else "NO COINCIDE", len(AGUJEROS), RECORTES[0]))
            exportar(comp_q)
        occ_a = cuadrantes[0]
        occs["chasis"] = occ_a
        occs["chasis_Q"] = cuadrantes

        # ---------- 2) piezas construidas con sus scripts (ya colocadas) ----------
        def pieza(clave, carpeta_p, archivo, alias):
            md = cargar(carpeta_p, archivo, alias)
            comp_p, n_p, v_p, e_p, c_p, s_p, ok_p = md.construir(root)
            occs[clave] = ultimo(root)
            log.append("%s: %.2f mm3 (esperado %.2f) %s" % (comp_p.name, v_p, e_p, "OK" if ok_p else "NO COINCIDE"))
            exportar(comp_p)
            return md

        pieza("B", "pieza_B_soporte_motor_direccion", "pieza_B_soporte_motor_direccion.py", "pieza_B_mod")
        pieza("D", "pieza_D_cremallera", "pieza_D_cremallera.py", "pieza_D_mod")
        pieza("E", "pieza_E_pinon", "pieza_E_pinon.py", "pieza_E_mod")
        pieza("J", "pieza_J_soporte_motor_traccion", "pieza_J_soporte_motor_traccion.py", "pieza_J_mod")
        pieza("M", "pieza_M_eje_trasero", "pieza_M_eje_trasero.py", "pieza_M_mod")
        pieza("N", "pieza_N_soporte_as5600", "pieza_N_soporte_as5600.py", "pieza_N_mod")

        md_c = cargar("pieza_C_soportes_varillas", "pieza_C_soportes_varillas.py", "pieza_C_mod")
        for signo, lado in ((-1, "Izq"), (1, "Der")):
            nombre, comp_c, n_c, v_c, e_c, d_c, ed_c, ok_c = md_c.construir_lado(root, signo)
            occs["C_" + lado] = ultimo(root)
            log.append("%s: %.2f mm3 (esperado %.2f) %s" % (nombre, v_c, e_c, "OK" if ok_c else "NO COINCIDE"))
            exportar(comp_c)

        md_c2 = cargar("pieza_C2_soportes_interiores", "pieza_C2_soportes_interiores.py", "pieza_C2_mod")
        for signo, lado in ((-1, "Izq"), (1, "Der")):
            nombre, comp_c2, n_c2, v_c2, e_c2, d_c2, ed_c2, ok_c2 = md_c2.construir_lado(root, signo)
            occs["C2_" + lado] = ultimo(root)
            log.append("%s: %.2f mm3 (esperado %.2f) %s" % (nombre, v_c2, e_c2, "OK" if ok_c2 else "NO COINCIDE"))
            exportar(comp_c2)

        md_f = cargar("pieza_F_bielas", "pieza_F_bielas.py", "pieza_F_mod")
        md_g = cargar("pieza_G_manguetas", "pieza_G_manguetas.py", "pieza_G_mod")
        for signo, lado in ((-1, "Izq"), (1, "Der")):
            nombre, comp_f, n_f, v_f, e_f, d_f, ed_f, ok_f = md_f.construir_lado(root, signo)
            occs["F_" + lado] = ultimo(root)
            log.append("%s: %.2f mm3 (esperado %.2f) %s" % (nombre, v_f, e_f, "OK" if ok_f else "NO COINCIDE"))
            exportar(comp_f)
            nombre, comp_g, n_g, v_g, e_g, d_g, ed_g, ok_g = md_g.construir_lado(root, signo)
            occs["G_" + lado] = ultimo(root)
            log.append("%s: %.2f mm3 (esperado %.2f) %s" % (nombre, v_g, e_g, "OK" if ok_g else "NO COINCIDE"))
            exportar(comp_g)

        md_h = cargar("pieza_H_llantas_delanteras", "pieza_H_llantas_delanteras.py", "pieza_H_mod")
        occ_h1, occ_h2, comp_h = md_h.construir_par(root)
        comp_h.bRepBodies.item(0).name = "H_Llanta_Delantera"
        occs["H_Der"], occs["H_Izq"] = occ_h1, occ_h2
        exportar(comp_h)

        md_k = cargar("pieza_K_engranes_traccion", "pieza_K_engranes_traccion.py", "pieza_K_mod")
        paso_deg = 360.0 / md_k.N_Z
        for clave, nombre_k, fase, yk in (("K_Eje", "K_Engrane_Eje", 90.0 - paso_deg / 2.0, md_k.Y_EJE),
                                          ("K_Motor", "K_Engrane_Motor", 270.0, md_k.Y_MOTOR)):
            comp_k, n_k, v_k, e_k, c_k, s_k, ok_k = md_k.construir(root, nombre_k, fase, yk, md_k.Z_EJE)
            occs[clave] = ultimo(root)
            log.append("%s: %.2f mm3 (esperado %.2f) %s" % (nombre_k, v_k, e_k, "OK" if ok_k else "NO COINCIDE"))
            exportar(comp_k)

        md_l = cargar("pieza_L_llantas_traseras", "pieza_L_llantas_traseras.py", "pieza_L_mod")
        for signo, lado in ((1, "Der"), (-1, "Izq")):
            comp_l, n_l, v_l, e_l, c_l, s_l, ok_l = md_l.construir(root, signo)
            occs["L_" + lado] = ultimo(root)
            log.append("%s: %.2f mm3 (esperado %.2f) %s" % (comp_l.name, v_l, e_l, "OK" if ok_l else "NO COINCIDE"))
            exportar(comp_l)

        # ---------- 3) piezas sin cambios, desde STEP (ya en su posicion final) ----------
        imp = app.importManager
        for clave, nombre in (("I_Izq", "I_Soporte_Rodamiento_Izq"), ("I_Der", "I_Soporte_Rodamiento_Der")):
            antes = root.occurrences.count
            imp.importToTarget(imp.createSTEPImportOptions(os.path.join(carpeta, nombre + ".step")), root)
            if root.occurrences.count > antes:
                occs[clave] = ultimo(root)
                try:
                    op = em.createSTLExportOptions(occs[clave].component, os.path.join(carpeta_stl, nombre + ".stl"))
                    op.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
                    em.execute(op)
                except Exception:
                    log.append("No se pudo exportar STL de " + nombre)
            else:
                log.append("NO se importo " + nombre)

        # ---------- 4) motores como volumen de referencia ----------
        m_dir = adsk.core.Matrix3D.create()
        m_dir.setToRotation(-math.pi / 2.0, adsk.core.Vector3D.create(1, 0, 0), adsk.core.Point3D.create(0, 0, 0))
        m_dir.translation = adsk.core.Vector3D.create(0, P.Y_CARA_MOTOR_DIR * MM, P.Z_EJE * MM)
        occs["Motor_Dir"], occs["Eje_Dir"] = construir_motor(root, "Motor_Direccion_JGA25", m_dir, True)
        occs["Motor_Trac"], occs["Eje_Trac"] = construir_motor(root, "Motor_Traccion_JGA25",
                                             H.matriz_a("-x", (P.X_CARA_MOTOR_TRAC, P.Y_MOTOR_TRAC, P.Z_EJE)), False)

        # ---------- 4b) modulo AS5600 (PCB + chip) e iman, como referencia ----------
        m_as = H.matriz_a("+y", (0.0, P.Y_PCB_FRENTE, P.Z_EJE))
        occ_pcb = root.occurrences.addNewComponent(m_as)
        comp_pcb = occ_pcb.component
        comp_pcb.name = "AS5600_PCB"
        hp = P.PCB_LADO / 2.0
        mm_ = P.PCB_SEP / 2.0
        poligono_agujeros(comp_pcb, [(-hp, -hp), (hp, -hp), (hp, hp), (-hp, hp)], 0.0, P.PCB_ESP,
                          [(sx * mm_, sy * mm_, 3.2) for sx in (-1, 1) for sy in (-1, 1)])
        occs["AS_PCB"] = occ_pcb
        occ_ic = root.occurrences.addNewComponent(m_as)
        comp_ic = occ_ic.component
        comp_ic.name = "AS5600_Chip"
        caja_agujeros(comp_ic, -2.45, -1.95, 2.45, 1.95, -1.75, 0.0)       # SOIC-8 aprox. 4.9 x 3.9 x 1.75
        occs["AS_IC"] = occ_ic
        occ_im = root.occurrences.addNewComponent(H.matriz_a("+y", (0.0, P.Y_IMAN_CARA - P.H_IMAN, P.Z_EJE)))
        comp_im = occ_im.component
        comp_im.name = "Iman_D6x2_5"
        cilindro(comp_im, 0.0, 0.0, P.D_IMAN / 2.0, 0.0, P.H_IMAN)
        occs["Iman"] = occ_im
        # comprobacion numerica del centrado (caja de cada pieza respecto del eje X = 0, Z = 27)
        def centro_xz(occ):
            bb = occ.bRepBodies.item(0).boundingBox
            return ((bb.minPoint.x + bb.maxPoint.x) / 2.0 / MM, (bb.minPoint.z + bb.maxPoint.z) / 2.0 / MM,
                    bb.minPoint.y / MM, bb.maxPoint.y / MM)
        for etiqueta, clave in (("chip AS5600", "AS_IC"), ("PCB AS5600", "AS_PCB"), ("iman", "Iman")):
            cx, cz, y0_, y1_ = centro_xz(occs[clave])
            ok_c = abs(cx) < 0.01 and abs(cz - P.Z_EJE) < 0.01
            log.append("Centrado %s: X %.3f, Z %.3f (eje del piñon X 0, Z 27), Y %.2f..%.2f -> %s"
                       % (etiqueta, cx, cz, y0_, y1_, "OK" if ok_c else "NO CENTRADO"))
        d_ic_im = app.measureManager.measureMinimumDistance(occs["Iman"].bRepBodies.item(0), occs["AS_IC"].bRepBodies.item(0)).value / MM
        log.append("Separacion cara del iman - cara del chip: %.3f mm (objetivo %.1f; el AS5600 pide 0.5 a 3 mm) %s"
                   % (d_ic_im, P.GAP_IMAN_IC, "OK" if abs(d_ic_im - P.GAP_IMAN_IC) < 0.01 else "REVISAR"))

        # ---------- 5) tornilleria, rodamientos, varillas ----------
        h = H.Herrajes(root)
        fijos = []     # herrajes que se quedan fijos al chasis
        # 5a) tornillos de las pestañas (M3x10 desde arriba + tuerca M3 bajo el chasis)
        for (x, y) in HUECOS_PESTANAS:
            fijos.append(h.tornillo("Tornillo_M3x10", 3.0, 10.0, 5.5, 3.0, "-z", (x, y, 7.0)))
            z_tuerca = -3.0 if (round(x, 2), round(y, 2)) in HUECOS_BAJO_PLACA else -2.4     # en el bolsillo de la placa de union
            fijos.append(h.tuerca("Tuerca_M3", 5.5, 2.4, 3.0, "+z", (x, y, z_tuerca)))
        # 5a2) placas de union del chasis partido (Pieza O) con tornillos M3x8 desde arriba y tuerca atrapada debajo
        placas = []
        for (nom_p, x0_, y0_, x1_, y1_, hu_) in MD_O.PLACAS:
            comp_p, n_p, v_p, e_p, c_p, s_p, ok_p = MD_O.construir_placa(root, nom_p, x0_, y0_, x1_, y1_, hu_)
            placas.append(ultimo(root))
            log.append("%s: %.2f mm3 (esperado %.2f) %s" % (nom_p, v_p, e_p, "OK" if ok_p else "NO COINCIDE"))
            exportar(comp_p)
        for (x, y) in HUECOS_UNION:
            fijos.append(h.tornillo("Tornillo_M3x8", 3.0, 8.0, 5.5, 3.0, "-z", (x, y, 4.0)))      # cabeza apoyada en la cara superior del chasis (Z = 4)
            fijos.append(h.tuerca("Tuerca_M3", 5.5, 2.4, 3.0, "+z", (x, y, -3.0)))
        fijos += placas
        # 5b) postes de pivote de las bielas: separador hex M3 de 21 mm + tornillo desde abajo + tornillo-eje arriba
        for (x, y) in HUECOS_POSTES:
            fijos.append(h.separador_hex("Separador_M3_hex_21", 5.5, 21.0, "+z", (x, y, 4.0)))
            fijos.append(h.tornillo("Tornillo_M3x8", 3.0, 8.0, 5.5, 3.0, "+z", (x, y, 0.0)))
            fijos.append(h.tornillo("Tornillo_M3x10", 3.0, 10.0, 5.5, 3.0, "-z", (x, y, 29.0)))
        # 5c) tornillos de las abrazaderas de los motores (M3x12 verticales desde arriba)
        for xc in (48.0, 20.0):
            fijos.append(h.tornillo("Tornillo_M3x12", 3.0, 12.0, 5.5, 3.0, "-z", (-19.0, xc + DESP_B, 33.0)))
        for xc in (54.0, 20.0):
            fijos.append(h.tornillo("Tornillo_M3x12", 3.0, 12.0, 5.5, 3.0, "-z", (TX_J - xc, P.Y_MOTOR_TRAC + 19.0, 33.0)))
        # 5d) varillas guia de la cremallera (D6 x 132) y rodamientos del eje trasero
        for z in (10.0, 18.0):
            fijos.append(h.varilla("Varilla_D6x45", 6.0, 45.0, "+x", (P.X_TOPE_INT - 6.5, P.Y_VARILLA, z)))      # X 20.5..65.5
            fijos.append(h.varilla("Varilla_D6x45", 6.0, 45.0, "+x", (-(P.X_TOPE_EXT + 10.5), P.Y_VARILLA, z)))
        for s in (-1, 1):
            for x0 in ((78.0, 85.0) if s > 0 else (-83.0, -90.0)):
                fijos.append(h.rodamiento("Rodamiento_624ZZ", 13.0, 4.0, 5.0, "+x", (x0, P.Y_TRAS, P.Z_EJE)))
        # 5d2) 4 tornillos M3x6 del PCB del AS5600 (desde el lado del chip, rosca directa en la pieza N)
        for sx in (-1, 1):
            for sz in (-1, 1):
                fijos.append(h.tornillo("Tornillo_M3x6", 3.0, 6.0, 5.5, 3.0, "+y",
                                        (sx * P.PCB_SEP / 2.0, P.Y_PCB_FRENTE, P.Z_EJE + sz * P.PCB_SEP / 2.0)))
        # 5e) pasadores de la cremallera (tornillo M3x25 desde abajo)
        pasadores = [h.tornillo("Tornillo_M3x25", 3.0, 24.0, 5.5, 3.0, "+z", (s * P.X_PASADOR, P.Y_PASADOR, 8.125))
                     for s in (-1, 1)]
        # 5f) conjunto de cada rueda delantera: mangueta (tornillos + eje M4) y llanta (rodamientos)
        pivote_x = P.X_PIVOTE
        nudillo = {}
        rueda = {}
        for s, lado in ((1, "Der"), (-1, "Izq")):
            piezas_n = []
            for dy in (3.5, -3.5):
                piezas_n.append(h.tornillo("Tornillo_M3x8_mangueta", 3.0, 8.0, 5.5, 3.0, "-z",
                                           (s * (pivote_x + 11.0), P.Y_PIVOTE + dy, 29.0)))
            x_int = P.X_LLANTA_INT
            x_ext = x_int + P.ANCHO_LLANTA
            d = "+x" if s > 0 else "-x"
            sentido = 1 if s > 0 else -1
            # arandelas M4 (D9 x d4.3 x 1): una entre la mangueta y la llanta y otra bajo la cabeza del tornillo
            piezas_n.append(h.arandela("Arandela_M4", 9.0, 4.3, 1.0, "+x",
                                       ((x_int - 1.0) if s > 0 else -x_int, P.Y_PIVOTE, P.Z_EJE)))
            piezas_n.append(h.arandela("Arandela_M4", 9.0, 4.3, 1.0, "+x",
                                       (x_ext if s > 0 else -(x_ext + 1.0), P.Y_PIVOTE, P.Z_EJE)))
            # tornillo M4x28: cabeza hacia afuera; tuerca M4 atrapada en la mangueta
            piezas_n.append(h.tornillo("Tornillo_M4x28", 4.0, 28.0, 7.0, 4.0, "-x" if s > 0 else "+x",
                                       (sentido * (x_ext + 1.0), P.Y_PIVOTE, P.Z_EJE)))
            x_tuerca = pivote_x + 19.75 - 1.6                       # tuerca de 3.2 mm centrada en X = pivote + 19.75
            piezas_n.append(h.tuerca("Tuerca_M4", 7.0, 3.2, 4.0, "+x",
                                     (x_tuerca if s > 0 else -(x_tuerca + 3.2), P.Y_PIVOTE, P.Z_EJE)))
            nudillo[lado] = piezas_n
            rod = [h.rodamiento("Rodamiento_624ZZ", 13.0, 4.0, 5.0, "+x",
                                ((x_int if s > 0 else -(x_int + 5.0)), P.Y_PIVOTE, P.Z_EJE)),
                   h.rodamiento("Rodamiento_624ZZ", 13.0, 4.0, 5.0, "+x",
                                ((x_ext - 5.0) if s > 0 else -x_ext, P.Y_PIVOTE, P.Z_EJE))]
            rueda[lado] = rod
        log.append("Herrajes: %d ocurrencias de %d tipos" % (sum(len(v) for v in h.ocurrencias.values()), len(h.tipos)))

        # ---------- 6) renombrar cuerpos con el nombre de su ocurrencia (para el reporte) ----------
        for occ in root.allOccurrences:
            if occ.childOccurrences.count == 0:
                for i in range(occ.component.bRepBodies.count):
                    occ.component.bRepBodies.item(i).name = occ.name.replace(":", "_") + ("" if i == 0 else "_%d" % i)

        # ---------- 7) interferencias de volumen (neutro) ----------
        def hojas():
            lista = []
            for o in root.allOccurrences:
                if o.childOccurrences.count == 0:
                    for i in range(o.bRepBodies.count):
                        lista.append(o.bRepBodies.item(i))
            return lista

        def interferencias(cuerpos, etiqueta):
            col = adsk.core.ObjectCollection.create()
            for b in cuerpos:
                col.add(b)
            entrada = design.createInterferenceInput(col)
            entrada.areCoincidentFacesIncluded = False
            res = design.analyzeInterference(entrada)
            log.append("Interferencias de volumen (%s): %d" % (etiqueta, res.count))
            for i in range(min(res.count, 25)):
                r = res.item(i)
                log.append("  - %s  x  %s  (%.3f mm3)" % (r.entityOne.name, r.entityTwo.name, r.interferenceBody.volume * 1000.0))

        todos = hojas()
        impresas = [b for b in todos if not any(k in b.name for k in
                                                 ("Tornillo", "Tuerca", "Arandela", "Rodamiento", "Separador", "Varilla",
                                                  "Motor_", "M_Eje", "AS5600", "Iman"))]
        interferencias(impresas, "solo piezas impresas")
        interferencias(todos, "todas las piezas y herrajes")
        mn = [1e9] * 3
        mx = [-1e9] * 3
        for b in todos:
            bb = b.boundingBox
            for i, (a, c) in enumerate(((bb.minPoint.x, bb.maxPoint.x), (bb.minPoint.y, bb.maxPoint.y),
                                        (bb.minPoint.z, bb.maxPoint.z))):
                mn[i] = min(mn[i], a / MM)
                mx[i] = max(mx[i], c / MM)
        log.append("Ocurrencias: %d | cuerpos: %d | caja total X %.1f..%.1f, Y %.1f..%.1f, Z %.1f..%.1f"
                   % (root.allOccurrences.count, len(todos), mn[0], mx[0], mn[1], mx[1], mn[2], mx[2]))

        # ---------- 8) grupos rigidos ----------
        def intentar(nombre, fn):
            try:
                r = fn()
                log.append("OK    " + nombre)
                return r
            except Exception:
                log.append("FALLO " + nombre + ": " + traceback.format_exc().strip().splitlines()[-1])
                return None

        for q_ in occs["chasis_Q"]:
            q_.isGrounded = True

        def grupo(nombre, lista_occ):
            def f():
                col = adsk.core.ObjectCollection.create()
                for o in lista_occ:
                    col.add(o)
                return root.rigidGroups.add(col, False)
            return intentar("grupo rigido " + nombre, f)

        fijos_total = occs["chasis_Q"][1:] + [occs[k] for k in ("chasis", "B", "J", "C_Izq", "C_Der", "C2_Izq", "C2_Der", "I_Izq", "I_Der", "Motor_Dir", "Motor_Trac", "N", "AS_PCB", "AS_IC")
                       if k in occs] + fijos
        grupo("chasis y piezas fijas", fijos_total)
        grupo("piñon de direccion + iman + eje del motor", [occs["E"], occs["Iman"], occs["Eje_Dir"]])
        grupo("cremallera + pasadores", [occs["D"]] + pasadores)
        for lado in ("Der", "Izq"):
            grupo("mangueta " + lado, [occs["F_" + lado], occs["G_" + lado]] + nudillo[lado])
            grupo("llanta delantera " + lado, [occs["H_" + lado]] + rueda[lado])
        grupo("engrane del motor de traccion + eje del motor", [occs["K_Motor"], occs["Eje_Trac"]])
        grupo("eje trasero + engrane + llantas", [occs["M"], occs["K_Eje"], occs["L_Der"], occs["L_Izq"]])

        # ---------- 9) articulaciones (as-built) con puntos de un boceto en Z = 27 ----------
        # (este tipo de diseno no permite puntos ni ejes de construccion; el boceto si)
        sk = root.sketches.add(_plano(root, P.Z_EJE))
        sk.name = "Referencias de articulaciones"

        def punto(x, y):
            return sk.sketchPoints.add(_a_boceto(sk, x, y, P.Z_EJE))

        JD = adsk.fusion.JointDirections

        def junta(nombre, occ1, occ2, pt, direccion, tipo):
            def f():
                geo = adsk.fusion.JointGeometry.createByPoint(pt)
                inp = root.asBuiltJoints.createInput(occ1, occ2, geo)
                if tipo == "rev":
                    inp.setAsRevoluteJointMotion(direccion, None)
                else:
                    inp.setAsSliderJointMotion(direccion, None)
                j = root.asBuiltJoints.add(inp)
                j.name = nombre
                return j
            return intentar("junta " + nombre, f)

        j_pinon = junta("giro del piñon de direccion", occs["E"], occs["Motor_Dir"], punto(0, P.Y_PINON + 4.0), JD.YAxisJointDirection, "rev")
        j_rack = junta("deslizamiento de la cremallera", occs["D"], occs["chasis"], punto(0, P.Y_PASADOR), JD.XAxisJointDirection, "slider")
        j_biela = {}
        for s_, nom in ((1, "Der"), (-1, "Izq")):
            j_biela[nom] = junta("giro del pivote " + nom, occs["F_" + nom], occs["chasis"],
                                 punto(s_ * P.X_PIVOTE, P.Y_PIVOTE), JD.ZAxisJointDirection, "rev")
            junta("giro de la llanta delantera " + nom, occs["H_" + nom], occs["G_" + nom],
                  punto(s_ * (P.X_LLANTA_INT + P.ANCHO_LLANTA / 2.0), P.Y_PIVOTE), JD.XAxisJointDirection, "rev")
        j_trac = junta("giro del piñon de traccion", occs["K_Motor"], occs["Motor_Trac"], punto(0, P.Y_MOTOR_TRAC), JD.XAxisJointDirection, "rev")
        j_eje = junta("giro del eje trasero", occs["M"], occs["chasis"], punto(0, P.Y_TRAS), JD.XAxisJointDirection, "rev")

        # ---------- 10) vinculos de movimiento ----------
        VI = adsk.core.ValueInput

        def crear_vinculo(ja, jb, va, vb, invertir):
            inp = root.motionLinks.createInput(ja, jb)
            inp.valueOne = VI.createByReal(va)
            inp.valueTwo = VI.createByReal(vb)
            inp.isReversed = invertir
            return root.motionLinks.add(inp)

        def angulo_z(o):
            m = o.transform2
            return math.degrees(math.atan2(m.getCell(1, 0), m.getCell(0, 0)))

        def angulo_x(o):
            m = o.transform2
            return math.degrees(math.atan2(m.getCell(2, 1), m.getCell(1, 1)))

        if j_pinon and j_rack:
            intentar("vinculo piñon de direccion <-> cremallera (1 rad = 10.5 mm)",
                     lambda: crear_vinculo(j_pinon, j_rack, 1.0, 1.05, True))
        if j_trac and j_eje:
            intentar("vinculo piñon de traccion <-> eje trasero (1:1, sentidos opuestos)",
                     lambda: crear_vinculo(j_trac, j_eje, 1.0, 1.0, True))

        # Ackermann: a 7.5 mm de cremallera la rueda interior gira 19.9 y la exterior 15.5 grados (la derecha es la
        # interior cuando la cremallera va a +X). Se ata cada biela a la cremallera con su razon; si el sentido sale
        # al reves se invierte el vinculo (se mide la posicion real de la biela).
        if j_rack:
            for nom, grados in (("Der", 19.90), ("Izq", 15.50)):
                if not j_biela.get(nom):
                    continue

                def atar(nom=nom, grados=grados):
                    vinc = crear_vinculo(j_rack, j_biela[nom], 0.75, math.radians(grados), False)
                    j_rack.jointMotion.slideValue = 0.75
                    ang = angulo_z(occs["F_" + nom])
                    j_rack.jointMotion.slideValue = 0.0
                    if ang > 0:     # con la cremallera a +X la rueda debe girar en sentido horario (angulo negativo)
                        vinc.deleteMe()
                        vinc = crear_vinculo(j_rack, j_biela[nom], 0.75, math.radians(grados), True)
                    return vinc
                intentar("vinculo cremallera <-> biela %s (%.1f grados a 7.5 mm)" % (nom, grados), atar)

        # ---------- 11) pruebas cinematicas con la posicion real de las piezas ----------
        def pose():
            p = ["cremallera %.2f mm" % (occs["D"].transform2.translation.x / MM)]
            for nom in ("Der", "Izq"):
                p.append("rueda %s %.2f gr" % (nom, angulo_z(occs["F_" + nom])))
            return "; ".join(p)

        def prueba_cremallera():
            res = []
            for d_mm in (7.5, 3.0, -3.0, -7.5):
                j_rack.jointMotion.slideValue = d_mm * MM
                res.append("d=%+.1f mm -> %s" % (d_mm, pose()))
            j_rack.jointMotion.slideValue = 0.0
            return res
        if j_rack:
            r = intentar("prueba: desplazar la cremallera", prueba_cremallera)
            for linea in (r or []):
                log.append("   " + linea)
            log.append("   (Ackermann ideal: 7.5 mm -> 19.90 / 15.50; 3 mm -> 7.56 / 6.80, rueda interior primero)")

        def prueba_extremos():
            res = []
            for d_mm in (7.5, -7.5, 8.0, -8.0):
                j_rack.jointMotion.slideValue = d_mm * MM
                col = adsk.core.ObjectCollection.create()
                for b in hojas():
                    col.add(b)
                entrada = design.createInterferenceInput(col)
                entrada.areCoincidentFacesIncluded = False
                r = design.analyzeInterference(entrada)
                nuevos = []
                for i in range(r.count):
                    t = r.item(i)
                    nombres = t.entityOne.name + " x " + t.entityTwo.name
                    if "Tornillo" in nombres or "Separador" in nombres:
                        continue        # roscas de M3 (esperado)
                    if ("E_Pinon" in nombres and "Motor_Direccion" in nombres) or ("K_Engrane_Motor" in nombres and "Motor_Traccion" in nombres):
                        continue        # el eje del motor del modelo no gira con el piñon (falso positivo)
                    nuevos.append("%s (%.2f mm3)" % (nombres, t.interferenceBody.volume * 1000.0))
                res.append("cremallera %+.1f mm: %d interferencias sin contar roscas%s" % (
                    d_mm, len(nuevos), (": " + "; ".join(nuevos[:6])) if nuevos else ""))
                if abs(d_mm) > 7.9:       # a los topes: distancia minima de cada llanta delantera al chasis y de la corredera al bloque
                    for lado_ in ("Der", "Izq"):
                        dmin = min(app.measureManager.measureMinimumDistance(occs["H_" + lado_].bRepBodies.item(0),
                                                                              q.bRepBodies.item(0)).value / MM
                                   for q in occs["chasis_Q"])
                        res.append("   tope %+.1f mm: distancia minima llanta %s - chasis = %.2f mm (objetivo >= 3) %s"
                                   % (d_mm, lado_, dmin, "OK" if dmin >= 3.0 else "REVISAR"))
                        clave_b = ("C_" if (d_mm > 0) == (lado_ == "Der") else "C2_") + lado_
                        dtope = app.measureManager.measureMinimumDistance(occs["D"].bRepBodies.item(0),
                                                                           occs[clave_b].bRepBodies.item(0)).value / MM
                        res.append("   tope %+.1f mm: corredera - bloque %s = %.3f mm (0 = apoyada en el tope) %s"
                                   % (d_mm, clave_b, dtope, "OK" if dtope < 0.01 else "REVISAR"))
            j_rack.jointMotion.slideValue = 0.0
            return res
        if j_rack:
            r = intentar("prueba: interferencias con las ruedas giradas al maximo", prueba_extremos)
            for linea in (r or []):
                log.append("   " + linea)

        def prueba_pinon():
            j_pinon.jointMotion.rotationValue = 0.5
            r = pose()
            j_pinon.jointMotion.rotationValue = 0.0
            return "piñon 0.5 rad -> " + r
        if j_pinon:
            r = intentar("prueba: girar el piñon de direccion", prueba_pinon)
            if r:
                log.append("   " + r)

        def prueba_traccion():
            j_trac.jointMotion.rotationValue = math.pi / 2.0
            r = "piñon de traccion 90 gr -> eje trasero %.2f gr, engrane del eje %.2f gr, llanta trasera Der %.2f gr" % (
                angulo_x(occs["M"]), angulo_x(occs["K_Eje"]), angulo_x(occs["L_Der"]))
            j_trac.jointMotion.rotationValue = 0.0
            return r
        if j_trac and j_eje:
            r = intentar("prueba: girar el piñon de traccion", prueba_traccion)
            if r:
                log.append("   " + r)

        # ---------- 12) carpeta FINAL: todas las partes, toda la tornilleria y topes, lista de materiales, vista ----------
        carpeta_final = os.path.join(CARPETA_RAIZ, "final")
        # STL "crudos" (tal como salen del modelo); orientar_stl.py los acuesta y los deja en final/1_, 2_, 3_
        sub_imp = os.path.join(carpeta_final, "_stl_crudo", "1_partes_impresas")
        sub_comp = os.path.join(carpeta_final, "_stl_crudo", "2_partes_compradas")
        sub_torn = os.path.join(carpeta_final, "_stl_crudo", "3_tornilleria_y_topes")
        carpeta_cad = os.path.join(carpeta_final, "_cad_step")
        for d_ in (carpeta_final, sub_imp, sub_comp, sub_torn, carpeta_cad):
            os.makedirs(d_, exist_ok=True)
        conteo, comps = {}, {}
        for o in root.allOccurrences:
            if o.childOccurrences.count == 0:
                nom = o.component.name
                comps[nom] = o.component
                conteo[nom] = conteo.get(nom, 0) + 1
        compradas = ("Motor_", "Eje_Motor", "M_Eje", "AS5600", "Iman")
        topes = ("C_Soporte_Varillas", "C2_Soporte_Interior")        # los bloques de varillas son los topes duros de la cremallera
        filas = {"imp": [], "comp": [], "torn": []}

        def exp_comp(nom, comp, carpeta_d, stl):
            op = em.createSTLExportOptions(comp, os.path.join(carpeta_d, nom + ".stl"))
            op.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            em.execute(op)
            if carpeta_d != sub_torn or "TOPE" not in nom:
                em.execute(em.createSTEPExportOptions(os.path.join(carpeta_cad, nom + ".step"), comp))

        for nom in sorted(comps):
            comp = comps[nom]
            cant = conteo[nom]
            try:
                if nom in h.tipos:
                    v_h = comp.bRepBodies.item(0).physicalProperties.volume * 1000.0 if comp.bRepBodies.count else 0.0
                    log.append("%s herraje %s: %.2f mm3 por pieza%s" % ("OK   " if v_h > 0.5 else "FALLO", nom, v_h, "" if v_h > 0.5 else " (VACIO!)"))
                    exp_comp(nom, comp, sub_torn, False)
                    filas["torn"].append((nom, cant))
                elif any(nom.startswith(k) for k in compradas):
                    exp_comp(nom, comp, sub_comp, False)
                    filas["comp"].append((nom, cant))
                else:
                    exp_comp(nom, comp, sub_imp, True)
                    filas["imp"].append((nom, cant))
                    if any(k in nom for k in topes):
                        exp_comp(nom, comp, sub_torn, True)
                        filas["torn"].append((nom + "  (TOPE de la cremallera, impreso)", cant))
            except Exception:
                log.append("FINAL: no se pudo exportar " + nom + ": " + traceback.format_exc().strip().splitlines()[-1])
        lista = ["LISTA DE MATERIALES DEL CARRO ACKERMANN (generada del ensamble)", ""]
        for titulo, clave in (("PARTES IMPRESAS (cantidad en el carro)", "imp"), ("PARTES COMPRADAS / DE REFERENCIA", "comp"),
                              ("TORNILLERIA, RODAMIENTOS, VARILLAS Y TOPES", "torn")):
            lista.append(titulo)
            for nom, cant in filas[clave]:
                lista.append("  %3d x %s" % (cant, nom))
            lista.append("")
        with open(os.path.join(carpeta_final, "lista_de_materiales.txt"), "w", encoding="utf-8") as f:
            f.write(chr(10).join(lista))
        log.append("FINAL: %d partes impresas, %d compradas/referencia, %d de tornilleria y topes (carpeta final)"
                   % (len(filas["imp"]), len(filas["comp"]), len(filas["torn"])))
        try:
            em.execute(em.createSTEPExportOptions(os.path.join(carpeta_final, "carro_completo_chasis_partido.step")))
            em.execute(em.createFusionArchiveExportOptions(os.path.join(carpeta_final, "carro_completo_chasis_partido.f3d")))
        except Exception:
            log.append("FINAL: no se pudo exportar el ensamble completo")
        try:
            vp = app.activeViewport
            cam = vp.camera
            cam.viewOrientation = adsk.core.ViewOrientations.IsoTopRightViewOrientation
            vp.camera = cam
            vp.fit()
            vp.saveAsImageFile(os.path.join(carpeta_final, "ensamble_final.png"), 1920, 1080)
        except Exception:
            log.append("FINAL: no se pudo guardar la imagen del ensamble")

        texto = "Ensamble completo del carro (rev. 7, chasis partido)\n" + "\n".join(log)
        with open(os.path.join(carpeta, "reporte_ensamble.txt"), "w", encoding="utf-8") as f:
            f.write(texto + "\n")
        em.execute(em.createSTEPExportOptions(os.path.join(carpeta, "carro_completo.step")))
        try:
            em.execute(em.createFusionArchiveExportOptions(os.path.join(carpeta, "carro_completo.f3d")))   # conserva articulaciones y vinculos
        except Exception:
            log.append("No se pudo exportar carro_completo.f3d")
        ui.messageBox(texto if len(texto) < 3500 else texto[:3500] + "\n... (ver reporte_ensamble.txt)")
    except Exception:
        texto = "Fallo en el ensamble:\n%s\n\nReporte parcial:\n%s" % (traceback.format_exc(), "\n".join(log))
        try:
            with open(os.path.join(CARPETA_RAIZ, "piezas", "reporte_ensamble.txt"), "w", encoding="utf-8") as f:
                f.write(texto + "\n")
        except Exception:
            pass
        ui.messageBox(texto[:3500])
    finally:
        prefs.defaultModelingOrientation = orientacion_previa
