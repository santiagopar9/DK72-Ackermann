# -*- coding: utf-8 -*-
"""generar_planos_conjuntos.py - Planos acotados del ENSAMBLE general (2 hojas), de cada SUBENSAMBLE (grupos 01-10 + tornilleria) y lista de
partes (BOM) del DK72-R1 rev3. Uso: python3 generar_planos_conjuntos.py [carpeta_salida]"""
import os, sys, math, time
import numpy as np
import cadquery as cq
from matplotlib.backends.backend_pdf import PdfPages
import ensamble_r1_cq as A, ensamble_r1 as E, cq_comun as C, r1_piezas as RP, r3_herrajes as HR, r1_params as P
import tabla_piezas as T
import planos_pieza as PP
from planos_pieza import Vista, dibujar_vista, _reducir
from planos_hoja import Hoja, W, H, ESCALAS, etiqueta_escala, fmt

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/cad_r3/planos"
os.makedirs(os.path.join(OUT, "ensambles"), exist_ok=True)
filas, total, masa_id, base = T.generar(verbose=False)
datos = {f[0]: f for f in filas}

# ------------------------- componentes posicionados (sistema del carro, piso z=0) -------------------------
cache, comps = {}, []
for pid, nombre, R, t in A.colocaciones(0.0):
    if pid not in cache:
        cache[pid] = C.pieza_a_cq(base[pid]).val()
    comps.append((pid, nombre, cache[pid].moved(C.localizacion(R, t))))


def compuesto(sel):
    return cq.Compound.makeCompound([s for pid, n, s in comps if sel(pid, n)])


def bbox(sel):
    bs = [s.BoundingBox() for pid, n, s in comps if sel(pid, n)]
    return (min(b.xmin for b in bs), min(b.ymin for b in bs), min(b.zmin for b in bs), max(b.xmax for b in bs), max(b.ymax for b in bs), max(b.zmax for b in bs))


# vistas del carro: observador, eje x de imagen
DIRS = {"F": ((0, 1, 0), (-1, 0, 0)), "T": ((0, 0, 1), (1, 0, 0)), "L": ((-1, 0, 0), (0, -1, 0)),
        "B": ((0, -1, 0), (1, 0, 0)), "R": ((1, 0, 0), (0, 1, 0)), "U": ((0, 0, -1), (1, 0, 0))}
NOMBRE = {"F": "VISTA FRONTAL", "T": "PLANTA (superior)", "L": "LATERAL IZQUIERDA", "B": "VISTA POSTERIOR", "R": "LATERAL DERECHA", "U": "VISTA INFERIOR"}


def img(v, p3):
    """Punto 3D del carro -> coordenadas de imagen de la vista v."""
    return float(np.dot(p3, v.Vx)), float(np.dot(p3, v.Vy))


def cadena(hoja, v, eje, niveles3d, fila=1, lado=None, rotulos=None, sep=None):
    """Cadena de cotas entre 'niveles3d' (puntos 3D con SOLO la coordenada relevante) sobre la vista v. eje 'h' o 'v'. lado: 'abajo/arriba' o 'izq/der'."""
    k = 0 if eje == "h" else 1
    vals = sorted(set(round(img(v, p)[k], 2) for p in niveles3d))
    # elimina niveles muy juntos (<sep papel)
    sep = (7.0 if eje == "h" else 6.2) / v.s if sep is None else sep
    lim = [vals[0]]
    for x in vals[1:]:
        if x - lim[-1] >= sep:
            lim.append(x)
    if len(lim) > 1 and lim[-1] != vals[-1]:
        lim[-1] = vals[-1]
    vals = lim
    d = 8.5 * fila
    if eje == "h":
        lado = lado or "abajo"
        y_obj = v.p(0, v.y0 if lado == "abajo" else v.y1)[1]
        y_dim = y_obj + (-d if lado == "abajo" else d)
        for a, b in zip(vals[:-1], vals[1:]):
            hoja.cota_h(v.p(a, 0)[0], v.p(b, 0)[0], y_obj, y_dim, (rotulos or {}).get((a, b), fmt(b - a)))
    else:
        lado = lado or "izq"
        x_obj = v.p(v.x0 if lado == "izq" else v.x1, 0)[0]
        x_dim = x_obj + (-d if lado == "izq" else d)
        for a, b in zip(vals[:-1], vals[1:]):
            hoja.cota_v(v.p(0, a)[1], v.p(0, b)[1], x_obj, x_dim, (rotulos or {}).get((a, b), fmt(b - a)))
    return vals


