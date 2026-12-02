"""Modelo parametrico del carro a escala  -  version 2.

Traccion trasera (1x JGA25-370 + engranajes rectos).
Direccion Ackermann con PALANCA CENTRAL y DOS BIELAS (1x JGA25-370).
Chasis con pasos de rueda para dar campo de giro.

Unidades: mm.  X adelante, Y izquierda, Z arriba, origen en el suelo.
"""
import numpy as np
from geom import *
import steer as ST

# =========================================================== PARAMETROS ====
P = dict(
    # --- ruedas y ejes ---
    wheel_d      = 65.0,
    wheel_w      = 27.0,
    track        = 150.0,      # centro a centro de rueda
    wheelbase    = 190.0,
    # --- chasis ---
    plate_t      = 4.0,
    plate_z      = 16.0,       # cara inferior (despeje al suelo)
    plate_x0     = -130.0,
    plate_x1     = 145.0,
    w_rear       = 46.0,       # semiancho zona trasera / central
    w_front      = 38.0,       # semiancho en la zona de pasos de rueda
    arch_x0      = 46.0,       # inicio del estrechamiento
    arch_x1      = 54.0,
    # --- deck de electronica ---
    deck_h       = 36.0,
    deck_t       = 4.0,
    deck_l       = 200.0,
    deck_w       = 70.0,
    deck_cx      = -20.0,
    # --- protoboard y FPGA ---
    bb_l         = 190.0, bb_w = 55.0, bb_t = 9.0,
    fpga_l       = 61.0,  fpga_w = 23.0, fpga_t = 1.6,
    # --- transmision trasera ---
    module       = 1.5,
    z_pinon      = 12,
    z_corona     = 24,
    gear_w       = 8.0,
    axle_d       = 8.0,
    gear_y       = 17.0,
    brg_y        = 40.0,
    # --- direccion (optimizada, ver steer.optimize) ---
    kingpin_y    = 52.0,
    kingpin_d    = 5.0,
    link_z       = 12.0,       # plano de las bielas
    arm_len      = 40.0,
    arm_ang      = 20.5,       # grados hacia adentro desde el eje -X
    bell_x       = 130.0,      # centro de la palanca = eje del motor
    bell_r       = 28.0,       # radio de los pernos de la palanca
    phi_max      = 18.0,       # tope de giro de la palanca
    # --- motor ---
    mot_gb_d     = 25.0, mot_gb_l = 22.0,
    mot_can_d    = 24.4, mot_can_l = 30.8,
    mot_shaft_d  = 4.0,  mot_shaft_l = 11.5,
    enc_d        = 22.0, enc_l = 12.0,
)

C = dict(
    plate   = (0.36, 0.40, 0.47),
    deck    = (0.36, 0.40, 0.47),
    alu     = (0.74, 0.76, 0.80),
    steel   = (0.55, 0.57, 0.62),
    dark    = (0.22, 0.23, 0.26),
    motor   = (0.30, 0.32, 0.36),
    gearbox = (0.68, 0.70, 0.74),
    gear    = (0.93, 0.66, 0.22),
    tire    = (0.13, 0.13, 0.15),
    rim     = (0.85, 0.72, 0.20),
    bb      = (0.93, 0.93, 0.90),
    pcb     = (0.09, 0.42, 0.30),
    pcbf    = (0.10, 0.16, 0.42),
    batt    = (0.16, 0.28, 0.52),
    red     = (0.80, 0.26, 0.22),
    orange  = (0.91, 0.55, 0.16),
    knuckle = (0.30, 0.45, 0.80),
    link    = (0.72, 0.68, 0.30),
    crank   = (0.62, 0.35, 0.72),
    brg     = (0.45, 0.47, 0.52),
)


# ------------------------------------------------------- derivados --------
def derive(p=P):
    d = dict(p)
    d['axle_z']    = p['wheel_d']/2
    d['rear_x']    = -p['wheelbase']/2
    d['front_x']   = +p['wheelbase']/2
    d['plate_top'] = p['plate_z'] + p['plate_t']
    d['deck_z']    = d['plate_top'] + p['deck_h']
    d['rp1']       = p['module']*p['z_pinon']/2
    d['rp2']       = p['module']*p['z_corona']/2
    d['cd']        = d['rp1'] + d['rp2']
    d['ratio']     = p['z_corona']/p['z_pinon']
    d['mot_x']     = d['rear_x'] + d['cd']
    d['stub']      = p['track']/2 - p['kingpin_y']     # voladizo de la mangueta
    return d

