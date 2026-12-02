"""Render individual acotado de cada pieza del vehiculo."""
import os, numpy as np
import model as M
from geom import *
from render import Scene, Annotator
from views import fit_camera, fit_ortho, bounds

OUT = "out/piezas"
os.makedirs(OUT, exist_ok=True)
P, D, C = M.P, M.D, M.C
M.init()
W, H = 1500, 1000


def render_part(parts, fname, title, sub, dims=(), notes=(), leaders=(),
                az=38, el=22, fov=26, margin=1.34, ortho=False, shadow=True,
                shift=(0, -8)):
    if not isinstance(parts, list): parts = parts.parts if hasattr(parts, 'parts') else [parts]
    sc = Scene(W, H, ss=2); sc.add(parts)
    sc.shadow = shadow
    lo, _ = bounds(parts)
    sc.ground_z = float(lo[2]) - 3.0
    if ortho:
        cam = fit_ortho(parts, az, el, W, H, margin=margin)
    else:
        cam = fit_camera(parts, az=az, el=el, fov=fov, margin=margin,
                         W=W, H=H, shift=shift)
    im = sc.render(cam)
    an = Annotator(im, sc, cam)
    an.title(title, sub)
    x0, y0, x1, y1 = an.bbox_screen(parts)
    for spec in dims:
        kind, a, b, off, txt = spec
        if kind == 'h':
            y = (y1 + off) if off > 0 else (y0 + off)
            an.dim_h(a, b, y, txt)
        else:
            x = (x1 + off) if off > 0 else (x0 + off)
            an.dim_v(a, b, x, txt)
    for p3, xy, txt in leaders:
        an.leader(p3, xy, txt, size=15)
    if notes: an.note(list(notes))
    an.save(f"{OUT}/{fname}.png")
    print("  ", fname)


# ============================================================== PIEZAS =====

def p_chasis():
    m = M.chassis_plate()
    m.translate(z=-P['plate_z'])
    x0, x1 = P['plate_x0'], P['plate_x1']
    wr, wf = P['w_rear'], P['w_front']
    render_part([m], "01_placa_chasis", "1 - Placa de chasis",
        "Corte laser / CNC en acrilico o MDF de 4 mm  (1 pieza)",
        dims=[('h', (x0, -wr, 0), (x1, -wr, 0), 78, f"{x1-x0:.0f}"),
              ('v', (-60, -wr, 0), (-60, wr, 0), -70, f"{2*wr:.0f}"),
              ('h', (D['rear_x'], wr, 0), (D['front_x'], wr, 0), -60,
               f"entre ejes {P['wheelbase']:.0f}")],
        leaders=[((D['rear_x'], P['gear_y'], 4), (250, 300),
                  "Ventana de corona  54 x 26"),
                 ((P['bell_x'], 0, 4), (1200, 300), "Paso eje direccion  D12"),
                 ((100, wf, 4), (1200, 380),
                  f"Paso de rueda: {2*wf:.0f} mm de ancho desde x = {P['arch_x1']:.0f}"),
                 ((-38, -30, 4), (250, 770), "Paso de cableado  28 x 20")],
        notes=[f"Espesor 4 mm. Ancho {2*wr:.0f} mm atras y {2*wf:.0f} mm en la zona "
               f"de las ruedas directrices.",
               f"El estrechamiento es lo que da campo de giro: deja {6.2:.1f} mm de "
               f"holgura con el neumatico a tope.",
               f"4 agujeros M3 para los separadores del deck."],
        az=270, el=89.9, ortho=True, margin=1.42, shadow=False)


def p_deck():
    m = M.deck_plate(); m.translate(-P['deck_cx'], 0, -D['deck_z'])
    render_part([m], "02_deck_electronica", "2 - Deck de electronica",
        "Corte laser / CNC en acrilico o MDF de 4 mm  (1 pieza)",
        dims=[('h', (-P['deck_l']/2, -P['deck_w']/2, 0),
                    (P['deck_l']/2, -P['deck_w']/2, 0), 70, f"{P['deck_l']:.0f}"),
              ('v', (-P['deck_l']/2, -P['deck_w']/2, 0),
                    (-P['deck_l']/2, P['deck_w']/2, 0), -70, f"{P['deck_w']:.0f}")],
        leaders=[((-P['deck_l']/2+12, P['deck_w']/2-9, 4), (240, 300),
                  "4 x M3 (D3,4) para separadores"),
                 ((P['deck_l']/2-34, 0, 4), (1180, 300), "Ventana de cables 16 x 30")],
        notes=["Espesor 4 mm, esquinas R8.",
               f"La protoboard de {P['bb_l']:.0f} mm se pega centrada sobre esta placa."],
        az=270, el=89.9, ortho=True, margin=1.40, shadow=False)