def total(hoja, v, eje, lado, fila, a=None, b=None, txt=None):
    k = 0 if eje == "h" else 1
    lo = (v.x0, v.y0)[k] if a is None else a
    hi = (v.x1, v.y1)[k] if b is None else b
    d = 8.5 * fila
    if eje == "h":
        y_obj = v.p(0, v.y0 if lado == "abajo" else v.y1)[1]
        hoja.cota_h(v.p(lo, 0)[0], v.p(hi, 0)[0], y_obj, y_obj + (-d if lado == "abajo" else d), txt or fmt(hi - lo))
    else:
        x_obj = v.p(v.x0 if lado == "izq" else v.x1, 0)[0]
        hoja.cota_v(v.p(0, lo)[1], v.p(0, hi)[1], x_obj, x_obj + (-d if lado == "izq" else d), txt or fmt(hi - lo))


def layout(vs, dims_FTL):
    """Coloca F, T, L en 1er diedro con una escala comun y devuelve s."""
    F, Tt, Lt = vs
    ancho = W - 2 * 12 - 2 * 40 - 30
    alto = H - 2 * 12 - 72 + 10 - 2 * 38 - 4
    s = ESCALAS[-1]
    for c in ESCALAS:
        if (F.w + Lt.w) * c <= ancho and (F.h + Tt.h) * c <= alto:
            s = c; break
    for v in vs:
        v.s = s
    F.org = (12 + 42.0, H - 12 - 8.0 - F.h * s)
    Lt.org = (F.org[0] + F.w * s + 34.0, F.org[1])
    Tt.org = (F.org[0], F.org[1] - 40.0 - Tt.h * s)
    return s


def ficha(nombre, idc, material, cant, medidas, masa, notas, sub=""):
    return dict(nombre=nombre, id=idc, material=material, cant=cant, medidas=medidas, masa=masa, notas=notas, subtitulo=sub)


# ======================================================================================================
def fila_vistas(keys, comp, ancho_max=None, alto_max=179.0, gap=48.0):
    """Vistas en una fila (misma altura superior) con escala estandar comun. Devuelve (dict, s)."""
    vs = {k: Vista(k, comp, *DIRS[k]) for k in keys}
    ancho_max = ancho_max or (W - 2 * 12 - 56.0)
    s = ESCALAS[-1]
    for c in ESCALAS:
        if sum(v.w for v in vs.values()) * c + gap * (len(vs) - 1) <= ancho_max and max(v.h for v in vs.values()) * c <= alto_max:
            s = c; break
    x = 12 + 44.0
    ytop = H - 12 - 14.0
    for k in keys:
        v = vs[k]; v.s = s
        v.org = (x, ytop - v.h * s)
        x += v.w * s + gap
    return vs, s


def datos_clave(h, x0, y0, b, zA, chasis):
    claves = [
        ("DATOS CLAVE (mm)", None),
        ("Distancia entre ejes", fmt(P.L)), ("Via (entre centros de rueda)", fmt(P.VIA)),
        ("Ancho total", fmt(b[3] - b[0])), ("Largo total", fmt(b[4] - b[1])), ("Alto total (sobre el piso)", fmt(b[5])),
        ("Llanta Ø x ancho", "%s x %s" % (fmt(P.LLANTA_D_EXT), fmt(P.LLANTA_ANCHO))),
        ("Altura del eje sobre el piso", fmt(zA)),
        ("Luz libre de la bandeja al piso", fmt(chasis[2])),
        ("Voladizo trasero / delantero", "%s / %s" % (fmt(-b[1]), fmt(b[4] - P.L))),
        ("Giro max. rueda interior", "40 grados"),
        ("Masa estimada [S]", "%.0f g" % total_masa()),
    ]
    for k, (a, bb_) in enumerate(claves):
        yy = y0 - k * 5.2
        if bb_ is None:
            h.texto(x0, yy, a, fs=7, ha="left", bold=True)
        else:
            h.texto(x0, yy, a, fs=6.2, ha="left"); h.texto(x0 + 62, yy, bb_, fs=6.2, ha="left", bold=True)


