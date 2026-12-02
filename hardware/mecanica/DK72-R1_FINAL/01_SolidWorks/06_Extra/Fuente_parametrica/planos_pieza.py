# -*- coding: utf-8 -*-
"""planos_pieza.py - Plano acotado A3 de UNA pieza: vistas principal / planta / lateral (1er diedro) con lineas ocultas, cotas encadenadas y
generales, llamadas y tabla de agujeros, isometrica y cajetin. Usa HLR de OpenCascade (planos_lib) y la hoja de planos_hoja."""
import math
import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder
import planos_lib as L
from planos_hoja import Hoja, W, H, ESCALAS, etiqueta_escala, fmt

SEP_H, SEP_V = 7.5, 4.2   # separacion minima entre cotas consecutivas en papel (mm)
Y_BASE = 72.0      # sobre el cajetin
MARGEN = 12.0


# ----------------------------------------------------------------------------------------------
def _circulos(vis):
    """Circulos completos (cx, cy, r) y arcos (cx, cy, r) detectados entre las aristas visibles de tipo 'C'."""
    completos, arcos = [], []
    for tipo, pts in vis:
        if tipo != "C" or len(pts) < 4:
            continue
        P = np.array(pts)
        cerrado = np.hypot(*(P[0] - P[-1])) < 1e-3
        # ajuste algebraico de circunferencia
        A = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]
        b = (P ** 2).sum(1)
        try:
            sol = np.linalg.lstsq(A, b, rcond=None)[0]
        except Exception:
            continue
        cx, cy = sol[0], sol[1]
        r2 = sol[2] + cx ** 2 + cy ** 2
        if r2 <= 0:
            continue
        r = math.sqrt(r2)
        res = np.abs(np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r).max()
        if res > 0.03 or r < 0.25 or r > 400:
            continue
        (completos if cerrado else arcos).append((round(cx, 3), round(cy, 3), round(r, 3)))
    return completos, arcos


def _coords_lineas(vis, tol=0.01):
    """Coordenadas x (lineas verticales) e y (horizontales) con su peso (longitud total) de las rectas visibles."""
    xs, ys = {}, {}
    for tipo, pts in vis:
        if tipo != "L":
            continue
        (x0, y0), (x1, y1) = pts[0], pts[-1]
        l = math.hypot(x1 - x0, y1 - y0)
        if l < 0.25:
            continue
        if abs(x1 - x0) < 1e-6:
            k = round(x0 / tol) * tol; xs[round(k, 3)] = xs.get(round(k, 3), 0) + l
        elif abs(y1 - y0) < 1e-6:
            k = round(y0 / tol) * tol; ys[round(k, 3)] = ys.get(round(k, 3), 0) + l
    return xs, ys


def _reducir(coords, lo, hi, maxn=12, sep=0.05):
    """Lista ordenada de coordenadas distintas (>0.05 mm) con los extremos lo/hi; si hay demasiadas conserva las de mayor peso."""
    items = sorted(coords.items())
    ded = []
    for k, w in items:
        if ded and abs(k - ded[-1][0]) < 0.05:
            if w > ded[-1][1]:
                ded[-1] = (k, w)
            continue
        ded.append((k, w))
    ded = [(k, w) for k, w in ded if lo + sep < k < hi - sep]
    if len(ded) > maxn:
        ded = sorted(sorted(ded, key=lambda t: -t[1])[:maxn])
    # separacion minima en papel: si dos coordenadas quedan mas cerca que 'sep' se conserva la de mayor peso
    cambio = True
    while cambio:
        cambio = False
        pts = [lo] + [k for k, _ in ded] + [hi]
        for i in range(1, len(pts) - 1):
            if pts[i] - pts[i - 1] < sep or pts[i + 1] - pts[i] < sep:
                # quitar la interior de menor peso entre las conflictivas
                ded = [t for t in ded if t[0] != pts[i]]
                cambio = True
                break
    return [lo] + [k for k, _ in ded] + [hi]


def _tags_diametro(solido, vx, vy):
    """Pares de silueta (clave eje, lo, hi) -> diametro de los cilindros cuyo eje es paralelo al plano de la imagen."""
    tags = {}
    for f in solido.Faces():
        try:
            if f.geomType() != "CYLINDER":
                continue
            cil = BRepAdaptor_Surface(f.wrapped).Cylinder()
            a = cil.Axis().Direction(); p = cil.Axis().Location(); r = cil.Radius()
            a = np.array([a.X(), a.Y(), a.Z()]); p = np.array([p.X(), p.Y(), p.Z()])
            if abs(a @ vx) > 0.9999:
                c = p @ vy; tags[("y", round(c - r, 2), round(c + r, 2))] = 2 * r
            elif abs(a @ vy) > 0.9999:
                c = p @ vx; tags[("x", round(c - r, 2), round(c + r, 2))] = 2 * r
        except Exception:
            continue
    return tags


