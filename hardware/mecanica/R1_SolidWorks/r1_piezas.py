# -*- coding: utf-8 -*-
"""
r1_piezas.py - Definicion de TODAS las piezas del DK72-R1 (una funcion por grupo; los scripts pieza_r1_*.py solo
llaman a ejecutar(grupo()).  El ensamble y el verificador usan estas mismas definiciones: UNA sola fuente de verdad).

Cada pieza esta en su sistema LOCAL: boceto en el plano Alzado (x, y), extrusion en +z (o -z si inv=True).
La colocacion global (rotacion + traslacion) esta en ensamble_r1.PLACEMENTS.

Material (maximo metal, pedido de Santiago):
    acero     : eje, engranes 16T, rodamientos, bielas, pivotes, ejes de rueda delanteros, separadores hexagonales
    aluminio  : chumaceras, placas de motor, placas de direccion, manguetas, cremallera (6061/6082 cortado por chorro de agua o CNC)
    PLA       : solo bandeja base y cubierta intermedia (portadores sin carga estructural principal)
    latón     : insertos M3 heat-set (en la lista de materiales; no se modelan)
"""
import math
import r1_params as P
from r1_lib import (Capa, Pieza, circ, rect, rrect, hexagono, forma_d, envolvente_convexa, area, trasladar,
                    espejo_x, rotar, perfil_engrane, perfil_cremallera)


# ============================================================================================
# GRUPO 01 - Chumacera de aluminio + rodamiento 626ZZ   (PRIORIDAD 1)
# ============================================================================================
def _chumacera(lado):
    """Chumacera de aluminio: disco de apoyo de 6 mm (asiento del rodamiento Ø19) + placa de 3 mm con 3 orejas para
    separadores. Local: x -> +Y global (derecha) / -Y (izquierda), y -> +Z, origen en el eje del rodamiento.
    lado = +1 derecha, -1 izquierda (la izquierda lleva las orejas espejadas porque su rotacion invierte x)."""
    s = 1.0 if lado > 0 else -1.0
    asiento = circ(0.0, 0.0, (P.ROD_D_EXT + P.HOL_ROD_METAL) / 2.0, 96)
    orejas = [(s * dy, dz) for (dy, dz) in P.SEP_PATRON]
    # casco convexo del disco (r = 15) y de las tres orejas (r = 5)
    pts = list(circ(0.0, 0.0, 15.0, 48))
    for (ox, oy) in orejas:
        pts += circ(ox, oy, 5.0, 24)
    placa = envolvente_convexa(pts)
    huecos_placa = [asiento] + [circ(ox, oy, P.D_M3_PASA / 2.0, 24) for (ox, oy) in orejas]
    capa_placa = Capa(placa, huecos_placa, prof=3.0)
    capa_disco = Capa(circ(0.0, 0.0, 15.0, 96), [asiento], prof=P.X_CHUM1 - P.X_CHUM0)

    def vol():
        # el disco de 6 mm esta contenido en la placa (nido): 0-3 mm = placa neta ; 3-6 mm = disco neto
        return capa_placa.area_neta() * 3.0 + capa_disco.area_neta() * (capa_disco.prof - 3.0)
    return Pieza("R1-01%s_chumacera_Al" % ("D" if lado > 0 else "I"), "Chumacera de aluminio (%s)" % ("der" if lado > 0 else "izq"),
                 "aluminio", [capa_placa, capa_disco], vol_formula=vol, cantidad=1,
                 rol="Soporte del rodamiento 626ZZ del eje trasero, tipo chumacera (carcasa metalica)",
                 notas="Asiento Ø19.00 (H7) en aluminio: se escarea/rectifica; si se imprime en PLA usar Ø19.175. "
                       "3 orejas M3 para separadores hexagonales de 10 mm hacia la placa de motor.")