def etiquetas(h, vs, s):
    for k, v in vs.items():
        h.texto(v.p(v.x0, 0)[0] + v.w * s / 2, v.p(0, v.y1)[1] + 4.2, NOMBRE[k], fs=6.5, bold=True)


def cierre(h, nombre, b, s, hoja_txt, notas, pdf):
    d = ficha(nombre, "DK72-R1_ENSAMBLE_GENERAL", "Ver lista de partes", "1", "%.1f x %.1f x %.1f" % (b[3] - b[0], b[4] - b[1], b[5]),
              "%.0f g [S]" % total_masa(), notas, "Plano de conjunto")
    d["escala"] = etiqueta_escala(s); d["hoja"] = hoja_txt
    h.cajetin(d)
    h.guardar_pagina(pdf)


def niveles_general(b):
    zA = P.Z_EJE + P.DZ_LLANTA
    chasis = bbox(lambda pid, n: pid == "R1-08A_bandeja_base_PLA")
    deck = bbox(lambda pid, n: pid == "R1-08B_deck_computo_PLA")
    radar = bbox(lambda pid, n: n.startswith("rad_"))
    pcb = bbox(lambda pid, n: n == "pcb")
    zs = [(0, 0, 0), (0, 0, zA), (0, 0, chasis[2]), (0, 0, chasis[5]), (0, 0, deck[2]), (0, 0, deck[5]), (0, 0, radar[2]), (0, 0, b[5])]
    xs = [(b[0], 0, 0), (-P.X_RUEDA, 0, 0), (P.X_RUEDA, 0, 0), (b[3], 0, 0)]
    ys = [(0, b[1], 0), (0, 0, 0), (0, P.L, 0), (0, b[4], 0)]
    return zA, chasis, zs, xs, ys


def hoja_general_1(pdf, cl):
    comp = compuesto(lambda pid, n: True)
    b = bbox(lambda pid, n: True)
    zA, chasis, zs, xs, ys = niveles_general(b)
    vs, s = fila_vistas(["F", "L"], comp)
    h = Hoja(); h.marco()
    for v in vs.values():
        dibujar_vista(h, v)
    F, Lt = vs["F"], vs["L"]
    cadena(h, F, "h", xs, fila=1, lado="abajo"); total(h, F, "h", "abajo", 2)
    cadena(h, F, "v", zs, fila=1, lado="izq"); total(h, F, "v", "izq", 2)
    cadena(h, Lt, "h", ys, fila=1, lado="abajo"); total(h, Lt, "h", "abajo", 2)
    cadena(h, Lt, "v", zs, fila=1, lado="der")
    xo = Lt.p(Lt.x1, 0)[0]
    h.cota_v(Lt.p(0, 0)[1], Lt.p(0, P.LLANTA_D_EXT)[1], xo, xo + 17.0, "Ø%s" % fmt(P.LLANTA_D_EXT))
    etiquetas(h, vs, s)
    datos_clave(h, 60.0, F.org[1] - 36.0, b, zA, chasis)
    cierre(h, "Ensamble general DK72-R1 rev3 (1/3): frontal y lateral", b, s, "1/3",
           "Vistas con lineas ocultas de %d piezas y herrajes posicionados. Origen: centro del eje trasero proyectado al piso; +X derecha, +Y frente, +Z arriba. "
           "Las llantas de caucho (Ø%s x %s) elevan el eje a %s mm; el piso queda en z = 0. Cotas verticales: piso, eje, base y tope de bandeja, base y tope del deck, base del radar, tope total. "
           "Medidas con [S]/[D] en la lista de partes." % (len(comps), fmt(P.LLANTA_D_EXT), fmt(P.LLANTA_ANCHO), fmt(zA)), pdf)
    return b


