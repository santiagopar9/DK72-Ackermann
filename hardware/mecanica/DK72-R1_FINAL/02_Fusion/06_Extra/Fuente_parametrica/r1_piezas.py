# -*- coding: utf-8 -*-
"""
r1_piezas.py (REV3) - Definicion de TODAS las piezas del DK72-R1. El ensamble y el verificador usan estas mismas definiciones.

Cada pieza esta en su sistema LOCAL (eje de extrusion = z local; plano del eje D hacia +y local). La colocacion global esta en ensamble_r1.py.

Material (maximo metal, pedido de Santiago):
    acero    : eje trasero Ø8, engranes 16T, bielas, casquillos, separadores hexagonales, abrazaderas de motor, tornilleria
    aluminio : chumaceras, placas de motor, placas de direccion, manguetas, cremallera, bujes de las ruedas motrices
    PLA      : bandeja con cunas, cubierta, bujes de ruedas libres, guia de cremallera, puentes de baterias, clips (rojo / blanco / verde / negro)
"""
import math

import cadquery as cq

import r1_params as P
import cq_ayuda as A
from cq_comun import capa_a_solido, _extruir
from r1_lib import (Capa, Pieza, PiezaCQ, circ, rect, rrect, hexagono, forma_d, envolvente_convexa, area, trasladar,
                    espejo_x, rotar, perfil_engrane, perfil_cremallera)

Z = (0, 0, 1)
AGUJERO_PASO = 1.6          # radio del agujero de paso M3 (Ø3.2)
AGUJERO_ROSCA = 1.55        # radio del agujero roscado M3 (Ø3.1)


def _union(lista):
    sol = lista[0]
    for s in lista[1:]:
        sol = sol.union(s)
    return sol


def _cortes(sol, cortes):
    for c in cortes:
        sol = sol.cut(c)
    return sol


# ============================================================================================
# GRUPO 01 - Chumacera de aluminio + rodamiento 608ZZ
# ============================================================================================
def _chumacera(lado):
    """Chumacera de aluminio: placa de 3 mm con 3 orejas + disco de 8 mm (asiento Ø22 de 7 mm para el 608ZZ + labio de 1 mm Ø19).
    Local: x -> +Y global (derecha) / -Y (izquierda), y -> +Z, origen en el eje del rodamiento; z = hacia afuera del carro."""
    s = 1.0 if lado > 0 else -1.0

    def b():
        orejas = [(s * dy, dz) for (dy, dz) in P.SEP_PATRON]
        pts = list(circ(0.0, 0.0, P.R_CHUM_DISCO, 48))
        for (ox, oy) in orejas:
            pts += circ(ox, oy, 5.0, 24)
        placa = capa_a_solido(Capa(envolvente_convexa(pts), [circ(ox, oy, AGUJERO_PASO, 24) for (ox, oy) in orejas], prof=3.0))
        disco = capa_a_solido(Capa(circ(0.0, 0.0, P.R_CHUM_DISCO, 96), [circ(0.0, 0.0, P.ROD_LABIO_D / 2.0, 96)], prof=P.X_CHUM1 - P.X_CHUM0))
        asiento = A.cil((0, 0, -0.5), Z, P.ROD_D_EXT / 2.0, P.ROD_ANCHO + 0.5)
        return placa.union(disco).cut(asiento)
    return PiezaCQ("R1-01%s_chumacera_Al" % ("D" if lado > 0 else "I"), "Chumacera de aluminio (%s)" % ("der" if lado > 0 else "izq"),
                   "aluminio", b, cantidad=1,
                   rol="Soporte del rodamiento 608ZZ del eje trasero, tipo chumacera (carcasa metalica)",
                   notas="Asiento Ø22 (H7) para el 608ZZ con labio de retencion de 1 mm; 3 orejas con agujero de paso M3 para pernos pasantes con "
                         "separadores hexagonales de 14 mm hacia la placa de motor. Disco de Ø26: queda a 16 mm del piso.")


def _rodamiento_608():
    return Pieza("R1-01R_rodamiento_608ZZ", "Rodamiento 608ZZ (8x22x7)", "comprada",
                 [Capa(circ(0, 0, P.ROD_D_EXT / 2.0, 96), [circ(0, 0, P.ROD_D_INT / 2.0, 48)], prof=P.ROD_ANCHO)],
                 cantidad=2, comprada=True, masa_fija_g=12.0,
                 rol="Rodamiento de acero del eje trasero (608ZZ: el de patineta, comun y barato)",
                 notas="[S] dimensiones ISO 8x22x7; masa 12 g [S]. CONFIRMAR con calibrador al comprar.")


def grupo01():
    return [_chumacera(+1), _chumacera(-1), _rodamiento_608()]


# ============================================================================================
# GRUPO 02 - Eje trasero de acero Ø8 con plano D
# ============================================================================================
def grupo02():
    def b():
        return A.eje_D(P.EJE_D / 2.0, P.EJE_PLANO_DIST, 2.0 * P.EJE_X_FIN)
    return [PiezaCQ("R1-02_eje_trasero", "Eje trasero de acero Ø8 con plano D (234 mm)", "acero", b,
                    rol="Une las dos ruedas traseras y el engrane de eje; apoyado en 2 rodamientos 608ZZ",
                    notas="REV3: Ø8 en vez de Ø6 -> rigidez a flexion x3.2 y a torsion x3.2. Plano D a 3.2 mm del centro [S] (medir en el eje comprado); "
                          "plano hacia +Z (arriba), donde apoyan los prisioneros del engrane y de los bujes. Largo 234 mm. Ø8 h6 rectificado.")]


# ============================================================================================
# GRUPO 03 - Engranes 16T de acero con cuello cilindrico y prisionero M3 sobre el plano D
# ============================================================================================
def grupo03():
    cont, rad = perfil_engrane(P.MOD_TR, P.Z_DIENTES)

    def b_eje():
        cara = _extruir(cont, 0.0, P.ENG_CARA_EJE)
        cuello = A.cil((0, 0, 0), Z, P.CUELLO_R_EJE, P.ENG_CARA_EJE + P.CUELLO_EJE)
        sol = cara.union(cuello)
        sol = sol.cut(A.hueco_D(P.EJE_D / 2.0, P.EJE_PLANO_DIST, 0.0, P.ENG_CARA_EJE + P.CUELLO_EJE))
        return sol.cut(A.agujero_radial(P.CUELLO_R_EJE, P.ENG_CARA_EJE + P.CUELLO_EJE / 2.0, P.EJE_PLANO_DIST, AGUJERO_ROSCA))
    eje = PiezaCQ("R1-03A_engrane_eje_16T", "Engrane de eje 16T m1.5 (acero) con cuello y prisionero", "acero", b_eje,
                  rol="Engrane conducido 1:1 sobre el eje trasero; agujero D Ø8 exacto + prisionero M3x3 radial sobre el plano D (sin juego)",
                  notas="Cara de 8 mm + cuello Ø12.4 x 5 mm HACIA AFUERA. Modulo 1.5 [S]: medir Ø exterior/18.")
    cont_m = rotar(cont, 180.0 / P.Z_DIENTES + P.FASE_ENG_MOTOR)

    def b_mot():
        cara = _extruir(cont_m, -P.ENG_CARA_MOTOR, 0.0)
        cuello = A.cil((0, 0, 0), Z, P.CUELLO_R_MOTOR, P.CUELLO_MOTOR)
        sol = cara.union(cuello)
        sol = sol.cut(A.hueco_D(P.MOT_EJE_D / 2.0, P.MOT_EJE_PLANO_DIST, -P.ENG_CARA_MOTOR, P.CUELLO_MOTOR))
        return sol.cut(A.agujero_radial(P.CUELLO_R_MOTOR, P.CUELLO_MOTOR / 2.0, P.MOT_EJE_PLANO_DIST, AGUJERO_ROSCA))
    mot = PiezaCQ("R1-03B_engrane_motor_16T", "Engrane de motor 16T m1.5 (acero) con cuello y prisionero", "acero", b_mot,
                  rol="Engrane motriz sobre el eje D Ø4 del JGA25-130; agujero D exacto (plano a 1.5 mm del centro) + prisionero M3x3",
                  notas="Cara de 5 mm + cuello Ø9 x 3 mm: caben en los 9 mm de eje libre.")
    # --- topes axiales (rev3b) ---
    def b_collar():
        s = A.cil((0, 0, 0), Z, P.COLLAR_OD / 2.0, P.COLLAR_L)
        s = s.cut(A.hueco_D(P.EJE_D / 2.0, P.EJE_PLANO_DIST, 0.0, P.COLLAR_L))
        return s.cut(A.agujero_radial(P.COLLAR_OD / 2.0, P.COLLAR_L / 2.0, P.EJE_PLANO_DIST, AGUJERO_ROSCA))
    collar = PiezaCQ("R1-03C_collar_tope_eje", "Collar de tope del eje trasero (acero, prisionero M3x3)", "acero", b_collar,
                     rol="Impide que el eje trasero se corra hacia la derecha: queda a 0.2 mm de la cara interior de la chumacera izquierda",
                     notas="Ø12.4 x 6 con agujero D Ø8 + prisionero M3x3 sobre el plano D. Va en el lado IZQUIERDO del eje, entre la chumacera y la placa de apoyo.")

    def _aran(od, id_, t):
        def b():
            return A.cil((0, 0, 0), Z, od / 2.0, t).cut(A.cil((0, 0, -1), Z, id_ / 2.0, t + 2))
        return b
    ar_eje = PiezaCQ("R1-03D_arandela_empuje_eje", "Arandela de empuje del eje (acero, Ø12 x 0.2)", "acero", _aran(P.ARAN_EJE_OD, P.ARAN_EJE_ID, P.ARAN_EJE_T),
                     comprada=True, rol="Entre el cuello del engrane de eje y la chumacera derecha: el empuje axial va acero contra acero",
                     notas="Flota libre en el eje (ID 8.4); gira con el engrane. Shim comercial Ø8 x Ø12 x 0.2.")
    ar_mot = PiezaCQ("R1-03E_arandela_empuje_motor", "Arandela de empuje del motor (acero, Ø8 x 0.4)", "acero", _aran(P.ARAN_MOT_OD, P.ARAN_MOT_ID, P.ARAN_MOT_T),
                     comprada=True, rol="Entre la placa del motor y la cara del engrane del motor: evita el roce engrane-aluminio",
                     notas="ID 4.3 sobre el eje D Ø4; apoya en la placa (x = 73) con el engrane a 0.1 mm.")
    return [eje, mot, collar, ar_eje, ar_mot]


