# -*- coding: utf-8 -*-
"""planos_hoja.py - Hoja A3 (matplotlib -> PDF) con cajetin ISO, cotas lineales, llamadas de agujeros y tabla.
Todo en coordenadas de PAPEL (mm): 420 x 297. Las vistas se dibujan con escala s y un origen de papel."""
import math, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle

W, H = 420.0, 297.0
FS = 7.0                      # pt de las cotas (~2.5 mm)
FS_MM = FS * 25.4 / 72.0      # alto del texto en mm
ANCHO_CHAR = 0.62 * FS_MM     # ancho medio de un caracter (mm)
FONT = "DejaVu Sans"
ESCALAS = [20, 10, 5, 4, 2.5, 2, 1, 0.5, 0.4, 0.25, 0.2, 0.1, 0.05]


def etiqueta_escala(s):
    return ("%g:1" % s) if s >= 1 else ("1:%g" % round(1.0 / s, 3))


def fmt(v):
    t = ("%.2f" % abs(v)).rstrip("0").rstrip(".")
    return t if t else "0"


class Hoja:
    def __init__(self):
        self.fig = plt.figure(figsize=(W / 25.4, H / 25.4), dpi=100)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, W); self.ax.set_ylim(0, H); self.ax.set_aspect("equal"); self.ax.axis("off")
        self.ocupado = []     # rectangulos de texto ya puestos (xmin, ymin, xmax, ymax) para evitar choques

    # ---------------- primitivas ----------------
    def linea(self, p0, p1, lw=0.5, c="k", ls="-", z=2):
        self.ax.plot([p0[0], p1[0]], [p0[1], p1[1]], lw=lw * 2.835 * 0.5, color=c, ls=ls, solid_capstyle="butt", zorder=z)

    def poli(self, pts, lw=0.5, c="k", ls="-", z=2):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        self.ax.plot(xs, ys, lw=lw * 2.835 * 0.5, color=c, ls=ls, solid_capstyle="round", zorder=z)

    def texto(self, x, y, s, fs=FS, ha="center", va="center", rot=0, bold=False, c="k", fondo=False, z=6):
        t = self.ax.text(x, y, s, fontsize=fs, ha=ha, va=va, rotation=rot, family=FONT, fontweight="bold" if bold else "normal", color=c, zorder=z,
                         bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.9) if fondo else None)
        return t

    def flecha(self, p, d, largo=2.4, ancho=0.9):
        """Punta de flecha rellena en p apuntando hacia el vector unitario d."""
        n = (-d[1], d[0])
        b = (p[0] - d[0] * largo, p[1] - d[1] * largo)
        self.ax.add_patch(Polygon([p, (b[0] + n[0] * ancho / 2, b[1] + n[1] * ancho / 2), (b[0] - n[0] * ancho / 2, b[1] - n[1] * ancho / 2)],
                                  closed=True, fc="k", ec="k", lw=0.2, zorder=4))

    # ---------------- cotas ----------------
    def cota_h(self, xa, xb, y_obj, y_dim, txt, y_obj_b=None):
        """Cota horizontal entre xa y xb (papel). Lineas de extension desde y_obj hasta y_dim (+1.5 mm). Devuelve el centro del texto."""
        yb = y_obj if y_obj_b is None else y_obj_b
        sg = 1 if y_dim >= y_obj else -1
        for x, yo in ((xa, y_obj), (xb, yb)):
            self.linea((x, yo + sg * 1.0), (x, y_dim + sg * 1.6), lw=0.25)
        if xa > xb:
            xa, xb = xb, xa
        L = xb - xa
        tw = len(txt) * ANCHO_CHAR
        self.linea((xa, y_dim), (xb, y_dim), lw=0.25)
        if L >= tw + 5.5:
            self.flecha((xa, y_dim), (1, 0)); self.flecha((xb, y_dim), (-1, 0))
            self.texto((xa + xb) / 2, y_dim + sg * (FS_MM * 0.62 + 0.4) if sg > 0 else y_dim + FS_MM * 0.62 + 0.4, txt)
        else:
            self.flecha((xa, y_dim), (-1, 0)); self.flecha((xb, y_dim), (1, 0))
            self.linea((xa - 3.5, y_dim), (xa, y_dim), lw=0.25); self.linea((xb, y_dim), (xb + 3.5, y_dim), lw=0.25)
            self.texto(xb + 4.0 + tw / 2, y_dim + FS_MM * 0.62 + 0.4, txt, ha="center")
        return (xa + xb) / 2

    def cota_v(self, ya, yb, x_obj, x_dim, txt, x_obj_b=None):
        """Cota vertical entre ya y yb (papel); texto girado 90 grados."""
        xb_ = x_obj if x_obj_b is None else x_obj_b
        sg = 1 if x_dim >= x_obj else -1
        for y, xo in ((ya, x_obj), (yb, xb_)):
            self.linea((xo + sg * 1.0, y), (x_dim + sg * 1.6, y), lw=0.25)
        if ya > yb:
            ya, yb = yb, ya
        L = yb - ya
        tw = len(txt) * ANCHO_CHAR
        self.linea((x_dim, ya), (x_dim, yb), lw=0.25)
        tx = x_dim - FS_MM * 0.62 - 0.4
        if L >= tw + 5.5:
            self.flecha((x_dim, ya), (0, 1)); self.flecha((x_dim, yb), (0, -1))
            self.texto(tx, (ya + yb) / 2, txt, rot=90)
        else:
            self.flecha((x_dim, ya), (0, -1)); self.flecha((x_dim, yb), (0, 1))
            self.linea((x_dim, ya - 3.5), (x_dim, ya), lw=0.25); self.linea((x_dim, yb), (x_dim, yb + 3.5), lw=0.25)
            self.texto(tx, yb + 4.0 + tw / 2, txt, rot=90)

    # ---------------- cajetin ----------------
    def marco(self):
        self.ax.add_patch(Rectangle((10, 10), W - 20, H - 20, fc="none", ec="k", lw=1.1, zorder=1))
        # marcas de centrado
        for x in (W / 2,):
            self.linea((x, 10), (x, 14), lw=0.5); self.linea((x, H - 10), (x, H - 14), lw=0.5)
        for y in (H / 2,):
            self.linea((10, y), (14, y), lw=0.5); self.linea((W - 10, y), (W - 14, y), lw=0.5)

    def simbolo_1er_diedro(self, x, y):
        """Simbolo de proyeccion del 1er diedro (ISO): tronco de cono a la izquierda, circulos concentricos a la derecha."""
        self.poli([(x, y - 3.2), (x + 9, y - 1.6), (x + 9, y + 1.6), (x, y + 3.2), (x, y - 3.2)], lw=0.35)
        self.linea((x - 1, y), (x + 10, y), lw=0.18, c="k", ls="-.")
        cx = x + 16
        self.ax.add_patch(Circle((cx, y), 3.2, fc="none", ec="k", lw=0.5, zorder=3)); self.ax.add_patch(Circle((cx, y), 1.6, fc="none", ec="k", lw=0.5, zorder=3))
        self.linea((cx - 4.6, y), (cx + 4.6, y), lw=0.18, ls="-."); self.linea((cx, y - 4.6), (cx, y + 4.6), lw=0.18, ls="-.")

    def cajetin(self, d):
        """d: dict con nombre, id, material, cant, masa, medidas, escala, hoja, notas, rotulos, titulo_proyecto."""
        y0, y1 = 10.0, 66.0
        self.linea((10, y1), (W - 10, y1), lw=0.9)
        xs = 222.0
        self.linea((xs, y0), (xs, y1), lw=0.9)
        # notas (izquierda)
        self.texto(14, y1 - 4, "NOTAS", fs=7, ha="left", bold=True)
        notas = d.get("notas", "")
        lineas = []
        for par in notas.split("\n"):
            lineas += textwrap.wrap(par, 112) or [""]
        max_l = 9
        if len(lineas) > max_l:
            lineas = lineas[:max_l - 1] + [lineas[max_l - 1][:105] + " ..."]
        for k, l in enumerate(lineas):
            self.texto(14, y1 - 9.3 - k * 4.6, l, fs=5.8, ha="left")
        # rejilla de campos (derecha)
        filas = [y1, y1 - 9.5, y1 - 19.5, y1 - 29.5, y1 - 39.5, y1 - 48, y0]
        for yy in filas[1:-1]:
            self.linea((xs, yy), (W - 10, yy), lw=0.35)
        self.texto(xs + 2, filas[0] - 3.2, d.get("proyecto", "DK72-R1  carro Ackermann + FPGA Tang Nano 9K  |  UMNG Mecatronica"), fs=6.2, ha="left")
        self.texto(xs + 2, filas[0] - 7.4, d.get("subtitulo", ""), fs=5.6, ha="left", c="#444444")
        self.texto(xs + 2, filas[1] - 3.5, d["nombre"], fs=9.5, ha="left", bold=True)
        self.texto(xs + 2, filas[1] - 7.7, d["id"], fs=6.2, ha="left", c="#333333")
        xm = xs + 95
        self.linea((xm, filas[2]), (xm, filas[4]), lw=0.35)
        self.texto(xs + 2, filas[2] - 2.6, "Material / color", fs=5, ha="left", c="#555555"); self.texto(xs + 2, filas[2] - 6.8, d["material"][:52], fs=6.3, ha="left")
        self.texto(xm + 2, filas[2] - 2.6, "Medidas generales (mm)", fs=5, ha="left", c="#555555"); self.texto(xm + 2, filas[2] - 6.8, d["medidas"], fs=6.3, ha="left")
        self.texto(xs + 2, filas[3] - 2.6, "Cantidad en el ensamble", fs=5, ha="left", c="#555555"); self.texto(xs + 2, filas[3] - 6.8, str(d["cant"]), fs=6.3, ha="left")
        self.texto(xm + 2, filas[3] - 2.6, "Masa unitaria", fs=5, ha="left", c="#555555"); self.texto(xm + 2, filas[3] - 6.8, d["masa"], fs=6.3, ha="left")
        xe = xs + 60
        self.linea((xe, filas[4]), (xe, filas[5]), lw=0.35)
        self.linea((xe + 45, filas[4]), (xe + 45, filas[5]), lw=0.35)
        self.texto(xs + 2, filas[4] - 2.6, "Escala", fs=5, ha="left", c="#555555"); self.texto(xs + 2, filas[4] - 6.2, d["escala"], fs=8, ha="left", bold=True)
        self.texto(xe + 2, filas[4] - 2.6, "Unidades / tolerancia general", fs=5, ha="left", c="#555555")
        self.texto(xe + 2, filas[4] - 6.2, d.get("tol", "mm | ISO 2768-m"), fs=5.8, ha="left")
        self.texto(xe + 47, filas[4] - 2.6, "Hoja", fs=5, ha="left", c="#555555"); self.texto(xe + 47, filas[4] - 6.2, d["hoja"], fs=7, ha="left", bold=True)
        self.texto(xs + 2, filas[5] - 3.2, "Dibujo: Santiago | Rev3 | 2026-11-03", fs=5.8, ha="left")
        self.texto(xs + 2, filas[5] - 6.4, d.get("rotulos", "Rotulos: RV verificado | I interpretacion | S supuesto | D desconocido"), fs=5.2, ha="left", c="#444444")
        self.texto(xs + 2, filas[6] + 2.0, d.get("pie", ""), fs=5, ha="left", c="#444444")
        self.simbolo_1er_diedro(W - 42, (filas[5] + filas[6]) / 2 + 0.5)
        self.texto(W - 28, filas[6] + 2.0, "1er diedro (ISO)", fs=4.6, ha="center", c="#444444")

    def guardar_pagina(self, pdf):
        pdf.savefig(self.fig)
        plt.close(self.fig)