D = derive()

STEER = ST.Steering(D['front_x'], D['rear_x'], P['kingpin_y'],
                    P['track'], P['wheelbase'],
                    arm=P['arm_len'], arm_ang=P['arm_ang'],
                    bell_x=P['bell_x'], bell_r=P['bell_r'])
D['tie_len'] = STEER.tie
D['ball_L'] = STEER.B0L
D['ack_deg'] = STEER.ack_theoretical()


def init():
    return D


# ====================================================== COMPONENTES ========

def jga25(with_encoder=True, name="JGA25-370"):
    """Motorreductor JGA25-370. Origen = centro de la cara de salida,
    eje hacia +Z."""
    p = P
    g = Group(name)
    gb = cylinder(p['mot_gb_d']/2, p['mot_gb_l'], 40, center=False,
                  name=name+" reductor", color=C['gearbox'])
    gb.translate(z=-p['mot_gb_l'])
    boss = cylinder(3.5, 2.5, 24, center=False, name=name+" buje",
                    color=C['gearbox'])
    sh = cylinder(p['mot_shaft_d']/2, p['mot_shaft_l'], 24, center=False,
                  name=name+" eje", color=C['steel'])
    can = cylinder(p['mot_can_d']/2, p['mot_can_l'], 40, center=False,
                   name=name+" motor", color=C['motor'])
    can.translate(z=-p['mot_gb_l']-p['mot_can_l'])
    cap = cylinder(p['mot_can_d']/2, 2.5, 40, center=False, name=name+" tapa",
                   color=C['dark'])
    cap.translate(z=-p['mot_gb_l']-p['mot_can_l']-2.5)
    g.add(gb, boss, sh, can, cap)
    for s in (-1, 1):
        h = cylinder(2.6, 4, 16, center=False, color=C['gearbox'])
        h.translate(x=s*8.5, z=-4); g.add(h)
    if with_encoder:
        e = cylinder(p['enc_d']/2, p['enc_l'], 32, center=False,
                     name=name+" encoder", color=C['pcb'])
        e.translate(z=-p['mot_gb_l']-p['mot_can_l']-2.5-p['enc_l'])
        con = box(12, 5, 6, center=False, color=C['bb'])
        con.translate(-6, -2.5, -p['mot_gb_l']-p['mot_can_l']-2.5-p['enc_l']-6)
        g.add(e, con)
    return g


def wheel(name="rueda"):
    p = P
    R, W = p['wheel_d']/2, p['wheel_w']
    g = Group(name)
    prof = [(R-9.5, -W/2), (R-2.0, -W/2+1.5), (R, -W/2+5),
            (R, W/2-5), (R-2.0, W/2-1.5), (R-9.5, W/2)]
    g.add(revolve(prof, 56, name=name+" neumatico", color=C['tire']))
    for k in range(22):
        tt = box(3.4, 7.5, W*0.80, color=(0.17, 0.17, 0.19))
        tt.translate(R-2.0, 0, 0).rotz(k*360/22)
        g.add(tt.rename(name+" taco"))
    rim = revolve([(7.0, -W/2+3), (R-9.0, -W/2+3), (R-9.0, W/2-3), (7.0, W/2-3)],
                  48, name=name+" rin", color=C['rim'])
    hub = tube(11.0, p['axle_d']/2, W-4, 32, name=name+" cubo", color=C['rim'])
    g.add(rim, hub)
    for k in range(6):
        s = box(R-16, 5.5, W-9, name=name+" radio", color=C['rim'])
        s.translate((R-16)/2 + 7, 0, 0).rotz(k*60)
        g.add(s)
    for m in g.parts: m.rotx(90)
    return g


