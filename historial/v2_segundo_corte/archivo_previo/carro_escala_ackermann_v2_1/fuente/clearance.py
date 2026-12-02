"""Analisis de holguras: envolvente barrida por las ruedas frente al chasis."""
import numpy as np


def wheel_corners(kx, ky, offset, R, halfw, delta_deg):
    """4 esquinas en planta de una rueda girada delta alrededor del perno
    maestro (kx, ky).  offset = distancia lateral del centro de rueda al perno."""
    a = np.radians(delta_deg)
    Rm = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    pts = []
    for dx in (-R, R):
        for dy in (-halfw, halfw):
            pts.append(Rm @ np.array([dx, offset + dy]) + np.array([kx, ky]))
    return np.array(pts)


def wheel_polys(st, wheel_d, wheel_w, track, seg):
    """Contornos de las dos ruedas delanteras para cada estado del barrido."""
    R, hw = wheel_d/2, wheel_w/2
    oL = track/2 - st.kp_y
    out = []
    for row in seg:
        out.append(wheel_corners(st.front_x,  st.kp_y,  oL, R, hw, row[1]))
        out.append(wheel_corners(st.front_x, -st.kp_y, -oL, R, hw, row[2]))
    return out


def inner_envelope(polys, xs):
    """Para cada x, el |y| minimo alcanzado por el borde interior de las ruedas.
    Devuelve inf donde la rueda no cubre esa x."""
    env = np.full(len(xs), np.inf)
    for P in polys:
        n = len(P)
        # ordenar las 4 esquinas en un cuadrilatero convexo
        c = P.mean(0)
        ang = np.arctan2(P[:, 1]-c[1], P[:, 0]-c[0])
        Q = P[np.argsort(ang)]
        for i in range(len(Q)):
            a, b = Q[i], Q[(i+1) % len(Q)]
            if abs(b[0]-a[0]) < 1e-9: continue
            lo, hi = (a, b) if a[0] < b[0] else (b, a)
            m = (xs >= lo[0]) & (xs <= hi[0])
            if not m.any(): continue
            t = (xs[m]-lo[0])/(hi[0]-lo[0])
            y = np.abs(lo[1] + t*(hi[1]-lo[1]))
            env[m] = np.minimum(env[m], y)
    return env


def report(st, wheel_d, wheel_w, track, seg, plate_profile, x0, x1, step=1.0):
    """plate_profile(x) -> semiancho de la placa en esa x."""
    xs = np.arange(x0, x1+step, step)
    polys = wheel_polys(st, wheel_d, wheel_w, track, seg)
    env = inner_envelope(polys, xs)
    w = np.array([plate_profile(x) for x in xs])
    gap = env - w
    m = np.isfinite(env)
    return dict(xs=xs, env=env, w=w, gap=gap,
                min_gap=float(gap[m].min()) if m.any() else np.inf,
                x_min=float(xs[m][np.argmin(gap[m])]) if m.any() else 0.0)
