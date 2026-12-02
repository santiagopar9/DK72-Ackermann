"""Piezas fabricables listas para imprimir: solidos cerrados, con todos los
agujeros funcionales y con las tolerancias de ajuste ya aplicadas.

TOLERANCIAS APLICADAS (impresion FDM, boquilla 0,4 mm)
    M3 paso libre .................. D3,4
    M3 roscado en plastico ......... D2,8
    Perno maestro D5 (giro libre) .. D5,2
    Perno de rotula D3 ............. D3,2
    Eje del motor D4 con plano ..... D4,1 con plano a 3,6  (arrastre por chaveta)
    Rodamiento 608 (D22) ........... alojamiento D22,2
    Cuerpo del motor D25 ........... abrazadera D25,3
"""
import numpy as np
from geom import *
import model as M

P, D, C = M.P, M.D, M.C

# --------------------------------------------------------- tolerancias ----
M3_LIBRE   = 3.4
M3_ROSCA   = 2.8
KINGPIN    = 5.2
ROTULA     = 3.2
SHAFT_D    = 4.1
SHAFT_FLAT = 3.6
BRG_OD     = 16.2          # rodamiento 688ZZ (8 x 16 x 5)
MOT_D      = 25.3


def circ(cx, cy, d, n=28):
    return circle_poly(cx, cy, d/2.0, n)


# =============================================================== PIEZAS ====

def placa_chasis():
    """Placa de chasis con todos los agujeros de fijacion."""
    p, d = P, D
    holes = [
        rect_poly(d['rear_x'], p['gear_y'], 54, 16),          # paso de corona
        circ(p['bell_x'], 0, 9.0),                            # eje de direccion
        rect_poly(-34, -34, 20, 10),                          # paso de cableado
        rect_poly(58, 0, 22, 34),                             # aligeramiento
    ]
    for sx in (-1, 1):                                        # separadores deck
        for sy in (-1, 1):
            holes.append(circ(p['deck_cx']+sx*(p['deck_l']/2-12),
                              sy*(p['deck_w']/2-5), M3_LIBRE))
    for s in (-1, 1):                                         # chumaceras
        for dx in (-11, 11):
            holes.append(circ(d['rear_x']+dx, s*p['brg_y'], M3_LIBRE))
    for dx in (-13, 13):                       # pie del soporte de traccion
        holes.append(circ(d['mot_x']+dx, p['gear_y']-13.5, M3_LIBRE))
    for dx in (-16, 16):                       # ranuras para brida del motor
        holes.append(rect_poly(d['mot_x']+dx, -30.0, 3.5, 12))
    for s in (-1, 1):                          # cara del motor de direccion
        holes.append(circ(p['bell_x'], s*8.5, M3_LIBRE))
    for s in (-1, 1):                                         # soportes de viga
        holes.append(circ(d['front_x'], s*26, M3_LIBRE))
    for s in (-1, 1):                                         # topes mecanicos
        holes.append(circ(p['bell_x']-24, s*22, M3_ROSCA))
    return [plate(M._plate_outline(), holes, p['plate_t'], 0.0,
                  "placa_chasis", C['plate'])]


def deck_electronica():
    p = P
    holes = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            holes.append(circ(sx*(p['deck_l']/2-12), sy*(p['deck_w']/2-5),
                              M3_LIBRE))
    holes.append(rect_poly(p['deck_l']/2-34, 0, 16, 30))
    return [plate(rounded_rect(p['deck_l'], p['deck_w'], 8), holes,
                  p['deck_t'], 0.0, "deck_electronica", C['deck'])]


def pinon():
    g = plate(gear_profile(P['module'], P['z_pinon']),
              [dbore_poly(SHAFT_D, SHAFT_FLAT)], P['gear_w'], 0.0,
              "pinon_z12", C['gear'])
    return [g]


def corona():
    g = plate(gear_profile(P['module'], P['z_corona']),
              [circ(0, 0, 8.2, 36)], P['gear_w'], 0.0, "corona_z24", C['gear'])
    return [g]


def chumacera():
    """Soporte de rodamiento: cuerpo (alojamiento D22,2) + base con 2 x M3."""
    p, d = P, D
    h = d['axle_z'] - d['plate_top']              # 12,5 mm eje sobre la placa
    # cuerpo: extrusion en Y del perfil en XZ
    body_prof = np.array([(-14, -h), (14, -h), (14, 6), (9, 13), (-9, 13), (-14, 6)])
    body = plate(body_prof, [circ(0, 0, BRG_OD, 40)], 16.0, 0.0,
                 "chumacera_cuerpo", C['brg'])
    body.rotx(90).translate(0, 8.0, 0)            # eje del rodamiento -> Y
    # base: extrusion en Z con los 2 agujeros de fijacion
    base = plate(rounded_rect(48, 16, 3), [circ(-11, 0, M3_LIBRE),
                                           circ(11, 0, M3_LIBRE)],
                 4.0, 0.0, "chumacera_base", C['brg'])
    base.translate(0, 0, -h)
    return [body, base]


