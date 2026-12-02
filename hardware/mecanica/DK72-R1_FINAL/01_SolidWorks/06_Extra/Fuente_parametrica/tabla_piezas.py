# -*- coding: utf-8 -*-
"""tabla_piezas.py - Tabla final de piezas del DK72-R1 REV3: nombre, material o color de impresion, medidas, masa, cantidad (contada en el
ensamble) y rotulo. Rotulos: RV requisito verificado | I interpretacion | S supuesto | D desconocido.
Salida: tabla_piezas_R1.csv, tabla_piezas_R1.xlsx y centro_de_masa_R1.txt"""
import csv
import os
from collections import Counter

import r1_params as P
import r1_piezas as RP
import r3_herrajes as HR
import cq_comun as C
import ensamble_r1 as E
from r1_lib import DENSIDAD

MATERIAL = {
    "R1-01D_chumacera_Al": "Aluminio 6061-T6", "R1-01I_chumacera_Al": "Aluminio 6061-T6", "R1-01R_rodamiento_608ZZ": "Acero (rodamiento comprado)",
    "R1-02_eje_trasero": "Acero rectificado Ø8 h6 (a confirmar)", "R1-03A_engrane_eje_16T": "Acero 12L14/1215", "R1-03B_engrane_motor_16T": "Acero 12L14/1215", "R1-03C_collar_tope_eje": "Acero 12L14/1215", "R1-03D_arandela_empuje_eje": "Acero (shim comprado)", "R1-03E_arandela_empuje_motor": "Acero (shim comprado)",
    "R1-04D_placa_motor_Al": "Aluminio 6061-T6", "R1-04I_placa_apoyo_Al": "Aluminio 6061-T6", "R1-05A_cremallera_m1": "Aluminio 6061-T6",
    "R1-05B_pinon_direccion_16T": "Acero 12L14/1215", "R1-06D_mangueta_Al": "Aluminio 7075/6061", "R1-06I_mangueta_Al": "Aluminio 7075/6061",
    "R1-07A_placa_dir_inf_Al": "Aluminio 6061-T6", "R1-07B_placa_dir_sup_Al": "Aluminio 6061-T6", "R1-07C_soporte_motor_dir_Al": "Aluminio 6061-T6",
    "R1-08A_bandeja_base_PLA": "PLA ROJO (impresion 3D)", "R1-08B_deck_computo_PLA": "PLA BLANCO (impresion 3D)",
    "R1-10A_buje_interior_trasero_Al": "Aluminio 6061-T6", "R1-10B_buje_exterior_trasero_Al": "Aluminio 6061-T6",
    "R1-10C_buje_interior_delantero_PLA": "PLA NEGRO (impresion 3D)", "R1-10D_buje_exterior_delantero_PLA": "PLA NEGRO (impresion 3D)",
    "R1-10E_guia_cremallera_PLA": "PLA VERDE (impresion 3D)", "R1-10G_puente_baterias_PLA": "PLA VERDE (impresion 3D)",
    "R1-10H_clip_cable_PLA": "PLA NEGRO (impresion 3D)", "R1-10M_soporte_servo_PLA": "PLA NEGRO (impresion 3D)", "R1-10Q_soporte_VL53_PLA": "PLA NEGRO (impresion 3D)", "R1-10N_soporte_HC-SR04_PLA": "PLA NEGRO (impresion 3D)", "R1-10F_abrazadera_motor_acero": "Acero inoxidable 1.5 mm",
    "R1-09C_rodamiento_6809_rueda": "Acero (rodamiento comprado 6809-2RS)", "R1-09R_llanta_caucho": "Caucho negro (neopreno/TPU) [D]", "R1-09N_eje_salida_motor_D4": "Acero (parte del motor JGA25)",
}
# masas de envolventes y comprados (g). Fuente en ROTULO.
MASA_FIJA = {"R1-09E_bateria_samsung": 200.0, "R1-09F_caja_azul": 150.0, "R1-09G_L298N": 30.0, "R1-09H_Tang_Nano_9K": 20.0, "R1-09I_PCB_114x100": 45.0,
             "R1-09J_HC06_acostado": 8.0, "R1-09K_VL53L0X": 2.0, "R1-09L_servo_radar": 9.0, "R1-09M_HC-SR04": 9.0}
