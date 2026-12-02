"""Exportacion para fabricacion:
   STL binario (mm)  -> universal, lo abre cualquier laminador
   3MF               -> mismo modelo con unidades declaradas
   DXF y SVG         -> contornos 2D de las piezas de corte laser
   informe de validacion de mallas
"""
import os, struct, zipfile, numpy as np
from geom import *
import printable as PR
import meshcheck as MC
import model as M

OUT = "out/fabricacion"
P, D = M.P, M.D


def _dirs():
    for d in ("stl", "3mf", "corte_laser"):
        os.makedirs(f"{OUT}/{d}", exist_ok=True)


# ------------------------------------------------------------------ STL ---
def write_stl(meshes, path, name="pieza"):
    T = []
    for m in meshes:
        V, F = m.V, m.F
        a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        n = np.cross(b-a, c-a)
        ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
        T.append(np.concatenate([n/ln, a, b, c], axis=1))
    T = np.vstack(T).astype(np.float32)
    with open(path, "wb") as f:
        f.write((f"{name} - mm - carro escala Ackermann").ljust(80)[:80]
                .encode("ascii", "replace"))
        f.write(struct.pack("<I", len(T)))
        buf = bytearray()
        for row in T:
            buf += struct.pack("<12fH", *row.tolist(), 0)
        f.write(buf)
    return len(T)


# ------------------------------------------------------------------ 3MF ---
_CT = ('<?xml version="1.0" encoding="UTF-8"?>\n'
       '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
       '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
       '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
       '</Types>')
_RELS = ('<?xml version="1.0" encoding="UTF-8"?>\n'
         '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
         '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
         'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
         '</Relationships>')


def write_3mf(meshes, path):
    objs, items = [], []
    for i, m in enumerate(meshes, start=1):
        v = "".join(f'<vertex x="{p[0]:.5f}" y="{p[1]:.5f}" z="{p[2]:.5f}"/>'
                    for p in m.V)
        t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.F)
        objs.append(f'<object id="{i}" type="model"><mesh><vertices>{v}'
                    f'</vertices><triangles>{t}</triangles></mesh></object>')
        items.append(f'<item objectid="{i}"/>')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<model unit="millimeter" xml:lang="en-US" '
           'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
           '<resources>' + "".join(objs) + '</resources>'
           '<build>' + "".join(items) + '</build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _CT)
        z.writestr("_rels/.rels", _RELS)
        z.writestr("3D/3dmodel.model", xml)


# ------------------------------------------------------------ DXF / SVG ---
def _dxf_line(x1, y1, x2, y2, layer="CORTE"):
    return (f"0\nLINE\n8\n{layer}\n10\n{x1:.4f}\n20\n{y1:.4f}\n30\n0.0\n"
            f"11\n{x2:.4f}\n21\n{y2:.4f}\n31\n0.0\n")


def _dxf_circle(cx, cy, r, layer="CORTE"):
    return (f"0\nCIRCLE\n8\n{layer}\n10\n{cx:.4f}\n20\n{cy:.4f}\n30\n0.0\n"
            f"40\n{r:.4f}\n")


def write_dxf(loops, circles, path):
    """DXF R12 (LINE + CIRCLE): lo lee cualquier CAM de corte laser."""
    s = "0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n"
    s += "0\nSECTION\n2\nENTITIES\n"
    for L in loops:
        L = np.asarray(L, float)
        for i in range(len(L)):
            a, b = L[i], L[(i+1) % len(L)]
            s += _dxf_line(a[0], a[1], b[0], b[1])
    for cx, cy, r in circles:
        s += _dxf_circle(cx, cy, r)
    s += "0\nENDSEC\n0\nEOF\n"
    open(path, "w").write(s)


def write_svg(loops, circles, path, margin=6.0):
    pts = np.vstack([np.asarray(L, float) for L in loops])
    lo, hi = pts.min(0) - margin, pts.max(0) + margin
    w, h = hi - lo
    def T(p): return (p[0]-lo[0], hi[1]-p[1])          # SVG con Y hacia abajo
    body = []
    for L in loops:
        d = " ".join(("M" if i == 0 else "L") + f"{T(p)[0]:.3f},{T(p)[1]:.3f}"
                     for i, p in enumerate(np.asarray(L, float)))
        body.append(f'<path d="{d} Z" fill="none" stroke="#000" '
                    f'stroke-width="0.1"/>')
    for cx, cy, r in circles:
        x, y = T((cx, cy))
        body.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r:.3f}" '
                    f'fill="none" stroke="#000" stroke-width="0.1"/>')
    open(path, "w").write(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}mm" '
        f'height="{h:.3f}mm" viewBox="0 0 {w:.3f} {h:.3f}">\n'
        + "\n".join(body) + "\n</svg>\n")


# ------------------------------------------------------- contornos 2D -----
def _circle_entities(holes):
    """Separa los agujeros circulares (se exportan como CIRCLE) del resto."""
    circles, loops = [], []
    for h in holes:
        H = np.asarray(h, float)
        c = H.mean(0)
        r = np.linalg.norm(H - c, axis=1)
        if r.std() < 1e-3 and len(H) >= 10:
            circles.append((float(c[0]), float(c[1]), float(r.mean())))
        else:
            loops.append(H)
    return loops, circles