def p_rueda():
    g = M.wheel(); [m.translate(0, 0, 0) for m in g.parts]
    render_part(g.parts, "03_rueda", "3 - Rueda  D65 x 27",
        "Comercial: llanta de caucho con rin plastico, cubo para eje D8  (4 piezas)",
        dims=[('v', (0, 0, -P['wheel_d']/2), (0, 0, P['wheel_d']/2), 90,
               f"D{P['wheel_d']:.0f}"),
              ('h', (0, -P['wheel_w']/2, 0), (0, P['wheel_w']/2, 0), 70,
               f"{P['wheel_w']:.0f}")],
        leaders=[((0, 0, 8), (240, 320), f"Cubo para eje D{P['axle_d']:.0f} con prisionero M3")],
        notes=["Perimetro 204 mm. A 65 rpm de eje -> 0,22 m/s de velocidad lineal."],
        az=52, el=16, margin=1.46)


def p_motor():
    g = M.jga25(True, "JGA25-370")
    L = P['mot_gb_l']+P['mot_can_l']+2.5+P['enc_l']
    render_part(g.parts, "04_motor_jga25", "4 - Motorreductor JGA25-370 12 V",
        "Comercial, con encoder de cuadratura  (2 piezas: traccion y direccion)",
        dims=[('v', (0, 0, P['mot_shaft_l']), (0, 0, -L), 95, f"total {L+P['mot_shaft_l']:.0f}"),
              ('v', (0, 0, 0), (0, 0, P['mot_shaft_l']), -95, f"eje {P['mot_shaft_l']:.1f}"),
              ('h', (-P['mot_gb_d']/2, 0, -10), (P['mot_gb_d']/2, 0, -10), 75,
               f"D{P['mot_gb_d']:.0f}")],
        leaders=[((0, 0, 6), (1120, 360), f"Eje D{P['mot_shaft_d']:.0f} con plano"),
                 ((8.5, 0, -2), (1120, 440), "2 x M3 a 17 mm de separacion"),
                 ((0, 0, -L+6), (1120, 520), "Encoder de cuadratura (A/B)")],
        notes=["Reductor metalico D25. Alimentacion 12 V.",
               "Se recomienda la version con encoder para el motor de direccion:",
               "el FPGA lee la cuadratura y cierra el lazo de posicion."],
        az=35, el=12, margin=1.34)


def p_pinon():
    g = M.gear(P['module'], P['z_pinon'], P['gear_w'], bore=P['mot_shaft_d'],
               name="pinon", color=C['gear'])
    g.rotx(90)
    r = D['rp1']
    render_part([g], "05_pinon_z12", "5 - Pinon  m1,5  z12",
        "Impresion 3D en PETG/nylon o mecanizado  (1 pieza)",
        dims=[('v', (0, 0, -r-P['module']), (0, 0, r+P['module']), 95,
               f"D exterior {2*(r+P['module']):.0f}"),
              ('h', (0, -P['gear_w']/2, 0), (0, P['gear_w']/2, 0), 70,
               f"ancho {P['gear_w']:.0f}")],
        leaders=[((0, 0, 0), (240, 330), f"Agujero D{P['mot_shaft_d']:.0f} + prisionero M3"),
                 ((r, 0, 0), (1120, 330), f"D primitivo {2*r:.0f}")],
        notes=[f"Modulo {P['module']}, z = {P['z_pinon']}, angulo de presion 20 grados.",
               f"Va en el eje del motor de traccion."],
        az=48, el=20, margin=1.52)


def p_corona():
    g = M.gear(P['module'], P['z_corona'], P['gear_w'], bore=P['axle_d'],
               name="corona", color=C['gear'])
    g.rotx(90)
    r = D['rp2']
    render_part([g], "06_corona_z24", "6 - Corona  m1,5  z24",
        "Impresion 3D en PETG/nylon o mecanizado  (1 pieza)",
        dims=[('v', (0, 0, -r-P['module']), (0, 0, r+P['module']), 95,
               f"D exterior {2*(r+P['module']):.0f}"),
              ('h', (0, -P['gear_w']/2, 0), (0, P['gear_w']/2, 0), 70,
               f"ancho {P['gear_w']:.0f}")],
        leaders=[((0, 0, 0), (240, 330), f"Agujero D{P['axle_d']:.0f} + prisionero M3"),
                 ((r, 0, 0), (1120, 330), f"D primitivo {2*r:.0f}")],
        notes=[f"Modulo {P['module']}, z = {P['z_corona']}.",
               f"Relacion con el pinon i = {D['ratio']:.1f}. "
               f"Distancia entre centros {D['cd']:.1f} mm."],
        az=48, el=20, margin=1.52)