def _rodamiento():
    return Pieza("R1-01R_rodamiento_626ZZ", "Rodamiento 626ZZ (6x19x6)", "comprada",
                 [Capa(circ(0, 0, P.ROD_D_EXT / 2.0, 96), [circ(0, 0, P.ROD_D_INT / 2.0, 48)], prof=P.ROD_ANCHO)],
                 cantidad=2, comprada=True, masa_fija_g=8.0,
                 rol="Rodamiento de acero del eje trasero (serie 626ZZ elegida por Renata)",
                 notas="[S] dimensiones ISO de la serie 626ZZ; CONFIRMAR con calibrador al comprar. Masa 8 g [S].")


def grupo01():
    return [_chumacera(+1), _chumacera(-1), _rodamiento()]


# ============================================================================================
# GRUPO 02 - Eje trasero de acero Ø6 con plano D
# ============================================================================================
def grupo02():
    d = forma_d(P.EJE_D, P.EJE_PLANO_ACROSS, n=64)
    largo = 2.0 * P.EJE_X_FIN
    return [Pieza("R1-02_eje_trasero", "Eje trasero de acero Ø6 con plano D", "acero", [Capa(d, [], prof=largo)],
                  rol="Une las dos ruedas traseras y el engrane de eje; apoyado en 2 rodamientos 626ZZ pegados a las ruedas",
                  notas="Plano D de 5.5 mm de lado a lado [S] (medir en el eje comprado). Largo 224 mm. "
                        "Ø6 h6; rectificado. Plano hacia +Z (arriba).")]


# ============================================================================================
# GRUPO 03 - Engranes 16T de acero con cuello cilindrico y prisionero M3   (principio F1TENTH (e))
# ============================================================================================
def _hueco_d(d_eje, across):
    return forma_d(d_eje + 0.10, across + 0.05, n=48)    # holgura 0.1 mm sobre el eje (ajuste deslizante con prisionero)


def grupo03():
    cont, rad = perfil_engrane(P.MOD_TR, P.Z_DIENTES)
    # --- engrane del eje: cara 8 mm (z 0..8) + cuello Ø12 x 6 mm HACIA ADENTRO (z -6..0)
    hole_eje = _hueco_d(P.EJE_D, P.EJE_PLANO_ACROSS)
    cara = Capa(cont, [hole_eje], prof=P.ENG_CARA_EJE)
    cuello = Capa(circ(0, 0, 6.0, 72), [hole_eje], prof=P.CUELLO_EJE, inv=True)
    eje = Pieza("R1-03A_engrane_eje_16T", "Engrane de eje 16T m1.5 (acero) con cuello", "acero", [cara, cuello],
                rol="Engrane conducido 1:1 sobre el eje trasero, a 1.5 mm de la chumacera; cuello Ø12 para prisionero M3 sobre el plano D",
                notas="Prisionero M3 radial sobre el plano del eje: el agujero roscado radial NO esta en el CAD "
                      "(se hace al comprar el piñon, que normalmente lo trae). Módulo 1.5 [S]: medir Ø exterior/18.")
    # --- engrane del motor: cara 5 mm (inv, z -5..0) + cuello Ø10 x 3 mm hacia afuera (z 0..3); girado media paso para engranar
    cont_m = rotar(cont, 180.0 / P.Z_DIENTES)      # 11.25 grados: un hueco mira al engrane del eje
    hole_m = _hueco_d(P.MOT_EJE_D, P.MOT_EJE_PLANO)
    cara_m = Capa(cont_m, [hole_m], prof=P.ENG_CARA_MOTOR, inv=True)
    cuello_m = Capa(circ(0, 0, 5.0, 72), [hole_m], prof=P.CUELLO_MOTOR)
    mot = Pieza("R1-03B_engrane_motor_16T", "Engrane de motor 16T m1.5 (acero) con cuello", "acero", [cara_m, cuello_m],
                rol="Engrane motriz sobre el eje D Ø4 del JGA25-130; cuello de 3 mm para prisionero M3 sobre el plano de 3.5 mm",
                notas="Los 11.5 mm de eje libre de la ficha obligan a cara de 5 mm + cuello de 3 mm (2.5 de hombro + 3 de placa). "
                      "Cara de 5 mm: el contacto con el engrane del eje es de 5 mm de ancho.")
    return [eje, mot]


