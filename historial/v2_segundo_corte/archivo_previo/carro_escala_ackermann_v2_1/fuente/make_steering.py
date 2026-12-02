"""Laminas de la direccion Ackermann v2 (palanca central + 2 bielas)
y verificacion de holguras."""
import os, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon
import model as M
import clearance as CL
from geom import *
from render import Scene, Annotator, _font
from views import fit_camera, fit_ortho, bounds
from PIL import Image, ImageDraw

OUT = "out"
P, D, C, ST = M.P, M.D, M.C, M.STEER
AZUL, ROJO, VERDE, GRIS = "#1f4e79", "#c0392b", "#1e8449", "#7f8c8d"
OLIVA, MOR = "#8a8420", "#8e44ad"
MET = ST.metrics(96.0, 0.5, 30.0)
SEG = MET['seg']


def front_only(A):
    keep = ("viga", "mangueta", "perno maestro", "rueda delantera", "biela",
            "palanca", "motor direccion", "tope")
    return [m for m in A.parts if any(m.name.startswith(k) for k in keep)]


# ---------------------------------------------------- RENDER A TOPE -------
def locks():
    phi = P['phi_max']
    cases = [("TOPE A LA DERECHA", +phi), ("RUEDAS RECTAS", 0.0),
             ("TOPE A LA IZQUIERDA", -phi)]
    W, H = 660, 730
    tiles = []
    for title, ph in cases:
        A = M.build(ph)
        parts = front_only(A)
        _, _, dL, dR, _, _ = ST.solve(ph)
        sc = Scene(W, H, ss=2); sc.add(parts); sc.shadow = False
        cam = fit_ortho(parts, 270, 89.9, W, H, margin=1.16)
        im = sc.render(cam)
        an = Annotator(im, sc, cam)
        an.d.text((20, 16), title, font=_font(21, True), fill=(16, 20, 28))
        an.d.text((20, 44), f"palanca {ph:+.0f} grados     "
                  f"rueda izq {dL:+.1f}     rueda der {dR:+.1f}",
                  font=_font(15), fill=(96, 104, 120))
        tiles.append(an.im)
    sheet = Image.new("RGB", (3*W, H+96), (250, 250, 252))
    for i, t in enumerate(tiles): sheet.paste(t, (i*W, 96))
    d = ImageDraw.Draw(sheet)
    d.text((28, 22), "Direccion Ackermann - planta del tren delantero",
           font=_font(30, True), fill=(16, 20, 28))
    d.text((28, 62), "Un solo JGA25-370 gira la palanca central; las dos bielas "
           "empujan cada mangueta. La rueda interior siempre gira mas que la exterior.",
           font=_font(17), fill=(96, 104, 120))
    sheet.save(f"{OUT}/07_direccion_topes.png")
    print("   07_direccion_topes.png")


# ------------------------------------------------- ESQUEMA CINEMATICO -----
def _draw_linkage(ax, phi, lw=2.4, alpha=1.0, mono=None, wheels=True):
    BL, BR, dL, dR, PL, PR = ST.solve(phi)
    cA = mono or AZUL; cR = mono or OLIVA; cM = mono or MOR
    seg = lambda a, b, c, w=lw: ax.plot([a[0], b[0]], [a[1], b[1]], color=c,
                                        lw=w, alpha=alpha, zorder=3,
                                        solid_capstyle='round')
    seg(ST.KL, BL, cA); seg(ST.KR, BR, cA)          # brazos de mangueta
    seg(PL, BL, cR);    seg(PR, BR, cR)             # bielas
    seg(PL, PR, cM, lw*1.3)                         # palanca central
    for p_ in (ST.KL, ST.KR, BL, BR, PL, PR):
        ax.add_patch(Circle(p_, 2.6, fc='white',
                            ec=mono or "#111827", lw=1.3, zorder=4))
    ax.add_patch(Circle(ST.O, 3.2, fc=mono or MOR, ec='white', lw=1.2, zorder=5))
    if wheels:
        R, hw = P['wheel_d']/2, P['wheel_w']/2
        for K, ang, s in ((ST.KL, dL, +1), (ST.KR, dR, -1)):
            Q = CL.wheel_corners(K[0], K[1], s*D['stub'], R, hw, ang)
            c = Q.mean(0); a_ = np.arctan2(Q[:, 1]-c[1], Q[:, 0]-c[0])
            ax.add_patch(Polygon(Q[np.argsort(a_)], closed=True,
                                 fc=mono or "#111827", alpha=alpha*0.30,
                                 ec='none', zorder=2))
    return dL, dR