def p_chumacera():
    g = M.bearing_block()
    h = D['axle_z'] - D['plate_top']
    render_part(g.parts, "07_chumacera", "7 - Soporte de rodamiento del eje trasero",
        "Impresion 3D en PETG  (2 piezas) + rodamiento 608 o buje D8",
        dims=[('v', (0, 0, -h), (0, 0, 11), 95, f"eje a base {h:.1f}"),
              ('h', (0, -8, 0), (0, 8, 0), 70, "16")],
        leaders=[((0, 0, 0), (240, 330), f"Alojamiento D22 para eje D{P['axle_d']:.0f}"),
                 ((18, 0, -h), (1130, 430), "Orejas con agujero M3 al chasis")],
        notes=[f"Fija el eje trasero a {D['axle_z']:.1f} mm del suelo.",
               f"Separacion entre soportes: {2*P['brg_y']:.0f} mm (+/-{P['brg_y']:.0f})."],
        az=42, el=20, margin=1.46)


def p_eje():
    m = cylinder(P['axle_d']/2, 164, 40, axis='y', center=True,
                 name="eje trasero", color=C['steel'])
    render_part([m], "08_eje_trasero", "8 - Eje trasero",
        "Varilla de acero rectificado  (1 pieza)",
        dims=[('h', (0, -82, 0), (0, 82, 0), 70, "164"),
              ('v', (0, 0, -P['axle_d']/2), (0, 0, P['axle_d']/2), 95,
               f"D{P['axle_d']:.0f}")],
        notes=["Eje rigido: ambas ruedas traseras giran solidarias (sin diferencial).",
               f"Ruedas a +/-{P['track']/2:.0f} mm, soportes a +/-{P['brg_y']:.0f} mm, corona a +{P['gear_y']:.0f} mm."],
        az=55, el=18, margin=1.28)


def p_viga():
    m = box(16, 2*(P['kingpin_y']+6), 12, center=True,
            name="viga eje delantero", color=C['alu'])
    hs = []
    for s in (-1, 1):
        hs.append(cylinder(P['kingpin_d']/2, 30, 20, center=True,
                           name="perno maestro", color=C['steel'])
                  .translate(0, s*P['kingpin_y'], 0))
    render_part([m]+hs, "09_viga_delantera", "9 - Viga del eje delantero",
        "Perfil de aluminio o impresion 3D  (1 pieza)",
        dims=[('h', (0, -P['kingpin_y']-6, 0), (0, P['kingpin_y']+6, 0), 70,
               f"{2*(P['kingpin_y']+6):.0f}"),
              ('h', (0, -P['kingpin_y'], 0), (0, P['kingpin_y'], 0), -60,
               f"pernos maestros {2*P['kingpin_y']:.0f}"),
              ('v', (0, 0, -6), (0, 0, 6), 95, "12")],
        leaders=[((0, P['kingpin_y'], 6), (1120, 380),
                  f"Perno maestro D{P['kingpin_d']:.0f} vertical")],
        notes=["Seccion 16 x 12 mm. Se atornilla al chasis con dos montantes.",
               "Los pernos maestros deben quedar verticales (0 grados de avance)."],
        az=58, el=22, margin=1.30)


def p_mangueta():
    g = M.knuckle(+1, "mangueta")
    render_part(g.parts, "10_mangueta", "10 - Mangueta con brazo de direccion",
        "Impresion 3D en PETG  (2 piezas: izquierda y derecha en espejo)",
        dims=[('v', (0, 0, -14), (0, 0, 32), 100, "alto 46")],
        leaders=[((0, 0, 6), (250, 300), f"Perno maestro D{P['kingpin_d']:.0f}"),
                 ((0, D['stub'], 0), (1120, 320),
                  f"Eje de rueda D{P['axle_d']:.0f}, voladizo {D['stub']:.0f} mm"),
                 ((-37, -14, P['link_z']-D['axle_z']), (1120, 580),
                  f"Rotula del brazo a {P['arm_len']:.0f} mm")],
        notes=[f"Brazo de direccion: {P['arm_len']:.0f} mm a {P['arm_ang']:.1f} grados "
               f"hacia adentro.",
               f"(la regla geometrica clasica daria {D['ack_deg']:.1f} grados; el valor",
               f" optimizado baja el error Ackermann a 0,35 grados RMS)",
               f"El voladizo de {D['stub']:.0f} mm separa el perno maestro de la rueda "
               f"y da campo de giro."],
        az=118, el=34, margin=1.30)