# ============================================================================================
# GRUPO 04 - Placas de aluminio del tren trasero y separadores hexagonales
# ============================================================================================
def _placa_motor(con_motor, lado):
    s = 1.0 if lado > 0 else -1.0
    dz_m = P.Z_MOTOR_TR - P.Z_EJE
    lugs = [(s * (dy - P.Y_MOTOR_TR), dz - dz_m) for (dy, dz) in P.SEP_PATRON]
    pads = [(s * (py - P.Y_MOTOR_TR), P.PAD_Z - P.Z_MOTOR_TR) for py in P.PAD_Y]

    def b():
        pts = list(circ(0.0, 0.0, 13.5, 48))
        for (ox, oy) in lugs:
            pts += circ(ox, oy, 5.5, 24)
        for (ox, oy) in pads:
            pts += circ(ox, oy, 4.5, 24)
        huecos = [circ(ox, oy, AGUJERO_PASO, 24) for (ox, oy) in lugs + pads]
        motor = []
        if con_motor:
            motor = [(0.0, -P.MOT_M3_SEP / 2.0), (0.0, P.MOT_M3_SEP / 2.0)]
            huecos += [circ(0.0, 0.0, 3.7, 48)] + [circ(ox, oy, AGUJERO_PASO, 24) for (ox, oy) in motor]
        sol = capa_a_solido(Capa(envolvente_convexa(pts), huecos, prof=3.0))
        # paso del eje trasero (Ø8) por la esquina de la placa: recorte de Ø11 (1.5 mm de holgura radial)
        sol = sol.cut(A.cil((s * (0.0 - P.Y_MOTOR_TR), P.Z_EJE - P.Z_MOTOR_TR, -1.0), Z, 5.5, 5.0))
        for (ox, oy) in pads + motor:       # avellanados en la cara EXTERIOR (z = 3): los tornillos quedan al ras y no tocan los engranes
            sol = sol.cut(A.avellanado((ox, oy, 3.0), (0, 0, -1)))
        return sol
    nom = "R1-04%s_placa_motor_Al" if con_motor else "R1-04%s_placa_apoyo_Al"
    return PiezaCQ(nom % ("D" if lado > 0 else "I"),
                   ("Placa de motor de tracción (der)" if con_motor else "Placa de apoyo espejo (izq)"),
                   "aluminio", b,
                   rol=("Placa de aluminio de 3 mm donde se atornilla el JGA25-130 (2xM3 avellanados a 17 mm, hombro Ø7.4); sostiene 3 pernos pasantes de la chumacera "
                        "y se atornilla a la bandeja con 2xM3 avellanados sobre insertos" if con_motor else
                        "Placa espejo del lado izquierdo: 3 pernos pasantes de la chumacera y 2xM3 avellanados a los tacos de la bandeja"),
                   notas="REV3: contorno convexo que rodea las 3 orejas, el motor (inclinado 30 grados) y los 2 tacos de la bandeja; el eje trasero pasa "
                         "a 10 mm del contorno. Punto mas bajo: z = 19.3 (bandeja a 18).")


def _separador(largo, nombre, cantidad):
    return Pieza("R1-04S_sep_hex_%d" % largo, "Separador hexagonal M3 hembra-hembra de acero, %d mm" % largo, "acero",
                 [Capa(hexagono(5.5), [circ(0, 0, AGUJERO_PASO, 24)], prof=float(largo))], cantidad=cantidad,
                 rol="Distancia fija entre placas metalicas (%s)" % nombre,
                 notas="Hexagono de 5.5 mm entre caras; el agujero de Ø3.2 representa el paso del perno/rosca M3.")


def grupo04():
    return [_placa_motor(True, +1), _placa_motor(False, -1),
            _separador(int(P.SEP_HEX_LARGO), "chumacera-placa", 6), _separador(5, "placa-bandeja", 4),
            _separador(25, "placa inf-sup", 4), _separador(int(P.Z_DECK0 - P.Z_PISO1), "bandeja-cubierta", 4), _separador(int(P.MAST_RADAR), "mastil radar", 2)]


# ============================================================================================
# GRUPO 05 - Direccion: cremallera, piñon, bielas, casquillos
# ============================================================================================
def _perfil_cremallera_xz():
    base = perfil_cremallera(P.MOD_DIR, P.RACK_LARGO, P.RACK_N_DIENTES, P.RACK_BARRA_H)
    zext = P.Z_RACK_EXT - P.Z_PRIM_RACK
    raiz = -1.25 * P.MOD_DIR
    m = P.RACK_LARGO / 2.0
    assert abs(base[2][0] - m) < 1e-9 and abs(base[-1][0] + m) < 1e-9
    return base[:2] + [(m, zext), (22.0, zext), (22.0, raiz)] + base[3:-1] + [(-22.0, raiz), (-22.0, zext), (-m, zext)]


def grupo05():
    rack = _perfil_cremallera_xz()
    ancho = P.Z_RACK1 - P.Z_RACK0
    r_pas = AGUJERO_PASO
    z_fondo = rack[0][1]
    alto_pas = P.Z_RACK_EXT - P.Z_PRIM_RACK - z_fondo
    taladros = [((sx * P.E_RACK, z_fondo - 0.5, ancho / 2.0), (0.0, 1.0, 0.0), r_pas, alto_pas + 1.0) for sx in (-1, 1)]

    def vol_rack():
        return area(rack) * ancho - 2.0 * math.pi * r_pas ** 2 * alto_pas
    cremallera = Pieza("R1-05A_cremallera_m1", "Cremallera m1 de 76 mm (aluminio)", "aluminio",
                       [Capa(rack, [], prof=ancho)], vol_formula=vol_rack, taladros=taladros,
                       rol="Convierte el giro del piñón (acostado, encima) en la carrera ±7.6 mm que mueve las dos bielas",
                       notas="Dientes de flancos rectos, 11 dientes, 20 grados, hacia ARRIBA. Carrera nominal ±7.3 mm (35 grados), máxima ±7.6 mm (40 grados). "
                             "Extremos macizos hasta z = %.0f con pasadores M3 verticales a ±30 mm (tornillo pasante + tuerca). Apoya sobre la guia de PLA "
                             "(R1-10E) y tiene de tope trasero la placa del soporte del motor." % P.Z_RACK_EXT)
    cont, rad = perfil_engrane(P.MOD_DIR, P.PINON_DIR_Z)
    cont = rotar(cont, 180.0 / P.PINON_DIR_Z)

    def b_pinon():
        cara = _extruir(cont, -P.PINON_CARA_H, 0.0)
        cuello = A.cil((0, 0, 0), Z, P.CUELLO_R_MOTOR, P.PINON_CUELLO_H)
        sol = cara.union(cuello)
        sol = sol.cut(A.hueco_D(P.MOT_EJE_D / 2.0, P.MOT_EJE_PLANO_DIST, -P.PINON_CARA_H, P.PINON_CUELLO_H))
        return sol.cut(A.agujero_radial(P.CUELLO_R_MOTOR, P.PINON_CUELLO_H / 2.0, P.MOT_EJE_PLANO_DIST, AGUJERO_ROSCA))
    pinon = PiezaCQ("R1-05B_pinon_direccion_16T", "Piñón de dirección 16T m1 (acero), agujero D + prisionero M3", "acero", b_pinon,
                    rol="Piñón en la punta del eje D Ø4 del JGA25-60 de dirección (motor ACOSTADO); engrana con la cremallera de abajo",
                    notas="REV3 (Santiago: 'no tiene las dimensiones del eje'): agujero D EXACTO (Ø4.1 con plano a 1.55 mm del centro; el eje del motor tiene "
                          "plano a 1.5 mm), cuello Ø9 x 3.5 con prisionero M3x3 radial sobre el plano. Ya no queda 'a presion': el plano D lo arrastra y el "
                          "prisionero lo inmoviliza. Ø primitivo 16 mm: 1 rad = 8 mm de cremallera; 35 grados interiores = 52 grados de giro del piñon.")
    ext = envolvente_convexa(circ(0, 0, 4.0, 24) + circ(P.BIELA_L, 0, 4.0, 24))
    biela = Pieza("R1-05C_biela_acero", "Biela plana de acero (46 mm entre centros)", "acero",
                  [Capa(ext, [circ(0, 0, AGUJERO_PASO, 24), circ(P.BIELA_L, 0, AGUJERO_PASO, 24)], prof=P.Z_BIELA1 - P.Z_BIELA0)],
                  cantidad=2, rol="Une el extremo de la cremallera con el brazo de la mangueta (cinemática de biela rígida)",
                  notas="Tira de acero 8 x 3 mm; articulaciones con tornillo M3 pasante, arandela y tuerca. Las dos bielas son idénticas.")
    cas3 = PiezaCQ("R1-05D_casquillo_pivote_%d" % int(P.CASQ_ABAJO), "Casquillo de pivote Ø8 x %d (acero)" % int(P.CASQ_ABAJO), "acero",
                   lambda: A.cil((0, 0, 0), Z, 4.0, P.CASQ_ABAJO).cut(A.cil((0, 0, -1), Z, 2.1, P.CASQ_ABAJO + 2)), cantidad=2,
                   rol="Cierra el hueco vertical entre la placa inferior y la mangueta (sin juego axial)")
    cas4 = PiezaCQ("R1-05D_casquillo_pivote_%d" % int(P.CASQ_ARRIBA), "Casquillo de pivote Ø8 x %d (acero)" % int(P.CASQ_ARRIBA), "acero",
                   lambda: A.cil((0, 0, 0), Z, 4.0, P.CASQ_ARRIBA).cut(A.cil((0, 0, -1), Z, 2.1, P.CASQ_ARRIBA + 2)), cantidad=2,
                   rol="Cierra el hueco vertical entre la mangueta y la placa superior")
    return [cremallera, pinon, biela, cas3, cas4]