class Vista:
    """Una vista proyectada con su posicion en el papel."""
    def __init__(self, nombre, solido, N, Vx):
        self.nombre = nombre
        self.N = np.array(N, float); self.Vx = np.array(Vx, float)
        self.Vy = np.cross(self.N, self.Vx)
        self.vis, self.ocu = L.proyectar(solido, N, Vx)
        todos = [p for _, pts in self.vis + self.ocu for p in pts]
        P = np.array(todos) if todos else np.zeros((1, 2))
        self.x0, self.y0 = P[:, 0].min(), P[:, 1].min()
        self.x1, self.y1 = P[:, 0].max(), P[:, 1].max()
        self.w, self.h = self.x1 - self.x0, self.y1 - self.y0
        self.tags = _tags_diametro(solido, self.Vx, self.Vy)
        self.org = (0.0, 0.0)     # papel: posicion de (x0, y0)
        self.s = 1.0

    def p(self, x, y):
        """Imagen (mm modelo) -> papel."""
        return (self.org[0] + (x - self.x0) * self.s, self.org[1] + (y - self.y0) * self.s)


def dibujar_vista(hoja, v, centros=True):
    ax = hoja
    for tipo, pts in v.ocu:
        hoja.poli([v.p(*q) for q in pts], lw=0.25, c="#777777", ls=(0, (2.2, 1.2)), z=2)
    for tipo, pts in v.vis:
        hoja.poli([v.p(*q) for q in pts], lw=0.5, c="k", z=3)