# ============================================================================================
# GRUPO 04 - Placas de aluminio del tren trasero y separadores hexagonales
# ============================================================================================
def _placa_motor(con_motor, lado):
    s = 1.0 if lado > 0 else -1.0
    out = rrect(-17.0, -21.0, 17.0, 17.0, 4.0)
    # pasadores de separadores relativos al eje del motor (y = 24, z = 32): (dy - 24, dz)
    pat = [(dy - P.Y_MOTOR_TR, dz) for (dy, dz) in P.SEP_PATRON]
    huecos = [circ(s * px, py, P.D_M3_PASA / 2.0, 24) for (px, py) in pat]
    huecos += [circ(s * -12.0, -7.0, P.D_M3_PASA / 2.0, 24), circ(s * 12.0, -7.0, P.D_M3_PASA / 2.0, 24)]   # a la bandeja (insertos)
    if con_motor:
        huecos += [circ(0, 0, 3.7, 48), circ(0, P.MOT_M3_SEP / 2.0, P.D_M3_PASA / 2.0, 24), circ(0, -P.MOT_M3_SEP / 2.0, P.D_M3_PASA / 2.0, 24)]
    nom = "R1-04%s_placa_motor_Al" if con_motor else "R1-04%s_placa_apoyo_Al"
    return Pieza(nom % ("D" if lado > 0 else "I"),
                 ("Placa de motor de tracción (der)" if con_motor else "Placa de apoyo espejo (izq)"),
                 "aluminio", [Capa(out, huecos, prof=3.0)],
                 rol=("Placa de aluminio de 3 mm donde se atornilla el JGA25-130 (2xM3 a 17 mm, hombro Ø7.4) y de la que cuelgan los 3 "
                      "separadores de la chumacera" if con_motor else "Placa espejo del lado izquierdo para los separadores de la chumacera izquierda"),
                 notas="Se atornilla a la pared lateral de la bandeja con 2 insertos M3 de latón.")


def _separador(largo, nombre, cantidad):
    return Pieza("R1-04S_sep_hex_%d" % largo, "Separador hexagonal M3 hembra-hembra de acero, %d mm" % largo, "acero",
                 [Capa(hexagono(5.5), [circ(0, 0, 1.25, 24)], prof=float(largo))], cantidad=cantidad,
                 rol="Distancia fija entre placas metalicas",
                 notas="Hexagono de 5.5 mm entre caras; rosca M3 representada por el agujero de 2.5 mm (macho de rosca).")


def grupo04():
    return [_placa_motor(True, +1), _placa_motor(False, -1),
            _separador(10, "chumacera-placa", 6), _separador(5, "placa-bandeja", 4),
            _separador(25, "placa inf-sup", 4), _separador(38, "bandeja-cubierta", 4), _separador(int(P.MAST_RADAR), "mastil radar", 2)]