def kinematics():
    fig = plt.figure(figsize=(16.4, 12.4), dpi=105)
    fig.patch.set_facecolor("white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.62, 1.0], hspace=0.26,
                          wspace=0.22, left=0.05, right=0.975, top=0.885,
                          bottom=0.065)

    ax = fig.add_subplot(gs[0, :])
    xs = np.arange(P['plate_x0'], P['plate_x1']+1, 1.0)
    wp = np.array([M.plate_half_width(x) for x in xs])
    ax.fill_between(xs, -wp, wp, color="#dfe4ea", ec="#aeb6c2", lw=1.2,
                    zorder=0, label="placa de chasis")
    _draw_linkage(ax, +P['phi_max'], lw=1.8, alpha=.9, mono="#c3cad4")
    _draw_linkage(ax, -P['phi_max'], lw=1.8, alpha=.9, mono="#c3cad4")
    _draw_linkage(ax, 0.0, lw=3.0)
    for K in (ST.KL, ST.KR):
        ax.plot([D['rear_x'], K[0]], [0, K[1]], '--', color="#c7cdd6", lw=1.0,
                zorder=1)
    lbl = [("perno maestro", ST.KL, (16, 22)),
           (f"brazo de mangueta\n{P['arm_len']:.0f} mm a {P['arm_ang']:.1f} grados",
            (ST.KL + ST.B0L)/2, (-30, 42)),
           (f"biela  {ST.tie:.2f} mm", (ST.B0L + ST.P0L)/2, (-14, 38)),
           (f"palanca central\npernos a {P['bell_r']:.0f} mm", ST.O, (56, 32)),
           ("motor de direccion JGA25-370", ST.O, (26, -42))]
    for t, p_, off in lbl:
        ax.annotate(t, p_, textcoords="offset points", xytext=off,
                    fontsize=10.5, color="#1f2937", ha='center',
                    arrowprops=dict(arrowstyle='-', color="#9ca3af", lw=.9))
    ax.text(-128, -86, "las prolongaciones de los brazos (linea de trazos) se cortan "
            "en el centro del eje trasero: condicion de Ackermann",
            fontsize=10.5, color="#6b7280")
    ax.set_aspect('equal'); ax.set_xlim(-136, 160); ax.set_ylim(-94, 94)
    ax.set_xlabel("x [mm]  (adelante ->)"); ax.set_ylabel("y [mm]")
    ax.set_title("a)  Mecanismo de direccion en planta - recto y ambos topes, "
                 "sobre la silueta del chasis",
                 loc='left', fontsize=13.5, fontweight='bold', pad=10)
    ax.grid(alpha=.16); [s.set_visible(False) for s in ax.spines.values()]

    ax2 = fig.add_subplot(gs[1, 0])
    m = SEG[:, 3] > 0.3
    out = SEG[m, 3]; inn = np.abs(SEG[m, 4])
    ide = np.array([abs(ST.ideal_inner(o)) for o in out])
    o = np.argsort(out)
    ax2.plot(out[o], inn[o], color=AZUL, lw=2.8, label="mecanismo real")
    ax2.plot(out[o], ide[o], '--', color=ROJO, lw=2.0, label="Ackermann ideal")
    ax2.plot(out[o], out[o], ':', color=GRIS, lw=1.6, label="sin Ackermann (paralelo)")
    ax2.set_xlabel("angulo de la rueda exterior [grados]")
    ax2.set_ylabel("angulo de la rueda interior [grados]")
    ax2.set_title(f"b)  Error Ackermann   RMS = {MET['rms']:.2f} grados",
                  loc='left', fontsize=13.5, fontweight='bold', pad=10)
    ax2.legend(frameon=False, fontsize=10.5, loc='upper left')
    ax2.grid(alpha=.25); [s.set_visible(False) for s in ax2.spines.values()]

    ax3 = fig.add_subplot(gs[1, 1])
    T = MET['table']
    k = np.abs(T[:, 0]) <= P['phi_max'] + 6
    ax3.plot(T[k, 0], T[k, 1], color=AZUL, lw=2.6, label="rueda izquierda")
    ax3.plot(T[k, 0], T[k, 2], color=VERDE, lw=2.6, label="rueda derecha")
    for s in (-1, 1):
        ax3.axvline(s*P['phi_max'], color=ROJO, ls='--', lw=1.4)
        ax3.annotate(f"tope {s*P['phi_max']:+.0f}", (s*P['phi_max'], 33),
                     fontsize=10, color=ROJO, ha='center')
    ax3.axhline(0, color="#9ca3af", lw=.9); ax3.axvline(0, color="#9ca3af", lw=.9)
    ax3.set_xlabel("giro de la palanca central [grados]")
    ax3.set_ylabel("angulo de la rueda [grados]")
    ax3.set_ylim(-38, 38)
    ax3.set_title("c)  Respuesta del mando (joystick -> palanca -> ruedas)",
                  loc='left', fontsize=13.5, fontweight='bold', pad=10)
    ax3.legend(frameon=False, fontsize=10.5, loc='lower right')
    ax3.grid(alpha=.25); [s.set_visible(False) for s in ax3.spines.values()]

    fig.text(0.05, 0.955, "Direccion Ackermann de palanca central y dos bielas",
             fontsize=22, fontweight='bold', color="#111827")
    fig.text(0.05, 0.922,
             f"Distancia entre ejes {P['wheelbase']:.0f} mm | via {P['track']:.0f} mm | "
             f"rueda exterior {MET['outer_L']:.1f} grados | rueda interior "
             f"{MET['inner_max']:.1f} grados | radio de giro {MET['R_L']:.0f} mm "
             f"igual a ambos lados",
             fontsize=12.5, color="#6b7280")
    fig.savefig(f"{OUT}/08_cinematica_direccion.png", facecolor="white")
    plt.close(fig)
    print("   08_cinematica_direccion.png")