# ============================================================================================
# GRUPO 06 - Mangueta con brazo, pierna y espigon Ø5 integrado (aluminio)
# ============================================================================================
def _mangueta(lado):
    s = 1.0 if lado > 0 else -1.0

    def b():
        cuerpo = rect(-6.5, -10.0, 2.5, 10.0)
        px, py = -P.ARM_R * math.sin(P.ARM_ALFA), -P.ARM_R * math.cos(P.ARM_ALFA)
        brazo = envolvente_convexa(cuerpo + circ(px, py, 5.5, 32))
        h_piv = circ(0, 0, 2.05, 48)
        h_pas = circ(px, py, AGUJERO_PASO, 24)
        if s < 0:
            cuerpo, brazo, h_piv, h_pas = espejo_x(cuerpo), espejo_x(brazo), espejo_x(h_piv), espejo_x(h_pas)
        capa_cuerpo = Capa(cuerpo, [h_piv], prof=P.Z_MANG1 - P.Z_MANG0, inv=True)
        capa_brazo = Capa(brazo, [h_piv, h_pas], prof=P.Z_RACK1 - P.Z_RACK0, inv=True)
        sol = capa_a_solido(capa_cuerpo).union(capa_a_solido(capa_brazo))
        # puente + pierna (aguas afuera del brazo de la placa inferior) + espigon Ø5 de la rueda, todo en una sola pieza
        zt = 0.0
        zb = P.Z_MANG0 - P.Z_MANG1                           # -18
        zl = P.LEG_Z0 - P.Z_MANG1                            # -26
        x_puente0 = 2.5 * s
        x_leg0, x_leg1 = (P.LEG_X0 - P.X_PIV) * s, (P.LEG_X1 - P.X_PIV) * s
        xs = sorted((x_puente0, x_leg0))
        puente = A.caja(min(x_puente0, x_leg0), -P.LEG_HY, zb, max(x_puente0, x_leg0), P.LEG_HY, zt)
        pierna = A.caja(min(x_leg0, x_leg1), -P.LEG_HY, zl, max(x_leg0, x_leg1), P.LEG_HY, zt)
        z_stub = P.Z_EJE - P.Z_MANG1
        largo_stub = (P.EJE_X_FIN - P.X_PIV) - (P.LEG_X1 - P.X_PIV)
        stub = A.cil((x_leg1, 0.0, z_stub), (s, 0, 0), P.STUB_D / 2.0, largo_stub + 0.0)
        return _union([sol, puente, pierna, stub])
    return PiezaCQ("R1-06%s_mangueta_Al" % ("D" if lado > 0 else "I"), "Mangueta con brazo, pierna y espigón Ø5 (%s)" % ("der" if lado > 0 else "izq"),
                   "aluminio", b,
                   rol="Gira sobre el perno M4 de pivote; el brazo (20 mm, 30 grados atrás-adentro) recibe la biela; su pierna baja el espigón Ø5 integrado hasta "
                       "el eje de la rueda (z = 29) por FUERA del brazo de la placa inferior",
                   notas="REV3: la rueda ahora es un rodamiento 6809 que gira libre sobre el espigón Ø5 (con buje de PLA y prisionero). Aluminio 7075 recomendado. "
                         "Cuerpo de 18 mm (z 32..50) = apoyo del pivote; pierna 4 x 11 mm (x 91.5..95.5).")


def grupo06():
    return [_mangueta(+1), _mangueta(-1)]


# ============================================================================================
# GRUPO 07 - Placas de dirección y soporte en L del motor de dirección
# ============================================================================================
def _arco(cx, cy, r, a0, a1, n=16):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


R_PUNTA_BRAZO = 4.0
OREJA_X = 63.0
OREJA_Y = P.L + 17.0


def _contorno_placa_dir(superior):
    xb = 56.0
    y0 = P.L - 10.0
    y1 = P.L + 6.0
    ya, yb = P.L - R_PUNTA_BRAZO, P.L + R_PUNTA_BRAZO
    pts = [(-xb, y0)]
    if not superior:
        pts += [(-20.0, y0), (-20.0, P.Y_TAB_INF0), (20.0, P.Y_TAB_INF0), (20.0, y0)]
    pts += [(xb, y0), (xb, ya), (P.X_PIV, ya)]
    pts += _arco(P.X_PIV, P.L, R_PUNTA_BRAZO, -90.0, 90.0)[1:-1]
    pts += [(P.X_PIV, yb)]
    if superior:
        pts += [(xb, yb), (xb, y1), (15.0, y1), (15.0, P.L + 20.0), (-15.0, P.L + 20.0), (-15.0, y1), (-xb, y1), (-xb, yb)]
    else:
        pts += [(OREJA_X, yb), (OREJA_X, OREJA_Y), (-OREJA_X, OREJA_Y), (-OREJA_X, yb)]      # labio delantero que porta los VL53L0X
    pts += [(-P.X_PIV, yb)]
    pts += _arco(-P.X_PIV, P.L, R_PUNTA_BRAZO, 90.0, 270.0)[1:-1]
    pts += [(-P.X_PIV, ya), (-xb, ya)]
    return pts


def grupo07():
    huecos_base = [circ(s * P.X_PIV, P.L, 2.05, 48) for s in (-1, 1)]
    h_sep = [circ(sx * 48.0, y, AGUJERO_PASO, 24) for sx in (-1, 1) for y in (P.L - 3.5, P.L + 3.0)]
    h_pie = [circ(sx * 10.0, P.Y_PIE_SOPORTE, AGUJERO_PASO, 24) for sx in (-1, 1)]
    yg = 0.5 * (P.GUIA_Y0 + P.GUIA_Y1 - 1.5)
    h_guia = [circ(sx * 12.0, yg, AGUJERO_PASO, 24) for sx in (-1, 1)]
    h_vl53 = [circ(s * P.VL53_X + d * P.VL53_TORN_DX, P.VL53_TORN_Y, AGUJERO_PASO, 24) for s in (-1, 1) for d in (-1, 1)]
    inf = Pieza("R1-07A_placa_dir_inf_Al", "Placa de dirección inferior (aluminio 3 mm)", "aluminio",
                [Capa(_contorno_placa_dir(False), huecos_base + h_sep + h_pie + h_guia + h_vl53, prof=3.0)],
                rol="Aloja el extremo inferior de los pivotes y sirve de base de la capa de dirección; su lengüeta central atrás recibe el soporte del motor y la guía "
                    "de la cremallera; su labio delantero porta los 2 VL53L0X",
                notas="Sobre 4 separadores de 5 mm sobre la bandeja (pernos M3x14 avellanados desde abajo). 2 tornillos del soporte del motor y 2 de la guia de la cremallera "
                      "(desde abajo, cabeza en el hueco de 5 mm).")
    sup_h = huecos_base + h_sep + [circ(x, y, AGUJERO_PASO, 24) for (x, y) in P.MAST_RADAR_XY]

    def b_sup():
        sol = capa_a_solido(Capa(_contorno_placa_dir(True), sup_h, prof=3.0))
        for (cx, cy, _r) in [(sx * 48.0, y, 0) for sx in (-1, 1) for y in (P.L - 3.5, P.L + 3.0)]:
            sol = sol.cut(A.avellanado((cx, cy, 3.0), (0, 0, -1)))
        return sol
    sup = PiezaCQ("R1-07B_placa_dir_sup_Al", "Placa de dirección superior (aluminio 3 mm)", "aluminio", b_sup,
                  rol="Cierra los pivotes por arriba y sostiene el mástil del radar; los tornillos de los 4 separadores de 25 quedan al ras (avellanados)",
                  notas="El motor de dirección va acostado y se sujeta al soporte en L, no a esta placa.")
    yf = P.Y_CARA_MD
    yp = yf + P.PLACA_MD_ESP
    z0, z1 = P.Z_PLACA_INF1, P.Z_MOT_DIR + 13.0
    ancho = 34.0
    perfil = [(P.Y_PIE_SOPORTE - 6.0, z0), (yp, z0), (yp, z1), (yf, z1), (yf, z0 + 3.0), (P.Y_PIE_SOPORTE - 6.0, z0 + 3.0)]
    r3 = AGUJERO_PASO
    e = P.PLACA_MD_ESP

    def b_sop():
        sol = _extruir(perfil, 0.0, ancho)
        sol = sol.cut(A.cil((yf - 1.0, P.Z_MOT_DIR, ancho / 2.0), (1, 0, 0), 3.7, e + 2.0))
        for dz in (-P.MOT_M3_SEP / 2.0, P.MOT_M3_SEP / 2.0):
            sol = sol.cut(A.cil((yf - 1.0, P.Z_MOT_DIR + dz, ancho / 2.0), (1, 0, 0), r3, e + 2.0))
            sol = sol.cut(A.avellanado((yp, P.Z_MOT_DIR + dz, ancho / 2.0), (-1, 0, 0)))
        for dx in (-10.0, 10.0):
            sol = sol.cut(A.cil((P.Y_PIE_SOPORTE, z0 - 1.0, ancho / 2.0 + dx), (0, 1, 0), r3, 5.0))
        return sol
    soporte = PiezaCQ("R1-07C_soporte_motor_dir_Al", "Soporte en L del motor de dirección (aluminio 3 mm)", "aluminio", b_sop,
                      rol="Sostiene el JGA25-60 de dirección ACOSTADO (cara del reductor contra la pata vertical, 2xM3 avellanados a 17 mm, hombro Ø7.4) "
                          "y hace de tope trasero de la cremallera",
                      notas="Se atornilla a la lengüeta de la placa inferior con 2xM3x10 + arandela + tuerca. Se complementa con 2 abrazaderas de acero sobre cunas "
                            "de la bandeja (R1-10F) que envuelven el cuerpo del motor.")
    return [inf, sup, soporte]