def bearing_block(name="chumacera"):
    p, d = P, D
    h = d['axle_z'] - d['plate_top']
    g = Group(name)
    body = prism(rounded_rect(26, 22, 5), 16, center=True,
                 name=name+" cuerpo", color=C['brg'])
    body.rotx(90); g.add(body)
    ped = box(26, 16, h+6, center=False, name=name+" pedestal", color=C['brg'])
    ped.translate(-13, -8, -h); g.add(ped)
    for s in (-1, 1):
        e = box(10, 16, 5, center=False, name=name+" oreja", color=C['brg'])
        e.translate(s*13 if s > 0 else -23, -8, -h); g.add(e)
    br = bearing(22, p['axle_d'], 7); br.rotx(90); g.add(br)
    return g


def knuckle(side=+1, name="mangueta"):
    """Mangueta con brazo de direccion. side=+1 izquierda.
    Origen = eje del perno maestro, z=0 a la altura del eje de rueda."""
    p, d = P, D
    g = Group(name)
    post = cylinder(7.0, 30, 28, center=False, name=name+" cuerpo",
                    color=C['knuckle'])
    post.translate(z=-6); g.add(post)
    # voladizo hasta el centro de la rueda
    stub = cylinder(p['axle_d']/2, d['stub']+11, 24, axis='y', center=False,
                    color=C['steel'])
    boss = cylinder(9.5, d['stub']-3, 24, axis='y', center=False,
                    color=C['knuckle'])
    if side < 0:
        for m in (stub, boss):
            m.V[:, 1] *= -1; m.F = m.F[:, ::-1].copy()
    g.add(stub.rename(name+" eje de rueda"), boss.rename(name+" voladizo"))
    # brazo de direccion (condicion Ackermann)
    ang = 180.0 + side*p['arm_ang']
    arm = prism(link_profile(p['arm_len'], 14, 9, 7), 7, center=False,
                name=name+" brazo", color=C['knuckle'])
    arm.rotz(ang).translate(z=p['link_z'] - d['axle_z'] - 3.5)
    g.add(arm)
    col = cylinder(4.5, d['axle_z']-p['link_z']+3, 20, center=False,
                   name=name+" columna", color=C['knuckle'])
    col.translate(z=p['link_z']-d['axle_z']); g.add(col)
    kp = cylinder(p['kingpin_d']/2, 46, 20, center=False,
                  name="perno maestro", color=C['steel'])
    kp.translate(z=-14); g.add(kp)
    return g


def link_part(length, name, color, t=7.0, we=13.0, wm=9.0, re=6.5):
    return prism(link_profile(length, we, wm, re), t, center=False,
                 name=name, color=color)


def bellcrank(name="palanca central"):
    """Palanca de direccion: cubo al eje del motor y dos pernos a bell_r."""
    p = P
    g = Group(name)
    r = p['bell_r']
    body = prism(np.array([(-9, -6.5), (r-1, -10.5), (r+9, -3.0),
                           (r+9, 3.0), (r-1, 10.5), (-9, 6.5)]), 8,
                 center=False, name=name, color=C['crank'])
    for s in (0, 180):
        b = prism(np.array([(-9, -6.5), (r-1, -10.5), (r+9, -3.0),
                            (r+9, 3.0), (r-1, 10.5), (-9, 6.5)]), 8,
                  center=False, name=name, color=C['crank'])
        b.rotz(s + 90); g.add(b)
    hub = tube(9.0, p['mot_shaft_d']/2, 14, 28, center=False,
               name=name+" cubo", color=C['crank'])
    g.add(hub)
    scr = cylinder(1.5, 12, 12, axis='x', center=False,
                   name=name+" prisionero", color=C['steel'])
    scr.translate(-9, 0, 7); g.add(scr)
    for s in (-1, 1):
        pin = cylinder(2.6, 16, 20, center=False, name=name+" perno",
                       color=C['steel'])
        pin.translate(0, s*r, -4); g.add(pin)
    return g


def breadboard(name="protoboard"):
    p = P
    g = Group(name)
    g.add(prism(rounded_rect(p['bb_l'], p['bb_w'], 3), p['bb_t'],
                center=False, name=name, color=C['bb']))
    ch = box(p['bb_l']-16, 7.6, 1.6, center=False, name=name+" canal",
             color=(0.86, 0.86, 0.83))
    ch.translate(-(p['bb_l']-16)/2, -3.8, p['bb_t']-1.6); g.add(ch)
    for s in (-1, 1):
        for k, cc in ((0, C['red']), (1, (0.2, 0.35, 0.75))):
            r = box(p['bb_l']-14, 0.9, 0.5, center=False, color=cc)
            r.translate(-(p['bb_l']-14)/2,
                        s*(p['bb_w']/2-3.0-k*2.6)-0.45, p['bb_t'])
            g.add(r.rename(name+" riel"))
    for i in range(30):
        x = -p['bb_l']/2 + 12 + i*(p['bb_l']-24)/29
        for yy in (-16, -11, 11, 16):
            h = box(1.1, 1.1, 0.8, center=True, color=(0.55, 0.55, 0.53))
            h.translate(x, yy, p['bb_t']-0.4)
            g.add(h.rename(name+" perforacion"))
    return g


