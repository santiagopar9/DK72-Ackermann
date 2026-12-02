# -*- coding: utf-8 -*-
# Toma los STL "crudos" exportados por Fusion (impresion 3d/stl_crudo) y deja en impresion 3d/ una copia de cada pieza
# ya acostada sobre su cara plana mas grande (la que apoya en la cama), centrada en X/Y y con Z minimo = 0.
# Solo Python estandar (sin numpy). Uso: python orientar_stl.py
import os, struct, math, sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(RAIZ, "impresion 3d")
CRUDO = os.path.join(CARPETA, "stl_crudo")
# cantidades a imprimir de cada archivo (el resto, 1)
CANTIDAD = {"H_Llanta_Delantera": 2}


def leer_stl(ruta):
    datos = open(ruta, "rb").read()
    tris = []
    if len(datos) >= 84 and 84 + struct.unpack("<I", datos[80:84])[0] * 50 == len(datos):
        n = struct.unpack("<I", datos[80:84])[0]
        for i in range(n):
            v = struct.unpack("<12fH", datos[84 + 50 * i: 134 + 50 * i])
            tris.append(((v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11])))
    else:
        pts = []
        for linea in datos.decode("utf-8", "ignore").splitlines():
            t = linea.split()
            if len(t) == 4 and t[0] == "vertex":
                pts.append((float(t[1]), float(t[2]), float(t[3])))
        tris = [tuple(pts[i:i + 3]) for i in range(0, len(pts) - 2, 3)]
    return tris


def escribir_stl(ruta, tris, nombre):
    with open(ruta, "wb") as f:
        f.write(nombre.encode("ascii", "ignore")[:79].ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            m = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            f.write(struct.pack("<12fH", nx / m, ny / m, nz / m, *a, *b, *c, 0))


# las 6 orientaciones: funcion que lleva cada eje a la posicion de "abajo = -Z"
GIROS = {
    "tal cual": lambda p: p,
    "180 sobre X": lambda p: (p[0], -p[1], -p[2]),
    "+90 sobre X": lambda p: (p[0], -p[2], p[1]),
    "-90 sobre X": lambda p: (p[0], p[2], -p[1]),
    "+90 sobre Y": lambda p: (p[2], p[1], -p[0]),
    "-90 sobre Y": lambda p: (-p[2], p[1], p[0]),
}


def area_apoyo(tris, tol=0.05):
    """Area de las caras que miran hacia abajo y estan en el plano minimo de Z (superficie de apoyo en la cama)."""
    zmin = min(p[2] for t in tris for p in t)
    area = 0.0
    for a, b, c in tris:
        if max(a[2], b[2], c[2]) - zmin > tol:
            continue
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nz = ux * vy - uy * vx
        if nz < 0:                       # normal hacia -Z
            area += -nz / 2.0
    return area


def main(CRUDO=CRUDO, CARPETA=CARPETA):
    if not os.path.isdir(CRUDO):
        print("No existe", CRUDO)
        return 1
    os.makedirs(CARPETA, exist_ok=True)
    filas = []
    for nombre in sorted(os.listdir(CRUDO)):
        if not nombre.lower().endswith(".stl"):
            continue
        tris = leer_stl(os.path.join(CRUDO, nombre))
        mejor = None
        for etiqueta, g in GIROS.items():
            t2 = [tuple(g(p) for p in t) for t in tris]
            ap = area_apoyo(t2)
            alto = max(p[2] for t in t2 for p in t) - min(p[2] for t in t2 for p in t)
            clave = (round(ap, 1), -alto)
            if mejor is None or clave > mejor[0]:
                mejor = (clave, etiqueta, t2, ap)
        _, etiqueta, t2, ap = mejor
        xs = [p[0] for t in t2 for p in t]
        ys = [p[1] for t in t2 for p in t]
        zs = [p[2] for t in t2 for p in t]
        dx, dy, dz = (max(xs) + min(xs)) / 2.0, (max(ys) + min(ys)) / 2.0, min(zs)
        t3 = [tuple((p[0] - dx, p[1] - dy, p[2] - dz) for p in t) for t in t2]
        escribir_stl(os.path.join(CARPETA, nombre), t3, nombre[:-4])
        filas.append((nombre[:-4], etiqueta, max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), ap, len(tris)))
    lineas = ["%-34s %-12s %8s %8s %8s %10s %5s" % ("Archivo", "Orientacion", "X mm", "Y mm", "Z mm", "Apoyo mm2", "Cant")]
    for n, e, x, y, z, ap, nt in filas:
        lineas.append("%-34s %-12s %8.1f %8.1f %8.1f %10.0f %5d" % (n, e, x, y, z, ap, CANTIDAD.get(n, 1)))
    texto = "\n".join(lineas)
    open(os.path.join(CARPETA, "lista_de_piezas.txt"), "w", encoding="utf-8").write(texto + "\n")
    print(texto)
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "final":
        base = os.path.join(RAIZ, "final")
        for sub in ("1_partes_impresas", "2_partes_compradas", "3_tornilleria_y_topes"):
            print("==", sub)
            main(os.path.join(base, "_stl_crudo", sub), os.path.join(base, sub))
        sys.exit(0)
    sys.exit(main())