# ------------------------------------------------------- HOLGURAS ---------
def clearances():
    fig = plt.figure(figsize=(16.0, 9.8), dpi=105)
    fig.patch.set_facecolor("white")
    gs = fig.add_gridspec(2, 1, height_ratios=[1.55, 1.0], hspace=0.32,
                          left=0.06, right=0.975, top=0.87, bottom=0.08)

    rep = CL.report(ST, P['wheel_d'], P['wheel_w'], P['track'], SEG,
                    M.plate_half_width, P['plate_x0'], P['plate_x1'], 0.5)

    ax = fig.add_subplot(gs[0])
    xs = np.arange(P['plate_x0'], P['plate_x1']+1, 1.0)
    wp = np.array([M.plate_half_width(x) for x in xs])
    ax.fill_between(xs, -wp, wp, color="#dfe4ea", ec="#8b93a1", lw=1.4,
                    zorder=2, label="placa de chasis")
    polys = CL.wheel_polys(ST, P['wheel_d'], P['wheel_w'], P['track'], SEG[::6])
    for Q in polys:
        c = Q.mean(0); a_ = np.arctan2(Q[:, 1]-c[1], Q[:, 0]-c[0])
        ax.add_patch(Polygon(Q[np.argsort(a_)], closed=True, fc="#3b82f6",
                             alpha=.10, ec="#93c5fd", lw=.7, zorder=1))
    for s in (-1, 1):
        ax.add_patch(Polygon([[D['rear_x']-32.5, s*(P['track']/2-13.5)],
                              [D['rear_x']+32.5, s*(P['track']/2-13.5)],
                              [D['rear_x']+32.5, s*(P['track']/2+13.5)],
                              [D['rear_x']-32.5, s*(P['track']/2+13.5)]],
                             closed=True, fc="#94a3b8", alpha=.35,
                             ec="#64748b", lw=1.0, zorder=1))
    ok = np.isfinite(rep['env'])
    ax.plot(rep['xs'][ok],  rep['env'][ok], color=ROJO, lw=2.2, zorder=3,
            label="envolvente barrida por la rueda directriz")
    ax.plot(rep['xs'][ok], -rep['env'][ok], color=ROJO, lw=2.2, zorder=3)
    gg = np.where(ok, rep['gap'], 1e9)
    i = int(np.argmin(gg))
    ax.annotate(f"holgura minima {rep['min_gap']:.1f} mm\nen x = {rep['xs'][i]:.0f} mm",
                (rep['xs'][i], rep['env'][i]), textcoords="offset points",
                xytext=(-40, 52), fontsize=11, color=ROJO, ha='center',
                arrowprops=dict(arrowstyle='->', color=ROJO, lw=1.4))
    ax.set_aspect('equal'); ax.set_xlim(P['plate_x0']-12, P['plate_x1']+12)
    ax.set_ylim(-100, 100)
    ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
    ax.legend(frameon=False, fontsize=10.5, loc='lower left')
    ax.set_title("a)  Envolvente barrida por las ruedas frente a la silueta del chasis",
                 loc='left', fontsize=13.5, fontweight='bold', pad=10)
    ax.grid(alpha=.16); [s.set_visible(False) for s in ax.spines.values()]

    ax2 = fig.add_subplot(gs[1])
    g = np.where(ok, rep['gap'], np.nan)
    ax2.plot(rep['xs'], g, color=AZUL, lw=2.4)
    ax2.axhline(0, color=ROJO, lw=1.6)
    ax2.axhline(6, color=VERDE, ls='--', lw=1.4)
    ax2.fill_between(rep['xs'], 0, g, where=np.isfinite(g), color="#dbeafe", alpha=.7)
    ax2.annotate("interferencia", (P['plate_x0']+8, -2.0), fontsize=10, color=ROJO)
    ax2.annotate("holgura objetivo 6 mm", (P['plate_x0']+8, 7.2), fontsize=10,
                 color=VERDE)
    ax2.set_xlabel("x [mm]"); ax2.set_ylabel("holgura rueda-chasis [mm]")
    ax2.set_ylim(-5, 34)
    ax2.set_title("b)  Holgura entre el neumatico y el borde del chasis",
                  loc='left', fontsize=13.5, fontweight='bold', pad=10)
    ax2.grid(alpha=.25); [s.set_visible(False) for s in ax2.spines.values()]

    fig.text(0.06, 0.955, "Verificacion de holguras",
             fontsize=22, fontweight='bold', color="#111827")
    fig.text(0.06, 0.921,
             f"Barrido completo de la direccion (+/-{P['phi_max']:.0f} grados de "
             f"palanca) contra el perfil real del chasis.  Minimo "
             f"{rep['min_gap']:.1f} mm.",
             fontsize=12.5, color="#6b7280")
    fig.savefig(f"{OUT}/10_holguras.png", facecolor="white")
    plt.close(fig)
    print("   10_holguras.png  (min %.2f mm)" % rep['min_gap'])