# ============================================================================================
# GRUPO 05 - Dirección: cremallera, piñón, bielas, pivotes, ejes de rueda delanteros
# ============================================================================================
def grupo05():
    # --- cremallera (aluminio) con los dientes hacia -Y: se gira 180 grados el perfil base
    base = perfil_cremallera(P.MOD_DIR, P.RACK_LARGO, P.RACK_N_DIENTES, P.RACK_BARRA_H)
    rack = rotar(base, 180.0)
    y_barra = 1.25 * P.MOD_DIR + P.RACK_BARRA_H / 2.0       # centro de la barra tras girar (local y > 0)
    huecos = [circ(-P.E_RACK, y_barra, P.D_M3_PASA / 2.0, 24), circ(P.E_RACK, y_barra, P.D_M3_PASA / 2.0, 24)]
    cremallera = Pieza("R1-05A_cremallera_m1", "Cremallera m1 de 76 mm (aluminio)", "aluminio",
                       [Capa(rack, huecos, prof=P.Z_RACK1 - P.Z_RACK0)],
                       rol="Convierte el giro del piñón en la carrera ±7.6 mm que mueve las dos bielas",
                       notas="Dientes de flancos rectos (exactos para cremallera), 11 dientes, 20 grados. Carrera nominal ±7.3 mm (35 grados), "
                             "máxima ±7.6 mm (40 grados), tope duro ±8 mm. Guía lateral sobre la placa inferior: NO modelada.")
    # --- piñón de dirección 16T m1 (acero): cara 5 (z -5..0) + cuello Ø10 x 3.5 (z 0..3.5)
    cont, rad = perfil_engrane(P.MOD_DIR, P.PINON_DIR_Z)
    cont = rotar(cont, 180.0 / P.PINON_DIR_Z)
    hole = _hueco_d(P.MOT_EJE_D, P.MOT_EJE_PLANO)
    pinon = Pieza("R1-05B_pinon_direccion_16T", "Piñón de dirección 16T m1 (acero) con cuello", "acero",
                  [Capa(cont, [hole], prof=P.PINON_CARA_H, inv=True), Capa(circ(0, 0, 5.0, 72), [hole], prof=P.PINON_CUELLO_H)],
                  rol="Piñón sobre el eje D Ø4 del JGA25-60 de dirección (motor vertical); cuello de 3.5 mm para prisionero M3",
                  notas="Ø primitivo 16 mm: 1 rad = 8 mm de cremallera; 35 grados interiores = 52 grados de giro del piñón. "
                        "Aquí va el imán del AS5600 (cara superior del eje trasero del motor) si se usa.")
    # --- biela plana de acero 3 mm, 46 mm entre centros
    ext = envolvente_convexa(circ(0, 0, 4.0, 24) + circ(P.BIELA_L, 0, 4.0, 24))
    biela = Pieza("R1-05C_biela_acero", "Biela plana de acero (46 mm entre centros)", "acero",
                  [Capa(ext, [circ(0, 0, P.D_M3_PASA / 2.0, 24), circ(P.BIELA_L, 0, P.D_M3_PASA / 2.0, 24)], prof=P.Z_BIELA1 - P.Z_BIELA0)],
                  cantidad=2, rol="Une el extremo de la cremallera con el brazo de la mangueta (cinemática de biela rígida)",
                  notas="Tira de acero 8 x 3 mm; articulaciones con tornillo M3 y arandela. Las dos bielas son idénticas.")
    pivote = Pieza("R1-05D_pivote_acero_D4", "Perno de pivote Ø4 x 31 (acero)", "acero",
                   [Capa(circ(0, 0, 2.0, 48), [], prof=P.Z_PIVOTE1 - P.Z_PIVOTE0)], cantidad=2,
                   rol="Eje vertical de giro de la mangueta, entre la placa inferior y la superior")
    stub = Pieza("R1-05E_eje_rueda_del_D5", "Eje de rueda delantera Ø5 x 24.5 (acero)", "acero",
                 [Capa(circ(0, 0, 2.5, 48), [], prof=24.5)], cantidad=2,
                 rol="Semieje de la rueda delantera, fijado a la mangueta",
                 notas="La fijación a la mangueta (roscado M5 radial o prisionero) NO esta modelada: DETALLE PENDIENTE.")
    return [cremallera, pinon, biela, pivote, stub]