def corte_laser():
    """Contornos de las dos placas planas para corte laser."""
    p, d = P, D
    salida = []
    # --- placa de chasis ---
    import printable
    holes = []
    holes.append(rect_poly(d['rear_x'], p['gear_y'], 54, 16))
    holes.append(printable.circ(p['bell_x'], 0, 9.0))
    holes.append(rect_poly(-34, -34, 20, 10))
    holes.append(rect_poly(58, 0, 22, 34))
    for sx in (-1, 1):
        for sy in (-1, 1):
            holes.append(printable.circ(p['deck_cx']+sx*(p['deck_l']/2-12),
                                        sy*(p['deck_w']/2-5), printable.M3_LIBRE))
    for s in (-1, 1):
        for dx in (-11, 11):
            holes.append(printable.circ(d['rear_x']+dx, s*p['brg_y'],
                                        printable.M3_LIBRE))
    for dx in (-13, 13):
        holes.append(printable.circ(d['mot_x']+dx, p['gear_y']-13.5,
                                    printable.M3_LIBRE))
    for dx in (-16, 16):
        holes.append(rect_poly(d['mot_x']+dx, -30.0, 3.5, 12))
    for s in (-1, 1):
        holes.append(printable.circ(p['bell_x'], s*8.5, printable.M3_LIBRE))
    for s in (-1, 1):
        holes.append(printable.circ(d['front_x'], s*26, printable.M3_LIBRE))
    for s in (-1, 1):
        holes.append(printable.circ(p['bell_x']-24, s*22, printable.M3_ROSCA))
    lo, ci = _circle_entities(holes)
    salida.append(("01_placa_chasis", [M._plate_outline()] + lo, ci))
    # --- deck ---
    holes = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            holes.append(printable.circ(sx*(p['deck_l']/2-12),
                                        sy*(p['deck_w']/2-5), printable.M3_LIBRE))
    holes.append(rect_poly(p['deck_l']/2-34, 0, 16, 30))
    lo, ci = _circle_entities(holes)
    salida.append(("02_deck_electronica",
                   [rounded_rect(p['deck_l'], p['deck_w'], 8)] + lo, ci))
    return salida


# ----------------------------------------------------------------- main ---
def main():
    _dirs()
    filas, avisos = [], 0
    for nm, fn, qty, proc in PR.CATALOGO:
        ms = fn()
        # apoyar la pieza sobre z=0
        zmin = min(float(m.V[:, 2].min()) for m in ms)
        for m in ms: m.translate(z=-zmin)
        n = write_stl(ms, f"{OUT}/stl/{nm}.stl", nm)
        write_3mf(ms, f"{OUT}/3mf/{nm}.3mf")
        rs = [MC.check([m], m.name) for m in ms]
        ok = all(r['estanca'] and r['normales_ok'] and r['degenerados'] == 0
                 for r in rs)
        if not ok: avisos += 1
        V = np.vstack([m.V for m in ms])
        tam = V.max(0) - V.min(0)
        vol = sum(r['volumen_mm3'] for r in rs)
        filas.append((nm, qty, proc, len(ms), n, tam, vol, ok))
    for nm, fn, qty, proc in PR.CATALOGO_PARTIDO:
        ms = fn()
        zmin = min(float(m.V[:, 2].min()) for m in ms)
        for m in ms: m.translate(z=-zmin)
        n = write_stl(ms, f"{OUT}/stl/{nm}.stl", nm)
        write_3mf(ms, f"{OUT}/3mf/{nm}.3mf")
        rs = [MC.check([m], m.name) for m in ms]
        ok = all(r['estanca'] and r['normales_ok'] for r in rs)
        if not ok: avisos += 1
        V = np.vstack([m.V for m in ms]); tam = V.max(0) - V.min(0)
        filas.append((nm, qty, proc, len(ms), n, tam,
                      sum(r['volumen_mm3'] for r in rs), ok))
    for nm, loops, circles in corte_laser():
        write_dxf(loops, circles, f"{OUT}/corte_laser/{nm}.dxf")
        write_svg(loops, circles, f"{OUT}/corte_laser/{nm}.svg")

    # ---- informe ----
    L = ["INFORME DE VALIDACION DE MALLAS",
         "=" * 78,
         "Todas las piezas en milimetros, apoyadas sobre Z = 0.",
         "'volumenes' = solidos cerrados que el laminador fusiona automaticamente.",
         ""]
    L.append(f"{'pieza':26s} {'cant':>4s} {'vol':>4s} {'tri':>6s} "
             f"{'tamano (mm)':>22s} {'material':>9s}  estado")
    L.append("-"*78)
    for nm, qty, proc, nv, n, tam, vol, ok in filas:
        L.append(f"{nm:26s} {qty:4d} {nv:4d} {n:6d} "
                 f"{tam[0]:6.1f} x{tam[1]:6.1f} x{tam[2]:6.1f} "
                 f"{vol/1000:7.1f} cm3  {'OK' if ok else 'REVISAR'}")
    L += ["",
          "Las piezas 01a/01b/01c son la ALTERNATIVA al chasis entero (01):",
          "el chasis completo mide 275 mm y no entra en camas de 220 x 220.",
          "Imprimi 01 si tu cama lo permite, o 01a + 01b + 01c si no.",
          "", f"Piezas con aviso: {avisos}",
          "", "Formatos generados:",
          "  stl/          STL binario, milimetros  (universal)",
          "  3mf/          3MF con unidades declaradas (Cura, PrusaSlicer, Orca, Bambu)",
          "  corte_laser/  DXF R12 y SVG de las dos placas planas"]
    open(f"{OUT}/INFORME_mallas.txt", "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