def p_biela():
    L = D['tie_len']
    m = M.link_part(L, "biela de direccion", C['link'], t=6, we=13, wm=9, re=6.5)
    render_part([m], "11_biela_direccion", "11 - Biela de direccion",
        "Impresion 3D en PETG o varilla con rotulas M3  (2 piezas iguales)",
        dims=[('h', (0, 0, 3), (L, 0, 3), 70, f"entre centros {L:.2f}"),
              ('v', (0, -6.5, 0), (0, 6.5, 0), -80, "13")],
        leaders=[((0, 0, 6), (250, 330), "Rotula al perno de la palanca"),
                 ((L, 0, 6), (1130, 330), "Rotula al brazo de la mangueta")],
        notes=[f"Longitud critica: {L:.2f} mm entre centros.",
               "Las dos bielas son identicas; el mecanismo es simetrico.",
               "Agujeros D3 (rotulas M3 o tornillo M3 con arandelas)."],
        az=30, el=34, margin=1.26)


def p_palanca():
    g = M.bellcrank()
    r = P['bell_r']
    render_part(g.parts, "12_palanca_central", "12 - Palanca central de direccion",
        "Impresion 3D en PETG  (1 pieza)",
        dims=[('v', (0, -r, 4), (0, r, 4), 95, f"entre pernos {2*r:.0f}"),
              ('h', (0, 0, -4), (0, 0, 14), -95, "14")],
        leaders=[((0, 0, 12), (250, 320), f"Cubo D{P['mot_shaft_d']:.0f} + prisionero M3"),
                 ((0, r, 2), (1120, 380), "Perno D3 para la biela")],
        notes=[f"Va calada al eje del motor de direccion. Radio de perno {r:.0f} mm.",
               f"Girando +/-{P['phi_max']:.0f} grados da +/-22,0 grados en la rueda "
               f"exterior",
               f"(radio de giro 470 mm, igual a ambos lados)."],
        az=90, el=52, margin=1.36)


def p_abrazadera():
    g = M.motor_bracket("soporte motor")
    render_part(g.parts, "13_soporte_motor", "13 - Escuadra del motor de traccion",
        "Impresion 3D en PETG  (1 pieza)",
        dims=[('h', (-17, 0, 0), (17, 0, 0), 70, "34")],
        leaders=[((0, 3, 0), (1130, 340), "Agujero D7 de paso del eje"),
                 ((8.5, 3, 0), (1130, 420), "2 x M3 a 17 mm (cara del reductor)"),
                 ((13, -12, -12.5), (1130, 560), "2 x M3 al chasis")],
        notes=["Se atornilla a la cara del reductor del JGA25-370.",
               "El cuerpo del motor se sujeta ademas con una brida plastica",
               "que pasa por las dos ranuras del chasis."],
        az=40, el=24, margin=1.52)


def p_control():
    g = Group("control")
    bb = M.breadboard(); g.add(bb)
    tn = M.tang_nano()
    tn.transform(lambda m: m.translate(-18, 0, P['bb_t']+8.5))
    g.add(tn)
    render_part(g.parts, "14_protoboard_fpga", "14 - Protoboard 190 mm + Tang Nano 9K",
        "Cerebro del vehiculo: FPGA Gowin GW1NR-9 sobre protoboard",
        dims=[('h', (-P['bb_l']/2, -P['bb_w']/2, 0), (P['bb_l']/2, -P['bb_w']/2, 0),
               70, f"protoboard {P['bb_l']:.0f}"),
              ('v', (-P['bb_l']/2, -P['bb_w']/2, 0), (-P['bb_l']/2, P['bb_w']/2, 0),
               -75, f"{P['bb_w']:.0f}")],
        leaders=[((-18, 0, P['bb_t']+10), (1130, 300),
                  f"Tang Nano 9K  {P['fpga_l']:.0f} x {P['fpga_w']:.0f} mm"),
                 ((-18, 10.16, P['bb_t']+4), (1130, 380),
                  "2 x 24 pines, paso 2,54 mm")],
        notes=["El Tang Nano 9K monta a caballo sobre el canal central de la protoboard.",
               "Deja 2 filas libres a cada lado para el cableado."],
        az=42, el=32, margin=1.30, shadow=False)


def p_separador():
    g = M.standoff(P['deck_h'])
    render_part(g.parts, "15_separador", "15 - Separador del deck",
        "Separador hexagonal M3 metalico o nylon  (4 piezas)",
        dims=[('v', (0, 0, 0), (0, 0, P['deck_h']), 90, f"{P['deck_h']:.0f}")],
        notes=[f"Altura {P['deck_h']:.0f} mm entre la cara superior del chasis y "
               f"la inferior del deck.",
               "Tornillo M3 x 8 en cada extremo."],
        az=40, el=14, margin=1.26)


ALL = [p_chasis, p_deck, p_rueda, p_motor, p_pinon, p_corona, p_chumacera,
       p_eje, p_viga, p_mangueta, p_biela, p_palanca,
       p_abrazadera, p_control, p_separador]

if __name__ == "__main__":
    import sys
    sel = sys.argv[1:]
    for f in ALL:
        if sel and not any(s in f.__name__ for s in sel): continue
        f()