def total_masa():
    return sum(f[6] for f in filas)


def hoja_general_2(pdf, b):
    comp = compuesto(lambda pid, n: True)
    zA, chasis, zs, xs, ys = niveles_general(b)
    vs, s = fila_vistas(["T", "U"], comp)
    h = Hoja(); h.marco()
    for v in vs.values():
        dibujar_vista(h, v)
    for k in "TU":
        cadena(h, vs[k], "h", xs, fila=1, lado="abajo"); total(h, vs[k], "h", "abajo", 2)
        cadena(h, vs[k], "v", ys, fila=1, lado="izq"); total(h, vs[k], "v", "izq", 2)
    etiquetas(h, vs, s)
    cierre(h, "Ensamble general DK72-R1 rev3 (2/3): planta e inferior", b, s, "2/3",
           "Planta (superior) e inferior. Cotas: ancho total, via entre centros de rueda (204), voladizos laterales; largo total, voladizo trasero, distancia entre ejes (197) y voladizo delantero.", pdf)


def hoja_general_3(pdf, b):
    comp = compuesto(lambda pid, n: True)
    zA, chasis, zs, xs, ys = niveles_general(b)
    vs, s = fila_vistas(["B", "R"], comp)
    h = Hoja(); h.marco()
    for v in vs.values():
        dibujar_vista(h, v)
    Bk, Rt = vs["B"], vs["R"]
    cadena(h, Bk, "h", xs, fila=1, lado="abajo"); total(h, Bk, "h", "abajo", 2)
    cadena(h, Bk, "v", zs, fila=1, lado="izq"); total(h, Bk, "v", "izq", 2)
    cadena(h, Rt, "h", ys, fila=1, lado="abajo"); total(h, Rt, "h", "abajo", 2)
    cadena(h, Rt, "v", zs, fila=1, lado="der")
    etiquetas(h, vs, s)
    N = np.array([1.0, 1.0, 0.9]); N /= np.linalg.norm(N)
    right = np.cross(-N, np.array([0, 0, 1.0])); right /= np.linalg.norm(right)
    I = Vista("I", comp, N, right)
    x_min = 60.0; x_max = W - 60.0; y_min = 80; y_max = Bk.org[1] - 34.0
    aw, ah = x_max - x_min, y_max - y_min
    if aw > 40 and ah > 30:
        si = min(aw / I.w, ah / I.h)
        I.s = si; I.org = (x_min + (aw - I.w * si) / 2, y_min + (ah - I.h * si) / 2)
        for tipo, pts in I.vis:
            h.poli([I.p(*q) for q in pts], lw=0.3, c="k", z=3)
        h.texto(x_min + aw / 2, y_min + ah + 2, "ISOMETRICA (sin cotas) esc. %s" % etiqueta_escala(si), fs=6, bold=True)
    cierre(h, "Ensamble general DK72-R1 rev3 (3/3): posterior, lateral derecha e isometrica", b, s, "3/3",
           "Vista posterior, lateral derecha e isometrica. La altura maxima la da el radar HC-SR04 sobre el servo SG90.", pdf)


