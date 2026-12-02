# -*- coding: utf-8 -*-
"""
r3_herrajes.py - Tornilleria COMERCIAL del DK72-R1 rev3 (tornillos, prisioneros, tuercas, arandelas, insertos).

Sistema local de cada herraje: el eje es +z y apunta de la CABEZA hacia la PUNTA; z = 0 es la cara de apoyo de la cabeza
(la cabeza queda en z < 0, el vastago en z > 0). Para los avellanados (DIN 7991) z = 0 es la cara superior (al ras) y el cono entra en z > 0.
Tuercas, arandelas e insertos ocupan z entre 0 y su espesor (z = 0 es la cara que mira a la cabeza).
Dimensiones nominales (ISO): M3 cilindrico DIN 912: cabeza Ø5.5 x 3; DIN 7991: cabeza Ø6 x 1.65 (cono de 1.5); tuerca DIN 934: 5.5 AF x 2.4;
arandela DIN 125: Ø7 x 0.5 (agujero 3.2); M4: cabeza Ø7 x 4, tuerca 7 AF x 3.2, arandela Ø9 x 0.8 (agujero 4.3); inserto M3 termico: Ø4.6 x 5.7.
El vastago se modela en el diametro nominal (la rosca no se dibuja); los agujeros de paso son de Ø3.2 y los roscados de Ø3.1 (holgura de 0.05 por lado).
"""
import math
import re

import cq_ayuda as A
from r1_lib import PiezaCQ

Z = (0, 0, 1)


def _socket(af, prof, z0, z1):
    """Hueco hexagonal de la cabeza (cosmetico): prisma de 'af' mm entre caras, de z0 a z1 (eje z)."""
    return A.hexagono_prisma(af, (0, 0, z0), Z, z1 - z0)


def tornillo_cil(d, L, hd, hh, socket_af, socket_prof):
    def b():
        # cabeza ISO 4762: canto superior redondeado (chaflan 0.3), hexagono interior con fondo conico
        cabeza = A.cil((0, 0, -hh), Z, hd / 2.0, hh)
        canto = A.cil((0, 0, -hh - 0.01), Z, hd / 2.0 + 1.0, 0.31).cut(A.cono((0, 0, -hh - 0.01), Z, hd / 2.0 - 0.3, hd / 2.0, 0.31))
        cabeza = cabeza.cut(canto)
        cabeza = cabeza.cut(_socket(socket_af, socket_prof, -hh - 0.1, -hh + socket_prof))
        cabeza = cabeza.cut(A.cono((0, 0, -hh + socket_prof - 0.01), Z, socket_af / 2.0, 0.05, socket_af / 3.0))
        # vastago con punta achaflanada (0.3 mm a 45 grados), como sale de fabrica
        r = d / 2.0
        vastago = A.cil((0, 0, 0), Z, r, L - 0.3).union(A.cono((0, 0, L - 0.3), Z, r, r - 0.3, 0.3))
        return cabeza.union(vastago)
    return b


def tornillo_avell(d, L):
    def b():
        r = d / 2.0
        vastago = A.cil((0, 0, 0), Z, r, L - 0.3).union(A.cono((0, 0, L - 0.3), Z, r, r - 0.3, 0.3))
        cono = A.cono((0, 0, 0), Z, 3.0, r, 1.5)
        s = vastago.union(cono)
        return s.cut(_socket(2.0, 1.2, -0.1, 1.2))
    return b


def prisionero(d, L):
    def b():
        c = A.cil((0, 0, 0), Z, d / 2.0, L)
        return c.cut(_socket(1.5, 1.0, -0.1, 1.0))
    return b


def tuerca(af, t, d):
    """Tuerca hexagonal ISO 4032 con el chaflan de 30 grados en las esquinas de ambas caras (circulo de apoyo = 0.95 x entrecaras)."""
    def b():
        nut = A.hexagono_prisma(af, (0, 0, 0), Z, t)
        r_esq = af / math.sqrt(3.0)            # radio a las esquinas
        r_ap = 0.95 * af / 2.0                 # radio del circulo de apoyo
        h = (r_esq - r_ap) * math.tan(math.radians(30.0))
        for z0, sentido in ((0.0, 1), (t, -1)):
            anillo = A.cil((0, 0, z0 - sentido * 0.01 if sentido > 0 else z0 - h - 0.01), Z, r_esq + 1.0, h + 0.02)
            if sentido > 0:
                cono = A.cono((0, 0, z0 - 0.01), Z, r_ap, r_esq + 0.01, h + 0.02)
            else:
                cono = A.cono((0, 0, z0 - h - 0.01), Z, r_esq + 0.01, r_ap, h + 0.02)
            nut = nut.cut(anillo.cut(cono))
        return nut.cut(A.cil((0, 0, -1), Z, d / 2.0 + 0.05, t + 2))
    return b


def arandela(od, t, d_int):
    def b():
        return A.cil((0, 0, 0), Z, od / 2.0, t).cut(A.cil((0, 0, -1), Z, d_int / 2.0, t + 2))
    return b