def viga_delantera():
    """Viga del eje delantero: 2 agujeros de perno maestro + 2 de fijacion."""
    p = P
    L = 2*(p['kingpin_y'] + 6)
    holes = [circ(0,  p['kingpin_y'], KINGPIN, 32),
             circ(0, -p['kingpin_y'], KINGPIN, 32),
             circ(0,  26, M3_LIBRE), circ(0, -26, M3_LIBRE)]
    return [plate(rect_poly(0, 0, 16, L), holes, 12.0, 0.0,
                  "viga_delantera", C['alu'])]


def soporte_viga():
    """Montante entre el chasis y la viga delantera (2 piezas)."""
    h = D['axle_z'] - 6 - D['plate_top']          # 6,5 mm
    return [plate(rect_poly(0, 0, 16, 12), [circ(0, 0, M3_LIBRE)],
                  max(h, 6.0), 0.0, "soporte_viga", C['alu'])]


def mangueta(side=+1):
    """Mangueta: columna con agujero de perno maestro, voladizo del eje de
    rueda y brazo de direccion.  3 volumenes cerrados fusionados."""
    p, d = P, D
    nm = "mangueta_izquierda" if side > 0 else "mangueta_derecha"
    zt = p['link_z'] - d['axle_z']                # brazo respecto al eje (-20,5)
    out = []
    # columna vertical con el agujero del perno maestro
    col = plate(circle_poly(0, 0, 7.0, 40), [circ(0, 0, KINGPIN, 32)],
                46.0, 0.0, nm+"_columna", C['knuckle'])
    col.translate(0, 0, zt - 3.5)
    out.append(col)
    # voladizo + eje de rueda (macizo, la rueda gira sobre el)
    boss = cylinder(9.5, d['stub']-3, 32, axis='y', center=False,
                    name=nm+"_voladizo", color=C['knuckle'])
    stub = cylinder(3.9, d['stub']+11, 32, axis='y', center=False,
                    name=nm+"_eje_rueda", color=C['steel'])
    if side < 0:
        for m in (boss, stub):
            m.V[:, 1] *= -1; m.F = m.F[:, ::-1].copy()
    out += [boss, stub]
    # brazo de direccion con el agujero de rotula
    ang = 180.0 + side*p['arm_ang']
    prof = link_profile(p['arm_len'], 14, 9, 7)
    arm = plate(prof, [circ(p['arm_len'], 0, ROTULA)], 7.0, 0.0,
                nm+"_brazo", C['knuckle'])
    arm.rotz(ang).translate(0, 0, zt - 3.5)
    out.append(arm)
    return out


def biela():
    """Biela de direccion (2 piezas iguales)."""
    L = float(D['tie_len'])
    prof = link_profile(L, 13, 9, 6.5)
    return [plate(prof, [circ(0, 0, ROTULA), circ(L, 0, ROTULA)], 6.0, 0.0,
                  "biela_direccion", C['link'])]


def palanca_central():
    """Palanca de direccion: barra con cubo de eje D y dos pernos a bell_r."""
    p = P
    r = p['bell_r']
    outer = rounded_rect(22.0, 2*(r + 9.0), 11.0, n=14)
    holes = [dbore_poly(SHAFT_D, SHAFT_FLAT),
             circ(0,  r, ROTULA), circ(0, -r, ROTULA)]
    body = plate(outer, holes, 8.0, 0.0, "palanca_central", C['crank'])
    hub = plate(circle_poly(0, 0, 9.0, 40), [dbore_poly(SHAFT_D, SHAFT_FLAT)],
                14.0, 0.0, "palanca_cubo", C['crank'])
    return [body, hub]


def soporte_motor():
    """Escuadra del motor de traccion: se atornilla a la cara del reductor
    (2 x M3 a 17 mm) y al chasis (2 x M3)."""
    h = D['axle_z'] - D['plate_top']
    cara = plate(np.array([(-17, -h), (17, -h), (17, 17), (10, 21),
                           (-10, 21), (-17, 17)]),
                 [circ(0, 0, 7.5, 28), circ(-8.5, 0, M3_LIBRE),
                  circ(8.5, 0, M3_LIBRE)],
                 3.0, 0.0, "soporte_motor_cara", C['orange'])
    cara.rotx(90).translate(0, 3.0, 0)
    pie = plate(rounded_rect(34, 18, 3), [circ(-13, 0, M3_LIBRE),
                                          circ(13, 0, M3_LIBRE)],
                4.0, 0.0, "soporte_motor_pie", C['orange'])
    pie.translate(0, -6.0, -h)
    return [cara, pie]