# ----------------------------------------------------------------------------------------------
def plano_pieza(hoja, pieza, solido, con_iso=True):
    """Dibuja el plano de 'pieza' (objeto Pieza) con 'solido' (cq.Shape en coordenadas locales). 'ficha' = dict con material/cant/masa/notas/rotulos.
    Devuelve el numero de agujeros tabulados."""
    bb = solido.BoundingBox()
    dims = (bb.xlen, bb.ylen, bb.zlen)
    u, v_, w = L.marco_vistas(dims)
    F = Vista("F", solido, w, u)                 # principal: observador en +w, x = u
    T = Vista("T", solido, v_, u)                # planta: observador en +v, x = u
    Lt = Vista("L", solido, -u, w)               # lateral izquierda: observador en -u, x = w
    # coordenadas canonicas para no repetir cotas: u, v, w
    du, dv, dw = F.w, F.h, Lt.w
    # ---- escala ----
    ancho_disp = W - 2 * MARGEN - 2 * 40.0 - 30.0
    alto_disp = H - 2 * MARGEN - Y_BASE + 10 - 2 * 38.0 - 4
    s = ESCALAS[-1]
    for cand in ESCALAS:
        if (du + dw) * cand <= ancho_disp and (dv + dw) * cand <= alto_disp:
            s = cand
            break
    for vv in (F, T, Lt):
        vv.s = s
    # ---- posicion (1er diedro: F arriba-izq, L a la derecha, T debajo) ----
    x_F = MARGEN + 42.0
    y_top = H - MARGEN - 8.0
    F.org = (x_F, y_top - dv * s)
    Lt.org = (F.org[0] + du * s + 34.0, F.org[1])
    T.org = (F.org[0], F.org[1] - 40.0 - dw * s)
    for vv in (F, T, Lt):
        dibujar_vista(hoja, vv)

    # ----------- cotas -----------
    cu_hecho, cv_hecho, cw_hecho = [], [], []
    marcados = []        # tablas de agujeros

    def cadena_h(vv, xs_lista, y_fila0, fila_ancho, tags, subir, hecho, canon=lambda x: x):
        """Cadena horizontal: segmentos consecutivos (fila 1) y total (fila 2)."""
        y_obj = vv.p(0, vv.y0)[1] if not subir else vv.p(0, vv.y1)[1]
        sg = 1 if subir else -1
        y1 = y_obj + sg * 9.0
        y2 = y_obj + sg * 18.0
        nuevos = [c for c in xs_lista if not any(abs(canon(c) - h) < 0.05 for h in hecho)]
        pts = sorted(set([round(c, 3) for c in xs_lista]))
        if len(pts) > 2:
            for a_, b_ in zip(pts[:-1], pts[1:]):
                if all(abs(canon(a_) - h) < 0.05 for h in hecho) and all(abs(canon(b_) - h) < 0.05 for h in hecho):
                    continue
                d = b_ - a_
                txt = _txt(tags, ("x", round(a_, 2), round(b_, 2)), d)
                hoja.cota_h(vv.p(a_, 0)[0], vv.p(b_, 0)[0], y_obj, y1, txt)
        return pts

    def _txt(tags, clave, d):
        if clave in tags:
            return "Ø" + fmt(tags[clave])
        return fmt(d)

    # F: horizontal (u) y vertical (v)
    xsF, ysF = _coords_lineas(F.vis)
    compF, arcF = _circulos(F.vis)
    compT, arcT = _circulos(T.vis)
    compL, arcL = _circulos(Lt.vis)
    for (cx, cy, r) in compF:
        xsF[round(cx, 3)] = xsF.get(round(cx, 3), 0) + 5; ysF[round(cy, 3)] = ysF.get(round(cy, 3), 0) + 5
    listaX = _reducir(xsF, F.x0, F.x1, sep=SEP_H / s)
    listaY = _reducir(ysF, F.y0, F.y1, sep=SEP_V / s)

    def horiz(vv, lista, tags, subir, omitir):
        y_obj = vv.p(0, vv.y1 if subir else vv.y0)[1]
        sg = 1 if subir else -1
        y1_, y2_ = y_obj + sg * 8.5, y_obj + sg * 17.0
        if len(lista) > 2:
            for a_, b_ in zip(lista[:-1], lista[1:]):
                if omitir(a_) and omitir(b_):
                    continue
                hoja.cota_h(vv.p(a_, 0)[0], vv.p(b_, 0)[0], y_obj, y1_, _txt(tags, ("x", round(a_, 2), round(b_, 2)), b_ - a_))
            ytot = y2_
        else:
            ytot = y1_
        return ytot

    def vert(vv, lista, tags, izq, omitir):
        x_obj = vv.p(vv.x0 if izq else vv.x1, 0)[0]
        sg = -1 if izq else 1
        x1_, x2_ = x_obj + sg * 8.5, x_obj + sg * 17.0
        if len(lista) > 2:
            for a_, b_ in zip(lista[:-1], lista[1:]):
                if omitir(a_) and omitir(b_):
                    continue
                hoja.cota_v(vv.p(0, a_)[1], vv.p(0, b_)[1], x_obj, x1_, _txt(tags, ("y", round(a_, 2), round(b_, 2)), b_ - a_))
            xtot = x2_
        else:
            xtot = x1_
        return xtot

    # --- F: u (abajo, entre F y T) y v (izquierda)
    yt = horiz(F, listaX, F.tags, False, lambda a: False)
    hoja.cota_h(F.p(F.x0, 0)[0], F.p(F.x1, 0)[0], F.p(0, F.y0)[1], yt, _txt(F.tags, ("x", round(F.x0, 2), round(F.x1, 2)), F.w))
    xt = vert(F, listaY, F.tags, True, lambda a: False)
    hoja.cota_v(F.p(0, F.y0)[1], F.p(0, F.y1)[1], F.p(F.x0, 0)[0], xt, _txt(F.tags, ("y", round(F.y0, 2), round(F.y1, 2)), F.h))
    cu = [x for x in listaX]; cv = [y for y in listaY]
    # --- T: w en vertical (izquierda); u solo lo nuevo
    xsT, ysT = _coords_lineas(T.vis)
    for (cx, cy, r) in compT:
        xsT[round(cx, 3)] = xsT.get(round(cx, 3), 0) + 5; ysT[round(cy, 3)] = ysT.get(round(cy, 3), 0) + 5
    lXT = _reducir(xsT, T.x0, T.x1, sep=SEP_H / s)
    nuevosX = [c for c in lXT if not any(abs(c - k) < 0.05 for k in cu)]
    if nuevosX:
        allx = sorted(set(round(c, 3) for c in lXT))
        y_obj = T.p(0, T.y0)[1]
        for a_, b_ in zip(allx[:-1], allx[1:]):
            if any(abs(a_ - k) < 0.05 for k in cu) and any(abs(b_ - k) < 0.05 for k in cu):
                continue
            hoja.cota_h(T.p(a_, 0)[0], T.p(b_, 0)[0], y_obj, y_obj - 8.5, fmt(b_ - a_))
    lYT = _reducir(ysT, T.y0, T.y1, sep=SEP_V / s)
    xt = vert(T, lYT, T.tags, True, lambda a: False)
    hoja.cota_v(T.p(0, T.y0)[1], T.p(0, T.y1)[1], T.p(T.x0, 0)[0], xt, _txt(T.tags, ("y", round(T.y0, 2), round(T.y1, 2)), T.h))
    # canonico w: T.y = -w ; L.x = w
    cw = sorted(set(round(-y, 3) for y in lYT))
    # --- L: w en horizontal (abajo) solo lo que T no mostro (nada: ya esta); v solo lo nuevo
    xsL, ysL = _coords_lineas(Lt.vis)
    for (cx, cy, r) in compL:
        xsL[round(cx, 3)] = xsL.get(round(cx, 3), 0) + 5; ysL[round(cy, 3)] = ysL.get(round(cy, 3), 0) + 5
    lYL = _reducir(ysL, Lt.y0, Lt.y1, sep=SEP_V / s)
    nY = [c for c in lYL if not any(abs(c - k) < 0.05 for k in cv)]
    if nY:
        ally = sorted(set(round(c, 3) for c in lYL))
        x_obj = Lt.p(Lt.x1, 0)[0]
        for a_, b_ in zip(ally[:-1], ally[1:]):
            if any(abs(a_ - k) < 0.05 for k in cv) and any(abs(b_ - k) < 0.05 for k in cv):
                continue
            hoja.cota_v(Lt.p(0, a_)[1], Lt.p(0, b_)[1], x_obj, x_obj + 8.5, _txt(Lt.tags, ("y", round(a_, 2), round(b_, 2)), b_ - a_))
    lXL = _reducir(xsL, Lt.x0, Lt.x1, sep=SEP_H / s)
    nX = [c for c in lXL if not any(abs(c - k) < 0.05 for k in cw)]
    if nX:
        allx = sorted(set(round(c, 3) for c in lXL))
        y_obj = Lt.p(0, Lt.y0)[1]
        for a_, b_ in zip(allx[:-1], allx[1:]):
            if any(abs(a_ - k) < 0.05 for k in cw) and any(abs(b_ - k) < 0.05 for k in cw):
                continue
            hoja.cota_h(Lt.p(a_, 0)[0], Lt.p(b_, 0)[0], y_obj, y_obj - 8.5, fmt(b_ - a_))

    # ----------- agujeros: llamadas y tabla -----------
    tabla = []
    letra_i = 0
    for vv, comp, arcs in ((F, compF, arcF), (T, compT, arcT), (Lt, compL, arcL)):
        if not comp:
            continue
        grupos = {}
        for (cx, cy, r) in comp:
            grupos.setdefault(round(2 * r, 2), []).append((cx, cy, r))
        for d, lst in sorted(grupos.items(), key=lambda kv: -kv[0]):
            letra = chr(ord("A") + letra_i % 26) + ("" if letra_i < 26 else str(letra_i // 26)); letra_i += 1
            lst = sorted(lst, key=lambda c: (round(c[1], 1), c[0]))
            for k, (cx, cy, r) in enumerate(lst):
                px, py = vv.p(cx, cy)
                rr = r * vv.s
                # marcas de centro
                hoja.linea((px - rr - 1.6, py), (px + rr + 1.6, py), lw=0.18, ls=(0, (6, 1.2, 1, 1.2)), z=3)
                hoja.linea((px, py - rr - 1.6), (px, py + rr + 1.6), lw=0.18, ls=(0, (6, 1.2, 1, 1.2)), z=3)
                if len(comp) <= 60:
                    hoja.texto(px + rr * 0.72 + 0.6, py + rr * 0.72 + 1.1, "%s%d" % (letra, k + 1), fs=4.6, ha="left", fondo=False, c="#0b3d91")
                tabla.append((vv.nombre, "%s%d" % (letra, k + 1), d, cx - vv.x0, cy - vv.y0))
            # llamada de grupo con directriz
            cx, cy, r = lst[0]
            px, py = vv.p(cx, cy)
            rr = r * vv.s
            ang = math.radians(35)
            q0 = (px + rr * math.cos(ang), py + rr * math.sin(ang))
            q1 = (q0[0] + 9.0, q0[1] + 7.0)
            hoja.linea(q0, q1, lw=0.25)
            hoja.linea(q1, (q1[0] + 4.0, q1[1]), lw=0.25)
            hoja.texto(q1[0] + 4.4, q1[1], "%d× Ø%s (%s)" % (len(lst), fmt(d), letra), fs=6.3, ha="left", fondo=True)
    # radios
    rads = {}
    for vv, arcs in ((F, arcF), (T, arcT), (Lt, arcL)):
        for (cx, cy, r) in arcs:
            rads.setdefault((vv.nombre, round(r, 2)), []).append((cx, cy, r))
    for (nm, r), lst in rads.items():
        vv = {"F": F, "T": T, "L": Lt}[nm]
        if r < 0.4:
            continue
        cx, cy, rr_ = lst[0]
        px, py = vv.p(cx, cy)
        ang = math.radians(55)
        q0 = (px + rr_ * vv.s * math.cos(ang), py + rr_ * vv.s * math.sin(ang))
        q1 = (q0[0] + 7.0, q0[1] + 6.0)
        hoja.linea(q0, q1, lw=0.25)
        hoja.texto(q1[0] + 0.8, q1[1], "%sR%s" % ("%d× " % len(lst) if len(lst) > 1 else "", fmt(r)), fs=6.0, ha="left", fondo=True)

    # nombre de vistas
    hoja.texto(F.p(F.x0, 0)[0] + F.w * s / 2, F.p(0, F.y1)[1] + 4.2, "VISTA PRINCIPAL", fs=6.0, bold=True)
    hoja.texto(T.p(T.x0, 0)[0] + T.w * s / 2, T.p(0, T.y1)[1] + 4.2, "PLANTA", fs=6.0, bold=True)
    hoja.texto(Lt.p(Lt.x0, 0)[0] + Lt.w * s / 2, Lt.p(0, Lt.y1)[1] + 4.2, "LATERAL IZQ.", fs=6.0, bold=True)

    # ----------- isometrica -----------
    if con_iso:
        N = w + 0.75 * u + 0.75 * v_
        N = N / np.linalg.norm(N)
        up = v_
        right = np.cross(-N, up); right = right / np.linalg.norm(right)
        I = Vista("I", solido, N, right)
        x_min = Lt.org[0] + Lt.w * s + 22
        x_max = W - MARGEN - 6
        y_min = Y_BASE + 6
        y_max = min(T.org[1] + dw * s + 10, Lt.org[1] - 30) if False else Lt.org[1] - 22
        aw, ah = x_max - x_min, y_max - y_min
        if aw > 45 and ah > 35:
            si = min(aw / max(I.w, 1e-6), ah / max(I.h, 1e-6), 8.0)
            I.s = si
            I.org = (x_min + (aw - I.w * si) / 2, y_min + (ah - I.h * si) / 2)
            for tipo, pts in I.vis:
                hoja.poli([I.p(*q) for q in pts], lw=0.35, c="k", z=3)
            hoja.texto(x_min + aw / 2, y_min + ah + 1.5, "ISOMETRICA (sin cotas) esc. %s" % etiqueta_escala(si), fs=5.6, bold=True)
    # origen de coordenadas del grupo de agujeros
    return tabla, s, (du, dv, dw)


def hoja_tabla_agujeros(pdf, ficha, tabla, hoja_txt, escala_txt):
    """Segunda hoja: tabla de agujeros (vista, etiqueta, Ø, X, Y respecto a la esquina inferior izquierda de esa vista)."""
    h = Hoja()
    h.marco()
    h.texto(MARGEN + 4, H - 20, "TABLA DE AGUJEROS - %s" % ficha["nombre"], fs=10, ha="left", bold=True)
    h.texto(MARGEN + 4, H - 27, "X, Y medidos desde la esquina inferior izquierda de la vista indicada (F = principal, T = planta, L = lateral). Unidades: mm.", fs=6.2, ha="left", c="#444444")
    cols = [("Vista", 18), ("Etiqueta", 24), ("Ø (mm)", 24), ("X (mm)", 28), ("Y (mm)", 28)]
    n = len(tabla)
    por_col = 38
    n_bloques = (n + por_col - 1) // por_col
    for b in range(n_bloques):
        x0 = MARGEN + 6 + b * 124
        y = H - 38
        xx = x0
        for nm, ancho in cols:
            h.texto(xx + ancho / 2, y, nm, fs=6.2, bold=True)
            xx += ancho
        h.linea((x0, y - 3), (x0 + sum(c[1] for c in cols), y - 3), lw=0.4)
        for k, fila in enumerate(tabla[b * por_col:(b + 1) * por_col]):
            yy = y - 8 - k * 5.4
            vals = [fila[0], fila[1], fmt(fila[2]), "%.2f" % fila[3], "%.2f" % fila[4]]
            xx = x0
            for (nm, ancho), val in zip(cols, vals):
                h.texto(xx + ancho / 2, yy, val, fs=6.2)
                xx += ancho
    d = dict(ficha); d["hoja"] = hoja_txt; d["escala"] = escala_txt
    h.cajetin(d)
    h.guardar_pagina(pdf)