def tang_nano(name="Tang Nano 9K"):
    p = P
    g = Group(name)
    g.add(prism(rounded_rect(p['fpga_l'], p['fpga_w'], 1.5), p['fpga_t'],
                center=False, name=name+" PCB", color=C['pcbf']))
    for lx, ly, lz, dx, dy, col, nm in [
            (9, 9, 1.1, -4.5, -4.5, C['dark'], " GW1NR-9"),
            (6, 5, 1.0, 6, -2.5, C['dark'], " flash"),
            (9, 7.5, 3.2, p['fpga_l']/2-6, -3.75, C['alu'], " USB-C"),
            (15, 6.5, 3.0, -p['fpga_l']/2+2, -3.25, C['alu'], " HDMI")]:
        b = box(lx, ly, lz, center=False, name=name+nm, color=col)
        b.translate(dx, dy, p['fpga_t']); g.add(b)
    for s in (-1, 1):
        for i in range(24):
            pin = box(0.64, 0.64, 11.5, center=False, color=(0.85, 0.78, 0.45))
            pin.translate(-29.2+i*2.54, s*10.16-0.32, -8.5)
            g.add(pin.rename(name+" pin"))
        strip = box(24*2.54, 2.5, 2.5, center=False, color=C['dark'])
        strip.translate(-30.0, s*10.16-1.25, -2.5)
        g.add(strip.rename(name+" tira"))
    for i in range(6):
        l = box(1.6, 0.8, 0.7, center=False, color=C['red'])
        l.translate(-14+i*3.2, 6, p['fpga_t']); g.add(l.rename(name+" LED"))
    return g


def hbridge(name="driver puente H"):
    g = Group(name)
    g.add(prism(rounded_rect(50, 44, 2), 1.6, center=False,
                name=name+" PCB", color=C['pcb']))
    hs = box(24, 22, 16, center=False, name=name+" disipador", color=C['alu'])
    hs.translate(-12, -11, 1.6); g.add(hs)
    for s in (-1, 1):
        t = box(6, 26, 9, center=False, name=name+" bornera",
                color=(0.15, 0.35, 0.65))
        t.translate(s*18-3, -13, 1.6); g.add(t)
    return g


def battery(name="bateria 12 V"):
    g = Group(name)
    g.add(prism(rounded_rect(105, 35, 4), 25, center=False, name=name,
                color=C['batt']))
    lbl = box(70, 0.5, 12, center=False, name=name+" etiqueta",
              color=(0.92, 0.92, 0.95))
    lbl.translate(-35, -17.8, 7); g.add(lbl)
    for s in (-1, 1):
        w_ = cylinder(2, 18, 12, axis='x', center=False,
                      color=C['red'] if s > 0 else C['dark'])
        w_.translate(52, s*6, 12); g.add(w_.rename(name+" cable"))
    return g


def standoff(h, name="separador"):
    g = Group(name)
    g.add(cylinder(3.0, h, 6, center=False, name=name, color=C['alu']))
    g.add(cylinder(1.6, h+9, 12, center=False, name=name+" M3",
                   color=C['steel']).translate(z=-4.5))
    return g


def motor_bracket(name="soporte motor"):
    """Escuadra que se atornilla a la cara del reductor (2 x M3 a 17 mm)
    y al chasis.  Origen = centro de la cara de salida, eje del motor en +Y."""
    d = D
    g = Group(name)
    h = d['axle_z'] - d['plate_top']
    cara = plate(np.array([(-17, -h), (17, -h), (17, 17), (10, 17),
                           (-10, 17), (-17, 17)]),
                 [circle_poly(0, 0, 3.5, 24),
                  circle_poly(-8.5, 0, 1.7, 14), circle_poly(8.5, 0, 1.7, 14)],
                 3.0, 0.0, name+" cara", C['orange'])
    cara.rotx(90)
    g.add(cara)
    pie = plate(rounded_rect(34, 18, 3), [circle_poly(-13, 0, 1.7, 14),
                                          circle_poly(13, 0, 1.7, 14)],
                4.0, 0.0, name+" pie", C['orange'])
    pie.translate(0, -12, -h)
    g.add(pie)
    return g