# ======================================================================================================
def hoja_subensamble(pdf, clave, titulo, ids, nota):
    sel = lambda pid, n: pid in ids
    if not any(sel(p, n) for p, n, _ in comps):
        return None
    comp = compuesto(sel)
    b = bbox(sel)
    F, Tt, Lt = (Vista(k, comp, *DIRS[k]) for k in "FTL")
    s = layout((F, Tt, Lt), None)
    h = Hoja(); h.marco()
    for v in (F, Tt, Lt):
        dibujar_vista(h, v)
    # cotas: extremos + niveles de los componentes mas importantes (centros) para ubicarlos en el carro
    def niveles(ax):
        k = {"x": 0, "y": 1, "z": 2}[ax]
        vals = {round(b[k], 2), round(b[k + 3], 2)}
        for pid, n, sld in comps:
            if pid in ids and not pid.startswith("R1-H-"):
                bb = sld.BoundingBox()
                for lo, hi in ((bb.xmin, bb.xmax), (bb.ymin, bb.ymax), (bb.zmin, bb.zmax))[k:k + 1]:
                    vals.add(round(lo, 2)); vals.add(round(hi, 2))
        return sorted(vals)
    def pts(ax, lst):
        return [{"x": (v, 0, 0), "y": (0, v, 0), "z": (0, 0, v)}[ax] for v in lst]
    def limitar(lst, maxn=8):
        if len(lst) <= maxn:
            return lst
        paso = len(lst) / float(maxn - 1)
        return sorted(set([lst[0], lst[-1]] + [lst[int(i * paso)] for i in range(1, maxn - 1)]))
    cadena(h, F, "h", pts("x", limitar(niveles("x"))), fila=1, lado="abajo"); total(h, F, "h", "abajo", 2)
    cadena(h, F, "v", pts("z", limitar(niveles("z"))), fila=1, lado="izq"); total(h, F, "v", "izq", 2)
    cadena(h, Lt, "h", pts("y", limitar(niveles("y"))), fila=1, lado="abajo"); total(h, Lt, "h", "abajo", 2)
    cadena(h, Tt, "v", pts("y", limitar(niveles("y"))), fila=1, lado="izq"); total(h, Tt, "v", "izq", 2)
    for v, k in ((F, "F"), (Tt, "T"), (Lt, "L")):
        h.texto(v.p(v.x0, 0)[0] + v.w * s / 2, v.p(0, v.y1)[1] + 4.2, NOMBRE[k], fs=6.5, bold=True)
    # lista de partes en el espacio libre (derecha) o en la 2.a hoja
    partes = {}
    for pid, n, sld in comps:
        if pid in ids:
            partes[pid] = partes.get(pid, 0) + 1
    d = ficha(titulo, "SUBENSAMBLE %s" % clave, "Ver lista de partes (hoja 2)", "1", "%.1f x %.1f x %.1f (en el carro)" % (b[3] - b[0], b[4] - b[1], b[5] - b[2]),
              "%.1f g [S]" % sum(datos[p][5] * c for p, c in partes.items()), nota + "\nCotas = coordenadas en el sistema del carro (origen: centro del eje trasero al piso; +X der., +Y frente, +Z arriba).", "Plano de subensamble")
    d["escala"] = etiqueta_escala(s); d["hoja"] = "1/2"
    h.cajetin(d)
    h.guardar_pagina(pdf)
    # hoja 2: partes
    t = Hoja(); t.marco()
    t.texto(16, H - 20, "LISTA DE PARTES - %s" % titulo, fs=10, ha="left", bold=True)
    cols = [("Item", 12), ("ID", 78), ("Pieza", 118), ("Cant.", 14), ("Material / color", 74), ("Medidas locales (mm)", 52), ("Masa unit. (g)", 24)]
    y = H - 32; x = 16
    for nm, w in cols:
        t.texto(x + w / 2, y, nm, fs=6.4, bold=True); x += w
    t.linea((16, y - 3), (16 + sum(c[1] for c in cols), y - 3), lw=0.5)
    for k, (pid, c) in enumerate(sorted(partes.items())):
        f = datos[pid]
        yy = y - 8 - k * 5.0
        vals = [str(k + 1), pid, f[1][:70], str(c), f[2][:44], f[4], "%.2f" % f[5]]
        x = 16
        for (nm, w), v_ in zip(cols, vals):
            t.texto(x + 1.2, yy, v_, fs=5.8, ha="left"); x += w
    d2 = dict(d); d2["hoja"] = "2/2"; d2["escala"] = "-"
    t.cajetin(d2)
    t.guardar_pagina(pdf)
    return b, partes


GRUPO_TXT = {"01": "Chumaceras y rodamientos del eje trasero", "02": "Eje trasero", "03": "Engranes de traccion", "04": "Placas, separadores y soportes del motor",
             "05": "Direccion: cremallera, pinon y bielas", "06": "Manguetas", "07": "Placas de direccion", "08": "Bandeja y deck",
             "09": "Motores, ruedas y electronica", "10": "Bujes, guias, soportes y accesorios (impresos y mecanizados)"}