# ============================================================================================
# GRUPO 08 - Bandeja base con cunas y tacos, y cubierta intermedia (PLA)
# ============================================================================================
def _contorno_bandeja():
    der = [(P.HW_TRAS, P.Y_ATRAS), (P.HW_TRAS, P.Y_MEDIO_0), (P.HW_MEDIO, P.Y_MEDIO_0 + 10.0), (P.HW_MEDIO, P.Y_MEDIO_1),
           (P.HW_DEL, P.Y_MEDIO_1 + 13.0), (P.HW_DEL, P.Y_ADELANTE)]
    izq = [(-x, y) for (x, y) in reversed(der)]
    return der + izq


# posiciones de los tornillos avellanados que entran por DEBAJO de la bandeja (x, y)
CLIPS = [(sx * 30.0, y) for sx in (-1, 1) for y in (135.0, 165.0)]
PUENTE_X = 73.75
DECK_SEP_Y = (-9.0, 42.0)
TORN_BANDEJA = ([(sx * 56.0, y) for sx in (-1, 1) for y in DECK_SEP_Y]                       # separadores de 43 de la cubierta
                + [(sx * 48.0, y) for sx in (-1, 1) for y in (P.L - 3.5, P.L + 3.0)]          # separadores de 5 de la placa inferior
                + [(sx * PUENTE_X, y) for sx in (-1, 1) for y in P.PUENTE_Y]                  # patas de los puentes de baterias
                + CLIPS)                                                                       # clips de cable


def _cuna_traccion(xc):
    """Cuna de PLA del motor de traccion (eje a lo largo de X): bloque de espesor CUNA_ESP con 'oreja' sobre el eje trasero y ranura Ø25.2."""
    ym, zm = P.Y_MOTOR_TR, P.Z_MOTOR_TR
    y_f = ym + 22.0
    perfil = [(5.0, P.Z_PISO1), (y_f, P.Z_PISO1), (y_f, zm), (0.3, zm), (0.3, 35.0), (5.0, 35.0)]     # (y, z); la oreja pasa a 2 mm sobre el eje trasero
    sol = A.poligono_extruido(perfil, "YZ", xc - P.CUNA_ESP / 2.0, xc + P.CUNA_ESP / 2.0)
    sol = sol.cut(A.cil((xc - P.CUNA_ESP, ym, zm), (1, 0, 0), P.STRAP_RI, 2 * P.CUNA_ESP))
    for y in (ym - P.STRAP_TORN, ym + P.STRAP_TORN):
        sol = sol.cut(A.cil((xc, y, zm + 0.5), (0, 0, -1), 2.3, 7.5))               # inserto M3 (Ø4.6)
    return sol


def _cuna_direccion(yc):
    """Cuna de PLA del motor de direccion (eje a lo largo de Y, centro x = 0, z = Z_MOT_DIR)."""
    zm = P.Z_MOT_DIR
    sol = A.caja(-22.0, yc - P.CUNA_ESP / 2.0, P.Z_PISO1, 22.0, yc + P.CUNA_ESP / 2.0, zm)
    sol = sol.cut(A.cil((0, yc - P.CUNA_ESP, zm), (0, 1, 0), P.STRAP_RI, 2 * P.CUNA_ESP))
    for x in (-P.STRAP_TORN, P.STRAP_TORN):
        sol = sol.cut(A.cil((x, yc, zm + 0.5), (0, 0, -1), 2.3, 7.5))
    return sol


def grupo08():
    out = _contorno_bandeja()
    sep_deck = [(sx * 56.0, y) for sx in (-1, 1) for y in DECK_SEP_Y]

    def b_bandeja():
        huecos = [circ(x, y, AGUJERO_PASO, 24) for (x, y) in TORN_BANDEJA]
        huecos += [rrect(-40.0, -8.0, -12.0, 8.0, 3.0, 6)]
        base = capa_a_solido(Capa(out, huecos, prof=P.Z_PISO1 - P.Z_PISO0)).translate((0, 0, P.Z_PISO0))
        h = P.Z_COSTILLA1 - P.Z_PISO0
        # costillas perimetrales (2 mm). El eje trasero (y = 0, z 25..33) pasa por una ventana: no hay costilla lateral en y -6..44.
        ribs = [rect(P.HW_TRAS - 2, P.Y_ATRAS + 2, P.HW_TRAS, -6.0), rect(-P.HW_TRAS, P.Y_ATRAS + 2, -P.HW_TRAS + 2, -6.0),
                rect(-P.HW_TRAS, P.Y_ATRAS, P.HW_TRAS, P.Y_ATRAS + 2),
                rect(P.HW_MEDIO - 2, 52.0, P.HW_MEDIO, P.Y_MEDIO_1 - 2.0), rect(-P.HW_MEDIO, 52.0, -P.HW_MEDIO + 2, P.Y_MEDIO_1 - 2.0),
                rect(P.HW_DEL - 2, P.Y_MEDIO_1 + 16.0, P.HW_DEL, P.L - 8.0), rect(-P.HW_DEL, P.Y_MEDIO_1 + 16.0, -P.HW_DEL + 2, P.L - 8.0),
                rect(P.HW_DEL - 2, P.L + 8.0, P.HW_DEL, P.Y_ADELANTE - 2), rect(-P.HW_DEL, P.L + 8.0, -P.HW_DEL + 2, P.Y_ADELANTE - 2),
                rect(-P.HW_DEL, P.Y_ADELANTE - 2, P.HW_DEL, P.Y_ADELANTE)]
        sol = base.union(_union([_extruir(r, P.Z_PISO0, P.Z_PISO0 + h) for r in ribs]))
        # tacos con inserto horizontal donde se atornillan las placas laterales del tren trasero
        for sx in (-1, 1):
            for py in P.PAD_Y:
                x0, x1 = (P.PAD_X0, P.X_PLACA_MOTOR0) if sx > 0 else (-P.X_PLACA_MOTOR0, -P.PAD_X0)
                sol = sol.union(A.caja(x0, py - P.PAD_H / 2.0, P.PAD_Z0, x1, py + P.PAD_H / 2.0, P.PAD_Z1))
                xi = P.X_PLACA_MOTOR0 * sx
                sol = sol.cut(A.cil((xi + 0.5 * sx, py, P.PAD_Z), (-sx, 0, 0), 2.3, 8.0))
        # cunas de los motores
        for xc in P.CUNA_TR_X:
            sol = sol.union(_cuna_traccion(xc))
        for yc in P.CUNA_DIR_Y:
            sol = sol.union(_cuna_direccion(yc))
        # avellanados por debajo
        for (x, y) in TORN_BANDEJA:
            sol = sol.cut(A.avellanado((x, y, P.Z_PISO0), (0, 0, 1)))
        return sol
    bandeja = PiezaCQ("R1-08A_bandeja_base_PLA", "Bandeja base (PLA rojo, 3 mm + costillas + cunas + tacos)", "PLA", b_bandeja,
                      rol="Nivel 1: portador de baterias, cunas de los 2 motores y capa de direccion; forma de 'botella'",
                      notas="REV3: 18 mm sobre el piso (antes 12). Cunas integradas (4) con ranura Ø25.2 e insertos M3 para las abrazaderas de acero; 4 tacos con inserto M3 "
                            "horizontal donde se atornillan las placas del tren trasero; avellanados por debajo para que no haya cabezas bajo el chasis; "
                            "ventana en la costilla trasera para el eje. Insertos termicos M3 de laton en todos los agujeros Ø4.6.")
    yb = 0.0

    def b_deck():
        deck_out = rrect(-60.0, -14.0, 60.0, 108.0, 6.0)
        deck_h = [circ(x, y, AGUJERO_PASO, 24) for (x, y) in sep_deck] + [rrect(-20.0, 96.0, 20.0, 104.0, 3.0, 6)]
        sol = capa_a_solido(Capa(deck_out, deck_h, prof=P.Z_DECK1 - P.Z_DECK0))
        for (x, y) in sep_deck:
            sol = sol.cut(A.avellanado((x, y, P.Z_DECK1 - P.Z_DECK0), (0, 0, -1)))
        return sol
    deck = PiezaCQ("R1-08B_deck_computo_PLA", "Deck de cómputo intermedio (PLA blanco 2.4 mm)", "PLA", b_deck,
                   rol="Nivel 2: PCB 114x100, L298N (ventilado), Tang Nano 9K y HC-06, sobre 4 separadores de 43 mm",
                   notas="Tornillos de los separadores avellanados al ras para que la PCB apoye plana.")
    return [bandeja, deck]