def motor_clamp(name="soporte motor"):
    g = Group(name)
    g.add(tube(16.5, 12.6, 12, 40, name=name+" abrazadera", color=C['orange']))
    base = box(40, 12, 8, center=False, name=name+" base", color=C['orange'])
    base.translate(-20, -6, -20.5); g.add(base)
    for s in (-1, 1):
        rib = box(6, 12, 12, center=False, name=name+" nervio", color=C['orange'])
        rib.translate(s*13-3, -6, -20.5); g.add(rib)
    return g


# ================================================== PLACAS DEL CHASIS ======

def plate_half_width(x, p=P):
    """Semiancho de la placa de chasis en funcion de x (perfil con pasos
    de rueda delanteros)."""
    if x <= p['arch_x0']: return p['w_rear']
    if x >= p['arch_x1']: return p['w_front']
    t = (x - p['arch_x0'])/(p['arch_x1'] - p['arch_x0'])
    return p['w_rear'] + t*(p['w_front'] - p['w_rear'])


def _plate_outline(p=P):
    x0, x1 = p['plate_x0'], p['plate_x1']
    wr, wf = p['w_rear'], p['w_front']
    a0, a1 = p['arch_x0'], p['arch_x1']
    top = [(x0+12, wr), (a0, wr), (a1, wf), (x1-18, wf), (x1, wf-14)]
    bot = [(x1, -(wf-14)), (x1-18, -wf), (a1, -wf), (a0, -wr),
           (x0+12, -wr), (x0, -(wr-12)), (x0, wr-12)]
    return np.array(bot + top)


def chassis_plate(name="placa de chasis"):
    p, d = P, D
    holes = [
        rect_poly(d['rear_x'], p['gear_y'], 54, 16),        # paso de la corona
        circle_poly(p['bell_x'], 0, 6.0, 20),               # eje de direccion
        rect_poly(-38, -30, 28, 20),                        # paso de cableado
        rect_poly(58, 0, 22, 34),                           # aligeramiento
    ]
    for sx in (-1, 1):
        for sy in (-1, 1):
            holes.append(circle_poly(p['deck_cx']+sx*(p['deck_l']/2-12),
                                     sy*(p['deck_w']/2-5), 1.7, 12))
    return plate(_plate_outline(), holes, p['plate_t'], p['plate_z'],
                 name, C['plate'])


def deck_plate(name="deck de electronica"):
    p = P
    outer = rounded_rect(p['deck_l'], p['deck_w'], 8)
    holes = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            holes.append(circle_poly(sx*(p['deck_l']/2-12),
                                     sy*(p['deck_w']/2-5), 1.7, 12))
    holes.append(rect_poly(p['deck_l']/2-34, 0, 16, 30))
    return plate(outer, holes, p['deck_t'], 0, name, C['deck']) \
        .translate(p['deck_cx'], 0, D['deck_z'])


# ================================================== ENSAMBLE COMPLETO ======

def _link_between(p0, p1, name, color, z=None, t=6.0):
    z = P['link_z'] if z is None else z
    L = float(np.linalg.norm(np.asarray(p1) - np.asarray(p0)))
    m = link_part(L, name, color, t=t, we=13, wm=9, re=6.5)
    ang = np.degrees(np.arctan2(p1[1]-p0[1], p1[0]-p0[0]))
    return m.rotz(ang).translate(p0[0], p0[1], z)


