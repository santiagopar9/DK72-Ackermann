# -*- coding: utf-8 -*-
"""
cq_ayuda.py - Primitivas CadQuery exactas (cilindros, conos, cajas, ejes D) para las piezas del R1 rev3.

Convencion de las piezas con eje: el eje de la pieza es el z LOCAL; el plano del eje D queda hacia +y LOCAL.
Todas las funciones devuelven cq.Workplane (se pueden unir con .union y restar con .cut).
"""
import math

import cadquery as cq

V = cq.Vector


def _wp(solido):
    return cq.Workplane("XY").newObject([solido])


def caja(x0, y0, z0, x1, y1, z1):
    """Caja alineada a los ejes entre dos esquinas."""
    return _wp(cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0)))


def cil(p, d, r, largo):
    """Cilindro exacto: punto de arranque p, direccion d (unitaria), radio r, largo."""
    return _wp(cq.Solid.makeCylinder(r, largo, V(*p), V(*d)))


def cono(p, d, r1, r2, h):
    """Tronco de cono: r1 en el punto p, r2 a h mm en la direccion d."""
    return _wp(cq.Solid.makeCone(r1, r2, h, V(*p), V(*d)))


def hexagono_prisma(af, p, d, largo):
    """Prisma hexagonal (af = mm entre caras) a lo largo de d desde p."""
    r = af / math.sqrt(3.0)
    pts = [(r * math.cos(math.radians(60 * k + 30)), r * math.sin(math.radians(60 * k + 30))) for k in range(6)]
    base = cq.Workplane("XY").polyline(pts).close().extrude(largo)       # eje +z
    return _orientar(base, p, d)


def _orientar(wp, p, d):
    """Lleva un solido construido a lo largo de +z con su origen en 0 al punto p con eje d."""
    d = _unit(d)
    # eje de giro = z x d ; angulo = acos(z . d)
    zx = (0.0 * d[2] - 1.0 * d[1], 1.0 * d[0] - 0.0 * d[2], 0.0)       # z x d = (0*dz - 1*dy, 1*dx - 0*dz, 0)
    s = math.hypot(zx[0], zx[1])
    ang = math.degrees(math.atan2(s, d[2]))
    if s < 1e-12:
        r = wp if d[2] > 0 else wp.rotate((0, 0, 0), (1, 0, 0), 180.0)
    else:
        r = wp.rotate((0, 0, 0), (zx[0], zx[1], 0.0), ang)
    return r.translate(p)


def _unit(d):
    n = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
    return (d[0] / n, d[1] / n, d[2] / n)


def eje_D(r, plano_dist, largo, z0=0.0, holgura=0.0):
    """Eje cilindrico con plano D (exacto): radio r (+holgura), plano a 'plano_dist' (+holgura) del centro hacia +y, eje z de z0 a z0+largo."""
    rr = r + holgura
    pl = plano_dist + holgura
    cilindro = cil((0, 0, z0), (0, 0, 1), rr, largo)
    return cilindro.intersect(caja(-rr - 1, -rr - 1, z0 - 1, rr + 1, pl, z0 + largo + 1))


def hueco_D(r, plano_dist, z0, z1, holgura=0.05):
    """Solido para RESTAR un agujero D de ajuste (r y plano con 'holgura')."""
    return eje_D(r, plano_dist, z1 - z0 + 2.0, z0 - 1.0, holgura)


def agujero_radial(r_exterior, z_centro, plano_dist, r_agujero=1.55, desde_arriba=True):
    """Cilindro para RESTAR un agujero radial (prisionero) desde la superficie (+y local) hasta el plano del eje D."""
    y0 = r_exterior + 0.5
    largo = y0 - (plano_dist + 0.05) + 0.2
    return cil((0, y0, z_centro), (0, -1, 0), r_agujero, largo)


def avellanado(p, d, r_cabeza=3.0, r_cuerpo=1.5, h=1.5):
    """Cono de avellanado (M3 DIN 7991): p = punto de la superficie, d = hacia el interior del material."""
    return cono(p, d, r_cabeza, r_cuerpo, h)


def poligono_extruido(pts, plano, z0, z1):
    """Extruye un poligono (lista de (a, b)) en el plano 'XY', 'XZ' o 'YZ' entre dos cotas de la normal.
    XY: (a,b) = (x,y), normal z.  YZ: (a,b) = (y,z), normal x.  XZ: (a,b) = (x,z), normal -y en CadQuery (se corrige para que z0..z1 sea y)."""
    if plano == "XY":
        return cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(z1 - z0)
    if plano == "YZ":
        return cq.Workplane("YZ").workplane(offset=z0).polyline(pts).close().extrude(z1 - z0)
    if plano == "XZ":
        w = cq.Workplane("XZ").workplane(offset=-z1).polyline(pts).close().extrude(z1 - z0)
        return w
    raise ValueError(plano)


def volumen(wp):
    return sum(s.Volume() for s in wp.solids().vals())
