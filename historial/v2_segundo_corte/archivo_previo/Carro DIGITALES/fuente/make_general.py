"""Renders generales del vehiculo: hero, vistas ortogonales, despiece."""
import os, numpy as np
import model as M
from geom import *
from render import Scene, Camera, orbit_eye, Annotator
from views import fit_camera, fit_ortho, bounds

OUT = "out"
os.makedirs(OUT, exist_ok=True)
P, D, C = M.P, M.D, M.C


def scene(parts, w=1600, h=1050, shadow=True, ss=2):
    sc = Scene(w, h, ss=ss)
    sc.add(parts)
    sc.shadow = shadow
    sc.ground_z = 0.0
    return sc


# --------------------------------------------------------------- HERO -----
def hero():
    A = M.build()
    sc = scene(A.parts, 1700, 980)
    cam = fit_camera(A.parts, az=36, el=19, fov=25, margin=1.19,
                     W=1700, H=980, shift=(0, -10))
    im = sc.render(cam)
    an = Annotator(im, sc, cam)
    an.title("Carro a escala - chasis FPGA",
             "Traccion trasera por engranajes + direccion Ackermann de bielas | "
             "2 x JGA25-370 12 V | Tang Nano 9K")
    an.leader((D['mot_x'], -24, D['axle_z']+11), (1330, 560),
              "Motor de traccion JGA25-370")
    an.leader((D['rear_x'], P['gear_y']-4, D['axle_z']+18), (1330, 470),
              "Transmision z12 / z24   i = 2,0")
    an.leader((P['bell_x']-11, 0, D['plate_top']+42), (300, 300),
              "Motor de direccion JGA25-370")
    an.leader((D['front_x']-6, P['kingpin_y'], D['axle_z']+4), (300, 380),
              "Mangueta + perno maestro")
    an.leader((D['deck_cx']-18, 0, D['deck_z']+P['deck_t']+P['bb_t']+11),
              (700, 175), "Tang Nano 9K sobre protoboard 190 mm")
    an.leader((10, -17, D['plate_top']+22), (1330, 660), "Bateria 12 V")
    an.note([
        f"Largo total 280 mm | Ancho total 177 mm | Alto 93 mm",
        f"Distancia entre ejes {P['wheelbase']:.0f} mm | Via {P['track']:.0f} mm | "
        f"Ruedas D{P['wheel_d']:.0f} x {P['wheel_w']:.0f} mm",
        f"Despeje al suelo {P['plate_z']:.0f} mm",
    ])
    an.save(f"{OUT}/01_general.png")


