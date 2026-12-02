# -*- coding: utf-8 -*-
"""planos_lib.py - Proyeccion con lineas ocultas (HLR de OpenCascade) y utilidades para los planos acotados del DK72-R1."""
import math
import numpy as np
import cadquery as cq
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.GeomAbs import GeomAbs_Line, GeomAbs_Circle, GeomAbs_Cylinder
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.BRepLib import BRepLib


def _aristas(compound):
    """Aristas de un compuesto OCC como lista de TopoDS_Edge."""
    out = []
    if compound is None or compound.IsNull():
        return out
    ex = TopExp_Explorer(compound, TopAbs_EDGE)
    while ex.More():
        out.append(TopoDS.Edge_s(ex.Current()))
        ex.Next()
    return out


def _polilinea(e, defl=0.03):
    """Edge OCC -> (tipo, [(x,y),...]) en coordenadas de imagen. tipo: 'L' recta, 'C' circulo/arco, 'O' otra."""
    try:
        BRepLib.BuildCurves3d_s(e, 1e-4)
        c = BRepAdaptor_Curve(e)
        t = c.GetType()
        if t == GeomAbs_Line:
            p0, p1 = c.Value(c.FirstParameter()), c.Value(c.LastParameter())
            return "L", [(p0.X(), p0.Y()), (p1.X(), p1.Y())]
        d = GCPnts_QuasiUniformDeflection(c, defl)
        pts = [(d.Value(i).X(), d.Value(i).Y()) for i in range(1, d.NbPoints() + 1)]
        if len(pts) < 2:
            return None
        return ("C" if t == GeomAbs_Circle else "O"), pts
    except Exception:
        return None


def proyectar(shape, N, Vx):
    """HLR de 'shape' (cq.Shape) observado desde +N con el eje x de la imagen = Vx.
    Devuelve (visibles, ocultas): listas de (tipo, puntos) en mm de la imagen (x derecha, y arriba)."""
    N = np.array(N, float); Vx = np.array(Vx, float)
    ax = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*N), gp_Dir(*Vx))
    h = HLRBRep_Algo()
    h.Add(shape.wrapped)
    h.Projector(HLRAlgo_Projector(ax))
    h.Update()
    h.Hide()
    r = HLRBRep_HLRToShape(h)
    vis, ocu = [], []
    for nm in ("VCompound", "Rg1LineVCompound", "OutLineVCompound"):
        for e in _aristas(getattr(r, nm)()):
            p = _polilinea(e)
            if p:
                vis.append(p)
    for nm in ("HCompound", "Rg1LineHCompound", "OutLineHCompound"):
        for e in _aristas(getattr(r, nm)()):
            p = _polilinea(e)
            if p:
                ocu.append(p)
    return vis, ocu


def marco_vistas(dims):
    """(u, v, w) de la vista principal: w = eje mas delgado (hacia el observador), u = eje mas largo de los otros dos, v = w x u.
    'dims' = (dx, dy, dz). Devuelve vectores unitarios (numpy)."""
    ejes = [np.array(a, float) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    orden = sorted(range(3), key=lambda i: dims[i])      # menor -> mayor
    w = ejes[orden[0]]
    u = ejes[orden[2]]
    v = np.cross(w, u)
    return u, v, w