# ============================================================================================
# GRUPO 09 - Envolventes: motores (cuerpo + eje D por separado), rodamientos-rueda, baterias, electronica, sensores
# ============================================================================================
def _perfil_motor_cuerpo():
    """Cuerpo del motor SIN el eje (el eje D es una pieza aparte para que gire con el piñon). x = 0 en la punta del eje; el cuerpo empieza en el hombro."""
    r_ho, r_cu, r_tr = P.MOT_HOMBRO_D / 2.0, P.MOT_R, 3.25
    x1 = P.MOT_EJE_LIBRE
    x2 = P.MOT_EJE_SALE
    x3 = x2 + P.MOT_L_REDUCTOR + P.MOT_CAJA_30_8
    x4 = x3 + P.MOT_TRAS
    return [(x1, 0.0), (x1, r_ho), (x2, r_ho), (x2, r_cu), (x3, r_cu), (x3, r_tr), (x4, r_tr), (x4, 0.0)], x4


def _motor(id_, nombre, rol, notas):
    def b():
        perfil, _ = _perfil_motor_cuerpo()
        sol = cq.Workplane("XY").polyline(perfil).close().revolve(360.0, (0, 0, 0), (1, 0, 0))
        for dz in (-P.MOT_M3_SEP / 2.0, P.MOT_M3_SEP / 2.0):
            sol = sol.cut(A.cil((P.MOT_EJE_SALE - 0.5, 0.0, dz), (1, 0, 0), AGUJERO_ROSCA, 5.5))     # 2 x M3 roscados, 5 mm de profundidad
        return sol
    return PiezaCQ(id_, nombre, "envolvente", b, comprada=True, masa_fija_g=P.M_MOTOR_G - 2.0, rol=rol, notas=notas)


def _eje_motor():
    return PiezaCQ("R1-09N_eje_salida_motor_D4", "Eje de salida Ø4 con plano D (9 mm libres)", "acero",
                   lambda: A.eje_D(P.MOT_EJE_D / 2.0, P.MOT_EJE_PLANO_DIST, P.MOT_EJE_LIBRE), cantidad=2, comprada=True, masa_fija_g=1.0,
                   rol="Eje de salida del motor JGA25 (Ø4, plano D a 1.5 mm del centro: 3.5 mm de lado a lado [RV plano del vendedor]); pieza aparte para animar su giro",
                   notas="Eje nominal Ø4 x 9 mm visibles (11.5 de la cara a la punta menos 2.5 del hombro Ø7). Largo del plano D [D]: se asume todo el tramo visible.")


def _rodamiento_rueda():
    return Pieza("R1-09C_rodamiento_6809_rueda", "Rodamiento 6809-2RS (45x58x7) = RUEDA", "comprada",
                 [Capa(circ(0, 0, P.ROD_RUEDA_D_EXT / 2.0, 144), [circ(0, 0, P.ROD_RUEDA_D_INT / 2.0, 96)], prof=P.ROD_RUEDA_B)],
                 cantidad=4, comprada=True, masa_fija_g=P.M_RUEDA_G,
                 rol="La rueda: el aro EXTERIOR toca el piso. Ø58 (antes Ø64). Trasero: bloqueado entre las 2 placas del buje (gira solidario con el eje). "
                     "Delantero: el aro interior queda fijo en el espigon y el exterior rueda libre.",
                 notas="[S] 6809-2RS: serie 68 (delgada), comun y barata; masa ~36 g. Alternativas: 6006-2RS (30x55x13, ~120 g) mas ancha pero 3x mas pesada; 6206 (30x62x16). "
                       "RIESGO: acero sobre piso liso agarra poco -> evaluar un O-ring/banda de TPU sobre el aro exterior (no se modela). MEDIR con calibrador.")


def _llanta_caucho():
    def b():
        w = cq.Workplane("XY").circle(P.LLANTA_D_EXT / 2.0).circle(P.LLANTA_D_INT / 2.0).extrude(P.LLANTA_ANCHO)
        try:
            r_ext = P.LLANTA_D_EXT / 2.0
            w = w.edges(cq.selectors.BoxSelector((-r_ext - 1, -r_ext - 1, -1), (r_ext + 1, r_ext + 1, P.LLANTA_ANCHO + 1))).edges(
                cq.selectors.RadiusNthSelector(1, directionMax=True)).fillet(1.2)   # bordes exteriores redondeados
        except Exception:
            pass
        return w
    return PiezaCQ("R1-09R_llanta_caucho", "Llanta de caucho Ø64 x 7 (sobre el rodamiento 6809)", "caucho", b, cantidad=4, comprada=True,
                   masa_fija_g=4.5,
                   rol="Banda de caucho que el usuario monta sobre el aro exterior del 6809 para que la rueda agarre el piso. Ø interior 58 (a ras del aro), Ø exterior 64, ancho 7",
                   notas="[D] espesor 3 mm y ancho 7 mm: asumidos, MEDIR el caucho real (O-ring/neopreno/TPU). [S] masa ~4.5 g (densidad 1.1 g/cm3). "
                         "Con la llanta el eje queda a 32 mm del piso (antes 29): la altura libre al piso sube 3 mm. Sin tacos ni dibujo de banda en el modelo.")


def _caja(id, nombre, dims, notas, masa=None, rol="", cantidad=1, taladros=None):
    area_c = dims[0] * dims[1]
    n_tal = len(taladros or [])
    vol = lambda: area_c * dims[2] - n_tal * math.pi * AGUJERO_PASO ** 2 * dims[2]
    return Pieza(id, nombre, "envolvente", [Capa(rect(-dims[0] / 2.0, -dims[1] / 2.0, dims[0] / 2.0, dims[1] / 2.0), [], prof=dims[2])],
                 cantidad=cantidad, comprada=True, masa_fija_g=masa, notas=notas, rol=rol, taladros=taladros, vol_formula=vol)


def _servo_sg90():
    """Servo SG90 del radar [S]. Local: eje de salida en x = y = 0, z = 0 en la base del cuerpo, cuerpo a lo largo de x."""
    def b():
        cx = P.SG90_CX
        cuerpo = A.caja(cx - P.SG90_L / 2.0, -P.SG90_W / 2.0, 0.0, cx + P.SG90_L / 2.0, P.SG90_W / 2.0, P.SG90_H)
        orejas = A.caja(cx - P.SG90_OREJA_L / 2.0, -P.SG90_W / 2.0, P.SG90_OREJA_Z, cx + P.SG90_OREJA_L / 2.0, P.SG90_W / 2.0,
                        P.SG90_OREJA_Z + P.SG90_OREJA_E)
        tapa = A.cil((0, 0, P.SG90_H), Z, P.SG90_W / 2.0, P.SG90_TAPA_H)
        tapa2 = A.cil((cx - 2.0, 0, P.SG90_H), Z, 3.0, 1.5)                       # segundo resalte de la tapa (tipico del SG90)
        estriado = A.cil((0, 0, P.SG90_H + P.SG90_TAPA_H), Z, 2.4, P.SG90_EJE_H)
        sol = _union([cuerpo, orejas, tapa, tapa2, estriado])
        for sx in (-1, 1):
            xa = cx + sx * P.SG90_AGUJ_SEP / 2.0
            sol = sol.cut(A.cil((xa, 0, P.SG90_OREJA_Z - 1), Z, P.SG90_AGUJ_D / 2.0, P.SG90_OREJA_E + 2))
            # ranura abierta hacia el extremo de la oreja, como en el servo real
            x0, x1 = sorted((xa, cx + sx * (P.SG90_OREJA_L / 2.0 + 1)))
            sol = sol.cut(A.caja(x0, -0.5, P.SG90_OREJA_Z - 1, x1, 0.5, P.SG90_OREJA_Z + P.SG90_OREJA_E + 1))
        return sol
    return PiezaCQ("R1-09L_servo_radar", "Servo SG90 del radar (envolvente detallada)", "envolvente", b, comprada=True, masa_fija_g=9.0,
                   rol="Gira el HC-SR04 de lado a lado (barrido del radar). Va metido en la ventana de su placa de PLA, apoyado por las orejas y fijado con "
                       "sus 2 tornillos autorroscantes M2",
                   notas="Medidas SG90 [S]: cuerpo 22.2 x 11.8 x 22.7, orejas de 32.2, alto total ~30-31, masa 9 g. MEDIR el servo real. "
                         "El uso del servo queda PENDIENTE DE CONFIRMACION POR ESCRITO del profesor.")