# ----------------------------------------------------- VISTAS ORTOGONALES -
def ortho_views():
    A = M.build()
    W, H = 1700, 1150
    specs = [("PLANTA (vista superior)", 90, 89.9),
             ("ALZADO LATERAL (costado izquierdo)", 90, 0.0),
             ("VISTA FRONTAL", 0.001, 0.0),
             ("VISTA POSTERIOR", 180, 0.0)]
    names = ['planta', 'lateral', 'frontal', 'posterior']
    lo, hi = bounds(A.parts)
    for i, (title, az, el) in enumerate(specs, 1):
        sc = scene(A.parts, W, H, shadow=False)
        sc.outline = True
        cam = fit_ortho(A.parts, az, el, W, H, margin=1.34)
        im = sc.render(cam)
        an = Annotator(im, sc, cam)
        an.title(title, "Cotas en milimetros")
        x0, y0, x1, y1 = an.bbox_screen(A.parts)
        if i == 1:      # planta
            an.dim_h((D['rear_x'], 0, 0), (D['front_x'], 0, 0), y0-52,
                     f"Distancia entre ejes  {P['wheelbase']:.0f}")
            an.dim_h((lo[0], 0, 0), (hi[0], 0, 0), y1+64,
                     f"Largo total  {hi[0]-lo[0]:.0f}")
            an.dim_v((D['front_x'], -P['track']/2, 0),
                     (D['front_x'], P['track']/2, 0), x1+58, f"Via  {P['track']:.0f}")
            an.dim_v((0, -hi[1], 0), (0, hi[1], 0), x0-58,
                     f"Ancho  {2*hi[1]:.0f}")
            an.leader((D['deck_cx'], P['bb_w']/2-6, D['deck_z']+12), (250, 300),
                      f"Protoboard {P['bb_l']:.0f} x {P['bb_w']:.0f}", size=15)
        elif i == 2:    # alzado lateral
            an.dim_v((lo[0], 0, 0), (lo[0], 0, hi[2]), x0-58, f"Alto  {hi[2]:.0f}")
            an.dim_h((D['rear_x'], 0, 0), (D['front_x'], 0, 0), y1+64,
                     f"Distancia entre ejes  {P['wheelbase']:.0f}")
            an.dim_v((0, 0, 0), (0, 0, P['plate_z']), x1+58,
                     f"Despeje  {P['plate_z']:.0f}", size=15)
            an.dim_v((-40, 0, D['plate_top']), (-40, 0, D['deck_z']), x1+140,
                     f"Deck  {P['deck_h']:.0f}", size=15)
            an.leader((D['front_x'], 0, D['axle_z']), (1230, 700),
                      f"Ejes a {D['axle_z']:.1f} del suelo", size=15)
        elif i == 3:    # frontal
            an.dim_h((D['front_x'], -P['track']/2, 0),
                     (D['front_x'], P['track']/2, 0), y1+64,
                     f"Via delantera  {P['track']:.0f}")
            an.dim_h((D['front_x'], -P['kingpin_y'], D['axle_z']),
                     (D['front_x'], P['kingpin_y'], D['axle_z']), y0-52,
                     f"Pernos maestros  {2*P['kingpin_y']:.0f}", size=15)
            an.dim_v((D['front_x'], 0, 0), (D['front_x'], 0, hi[2]), x1+58,
                     f"Alto  {hi[2]:.0f}")
        else:           # posterior
            an.dim_h((D['rear_x'], -P['track']/2, 0),
                     (D['rear_x'], P['track']/2, 0), y1+64,
                     f"Via trasera  {P['track']:.0f}")
            an.dim_v((D['rear_x'], 0, 0), (D['rear_x'], 0, hi[2]), x1+58,
                     f"Alto  {hi[2]:.0f}")
            an.leader((D['rear_x'], P['gear_y'], D['axle_z']-16), (1230, 700),
                      "Corona z24 sobre eje rigido D8", size=15)
        an.save(f"{OUT}/0{i+1}_vista_{names[i-1]}.png")


# ------------------------------------------------------------ DESPIECE ----
def exploded():
    """Vista explotada: separa los subconjuntos a lo largo de Z y X."""
    A = M.build()
    rules = [
        (("protoboard", "Tang Nano"), (0, 0, 105)),
        (("deck de electronica", "separador"), (0, 0, 62)),
        (("bateria", "driver"), (0, 0, 30)),
        (("motor traccion", "soporte motor traccion"), (-45, -40, 46)),
        (("pinon",), (-45, -12, 46)),
        (("corona",), (0, 46, 0)),
        (("eje trasero", "chumacera"), (-70, 0, 0)),
        (("rueda trasera",), (-118, 0, 0)),
        (("motor direccion", "soporte motor direccion"), (78, 0, 30)),
        (("palanca central",), (74, 0, -16)),
        (("biela de direccion",), (30, 30, -34)),
        
        (("mangueta", "perno maestro"), (52, 26, -8)),
        (("rueda delantera",), (110, 0, 0)),
        (("viga eje delantero", "soporte viga"), (34, 0, 0)),
        (("tope mecanico",), (30, 0, -20)),
    ]
    for m in A.parts:
        for keys, off in rules:
            if any(m.name.startswith(k) for k in keys):
                s = 1.0
                if m.name.startswith("rueda") or m.name.startswith("mangueta"):
                    s = 1.0
                sgn = np.sign(m.center()[1]) if abs(m.center()[1]) > 8 else 1.0
                m.translate(off[0], off[1]*sgn, off[2])
                break
    W, H = 1750, 1150
    sc = scene(A.parts, W, H, shadow=False)
    cam = fit_camera(A.parts, az=38, el=20, fov=25, margin=1.24, W=W, H=H)
    im = sc.render(cam)
    an = Annotator(im, sc, cam)
    an.title("Despiece del conjunto", "Orden de montaje sugerido de abajo hacia arriba")
    an.save(f"{OUT}/06_despiece.png")


if __name__ == "__main__":
    import sys
    fn = {"hero": hero, "ortho": ortho_views, "exp": exploded}
    for a in (sys.argv[1:] or list(fn)):
        print("->", a); fn[a]()