ROTULO = {
    "R1-01R_rodamiento_608ZZ": ("S", "S", "608ZZ ISO 8x22x7"),
    "R1-02_eje_trasero": ("I", "S", "Ø8 pedido para rigidez (x3.2); plano D a 3.2 mm [S]; medir el eje comprado"),
    "R1-03A_engrane_eje_16T": ("RV/S", "S", "16T 1:1 [RV]; modulo 1.5 [S]; agujero D exacto + prisionero M3"),
    "R1-03B_engrane_motor_16T": ("RV/S", "S", "Agujero D del eje Ø4 con plano a 1.5 mm [RV plano del motor] + prisionero M3"),
    "R1-03C_collar_tope_eje": ("I", "S", "Tope axial del eje: a 0.2 mm de la chumacera izquierda; prisionero M3x3 sobre el plano D"),
    "R1-03D_arandela_empuje_eje": ("I", "S", "Shim Ø8xØ12x0.2; hueco total 0.5 mm"),
    "R1-03E_arandela_empuje_motor": ("I", "S", "Shim Ø4xØ8x0.4 sobre el eje del motor"),
    "R1-05A_cremallera_m1": ("RV/S", "S", "Largo 76 [RV]; modulo 1 [S]"), "R1-05B_pinon_direccion_16T": ("S", "S", "Agujero D exacto Ø4 + prisionero M3x3"),
    "R1-05C_biela_acero": ("I", "S", "46 mm centro a centro (calculado)"),
    "R1-09A_env_JGA25-130": ("RV/D", "S", "Ø25, eje Ø4 D [RV]; L del reductor = %.1f mm [D]: medir" % P.MOT_L_REDUCTOR),
    "R1-09B_env_JGA25-60": ("RV/D", "S", "Idem; el de 60 rpm puede ser mas largo [D]"),
    "R1-09C_rodamiento_6809_rueda": ("S", "S", "6809-2RS 45x58x7 [S]: medir. Pedido: rodamiento comercial como rueda, Ø58 (antes 64)"),
    "R1-09R_llanta_caucho": ("D", "S", "Ø58 int x Ø64 ext x 7: el usuario pone el caucho; medir el real"),
    "R1-09E_bateria_samsung": ("RV/S", "D", "Huella 140x70 [RV]; espesor 15 [S]; masa [D]"), "R1-09F_caja_azul": ("RV/S", "D", "Huella 92x58 [RV]; espesor 20 [S]"),
    "R1-09G_L298N": ("RV", "S", ""), "R1-09H_Tang_Nano_9K": ("RV", "S", ""), "R1-09I_PCB_114x100": ("RV", "S", "agujeros de montaje [D]"),
    "R1-09J_HC06_acostado": ("S", "S", "37x16x6 supuesto"), "R1-09K_VL53L0X": ("RV/S", "S", "Huella 25x12.2 [RV]; espesores y tira de pines [S]; agujeros [D]"),
    "R1-09L_servo_radar": ("S", "S", "Pendiente de confirmacion escrita del profesor"), "R1-09M_HC-SR04": ("RV", "S", "ECHO a 5 V -> nivelar a 3.3 V"),
    "R1-10J_buzzer_12mm": ("S", "S", "Envolvente"), "R1-10K_LED_rojo_5mm": ("S", "S", "Envolvente"), "R1-10L_LED_verde_5mm": ("S", "S", "Envolvente"),
}


def piezas_usadas():
    """(dict id -> pieza, Counter id -> cantidad en el ensamble)."""
    base = {p.id: p for p in RP.todas()}
    cont = Counter()
    for pid, nombre, R, t, o in E.colocaciones(0.0):
        cont[pid] += 1
        if pid not in base:
            base[pid] = HR.pieza_herraje(pid)
    return base, cont