def inserto(od, L, d):
    """Inserto termico de laton M3 como los comerciales (foto de Santiago): cuerpo Ø'od' x L con DOS bandas de moleteado HELICOIDAL de mano
    contraria (la de arriba a +35 grados, la de abajo a -35 grados), garganta lisa al centro, chaflan en la cara visible y entrada conica abajo.
    Cada ranura de la helice se aproxima con un corte recto inclinado (la banda mide ~2.4 mm, el error frente a la helice real es < 0.05 mm).
    z = 0 es la cara que mira a la cabeza del tornillo (cara visible, al ras del PLA)."""
    def b():
        r = od / 2.0
        cuerpo = A.cil((0, 0, 0), Z, r, L)
        # garganta lisa central: 0.35 mm de profundidad
        zg0, zg1 = 0.45 * L, 0.55 * L
        garganta = A.cil((0, 0, zg0), Z, r + 1.0, zg1 - zg0).cut(A.cil((0, 0, zg0 - 1), Z, r - 0.35, zg1 - zg0 + 2))
        cuerpo = cuerpo.cut(garganta)
        n, ancho, prof, incl = 14, 0.55, 0.35, 35.0
        for (z0, z1, signo) in ((0.35, zg0, +1.0), (zg1, L - 0.35, -1.0)):
            zc, h = 0.5 * (z0 + z1), (z1 - z0)
            for k in range(n):
                # ranura: caja larga en z, apoyada en el radio exterior, inclinada alrededor del eje radial (x) y repartida en angulo
                ran = A.caja(r - prof, -ancho / 2.0, -h, r + 0.6, ancho / 2.0, h)
                ran = ran.rotate((0, 0, 0), (1, 0, 0), signo * incl)
                ran = ran.translate((0, 0, zc)).rotate((0, 0, 0), (0, 0, 1), k * 360.0 / n)
                # solo dentro de su banda
                ran = ran.intersect(A.cil((0, 0, z0), Z, r + 1.0, h))
                cuerpo = cuerpo.cut(ran)
        arriba = A.cil((0, 0, -0.01), Z, r + 1.0, 0.35).cut(A.cono((0, 0, -0.01), Z, r - 0.35, r, 0.36))
        abajo = A.cil((0, 0, L - 0.6), Z, r + 1.0, 0.61).cut(A.cono((0, 0, L - 0.6), Z, r, r - 0.5, 0.61))
        cuerpo = cuerpo.cut(arriba).cut(abajo)
        return cuerpo.cut(A.cil((0, 0, -1), Z, d / 2.0 + 0.05, L + 2))
    return b


def casquillo(od, id_, L):
    def b():
        return A.cil((0, 0, 0), Z, od / 2.0, L).cut(A.cil((0, 0, -1), Z, id_ / 2.0, L + 2))
    return b


def pieza_herraje(id_):
    """Devuelve la PiezaCQ de un herraje a partir de su id (ver los patrones)."""
    m = re.fullmatch(r"R1-H-M3x(\d+)_cil", id_)
    if m:
        L = float(m.group(1))
        return PiezaCQ(id_, "Tornillo M3x%d cabeza cilindrica DIN 912" % L, "acero", tornillo_cil(3.0, L, 5.5, 3.0, 2.5, 1.5), comprada=True,
                       rol="Tornillo de union (acero 8.8 zincado)", notas="Hueco hexagonal de 2.5 mm; rosca no dibujada (Ø nominal 3).")
    m = re.fullmatch(r"R1-H-M2x(\d+)_autorroscante", id_)
    if m:
        L = float(m.group(1))
        return PiezaCQ(id_, "Tornillo autorroscante M2x%d cabeza redonda (el que trae el SG90)" % L, "acero", tornillo_cil(2.0, L, 3.8, 1.6, 1.3, 0.8),
                       comprada=True, rol="Fija el servo a su placa de PLA o el soporte del radar a la bocina", notas="Viene con el servo SG90 [S].")
    m = re.fullmatch(r"R1-H-M3x(\d+)_avell", id_)
    if m:
        L = float(m.group(1))
        return PiezaCQ(id_, "Tornillo M3x%d avellanado DIN 7991" % L, "acero", tornillo_avell(3.0, L), comprada=True,
                       rol="Tornillo al ras (la cabeza entra en un avellanado de 90 grados)", notas="Longitud medida desde la cara superior de la cabeza.")
    m = re.fullmatch(r"R1-H-M3x(\d+)_prisionero", id_)
    if m:
        L = float(m.group(1))
        return PiezaCQ(id_, "Prisionero M3x%d (hueco hexagonal, punta plana)" % L, "acero", prisionero(3.0, L), comprada=True,
                       rol="Fija el buje o el piñon al plano D del eje", notas="Punta plana sobre el plano D.")
    table = {
        "R1-H-M3_tuerca": ("Tuerca M3 DIN 934", tuerca(5.5, 2.4, 3.0), "acero", "Tuerca hexagonal M3 (5.5 AF x 2.4)"),
        "R1-H-M3_arandela": ("Arandela M3 DIN 125", arandela(7.0, 0.5, 3.2), "acero", "Arandela plana M3 (Ø7 x 0.5)"),
        "R1-H-M3_inserto": ("Inserto termico M3 de laton (Ø4.6 x 5.7)", inserto(4.6, 5.7, 3.0), "latón", "Inserto roscado M3 que se funde en el PLA"),
        "R1-H-M4x35_cil": ("Tornillo M4x35 cabeza cilindrica DIN 912", tornillo_cil(4.0, 35.0, 7.0, 4.0, 3.0, 2.0), "acero", "Perno de pivote de la mangueta"),
        "R1-H-M4_tuerca": ("Tuerca M4 DIN 934", tuerca(7.0, 3.2, 4.0), "acero", "Tuerca del perno de pivote"),
        "R1-H-M4_arandela": ("Arandela M4 DIN 125", arandela(9.0, 0.8, 4.3), "acero", "Arandela bajo la tuerca del pivote"),
    }
    if id_ in table:
        nom, b, mat, rol = table[id_]
        return PiezaCQ(id_, nom, mat, b, comprada=True, rol=rol)
    raise KeyError(id_)