# ------------------------------------------------ TRANSMISION TRASERA -----
def rear():
    A = M.build(0.0)
    keep = ("placa de chasis", "eje trasero", "chumacera", "corona", "pinon",
            "motor traccion", "soporte motor traccion", "rueda trasera")
    parts = [m for m in A.parts if any(m.name.startswith(k) for k in keep)]
    W, H = 1500, 1000
    sc = Scene(W, H, ss=2); sc.add(parts); sc.shadow = True; sc.ground_z = 0.0
    cam = fit_camera(parts, az=132, el=26, fov=26, margin=1.24, W=W, H=H,
                     shift=(0, -10))
    im = sc.render(cam)
    an = Annotator(im, sc, cam)
    an.title("Transmision trasera - traccion",
             "1 x JGA25-370 12 V -> pinon z12 -> corona z24 -> eje rigido D8")
    an.leader((D['mot_x'], -20, D['axle_z']+13), (250, 300), "Motor JGA25-370")
    an.leader((D['mot_x'], P['gear_y'], D['axle_z']), (250, 380), "Pinon z12  m1,5")
    an.leader((D['rear_x'], P['gear_y'], D['axle_z']-16), (1150, 380),
              "Corona z24  m1,5")
    an.leader((D['rear_x'], P['brg_y'], D['axle_z']), (1150, 300),
              "Soporte de rodamiento")
    an.leader((D['rear_x'], -30, D['axle_z']), (1150, 620), "Eje rigido D8")
    an.note([
        f"Distancia entre centros {D['cd']:.1f} mm | relacion i = {D['ratio']:.1f}",
        "Eje rigido: las dos ruedas traseras giran solidarias (sin diferencial).",
        "Con un JGA25-370 de 130 rpm: 65 rpm en la rueda = 0,22 m/s y el doble de par.",
    ])
    an.save(f"{OUT}/09_transmision_trasera.png")
    print("   09_transmision_trasera.png")


if __name__ == "__main__":
    import sys
    fn = {"locks": locks, "kin": kinematics, "rear": rear, "clr": clearances}
    for a in (sys.argv[1:] or list(fn)):
        fn[a]()