def generar(carpeta=None, verbose=True):
    carpeta = carpeta or C.CARPETA
    base, cont = piezas_usadas()
    filas, masa_id = [], {}
    for pid in sorted(cont, key=lambda k: (k.startswith("R1-H-"), k)):
        p = base[pid]
        wp = C.pieza_a_cq(p)
        bb = C.caja(wp)
        dims = "%.1f x %.1f x %.1f" % (bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2])
        if p.id in MASA_FIJA:
            m, origen = MASA_FIJA[p.id], "valor supuesto"
        elif getattr(p, "masa_fija_g", None):
            m, origen = p.masa_fija_g, "valor supuesto/catalogo"
        else:
            m, origen = C.volumen(wp) / 1000.0 * DENSIDAD[p.material], "volumen CAD x densidad"
        masa_id[pid] = m
        if pid.startswith("R1-H-"):
            rd, rm, com = "S", "S", "Tornilleria comercial (dimensiones nominales ISO/DIN; rosca no dibujada)"
        else:
            rd, rm, com = ROTULO.get(pid, ("S", "S", ""))
        mat = MATERIAL.get(pid, "Acero zincado" if pid.startswith("R1-H-") and p.material == "acero" else
                           ("Laton" if p.material == "latón" else ("Acero (a confirmar)" if p.material == "acero" else p.material)))
        if p.cantidad != cont[pid] and not pid.startswith("R1-H-") and verbose:
            print("  aviso: %s cantidad declarada %d, en el ensamble %d (se usa la del ensamble)" % (pid, p.cantidad, cont[pid]))
        filas.append([pid, p.nombre, mat, cont[pid], dims, round(m, 2), round(m * cont[pid], 1), rd, rm, origen, (p.rol or "") + (" | " + com if com else "")])
    enc = ["ID", "Pieza", "Material / color de impresion", "Cant.", "Medidas locales (mm)", "Masa unit. (g)", "Masa total (g)",
           "Rotulo medidas", "Rotulo masa", "Base de la masa", "Funcion / comentario"]
    with open(os.path.join(carpeta, "tabla_piezas_R1.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(enc); w.writerows(filas)
    total = sum(r[6] for r in filas)
    try:
        import openpyxl
        wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Piezas R1 rev3"
        ws.append(enc)
        for r in filas:
            ws.append(r)
        ws.append([]); ws.append(["", "MASA TOTAL ESTIMADA (g) [S]", "", "", "", "", round(total, 1)])
        for col, wd in zip("ABCDEFGHIJK", (34, 50, 32, 7, 24, 12, 12, 12, 12, 24, 80)):
            ws.column_dimensions[col].width = wd
        wb.save(os.path.join(carpeta, "tabla_piezas_R1.xlsx"))
    except ImportError:
        print("openpyxl no instalado: solo CSV")
    if verbose:
        print("Tabla: %d filas (%d componentes) | masa total estimada %.0f g [S]" % (len(filas), sum(cont.values()), total))
    return filas, total, masa_id, base


def centro_de_masa(carpeta=None):
    """CM del carro (g y mm) y reparto de carga eje trasero/delantero con las masas de la tabla. Mismas colocaciones del ensamble a 0 grados."""
    carpeta = carpeta or C.CARPETA
    filas, total, masa_id, base = generar(carpeta, verbose=False)
    M = sx = sy = sz = 0.0
    mt = {"tren trasero (motor+engranes+placas+chumaceras)": [0.0, 0.0]}
    for pid, nombre, R, t, o in E.colocaciones(0.0):
        s = C.pieza_a_cq(base[pid]).val().moved(C.localizacion(R, t))
        c = s.Center()
        m = masa_id[pid]
        M += m; sx += m * c.x; sy += m * c.y; sz += m * c.z
    cx, cy, cz = sx / M, sy / M, sz / M
    f_tras = (P.L - cy) / P.L
    txt = ("Masa total %.0f g [S]\nCentro de masa: x = %.1f mm, y = %.1f mm (desde el eje trasero), z = %.1f mm (sobre el piso)\n"
           "Reparto de carga estatico: eje trasero %.1f %% | eje delantero %.1f %%\n" % (M, cx, cy, cz, 100 * f_tras, 100 * (1 - f_tras)))
    open(os.path.join(carpeta, "centro_de_masa_R1.txt"), "w").write(txt)
    print(txt)
    return M, cx, cy, cz


if __name__ == "__main__":
    generar()
    centro_de_masa()