def bom(pdf):
    """Lista de partes completa del carro (todas las paginas)."""
    cols = [("Item", 11), ("ID", 76), ("Pieza", 112), ("Cant.", 13), ("Material / color", 66), ("Medidas locales (mm)", 46), ("Masa u. (g)", 20), ("Masa tot. (g)", 22), ("Rotulo", 14)]
    por = 33
    N = (len(filas) + por - 1) // por
    for pg in range(N):
        t = Hoja(); t.marco()
        t.texto(16, H - 20, "LISTA DE PARTES COMPLETA - DK72-R1 rev3 (hoja %d/%d)" % (pg + 1, N), fs=10, ha="left", bold=True)
        y = H - 32; x = 16
        for nm, w in cols:
            t.texto(x + w / 2, y, nm, fs=6.2, bold=True); x += w
        t.linea((16, y - 3), (16 + sum(c[1] for c in cols), y - 3), lw=0.5)
        for k, f in enumerate(filas[pg * por:(pg + 1) * por]):
            yy = y - 8 - k * 5.3
            vals = [str(pg * por + k + 1), f[0], f[1][:68], str(f[3]), f[2][:40], f[4], "%.2f" % f[5], "%.1f" % f[6], "%s/%s" % (f[7], f[8])]
            x = 16
            for (nm, w), v_ in zip(cols, vals):
                t.texto(x + 1.2, yy, v_, fs=5.6, ha="left"); x += w
        if pg == N - 1:
            t.texto(16, 71.5, "MASA TOTAL ESTIMADA [S]: %.0f g  (%d tipos de pieza, %d componentes)" % (total_masa(), len(filas), len(comps)), fs=8, ha="left", bold=True)
        d = ficha("Lista de partes - DK72-R1 rev3", "DK72-R1_BOM", "-", "-", "-", "%.0f g" % total_masa(),
                  "Rotulos: RV requisito verificado | I interpretacion | S supuesto | D desconocido (primera letra = medidas, segunda = masa). La cantidad se cuenta del ensamble.", "Lista de partes")
        d["escala"] = "-"; d["hoja"] = "%d/%d" % (pg + 1, N)
        t.cajetin(d)
        t.guardar_pagina(pdf)


if __name__ == "__main__":
    t0 = time.time()
    ruta = os.path.join(OUT, "ensambles", "00_Ensamble_general_DK72-R1.pdf")
    with PdfPages(ruta) as pdf:
        b = hoja_general_1(pdf, None)
        hoja_general_2(pdf, b)
        hoja_general_3(pdf, b)
    print("general OK", time.time() - t0, "bbox", [round(x, 1) for x in b])
    from planos_hoja import plt
    base_ids = {p.id for p in RP.todas()}
    for n, g in RP.GRUPOS:
        ids = {p.id for p in g()}
        ruta = os.path.join(OUT, "ensambles", "%s_Subensamble_grupo_%s.pdf" % (n, n))
        with PdfPages(ruta) as pdf:
            r = hoja_subensamble(pdf, n, "Subensamble %s: %s" % (n, GRUPO_TXT[n]), ids, "Piezas del grupo %s en su posicion de ensamble." % n)
        print("grupo", n, "OK" if r else "(vacio)", round(time.time() - t0))
    ids_h = {pid for pid in datos if pid.startswith("R1-H-")}
    ruta = os.path.join(OUT, "ensambles", "11_Subensamble_tornilleria.pdf")
    with PdfPages(ruta) as pdf:
        hoja_subensamble(pdf, "11", "Subensamble 11: tornilleria, tuercas, arandelas e insertos", ids_h, "Todos los herrajes en su posicion de ensamble.")
    ruta = os.path.join(OUT, "ensambles", "99_Lista_de_partes_BOM.pdf")
    with PdfPages(ruta) as pdf:
        bom(pdf)
    print("TODO OK", round(time.time() - t0))
