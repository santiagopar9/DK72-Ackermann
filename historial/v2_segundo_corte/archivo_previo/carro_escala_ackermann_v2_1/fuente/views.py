"""Utilidades de encuadre y vistas."""
import numpy as np
from render import Scene, Camera, orbit_eye, Annotator


def bounds(parts):
    V = np.vstack([p.V for p in parts])
    return V.min(0), V.max(0)


def fit_camera(parts, az=35, el=24, fov=26, margin=1.06, target=None,
               W=1500, H=1000, shift=(0.0, 0.0)):
    """Camara en perspectiva que llena el encuadre (ajuste iterativo)."""
    lo, hi = bounds(parts)
    tgt = np.array(target if target is not None else (lo+hi)/2, float)
    R = float(np.linalg.norm(hi-lo)/2)
    V = np.vstack([p.V for p in parts])
    Vh = np.hstack([V, np.ones((len(V), 1))])
    dist = R/np.tan(np.radians(fov/2))*1.6
    cam = None
    for _ in range(24):
        cam = Camera(orbit_eye(tgt, dist, az, el), tgt, fov=fov)
        Pc = (Vh @ cam.V.T)[:, :3]
        z = np.maximum(-Pc[:, 2], 1e-6)
        f = (H/2)/np.tan(np.radians(fov)/2)
        sx = np.abs(f*Pc[:, 0]/z).max()/(W/2)
        sy = np.abs(f*Pc[:, 1]/z).max()/(H/2)
        s = max(sx, sy)*margin
        if abs(s - 1.0) < 0.005: break
        dist *= (1 + (s - 1.0)*0.85)
    # recentrar
    Pc = (Vh @ cam.V.T)[:, :3]
    z = np.maximum(-Pc[:, 2], 1e-6)
    f = (H/2)/np.tan(np.radians(fov)/2)
    px, py = f*Pc[:, 0]/z, f*Pc[:, 1]/z
    cx = (px.max()+px.min())/2/f*dist + shift[0]
    cy = (py.max()+py.min())/2/f*dist + shift[1]
    right, upv = cam.V[0, :3], cam.V[1, :3]
    t2 = tgt + right*cx + upv*cy
    return Camera(orbit_eye(t2, dist, az, el), t2, fov=fov)


def fit_ortho(parts, az, el, W, H, margin=1.10, target=None, up=(0, 0, 1)):
    """Camara ortografica que encuadra las piezas en un lienzo W x H."""
    lo, hi = bounds(parts)
    tgt = np.array(target if target is not None else (lo+hi)/2, float)
    R = float(np.linalg.norm(hi-lo))
    cam = Camera(orbit_eye(tgt, R*3+500, az, el), tgt, up=up,
                 ortho=True, ortho_h=100.0)
    V = np.vstack([p.V for p in parts])
    Vh = np.hstack([V, np.ones((len(V), 1))])
    Pc = (Vh @ cam.V.T)[:, :3]
    w = (Pc[:, 0].max()-Pc[:, 0].min())*margin
    h = (Pc[:, 1].max()-Pc[:, 1].min())*margin
    cam.ortho_h = max(h, w*H/W)
    cx = (Pc[:, 0].max()+Pc[:, 0].min())/2
    cy = (Pc[:, 1].max()+Pc[:, 1].min())/2
    # recentrar moviendo el objetivo en el plano de la camara
    right = cam.V[0, :3]; upv = cam.V[1, :3]
    cam2 = Camera(cam.eye + right*cx + upv*cy, tgt + right*cx + upv*cy,
                  up=up, ortho=True, ortho_h=cam.ortho_h)
    return cam2