def _vl53():
    """Modulo VL53L0X (tipo GY-530) [S]: PCB 25 x 12.2 x 1.6 [huella RV], bloque del sensor al frente y tira de 6 pines macho hacia ATRAS
    en el borde inferior (por ahi salen los cables). Local: PCB en z 0..1.6 (z = 0 = cara trasera), sensor hacia +z, pines hacia -z."""
    def b():
        bx, by = P.VL53[0] / 2.0, P.VL53[1] / 2.0
        pcb = A.caja(-bx, -by, 0.0, bx, by, P.VL53_PCB_E)
        sensor = A.caja(-5.0, -3.0, P.VL53_PCB_E, 5.0, 3.0, P.VL53_PCB_E + 2.0)               # chip + regulador (zona central)
        tira = A.caja(-7.6, -by + 0.5, -2.5, 7.6, -by + 3.0, 0.0)                              # plastico de la tira de pines (6 x 2.54)
        pines = A.caja(-7.3, -by + 1.45, -8.5, 7.3, -by + 2.05, -2.5)                           # pines (dibujados como una lamina)
        sol = _union([pcb, sensor, tira, pines])
        for sx in (-1, 1):
            sol = sol.cut(A.cil((sx * 10.0, by - 2.5, -1), Z, 1.1, P.VL53_PCB_E + 2))             # agujeros tipicos del modulo [S] (no se usan)
        return sol
    return PiezaCQ("R1-09K_VL53L0X", "VL53L0X (GY-530) vertical, mirando al frente", "envolvente", b, comprada=True, masa_fija_g=2.0, cantidad=2,
                   rol="Nivel 3 (sensores): 2 sensores de distancia frontales, de pie y mirando a +Y, en su soporte de PLA sobre el labio de la placa inferior",
                   notas="Huella 25 x 12.2 [RV]; espesores, posicion de la tira de pines y agujeros [S]: MEDIR el modulo. El soporte lo sujeta por los bordes "
                         "(ranuras), asi que no depende del patron de agujeros [D].")


def grupo09():
    tr = _motor("R1-09A_env_JGA25-130", "Envolvente motor JGA25-130 (tracción)",
                "Bloque de volumen del motor de tracción (Ø25, hombro Ø7, 2xM3 roscados a 17 mm)",
                "L del reductor = %.1f mm [I] (plano de Seeed: L depende de la relacion): MEDIR. Va inclinado 30 grados por encima de la linea eje-frente; "
                "lo sostienen la placa (2xM3) y 2 abrazaderas de acero sobre cunas. Masa 100 g [S, ficha 90-110 g]: pesar." % P.MOT_L_REDUCTOR)
    di = _motor("R1-09B_env_JGA25-60", "Envolvente motor JGA25-60 (dirección)",
                "Bloque de volumen del motor de dirección (misma familia, Ø25, hombro Ø7)",
                "Mismas dimensiones que el de tracción [S]; el de 60 rpm puede ser aun mas largo. Acostado: lo sostienen el soporte en L (2xM3) y 2 abrazaderas de acero. Masa 100 g [S].")
    cajas = [
        _caja("R1-09E_bateria_samsung", "Batería Samsung 140x70", P.BAT_SAMSUNG, "Huella [RV]; espesor 15 mm [S]: MEDIR. Masa: 34 o 60 g [D] (parecen bajas): PESAR.", rol="Nivel 1, atravesada en X, sobre el piso"),
        _caja("R1-09F_caja_azul", "Caja de celdas azules 92x58", P.BAT_AZUL, "Huella [RV]; espesor 20 mm [S]: MEDIR. Masa [D]: PESAR.", rol="Nivel 1, apilada sobre la Samsung; la retienen 2 puentes de PLA"),
        _caja("R1-09G_L298N", "Módulo L298N 43x43x27", P.L298N, "Dimensiones dadas por Patricia [RV]; masa [D]; agujeros de montaje [D].", rol="Nivel 2, ventilado, con el disipador libre"),
        _caja("R1-09H_Tang_Nano_9K", "Tang Nano 9K 70x26x10", P.TANG, "Dimensiones dadas por Patricia [RV]; masa [D].", rol="Nivel 2"),
        _caja("R1-09I_PCB_114x100", "PCB del proyecto 114x100x1.6", P.PCB, "Medida del informe v2 [RV]; masa con componentes [D].", rol="Nivel 2, 114 mm a lo ancho"),
        _caja("R1-09J_HC06_acostado", "HC-06 acostado 37x16x6", P.HC06, "[S] dimensiones del módulo: MEDIR.", rol="Nivel 2, vertical a la izquierda de la PCB"),
        _caja("R1-09M_HC-SR04", "HC-SR04 45x20x13.5", P.SR04,
              "Plano [RV]: placa 45x20x1.5 + capsulas de 12. PARTE BASE (Santiago: permitido). ECHO a 5 V: requiere nivelacion a 3.3 V.", rol="Nivel 3: punto mas alto, campo libre al frente"),
    ]
    return [tr, di, _eje_motor(), _rodamiento_rueda(), _llanta_caucho(), _servo_sg90(), _vl53()] + cajas


# ============================================================================================
# GRUPO 10 - Ruedas (bujes), abrazaderas de motor, guia de cremallera, puentes de bateria, clips, buzzer y LEDs
# ============================================================================================
def _hub_A(trasero):
    R = P.HUB_R_TRAS if trasero else P.HUB_R_DEL
    r_eje = 4.6 if trasero else 2.7

    def b():
        placa = A.cil((0, 0, 0), Z, R, P.HUB_E)
        anillo = A.cil((0, 0, P.HUB_E), Z, P.HUB_ANILLO_RE, P.HUB_ANILLO_L).cut(A.cil((0, 0, P.HUB_E - 1), Z, P.HUB_ANILLO_RI, P.HUB_ANILLO_L + 2))
        sol = placa.union(anillo).cut(A.cil((0, 0, -1), Z, r_eje, P.HUB_E + 2))
        zt = P.HUB_E + P.HUB_ANILLO_L
        for ang in P.HUB_TORN_ANG:
            x, y = P.HUB_TORN_R * math.cos(math.radians(ang)), P.HUB_TORN_R * math.sin(math.radians(ang))
            sol = sol.cut(A.cil((x, y, zt + 0.5), (0, 0, -1), AGUJERO_ROSCA, 6.5))
        return sol
    if trasero:
        return PiezaCQ("R1-10A_buje_interior_trasero_Al", "Buje interior de rueda trasera (aluminio): placa Ø56 + anillo Ø44.9", "aluminio", b, cantidad=2,
                       rol="Entra en el agujero del rodamiento 6809 (anillo Ø44.9 x 6.9) y aprieta su cara interior contra la placa exterior con 3xM3x8 roscados en el anillo",
                       notas="El rodamiento queda bloqueado (aros interior y exterior apretados entre las 2 placas de Ø56): gira como una rueda solida. "
                             "Agujero Ø9.2 de paso para el eje (no toca el eje). Material propuesto: aluminio 6061.")
    return PiezaCQ("R1-10C_buje_interior_delantero_PLA", "Buje interior de rueda delantera (PLA negro): placa Ø50 + anillo Ø44.9", "PLA", b, cantidad=2,
                   rol="Fija el aro INTERIOR del rodamiento 6809 delantero; el aro exterior queda libre (la placa es de Ø50, menor que el aro exterior)",
                   notas="Impresion 3D, negro, 100 % de relleno en el anillo.")