# ---- version partida del chasis para camas de impresion pequenas ---------
JUNTA_X = 10.0            # linea de corte
JUNTA_H = [(-18.0, 0.0), (-18.0, 30.0), (-18.0, -30.0),
           (38.0, 0.0), (38.0, 30.0), (38.0, -30.0)]


def _chasis_holes():
    p, d = P, D
    h = [rect_poly(d['rear_x'], p['gear_y'], 54, 16),
         circ(p['bell_x'], 0, 9.0),
         rect_poly(-34, -34, 20, 10),
         rect_poly(58, 0, 22, 34)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            h.append(circ(p['deck_cx']+sx*(p['deck_l']/2-12),
                          sy*(p['deck_w']/2-5), M3_LIBRE))
    for s in (-1, 1):
        for dx in (-11, 11):
            h.append(circ(d['rear_x']+dx, s*p['brg_y'], M3_LIBRE))
    for dx in (-13, 13):
        h.append(circ(d['mot_x']+dx, p['gear_y']-13.5, M3_LIBRE))
    for dx in (-16, 16):
        h.append(rect_poly(d['mot_x']+dx, -30.0, 3.5, 12))
    for s in (-1, 1):
        h.append(circ(p['bell_x'], s*8.5, M3_LIBRE))
    for s in (-1, 1):
        h.append(circ(d['front_x'], s*26, M3_LIBRE))
    for s in (-1, 1):
        h.append(circ(p['bell_x']-24, s*22, M3_ROSCA))
    for x, y in JUNTA_H:
        h.append(circ(x, y, M3_LIBRE))
    return h


def _clip_outline(poly, x0=None, x1=None):
    """Recorta un contorno por planos verticales (Sutherland-Hodgman)."""
    Q = [np.asarray(q, float) for q in poly]
    def clip(Q, keep):
        R = []
        for i in range(len(Q)):
            a, b = Q[i], Q[(i+1) % len(Q)]
            ka, kb = keep(a), keep(b)
            if ka: R.append(a)
            if ka != kb:
                t = (xc - a[0])/(b[0]-a[0])
                R.append(a + t*(b-a))
        return R
    if x0 is not None:
        xc = x0; Q = clip(Q, lambda p: p[0] >= x0)
    if x1 is not None:
        xc = x1; Q = clip(Q, lambda p: p[0] <= x1)
    return np.array(Q)


def _chasis_parte(x0, x1, nombre):
    p = P
    outer = _clip_outline(M._plate_outline(), x0, x1)
    holes = []
    for h in _chasis_holes():
        H = np.asarray(h, float)
        if H[:, 0].min() > x0 + 0.2 and H[:, 0].max() < x1 - 0.2:
            holes.append(H)
    return [plate(outer, holes, p['plate_t'], 0.0, nombre, C['plate'])]


def placa_chasis_trasera():
    return _chasis_parte(P['plate_x0']-1, JUNTA_X, "placa_chasis_trasera")


def placa_chasis_delantera():
    return _chasis_parte(JUNTA_X, P['plate_x1']+1, "placa_chasis_delantera")


def placa_union():
    """Cubrejunta que une las dos mitades del chasis por debajo."""
    holes = [circ(x - JUNTA_X, y, M3_LIBRE) for x, y in JUNTA_H]
    return [plate(rounded_rect(80.0, 80.0, 6.0), holes, 4.0, 0.0,
                  "placa_union", C['plate']).translate(JUNTA_X, 0.0, 0.0)]


CATALOGO = [
    ("01_placa_chasis",       placa_chasis,  1, "corte laser 4 mm / impresion"),
    ("02_deck_electronica",   deck_electronica, 1, "corte laser 4 mm / impresion"),
    ("03_pinon_z12",          pinon,         1, "impresion 3D"),
    ("04_corona_z24",         corona,        1, "impresion 3D"),
    ("05_chumacera",          chumacera,     2, "impresion 3D"),
    ("06_viga_delantera",     viga_delantera, 1, "impresion 3D / aluminio"),
    ("07_soporte_viga",       soporte_viga,  2, "impresion 3D"),
    ("08_mangueta_izquierda", lambda: mangueta(+1), 1, "impresion 3D"),
    ("09_mangueta_derecha",   lambda: mangueta(-1), 1, "impresion 3D"),
    ("10_biela_direccion",    biela,         2, "impresion 3D"),
    ("11_palanca_central",    palanca_central, 1, "impresion 3D"),
    ("12_soporte_motor",      soporte_motor, 1, "impresion 3D"),
]

# alternativa: chasis partido en dos para camas de 220 x 220
CATALOGO_PARTIDO = [
    ("01a_placa_chasis_trasera",   placa_chasis_trasera, 1, "impresion 3D"),
    ("01b_placa_chasis_delantera", placa_chasis_delantera, 1, "impresion 3D"),
    ("01c_placa_union",            placa_union, 1, "impresion 3D"),
]