# ============================================================================================
# GRUPO 06 - Mangueta con brazo (aluminio), derecha e izquierda
# ============================================================================================
def _mangueta(lado):
    s = 1.0 if lado > 0 else -1.0
    # local: origen en el perfil del pivote; x hacia +X global (la izquierda se espeja)
    cuerpo = rect(-6.5, -10.0, 2.5, 10.0)
    px, py = -P.ARM_R * math.sin(P.ARM_ALFA), -P.ARM_R * math.cos(P.ARM_ALFA)       # pasador del brazo
    brazo = envolvente_convexa(cuerpo + circ(px, py, 5.5, 32))
    h_piv = circ(0, 0, 2.05, 48)
    h_pas = circ(px, py, P.D_M3_PASA / 2.0, 24)
    if s < 0:
        cuerpo, brazo, h_piv, h_pas = espejo_x(cuerpo), espejo_x(brazo), espejo_x(h_piv), espejo_x(h_pas)
    capa_cuerpo = Capa(cuerpo, [h_piv], prof=P.Z_MANG1 - P.Z_MANG0, inv=True)
    capa_brazo = Capa(brazo, [h_piv, h_pas], prof=P.Z_RACK1 - P.Z_RACK0, inv=True)

    def vol():
        return capa_cuerpo.area_neta() * capa_cuerpo.prof + (capa_brazo.area_neta() - capa_cuerpo.area_neta()) * capa_brazo.prof
    return Pieza("R1-06%s_mangueta_Al" % ("D" if lado > 0 else "I"), "Mangueta con brazo de dirección (%s)" % ("der" if lado > 0 else "izq"),
                 "aluminio", [capa_cuerpo, capa_brazo], vol_formula=vol,
                 rol="Porta el semieje de la rueda delantera y gira sobre el perno de pivote; el brazo (20 mm, 30 grados atrás-adentro) recibe la biela",
                 notas="Cuerpo de 18 mm (z 26..44) = 18 mm de apoyo del pivote; lengüeta del brazo de 8 mm (z 36..44) a la altura de la "
                       "cremallera. Origen local en el eje del pivote, extrusión hacia -Z desde z = 44.")


def grupo06():
    return [_mangueta(+1), _mangueta(-1)]


# ============================================================================================
# GRUPO 07 - Placas de dirección inferior y superior (aluminio 3 mm)
# ============================================================================================
def _arco(cx, cy, r, a0, a1, n=16):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


R_PUNTA_BRAZO = 4.5     # el extremo del brazo es un semicirculo de r = 4.5 alrededor del pivote: la cara interior de la rueda
                        # esta a 5 mm del pivote, asi que ningun punto del brazo entra en la rueda al girar (verificado en verificar_r1.py)


def _contorno_placa_dir(superior):
    """Contorno de las placas de direccion (antihorario). Inferior: barra y = 150..168. Superior: y = 116..166 + lengueta del mastil."""
    xb = 60.0
    y0 = 116.0 if superior else 150.0
    y1 = 166.0 if superior else 168.0
    ya, yb = P.L - R_PUNTA_BRAZO, P.L + R_PUNTA_BRAZO        # 155.5 .. 164.5
    pts = [(-xb, y0), (xb, y0), (xb, ya), (P.X_PIV, ya)]
    pts += _arco(P.X_PIV, P.L, R_PUNTA_BRAZO, -90.0, 90.0)[1:-1]
    pts += [(P.X_PIV, yb), (xb, yb), (xb, y1)]
    if superior:
        pts += [(15.0, y1), (15.0, 180.0), (-15.0, 180.0), (-15.0, y1)]
    pts += [(-xb, y1), (-xb, yb), (-P.X_PIV, yb)]
    pts += _arco(-P.X_PIV, P.L, R_PUNTA_BRAZO, 90.0, 270.0)[1:-1]
    pts += [(-P.X_PIV, ya), (-xb, ya)]
    return pts