def _hub_B(trasero):
    R = P.HUB_R_TRAS if trasero else P.HUB_R_DEL
    br = P.BOSS_R_TRAS if trasero else P.BOSS_R_DEL

    def b():
        placa = A.cil((0, 0, 0), Z, R, P.HUB_E)
        boss = A.cil((0, 0, P.HUB_E), Z, br, P.BOSS_L)
        sol = placa.union(boss)
        if trasero:
            sol = sol.cut(A.hueco_D(P.EJE_D / 2.0, P.EJE_PLANO_DIST, 0.0, P.HUB_E + P.BOSS_L))
            sol = sol.cut(A.agujero_radial(br, P.HUB_E + P.BOSS_L / 2.0, P.EJE_PLANO_DIST, AGUJERO_ROSCA))
        else:
            sol = sol.cut(A.cil((0, 0, -1), Z, P.STUB_D / 2.0 + 0.05, P.HUB_E + P.BOSS_L + 2))
            sol = sol.cut(A.agujero_radial(br, P.HUB_E + P.BOSS_L / 2.0, P.STUB_D / 2.0, AGUJERO_ROSCA))
        for ang in P.HUB_TORN_ANG:
            x, y = P.HUB_TORN_R * math.cos(math.radians(ang)), P.HUB_TORN_R * math.sin(math.radians(ang))
            sol = sol.cut(A.cil((x, y, -1), Z, AGUJERO_PASO, P.HUB_E + 2))
        return sol
    if trasero:
        return PiezaCQ("R1-10B_buje_exterior_trasero_Al", "Buje exterior de rueda trasera (aluminio): placa Ø56 + cubo Ø16.4 con agujero D y prisionero", "aluminio", b, cantidad=2,
                       rol="Acopla el eje trasero Ø8 (agujero D exacto) con la rueda: el prisionero M3x5 apoya en el plano D; la placa aprieta el rodamiento",
                       notas="Cubo de 8 mm. Torque: eje -> plano D + prisionero -> buje -> 3xM3 -> anillo y placa -> friccion en ambos aros del rodamiento.")
    return PiezaCQ("R1-10D_buje_exterior_delantero_PLA", "Buje exterior de rueda delantera (PLA negro): placa Ø50 + cubo Ø11 con prisionero", "PLA", b, cantidad=2,
                   rol="Fija el buje al espigon Ø5 de la mangueta con un prisionero M3x3; aprieta el aro interior del rodamiento",
                   notas="Impresion 3D, negro. El espigon es redondo: el prisionero hace un hoyuelo; si se quiere, hacer un plano en el espigon.")


def _guia_cremallera():
    z0 = P.Z_PLACA_INF1
    zt = P.Z_RACK_FONDO - 0.3
    zl = z0 + 11.0
    y0, y1 = P.GUIA_Y0, P.GUIA_Y1
    yg = 0.5 * (y0 + y1 - 1.5)

    def b():
        perfil = [(y0, z0), (y1, z0), (y1, zl), (y1 - 1.5, zl), (y1 - 1.5, zt), (y0, zt)]
        sol = A.poligono_extruido(perfil, "YZ", -P.GUIA_X, P.GUIA_X)
        for sx in (-1, 1):
            # bolsillo hexagonal desde abajo para una tuerca M3 (AF 5.5 + 0.3) y agujero Ø3.2 hasta casi la cara superior
            sol = sol.cut(A.hexagono_prisma(5.8, (sx * 12.0, yg, z0 - 0.1), Z, 2.8))
            sol = sol.cut(A.cil((sx * 12.0, yg, z0 - 0.5), Z, AGUJERO_PASO, zt - z0 - 0.45 + 0.5))
        return sol
    return PiezaCQ("R1-10E_guia_cremallera_PLA", "Guía de la cremallera (PLA verde)", "PLA", b,
                   rol="Apoya la cremallera por debajo en la zona del piñon (0.3 mm de holgura) y la limita por delante con un labio; atras la limita la placa del soporte del motor",
                   notas="Se atornilla a la lengüeta de la placa inferior con 2xM3x6 desde abajo hacia 2 tuercas M3 atrapadas en bolsillos hexagonales de la guia (solo hay 4.5 mm de altura util). Resuelve el pendiente 'guia delantera NO modelada'.")


def _abrazadera():
    def b():
        ri, t, w = P.STRAP_RI, P.STRAP_T, P.STRAP_ANCHO
        anillo = A.cil((0, 0, 0), Z, ri + t, w).cut(A.cil((0, 0, -1), Z, ri, w + 2))
        mitad = anillo.intersect(A.caja(-ri - t - 1, 0, -1, ri + t + 1, ri + t + 1, w + 1))
        sol = mitad
        for sx in (-1, 1):
            x0, x1 = sorted((sx * ri, sx * (P.STRAP_TORN + 4.5)))
            sol = sol.union(A.caja(x0, 0, 0, x1, t, w))
            sol = sol.cut(A.cil((sx * P.STRAP_TORN, -1.0, w / 2.0), (0, 1, 0), AGUJERO_PASO, t + 2))
        # acabado de pieza doblada: radio de doblez de 1 mm en la union oreja-arco y puntas de las orejas redondeadas (R 2)
        try:
            sol = sol.edges("|Z").edges(cq.selectors.BoxSelector((ri + t - 0.2, t - 0.2, -1), (ri + t + 0.2, t + 0.2, w + 1))).fillet(1.0)
            sol = sol.edges("|Z").edges(cq.selectors.BoxSelector((-ri - t - 0.2, t - 0.2, -1), (-ri - t + 0.2, t + 0.2, w + 1))).fillet(1.0)
        except Exception:
            pass
        try:
            xe = P.STRAP_TORN + 4.5
            sol = sol.edges("|Y").edges(cq.selectors.BoxSelector((xe - 0.1, -1, -0.1), (xe + 0.1, t + 1, w + 0.1))).fillet(2.0)
            sol = sol.edges("|Y").edges(cq.selectors.BoxSelector((-xe - 0.1, -1, -0.1), (-xe + 0.1, t + 1, w + 0.1))).fillet(2.0)
        except Exception:
            pass
        return sol
    return PiezaCQ("R1-10F_abrazadera_motor_acero", "Abrazadera de acero para motor Ø25 (tira de 1.5 x 8 mm)", "acero", b, cantidad=4,
                   rol="Envuelve la mitad superior del cuerpo del motor (Ø25.2) y se atornilla con 2xM3x8 a la cuna de PLA, que envuelve la mitad inferior: el motor no puede "
                       "desplazarse ni girar",
                   notas="Requisito del encargo: abrazaderas de acero. 2 por motor (4 en total). Acero inoxidable 1.5 mm, conformado en U con 2 orejas de fijacion.")


def _puente_baterias():
    z0 = P.Z_PISO1
    zb0 = P.Z_AZUL0 + P.BAT_AZUL[2]
    zb1 = zb0 + 3.0

    def b():
        perfil = [(-77.0, z0), (-70.5, z0), (-70.5, zb0), (70.5, zb0), (70.5, z0), (77.0, z0), (77.0, zb1), (-77.0, zb1)]
        sol = A.poligono_extruido(perfil, "XZ", -P.PUENTE_ANCHO / 2.0, P.PUENTE_ANCHO / 2.0)
        for sx in (-1, 1):
            sol = sol.cut(A.cil((sx * P.PUENTE_X if False else sx * 73.75, 0.0, z0 - 0.5), Z, 2.3, 7.0))
        return sol
    return PiezaCQ("R1-10G_puente_baterias_PLA", "Puente retenedor de baterías (PLA verde)", "PLA", b, cantidad=2,
                   rol="Mantiene la caja azul (y con ella la Samsung) contra la bandeja sin cinta ni bridas: viga de 3 mm sobre la caja y 2 patas laterales atornilladas a la bandeja",
                   notas="Patas con inserto M3 (tornillo avellanado desde abajo). Holgura 0.5 mm a la Samsung.")


def _clip():
    def b():
        sol = A.caja(-6.0, -4.0, 0.0, 6.0, 4.0, 7.0)
        sol = sol.cut(A.cil((0, -5.0, 5.5), (0, 1, 0), 2.5, 10.0))
        return sol.cut(A.cil((0, 0, -0.5), Z, 2.3, 6.5))
    return PiezaCQ("R1-10H_clip_cable_PLA", "Clip de cable (PLA negro)", "PLA", b, cantidad=4,
                   rol="Guia de cables sobre la bandeja (sin bridas ni cinta): canal Ø5 abierto por arriba; se atornilla desde abajo con M3x8 avellanado en inserto",
                   notas="Canal para cable de hasta Ø4.5 mm.")


def _buzzer():
    return PiezaCQ("R1-10J_buzzer_12mm", "Buzzer activo Ø12 x 9.5", "envolvente", lambda: A.cil((0, 0, 0), Z, P.BUZZER[0] / 2.0, P.BUZZER[1]), comprada=True, masa_fija_g=2.0,
                   rol="Señal sonora, sobre la PCB (esquina derecha trasera)", notas="[S] dimensiones tipicas: MEDIR; masa [S].")


def _led(id_, nombre):
    return PiezaCQ(id_, nombre, "envolvente", lambda: A.cil((0, 0, 0), Z, P.LED_5MM[0] / 2.0, P.LED_5MM[1]), comprada=True, masa_fija_g=0.4,
                   rol="Indicador sobre la PCB", notas="[S] LED 5 mm: MEDIR.")


def _soporte_servo():
    """Placa de PLA (4 mm) con ventana para el cuerpo del SG90; las orejas apoyan encima y se atornillan con los M2 del servo."""
    y0 = P.Y_RADAR
    def b():
        xs = [x for (x, _y) in P.MAST_RADAR_XY]
        ym = P.MAST_RADAR_XY[0][1]
        perfil = rrect(-25.0, ym - 5.0, 25.0, y0 + 8.0, 3.0)
        cx = P.SG90_CX
        ventana = rect(cx - P.SG90_L / 2.0 - 0.2, y0 - P.SG90_W / 2.0 - 0.2, cx + P.SG90_L / 2.0 + 0.2, y0 + P.SG90_W / 2.0 + 0.2)
        huecos = [ventana] + [circ(x, ym, AGUJERO_PASO, 24) for x in xs]
        huecos += [circ(cx + sx * P.SG90_AGUJ_SEP / 2.0, y0, 1.0, 16) for sx in (-1, 1)]     # piloto del autorroscante M2 (dibujado a Ø2 nominal)
        sol = capa_a_solido(Capa(perfil, huecos, prof=P.PLACA_SERVO_E))
        for x in xs:
            sol = sol.cut(A.avellanado((x, ym, P.PLACA_SERVO_E), (0, 0, -1)))
        return sol.translate((0, 0, P.Z_PLACA_SERVO0))
    return PiezaCQ("R1-10M_soporte_servo_PLA", "Placa soporte del servo del radar (PLA negro, 4 mm)", "PLA", b,
                   rol="Sostiene el SG90: el cuerpo entra en la ventana y las orejas apoyan arriba (2 autorroscantes M2x8). Va sobre 2 mastiles de 13 mm "
                       "(M3x8 avellanados arriba, M3x6 por debajo de la placa superior)",
                   notas="Coordenadas ABSOLUTAS (se coloca en 0,0,0). El cuerpo del servo queda 1.1 mm sobre la placa superior de direccion.")


