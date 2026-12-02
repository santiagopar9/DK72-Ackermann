# -*- coding: utf-8 -*-
"""
cq_comun.py - Puente entre las definiciones de piezas del R1 (r1_piezas.py, de Renata) y CadQuery.

Cada Pieza del R1 es una lista de CAPAS (contorno + huecos + profundidad, en su sistema LOCAL). Aqui cada capa se
extruye con CadQuery (los contornos que son circulos se dibujan como CIRCULOS EXACTOS, no como poligonos, para que
SolidWorks vea cilindros reales), las capas se unen y el resultado se exporta a STEP.

Unidades: mm. Sistema global del carro: origen = centro del eje trasero al piso, +X derecha, +Y frente, +Z arriba.
"""
import math
import os

import cadquery as cq
from OCP.gp import gp_Trsf

CARPETA = os.path.dirname(os.path.abspath(__file__))
CARPETA_STEP = os.path.join(CARPETA, "step")


# --------------------------------------------------------------------------------------------
# Deteccion de circulos: un poligono cuyos vertices equidistan del centroide es un circulo
# --------------------------------------------------------------------------------------------
def _limpiar(pts):
    """Quita el ultimo punto si repite al primero y los puntos duplicados consecutivos."""
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-7:
            out.append((float(p[0]), float(p[1])))
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-7:
        out.pop()
    return out


def es_circulo(pts):
    """Devuelve (cx, cy, r) si el contorno es un circulo muestreado (>= 16 vertices equidistantes); si no, None."""
    if len(pts) < 16:
        return None
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    rs = [math.hypot(p[0] - cx, p[1] - cy) for p in pts]
    r = sum(rs) / len(rs)
    if max(abs(x - r) for x in rs) < 1e-6 * max(1.0, r):
        return cx, cy, r
    return None


def _extruir(pts, z0, z1):
    """Solido extruido del contorno 'pts' entre z0 y z1 (z1 > z0)."""
    pts = _limpiar(pts)
    circ = es_circulo(pts)
    wp = cq.Workplane("XY").workplane(offset=z0)
    if circ:
        cx, cy, r = circ
        return wp.center(cx, cy).circle(r).extrude(z1 - z0)
    return wp.polyline(pts).close().extrude(z1 - z0)


def capa_a_solido(capa):
    """Una Capa -> solido CadQuery (exterior menos huecos)."""
    z0, z1 = capa.z_rango()
    sol = _extruir(capa.exterior, z0, z1)
    for h in capa.huecos:
        # el cortador sobresale 1 mm por arriba y por abajo para no dejar caras coplanares
        sol = sol.cut(_extruir(h, z0 - 1.0, z1 + 1.0))
    return sol


def pieza_a_cq(pieza):
    """Pieza del R1 -> cq.Workplane con su solido, en el sistema LOCAL de la pieza."""
    if hasattr(pieza, "builder"):
        return pieza.cq()
    if pieza.revolucion is not None:
        perfil, _largo = pieza.revolucion
        pts = _limpiar(perfil)
        # el perfil esta en (x, r): se gira alrededor del eje X
        return cq.Workplane("XY").polyline(pts).close().revolve(360.0, (0, 0, 0), (1, 0, 0))
    sol = None
    for capa in pieza.capas:
        s = capa_a_solido(capa)
        sol = s if sol is None else sol.union(s)
    # taladros 3D (ejes distintos del de extrusion): cilindros restados
    for (p0, d, r, largo) in getattr(pieza, "taladros", []):
        cil = cq.Workplane("XY").add(cq.Solid.makeCylinder(r, largo, cq.Vector(*p0), cq.Vector(*d)))
        sol = sol.cut(cil)
    return sol.clean()


def volumen(wp):
    return sum(s.Volume() for s in wp.solids().vals())


def caja(wp):
    bb = wp.val().BoundingBox()
    return (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)


# --------------------------------------------------------------------------------------------
# Colocaciones (R, t) -> Location de CadQuery
# --------------------------------------------------------------------------------------------
def localizacion(R, t):
    tr = gp_Trsf()
    tr.SetValues(R[0][0], R[0][1], R[0][2], t[0],
                 R[1][0], R[1][1], R[1][2], t[1],
                 R[2][0], R[2][1], R[2][2], t[2])
    return cq.Location(tr)


def exportar_pieza(pieza, wp=None, carpeta=None):
    """Exporta la pieza a STEP (una por id) y devuelve la ruta."""
    carpeta = carpeta or CARPETA_STEP
    os.makedirs(carpeta, exist_ok=True)
    wp = wp if wp is not None else pieza_a_cq(pieza)
    ruta = os.path.join(carpeta, pieza.id + ".step")
    cq.exporters.export(wp, ruta, exportType="STEP")
    return ruta


def generar_grupo(piezas):
    """Genera y exporta un grupo de piezas; imprime volumen CadQuery vs volumen por formula (control)."""
    ok = True
    for p in piezas:
        wp = pieza_a_cq(p)
        v_cq = volumen(wp)
        v_f = p.volumen_formula()
        dif = abs(v_cq - v_f) / v_f * 100.0 if v_f else 0.0
        nsol = len(wp.solids().vals())
        ruta = exportar_pieza(p, wp)
        estado = "OK" if (dif < 2.0 and nsol == 1) else "REVISAR"
        ok &= (estado == "OK")
        print("[%s] %-34s vol CQ %10.1f mm3 | vol formula %10.1f mm3 | dif %5.2f %% | solidos %d | %s -> %s" % (
            estado, p.id, v_cq, v_f, dif, nsol, p.material, os.path.basename(ruta)))
    return ok