def grupo07():
    huecos_base = [circ(s * P.X_PIV, P.L, 2.05, 48) for s in (-1, 1)]
    inf = Pieza("R1-07A_placa_dir_inf_Al", "Placa de dirección inferior (aluminio 3 mm)", "aluminio",
                [Capa(_contorno_placa_dir(False), huecos_base + [circ(sx * 48.0, y, P.D_M3_PASA / 2.0, 24) for sx in (-1, 1) for y in (153.0, 163.0)], prof=3.0)],
                rol="Aloja el extremo inferior de los pivotes y sirve de base de la capa de dirección; brazos angostos para no chocar con la rueda girada",
                notas="Sobre 4 separadores de 5 mm sobre la bandeja. La guía de la cremallera y los topes ajustables van sobre esta placa (no modelados).")
    sup_h = huecos_base + [circ(sx * 48.0, y, P.D_M3_PASA / 2.0, 24) for sx in (-1, 1) for y in (153.0, 163.0)]
    sup_h += [circ(0, P.Y_PIN_PINON, 3.7, 48), circ(0, P.Y_PIN_PINON + P.MOT_M3_SEP / 2.0, P.D_M3_PASA / 2.0, 24),
              circ(0, P.Y_PIN_PINON - P.MOT_M3_SEP / 2.0, P.D_M3_PASA / 2.0, 24)]
    sup_h += [circ(-8.0, 174.0, P.D_M3_PASA / 2.0, 24), circ(8.0, 174.0, P.D_M3_PASA / 2.0, 24)]       # mastil del radar
    pts = _contorno_placa_dir(True)
    sup = Pieza("R1-07B_placa_dir_sup_Al", "Placa de dirección superior (aluminio 3 mm)", "aluminio",
                [Capa(pts, sup_h, prof=3.0)],
                rol="Cierra los pivotes por arriba, sostiene el JGA25-60 de dirección (vertical) y el mástil del radar",
                notas="El motor de dirección (cara del reductor) apoya sobre esta placa; el eje atraviesa el agujero Ø7.4 hacia abajo hasta el piñón.")
    return [inf, sup]


# ============================================================================================
# GRUPO 08 - Bandeja base y cubierta intermedia (PLA, portadores)
# ============================================================================================
def _contorno_bandeja():
    d = []
    der = [(P.HW_TRAS, P.Y_ATRAS), (P.HW_TRAS, P.Y_MEDIO_0), (P.HW_MEDIO, P.Y_MEDIO_0 + 10.0), (P.HW_MEDIO, P.Y_MEDIO_1),
           (P.HW_DEL, P.Y_MEDIO_1 + 13.0), (P.HW_DEL, P.Y_ADELANTE)]
    izq = [(-x, y) for (x, y) in reversed(der)]
    return der + izq


def grupo08():
    out = _contorno_bandeja()
    sep_deck = [(sx * 56.0, y) for sx in (-1, 1) for y in (6.0, 42.0)]
    sep_inf = [(sx * 48.0, y) for sx in (-1, 1) for y in (153.0, 163.0)]
    huecos = [circ(x, y, P.D_M4_PASA / 2.0 - 0.1, 24) for (x, y) in sep_deck + sep_inf]
    # ventanas de aligeramiento (zona de baterias queda maciza): 2 en el modulo trasero, entre motor y eje
    huecos += [rrect(-40.0, -8.0, -12.0, 8.0, 3.0, 6)]
    base = Capa(out, huecos, prof=P.Z_PISO1 - P.Z_PISO0)
    # costillas perimetrales (rectangulos disjuntos, 2 mm de espesor, hasta z = 23): altura total = 3 + 8 = 11
    h = P.Z_COSTILLA1 - P.Z_PISO0
    ribs = [rect(P.HW_TRAS - 2, P.Y_ATRAS + 2, P.HW_TRAS, 38.0), rect(-P.HW_TRAS, P.Y_ATRAS + 2, -P.HW_TRAS + 2, 38.0),
            rect(-P.HW_TRAS, P.Y_ATRAS, P.HW_TRAS, P.Y_ATRAS + 2),
            rect(P.HW_MEDIO - 2, 52.0, P.HW_MEDIO, 116.0), rect(-P.HW_MEDIO, 52.0, -P.HW_MEDIO + 2, 116.0),
            rect(P.HW_DEL - 2, 134.0, P.HW_DEL, P.Y_ADELANTE - 2), rect(-P.HW_DEL, 134.0, -P.HW_DEL + 2, P.Y_ADELANTE - 2),
            rect(-P.HW_DEL, P.Y_ADELANTE - 2, P.HW_DEL, P.Y_ADELANTE)]
    capas = [base] + [Capa(r, [], prof=h) for r in ribs]

    def vol():
        return base.area_neta() * base.prof + sum(area(r) for r in ribs) * (h - base.prof)
    bandeja = Pieza("R1-08A_bandeja_base_PLA", "Bandeja base (PLA, 3 mm + costillas de 2 mm)", "PLA", capas, vol_formula=vol,
                    rol="Nivel 1: portador de baterias, motor de traccion y capa de direccion; forma de 'botella' (modulos de eje mas angostos)",
                    notas="Las cargas de eje van por el metal (chumaceras-placas-separadores); la bandeja solo posiciona y soporta las baterias. "
                          "Pasos de rueda: modulo delantero a 134 mm de ancho para girar 35-40 grados sin tocar. "
                          "Insertos M3 de latón en los 8 agujeros Ø4.0 (piloto 4.0-4.2 de la guia de clase) y en las paredes laterales.")
    # --- cubierta intermedia (deck de computo)
    deck_out = rrect(-60.0, 0.0, 60.0, 108.0, 6.0)
    deck_h = [circ(x, y, P.D_M3_PASA / 2.0, 24) for (x, y) in sep_deck]
    deck_h += [rrect(-20.0, 96.0, 20.0, 104.0, 3.0, 6)]
    deck = Pieza("R1-08B_deck_computo_PLA", "Deck de cómputo intermedio (PLA 2.4 mm)", "PLA",
                 [Capa(deck_out, deck_h, prof=P.Z_DECK1 - P.Z_DECK0)],
                 rol="Nivel 2: PCB 114x100, L298N (ventilado), Tang Nano 9K y HC-06 acostado, sobre 4 separadores de 38 mm",
                 notas="Placa rigida y sustituible (principio F1TENTH). L298N con disipador hacia arriba y libre.")
    return [bandeja, deck]