def build(phi=0.0):
    """Ensamble completo. phi = angulo de la palanca de direccion [grados]."""
    p, d = P, D
    A = Group("carro")

    # ---------------- chasis, deck y electronica ----------------------
    A.add(chassis_plate(), deck_plate())
    for sx in (-1, 1):
        for sy in (-1, 1):
            s = standoff(p['deck_h'])
            s.transform(lambda m: m.translate(p['deck_cx']+sx*(p['deck_l']/2-12),
                                              sy*(p['deck_w']/2-5), d['plate_top']))
            A.add(s)
    bb = breadboard()
    bb.transform(lambda m: m.translate(p['deck_cx'], 0, d['deck_z']+p['deck_t']))
    A.add(bb)
    tn = tang_nano()
    tn.transform(lambda m: m.translate(p['deck_cx']-18, 0,
                                       d['deck_z']+p['deck_t']+p['bb_t']+8.5))
    A.add(tn)
    bt = battery()
    bt.transform(lambda m: m.translate(-2, 0, d['plate_top']))
    A.add(bt)
    hb = hbridge()
    hb.transform(lambda m: m.translate(-52, -26, d['plate_top']))
    A.add(hb)

    # ---------------- traccion trasera --------------------------------
    axle = cylinder(p['axle_d']/2, 2*(p['track']/2+7), 28, axis='y',
                    center=True, name="eje trasero", color=C['steel'])
    axle.translate(d['rear_x'], 0, d['axle_z']); A.add(axle)
    for s in (-1, 1):
        bl = bearing_block()
        bl.transform(lambda m: m.translate(d['rear_x'], s*p['brg_y'], d['axle_z']))
        A.add(bl)
    cor = gear(p['module'], p['z_corona'], p['gear_w'], bore=p['axle_d'],
               name="corona z24", color=C['gear'])
    cor.rotx(90).translate(d['rear_x'], p['gear_y'], d['axle_z']); A.add(cor)
    pin = gear(p['module'], p['z_pinon'], p['gear_w'], bore=p['mot_shaft_d'],
               name="pinon z12", color=C['gear'])
    pin.rotx(90).translate(d['mot_x'], p['gear_y'], d['axle_z']); A.add(pin)
    mt = jga25(True, "motor traccion")
    mt.transform(lambda m: m.rotx(-90).translate(d['mot_x'], p['gear_y']-7.5,
                                                 d['axle_z']))
    A.add(mt)
    esc = motor_bracket("soporte motor traccion")
    esc.transform(lambda m: m.translate(d['mot_x'], p['gear_y']-7.5, d['axle_z']))
    A.add(esc)
    for s in (-1, 1):
        w = wheel("rueda trasera")
        w.transform(lambda m: m.translate(d['rear_x'], s*p['track']/2, d['axle_z']))
        A.add(w)

    # ---------------- direccion delantera ------------------------------
    beam = box(16, 2*(p['kingpin_y']+6), 12, center=True,
               name="viga eje delantero", color=C['alu'])
    beam.translate(d['front_x'], 0, d['axle_z']); A.add(beam)
    for s in (-1, 1):
        up = box(16, 12, d['plate_z']-d['axle_z']-6+2, center=False,
                 name="soporte viga", color=C['alu'])
        up.translate(d['front_x']-8, s*26-6, d['axle_z']+6); A.add(up)

    sol = STEER.solve(phi)
    BL, BR, dL, dR, PL, PR = sol
    for s, ang, B, Pn in ((+1, dL, BL, PL), (-1, dR, BR, PR)):
        k = knuckle(s)
        k.transform(lambda m, a=ang, ss=s: m.rotz(a).translate(
            d['front_x'], ss*p['kingpin_y'], d['axle_z']))
        A.add(k)
        w = wheel("rueda delantera")
        w.transform(lambda m, a=ang, ss=s: m
                    .translate(0, ss*d['stub'], 0).rotz(a)
                    .translate(d['front_x'], ss*p['kingpin_y'], d['axle_z']))
        A.add(w)
        A.add(_link_between(Pn, B, "biela de direccion", C['link']))
    bc = bellcrank()
    bc.transform(lambda m: m.rotz(phi).translate(p['bell_x'], 0, p['link_z']-4))
    A.add(bc)
    ms = jga25(True, "motor direccion")
    ms.transform(lambda m: m.rotx(180).translate(p['bell_x'], 0, d['plate_top']))
    A.add(ms)
    for s in (-1, 1):                                   # topes mecanicos
        st_ = cylinder(3.5, 11, 16, center=False, name="tope mecanico",
                       color=C['red'])
        st_.translate(p['bell_x']-24, s*22, p['link_z']-2); A.add(st_)
    return A
