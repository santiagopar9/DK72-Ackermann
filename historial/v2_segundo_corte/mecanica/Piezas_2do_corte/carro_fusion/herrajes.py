# -*- coding: utf-8 -*-
# herrajes.py - Tornilleria, rodamientos, separadores y varillas del carro, como componentes con geometria simple.
# Medidas en mm. Cada tipo se modela UNA vez (con su eje en Z local) y se coloca muchas veces como ocurrencias del
# mismo componente, con una transformacion que lleva el eje Z local a la direccion pedida.
#   tornillo: la cabeza esta en Z local = -altura..0 y el vastago en 0..largo (punta hacia +Z local).
#   tuerca / arandela / rodamiento / separador / varilla: ocupan Z local = 0..espesor.
import math
import adsk.core, adsk.fusion
from fusion_base import MM
from fusion_huecos import disco, anillo, poligono_agujeros

_DIRS = {"+z": (0.0, (0, 0, 1)), "-z": (math.pi, (1, 0, 0)), "+x": (math.pi / 2.0, (0, 1, 0)),
         "-x": (-math.pi / 2.0, (0, 1, 0)), "+y": (-math.pi / 2.0, (1, 0, 0)), "-y": (math.pi / 2.0, (1, 0, 0))}


def matriz_a(direccion, pos):
    """Matriz que lleva el eje Z local a 'direccion' (+x, -x, +y, -y, +z, -z) y el origen local a pos = (x, y, z) mm."""
    ang, eje = _DIRS[direccion]
    m = adsk.core.Matrix3D.create()
    if ang != 0.0:
        m.setToRotation(ang, adsk.core.Vector3D.create(*eje), adsk.core.Point3D.create(0, 0, 0))
    m.translation = adsk.core.Vector3D.create(pos[0] * MM, pos[1] * MM, pos[2] * MM)
    return m


def hexagono(af):
    """Vertices (x, y) de un hexagono regular de 'af' mm entre caras, con los vertices sobre el eje X local."""
    r = af / math.sqrt(3.0)
    return [(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k))) for k in range(6)]


class Herrajes:
    def __init__(self, root):
        self.root = root
        self.tipos = {}        # nombre -> componente
        self.ocurrencias = {}  # nombre del tipo -> lista de ocurrencias

    def _colocar(self, nombre, constructor, direccion, pos):
        m = matriz_a(direccion, pos)
        if nombre not in self.tipos:
            occ = self.root.occurrences.addNewComponent(m)
            comp = occ.component
            comp.name = nombre
            constructor(comp)
            if comp.bRepBodies.count:
                comp.bRepBodies.item(0).name = nombre
            self.tipos[nombre] = comp
            self.ocurrencias[nombre] = [occ]
            return occ
        occ = self.root.occurrences.addExistingComponent(self.tipos[nombre], m)
        self.ocurrencias[nombre].append(occ)
        return occ

    # --- tipos ---
    def tornillo(self, nombre, d, largo, d_cabeza, h_cabeza, direccion, pos):
        """pos = punto bajo la cabeza; la punta apunta hacia 'direccion'."""
        def construir(c):
            disco(c, 0.0, 0.0, d_cabeza, -h_cabeza, 0.0)
            disco(c, 0.0, 0.0, d, 0.0, largo)
        return self._colocar(nombre, construir, direccion, pos)

    def tuerca(self, nombre, af, espesor, d_agujero, direccion, pos):
        def construir(c):
            poligono_agujeros(c, hexagono(af), 0.0, espesor, [(0.0, 0.0, d_agujero)])
        return self._colocar(nombre, construir, direccion, pos)

    def arandela(self, nombre, d_ext, d_int, espesor, direccion, pos):
        def construir(c):
            anillo(c, 0.0, 0.0, d_ext, d_int, 0.0, espesor)
        return self._colocar(nombre, construir, direccion, pos)

    def separador_hex(self, nombre, af, largo, direccion, pos):
        def construir(c):
            poligono_agujeros(c, hexagono(af), 0.0, largo)
        return self._colocar(nombre, construir, direccion, pos)

    def varilla(self, nombre, d, largo, direccion, pos):
        def construir(c):
            disco(c, 0.0, 0.0, d, 0.0, largo)
        return self._colocar(nombre, construir, direccion, pos)

    def rodamiento(self, nombre, d_ext, d_int, ancho, direccion, pos):
        return self.arandela(nombre, d_ext, d_int, ancho, direccion, pos)