# ============================================================================================
# GRUPO 09 - Envolventes: motores, ruedas, baterias, electronica, sensores
# ============================================================================================
def _perfil_motor():
    r_eje, r_ho, r_cu, r_tr = P.MOT_EJE_D / 2.0, P.MOT_HOMBRO_D / 2.0, P.MOT_D / 2.0, 3.25
    x1 = P.MOT_EJE_SALE - P.MOT_HOMBRO_H            # fin del eje, inicio del hombro
    x2 = P.MOT_EJE_SALE                              # cara del reductor
    x3 = x2 + P.MOT_L_REDUCTOR + P.MOT_CAJA_30_8     # fin del cuerpo
    x4 = x3 + P.MOT_TRAS                             # terminales/eje trasero
    return [(0.0, 0.0), (0.0, r_eje), (x1, r_eje), (x1, r_ho), (x2, r_ho), (x2, r_cu), (x3, r_cu), (x3, r_tr), (x4, r_tr), (x4, 0.0)], x4


def _caja(id, nombre, dims, notas, masa=None, rol="", cantidad=1):
    return Pieza(id, nombre, "envolvente", [Capa(rect(-dims[0] / 2.0, -dims[1] / 2.0, dims[0] / 2.0, dims[1] / 2.0), [], prof=dims[2])],
                 cantidad=cantidad, comprada=True, masa_fija_g=masa, notas=notas, rol=rol)