def _bocina():
    """Bocina doble del SG90 [S] (la que trae el servo): cubo Ø7 x 4 con brazo de 32 mm en la cara de arriba."""
    def b():
        hub = A.cil((0, 0, 0), Z, 3.5, P.BOCINA_HUB_H)
        brazo = capa_a_solido(Capa(envolvente_convexa(circ(-P.BOCINA_L / 2.0 + 2.0, 0, 2.0, 16) + circ(0, 0, 3.5, 24) +
                                                       circ(P.BOCINA_L / 2.0 - 2.0, 0, 2.0, 16)), [], prof=P.BOCINA_E))
        sol = hub.union(brazo.translate((0, 0, P.BOCINA_HUB_H - P.BOCINA_E)))
        sol = sol.cut(A.cil((0, 0, -0.1), Z, 2.45, P.SG90_EJE_H + 0.1))                  # estriado del eje
        for sx in (-1, 1):
            sol = sol.cut(A.cil((sx * 10.0, 0, P.BOCINA_HUB_H - P.BOCINA_E - 0.1), Z, 1.1, P.BOCINA_E + 0.2))      # paso Ø2.2 (M2)
        return sol
    return PiezaCQ("R1-10P_bocina_servo", "Bocina doble del SG90 (viene con el servo)", "envolvente", b, comprada=True, masa_fija_g=0.5,
                   rol="Transmite el giro del servo al soporte del radar", notas="[S] medidas tipicas; usar la que trae el servo.")


def _soporte_radar():
    """Soporte del HC-SR04 (PLA negro): base de 2 mm atornillada a la bocina + respaldo vertical con 2 pestañas que abrazan la placa del sensor."""
    def b():
        bx, by0, by1 = P.SR04[0] / 2.0 + 1.0, -P.SR04[1] / 2.0 - 1.5, P.SR04[1] / 2.0
        base = A.caja(-bx, by0, 0, bx, by1, P.SOPORTE_RADAR_E)
        respaldo = A.caja(-bx, by0, 0, bx, -P.SR04[1] / 2.0, P.SOPORTE_RADAR_E + P.SR04[2])
        pest = [A.caja(min(sx * (P.SR04[0] / 2.0), sx * bx), -P.SR04[1] / 2.0, 0, max(sx * (P.SR04[0] / 2.0), sx * bx),
                       -P.SR04[1] / 2.0 + 1.5 + 1.0, P.SOPORTE_RADAR_E + P.SR04[2]) for sx in (-1, 1)]
        sol = _union([base, respaldo] + pest)
        # ranuras de 1.6 mm en las pestañas donde entra el borde de la placa del sensor
        sol = sol.cut(A.caja(-P.SR04[0] / 2.0 - 0.6, -P.SR04[1] / 2.0, P.SOPORTE_RADAR_E, P.SR04[0] / 2.0 + 0.6, -P.SR04[1] / 2.0 + 1.6,
                             P.SOPORTE_RADAR_E + P.SR04[2] + 1))
        sol = sol.cut(A.cil((0, 0, -1), Z, 2.6, P.SOPORTE_RADAR_E + 2))                  # acceso al tornillo central de la bocina
        for sx in (-1, 1):
            sol = sol.cut(A.cil((sx * 10.0, 0, -1), Z, 1.0, P.SOPORTE_RADAR_E + 0.5))  # piloto ciego del autorroscante M2 que sube desde la bocina
        return sol
    return PiezaCQ("R1-10N_soporte_HC-SR04_PLA", "Soporte del radar HC-SR04 sobre la bocina (PLA negro)", "PLA", b,
                   rol="Une el HC-SR04 a la bocina del servo: base de 3 mm atornillada a la bocina con 2 autorroscantes M2x4 que suben por debajo del brazo, respaldo y pestañas con ranura que sujetan la "
                       "placa del sensor por los bordes (sin cinta ni bridas)",
                   notas="El patron de agujeros del HC-SR04 es [D]: por eso se sujeta por los bordes de la placa. Gira con el servo (radio de barrido 25 mm).")


def _soporte_vl53():
    """Soporte de PLA de un VL53L0X: pie atornillado al labio de la placa inferior (2xM3x10 + arandela + tuerca), repisa donde apoya el
    borde inferior del sensor, 2 rieles con ranura donde entra el PCB (se mete desde arriba) y un respaldo con ventana para que la tira de
    pines y los conectores Dupont salgan hacia ATRAS. Detras queda libre una zona de 15 mm para los cables. Local: x centrado en el sensor;
    y, z ABSOLUTOS del carro (se coloca en (xs, 0, 0))."""
    def b():
        bx = P.VL53[0] / 2.0
        y_pcb, e = P.VL53_Y_PCB, P.VL53_PCB_E
        z0 = P.Z_PLACA_INF1
        z_rep = z0 + 3.0                                     # cara superior del pie
        z_sens0 = P.VL53_ZC - P.VL53[1] / 2.0                # 35: borde inferior del sensor
        z_top = P.VL53_ZC + P.VL53[1] / 2.0 + 1.0            # rieles 1 mm por encima del sensor
        pie = A.caja(-22.5, y_pcb - 3.0, z0, 22.5, y_pcb + 6.0, z_rep)
        respaldo = A.caja(-16.0, y_pcb - 3.0, z_rep, 16.0, y_pcb, z_top)
        repisa = A.caja(-16.0, y_pcb - 3.0, z_rep, 16.0, y_pcb + 3.0, z_sens0)
        rieles = [A.caja(min(sx * (bx - 0.2), sx * 16.0), y_pcb, z_rep, max(sx * (bx - 0.2), sx * 16.0), y_pcb + 3.0, z_top) for sx in (-1, 1)]
        sol = _union([pie, respaldo, repisa] + rieles)
        # ranuras de los rieles: el PCB (1.6) entra con 0.15 de holgura y 0.3 de holgura lateral
        sol = sol.cut(A.caja(-bx - 0.3, y_pcb - 0.05, z_sens0, bx + 0.3, y_pcb + e + 0.15, z_top + 1.0))
        # despeje del frente del modulo entre los rieles (el sensor no toca nada)
        sol = sol.cut(A.caja(-bx + 0.2, y_pcb + e + 0.15, z_sens0, bx - 0.2, y_pcb + 4.0, z_top + 1.0))
        # ventana del respaldo para la tira de pines y los conectores (salida de cables hacia atras)
        sol = sol.cut(A.caja(-9.0, y_pcb - 4.0, z_sens0 - 0.5, 9.0, y_pcb + 0.1, z_sens0 + 4.5))
        # canal en la repisa para el doblez de los cables (los Dupont bajan y salen por detras)
        sol = sol.cut(A.caja(-9.0, y_pcb - 4.0, z_rep + 1.0, 9.0, y_pcb + 0.1, z_sens0 + 0.1))
        for sx in (-1, 1):
            sol = sol.cut(A.cil((sx * P.VL53_TORN_DX, P.VL53_TORN_Y, z0 - 1), Z, AGUJERO_PASO, 5.0))
        return sol
    return PiezaCQ("R1-10Q_soporte_VL53_PLA", "Soporte vertical del VL53L0X (PLA negro)", "PLA", b, cantidad=2,
                   rol="Pone cada VL53L0X de pie mirando al frente (+Y) a 41 mm del piso, con el campo de vision libre sobre la bandeja; el respaldo tiene "
                       "ventana y canal para que los cables Dupont salgan por detras (15 mm libres detras)",
                   notas="Pie de 45 x 9 x 3 mm con 2 agujeros M3. El sensor entra por arriba en las ranuras de los rieles y apoya en la repisa. Sin cinta ni bridas.")


def grupo10():
    return [_hub_A(True), _hub_B(True), _hub_A(False), _hub_B(False), _guia_cremallera(), _abrazadera(), _puente_baterias(), _clip(), _buzzer(),
            _led("R1-10K_LED_rojo_5mm", "LED rojo 5 mm"), _led("R1-10L_LED_verde_5mm", "LED verde 5 mm"), _soporte_servo(), _bocina(), _soporte_radar(), _soporte_vl53()]


GRUPOS = [("01", grupo01), ("02", grupo02), ("03", grupo03), ("04", grupo04), ("05", grupo05), ("06", grupo06),
          ("07", grupo07), ("08", grupo08), ("09", grupo09), ("10", grupo10)]


def todas():
    out = []
    for _n, g in GRUPOS:
        out += g()
    return out