def grupo09():
    perfil, largo = _perfil_motor()
    tr = Pieza("R1-09A_env_JGA25-130", "Envolvente motor JGA25-130 (tracción)", "envolvente", revolucion=(perfil, largo), comprada=True, masa_fija_g=P.M_MOTOR_G,
               rol="Bloque de volumen del motor de tracción (Ø25, eje Ø4 D, hombro Ø7)",
               notas="L del reductor = %.1f mm [I] (plano de Seeed: L depende de la relacion; el de 350 rpm mide 21): MEDIR. Eje modelado redondo (el plano D de 3.5 esta en los engranes). Masa 100 g [S, ficha 90-110 g]: pesar." % P.MOT_L_REDUCTOR, tol_pct=1.0)
    di = Pieza("R1-09B_env_JGA25-60", "Envolvente motor JGA25-60 (dirección)", "envolvente", revolucion=(perfil, largo), comprada=True, masa_fija_g=P.M_MOTOR_G,
               rol="Bloque de volumen del motor de dirección (misma familia, Ø25, eje Ø4 D)",
               notas="Mismas dimensiones que el de tracción [S]; el de 60 rpm puede ser aun mas largo. Masa 100 g [S, ficha 90-110 g]: pesar.", tol_pct=1.0)
    rueda_t = Pieza("R1-09C_rueda_trasera_64x22", "Rueda trasera Ø64 x 22", "comprada",
                    [Capa(circ(0, 0, P.R_RUEDA, 96), [circ(0, 0, P.EJE_D / 2.0, 48)], prof=P.W_RUEDA)], cantidad=2, comprada=True,
                    masa_fija_g=P.M_RUEDA_G, rol="Rueda real de Santiago (Ø64, 21 g [RV]); ancho 22 [I]; agujero del buje [D]: medir",
                    notas="Se fija al eje con el plano D y prisionero M3 radial en el buje.")
    rueda_d = Pieza("R1-09D_rueda_delantera_64x22", "Rueda delantera Ø64 x 22", "comprada",
                    [Capa(circ(0, 0, P.R_RUEDA, 96), [circ(0, 0, 2.5, 48)], prof=P.W_RUEDA)], cantidad=2, comprada=True,
                    masa_fija_g=P.M_RUEDA_G, rol="Rueda real de Santiago; gira libre sobre el semieje Ø5 [D: agujero del buje]")
    cajas = [
        _caja("R1-09E_bateria_samsung", "Batería Samsung 140x70", P.BAT_SAMSUNG, "Huella [RV]; espesor 15 mm [S]: MEDIR. Masa: 34 o 60 g [D] (parecen bajas): PESAR.", rol="Nivel 1, atravesada en X, sobre el piso"),
        _caja("R1-09F_caja_azul", "Caja de celdas azules 92x58", P.BAT_AZUL, "Huella [RV]; espesor 20 mm [S]: MEDIR. Masa [D]: PESAR.", rol="Nivel 1, apilada sobre la Samsung para no alargar el carro"),
        _caja("R1-09G_L298N", "Módulo L298N 43x43x27", P.L298N, "Dimensiones dadas por Patricia [RV]; masa [D].", rol="Nivel 2, ventilado, con el disipador libre"),
        _caja("R1-09H_Tang_Nano_9K", "Tang Nano 9K 70x26x10", P.TANG, "Dimensiones dadas por Patricia [RV]; masa [D].", rol="Nivel 2"),
        _caja("R1-09I_PCB_114x100", "PCB del proyecto 114x100x1.6", P.PCB, "Medida del informe v2 [RV]; masa con componentes [D].", rol="Nivel 2, 114 mm a lo ancho"),
        _caja("R1-09J_HC06_acostado", "HC-06 acostado 37x16x6", P.HC06, "[S] dimensiones del módulo: MEDIR. Acostado baja la altura total.", rol="Nivel 2, antena hacia el borde"),
        _caja("R1-09K_VL53L0X", "VL53L0X 25x12.2x5", P.VL53, "Huella [RV, plano]; alto 5 [S].", rol="Nivel 3 (sensores): frontales izquierdo y derecho", cantidad=2),
        _caja("R1-09L_servo_radar", "Servo del radar 23x12.5x23", P.SERVO,
              "[S] PARTE BASE del R1 (Santiago: el radar es casi obligatorio). El servo queda PENDIENTE DE CONFIRMACION POR ESCRITO del profesor (el proyecto lo tenia prohibido). Medir el servo real.", rol="Torre del radar"),
        _caja("R1-09M_HC-SR04", "HC-SR04 45x20x13.5", P.SR04,
              "Plano [RV]: placa 45x20x1.5 + capsulas de 12. PARTE BASE (Santiago: permitido). ECHO a 5 V: requiere nivelacion a 3.3 V.", rol="Nivel 3: punto mas alto, campo libre al frente"),
    ]
    return [tr, di, rueda_t, rueda_d] + cajas


GRUPOS = [("01", grupo01), ("02", grupo02), ("03", grupo03), ("04", grupo04), ("05", grupo05), ("06", grupo06),
          ("07", grupo07), ("08", grupo08), ("09", grupo09)]


def todas():
    out = []
    for _n, g in GRUPOS:
        out += g()
    return out
