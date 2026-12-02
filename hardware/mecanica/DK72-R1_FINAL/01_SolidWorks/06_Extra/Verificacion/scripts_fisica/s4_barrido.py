# -*- coding: utf-8 -*-
"""
s4_barrido.py - AGENTE A, tarea 4: barrido de movimientos en el CAD con interferencia por interseccion booleana (CadQuery/OCP).
SOLO LEE el CAD. Salida: s4_barrido_salida.txt (via redireccion).

Uso:  python -I s4_barrido.py [parte ...]      partes: base dir radar mesh_dir mesh_tr giro_tras limites
      (sin argumentos = todas)
Umbral de interferencia: volumen > UMBRAL mm3 (verificar_cq.py usa 0.5; aqui 0.05 para ser mas estricto).
Metodo: para cada angulo se colocan TODAS las piezas (common.colocaciones_signed = ensamble_r1 + giro con signo) y se prueban los pares
(movil, otro) cuya transformacion RELATIVA cambio respecto a la de 0 grados (los pares que se mueven juntos como cuerpo rigido no cambian
y ya estan cubiertos por la linea base de 0 grados).
"""
import itertools
import math
import sys
import time
sys.path.insert(0, "/home/claude/cad_r3/informes/scripts_fisica")
import common as K
from common import P, E
import cadquery as cq

UMBRAL = 0.05
T0 = time.time()

PERMITIDO_MOVER_DIR = ("cremallera", "pinon_dir", "eje_motor_dir", "prisionero_pinon", "biela_der", "biela_izq")


def es_movil_dir(n):
    return (n in PERMITIDO_MOVER_DIR or n.startswith("dd_") or n.startswith("di_") or
            n.endswith("_RACKD") or n.endswith("_ARMD") or n.endswith("_RACKI") or n.endswith("_ARMI"))


def es_movil_radar(n):
    return n.startswith("rad_")


def mt(R, t):
    return (R, t)


def rel(Ri, ti, Rj, tj):
    """transformacion de j respecto a i: (Ri^T Rj, Ri^T (tj - ti))."""
    Rt = E.transpuesta(Ri)
    d = (tj[0] - ti[0], tj[1] - ti[1], tj[2] - ti[2])
    return (E.matmul(Rt, Rj), tuple(sum(Rt[a][b] * d[b] for b in range(3)) for a in range(3)))


def mismo(r1, r2, tol=1e-6):
    return (max(abs(r1[0][a][b] - r2[0][a][b]) for a in range(3) for b in range(3)) < tol and max(abs(r1[1][a] - r2[1][a]) for a in range(3)) < 1e-4)


def bb_solapa(b1, b2, m=0.0):
    return not (b1.xmax + m < b2.xmin or b2.xmax + m < b1.xmin or b1.ymax + m < b2.ymin or b2.ymax + m < b1.ymin or b1.zmax + m < b2.zmin or b2.zmax + m < b1.zmin)


def volumen_int(s1, s2):
    try:
        return s1.intersect(s2).Volume()
    except Exception:
        return -1.0


def distancia(s1, s2):
    try:
        return s1.distance(s2)
    except Exception:
        try:
            return s1.distance_to(s2)
        except Exception:
            return float("nan")


def cargar(angulo=0.0, radar=0.0, s_rack=None):
    cu = K.cuerpos(angulo, radar, s_rack)
    return {n: dict(pid=v[0], R=v[1], t=v[2], s=v[3], bb=v[3].BoundingBox()) for n, v in cu.items()}


BASE0 = None


def base0():
    global BASE0
    if BASE0 is None:
        BASE0 = cargar(0.0, 0.0)
    return BASE0


def comparar(cur, movil_fn, etiqueta, clearance=False, margen=2.0, solo_pares_con=None):
    """Prueba pares (movil, cualquiera) con transformacion relativa distinta de la de 0 grados. Devuelve (lista de (n1,n2,vol)), (clearances)."""
    b0 = base0()
    # piezas realmente distintas de 0 grados
    cambiaron = [n for n in cur if not (mismo((cur[n]["R"], cur[n]["t"]), (b0[n]["R"], b0[n]["t"])))]
    # control: las que cambiaron deben ser todas 'moviles' por diseno; las demas son FIJAS y no deben cambiar
    fijas_movidas = [n for n in cambiaron if not movil_fn(n)]
    movs_sin_cambio = []
    malos, claros = [], []
    for m in cambiaron:
        for n in cur:
            if n == m or (n in cambiaron and n < m):
                continue
            r_cur = rel(cur[m]["R"], cur[m]["t"], cur[n]["R"], cur[n]["t"])
            r_0 = rel(b0[m]["R"], b0[m]["t"], b0[n]["R"], b0[n]["t"])
            if mismo(r_cur, r_0):
                continue
            if not bb_solapa(cur[m]["bb"], cur[n]["bb"], margen if clearance else 0.0):
                continue
            v = volumen_int(cur[m]["s"], cur[n]["s"]) if bb_solapa(cur[m]["bb"], cur[n]["bb"]) else 0.0
            if v > UMBRAL or v < 0:
                malos.append((m, n, v))
            elif clearance:
                claros.append((distancia(cur[m]["s"], cur[n]["s"]), m, n))
    return cambiaron, fijas_movidas, malos, sorted(claros)


def parte_base():
    print("=" * 110)
    print("A. LINEA BASE a 0 grados, umbral %.2f mm3 (el verificar_cq.py usa 0.5). Todos los pares con cajas solapadas." % UMBRAL)
    b = base0()
    nombres = list(b)
    malos = []
    for n1, n2 in itertools.combinations(nombres, 2):
        if bb_solapa(b[n1]["bb"], b[n2]["bb"]):
            v = volumen_int(b[n1]["s"], b[n2]["s"])
            if v > UMBRAL or v < 0:
                malos.append((n1, n2, v))
    print("   componentes: %d ; pares con interferencia > %.2f mm3: %d" % (len(nombres), UMBRAL, len(malos)))
    for n1, n2, v in sorted(malos, key=lambda m: -m[2]):
        print("      INTERFERENCIA %-30s x %-30s %9.3f mm3" % (n1, n2, v))
    print("   [t=%.0fs]" % (time.time() - T0))


def parte_dir():
    print("=" * 110)
    print("B. BARRIDO DE DIRECCION -40..+40 paso 5 (+ = derecha). Pares (movil, otro) con transformacion relativa distinta de 0 grados.")
    tabla = []
    for a in range(-40, 41, 5):
        if a == 0:
            continue
        cur = cargar(float(a), 0.0)
        cambiaron, fijas_movidas, malos, _ = comparar(cur, es_movil_dir, "dir")
        print("   angulo %+3d: %3d piezas cambiaron de posicion | piezas FIJAS que se movieron: %s | interferencias nuevas: %d  [t=%.0fs]" % (
            a, len(cambiaron), fijas_movidas if fijas_movidas else "ninguna", len(malos), time.time() - T0))
        for m, n, v in sorted(malos, key=lambda x: -x[2]):
            print("        CONTACTO %+3d: %-26s x %-26s %9.3f mm3" % (a, m, n, v))
        tabla.append((a, len(cambiaron), fijas_movidas, malos))
    return tabla


def parte_claros():
    print("=" * 110)
    print("B2. HOLGURAS MINIMAS de las piezas de la direccion a +-35 y +-40 (distancia entre solidos; solo pares que cambiaron respecto a 0 grados, < 2 mm)")
    for a in (40, -40, 35):
        cur = cargar(float(a), 0.0)
        cambiaron, _, malos, claros = comparar(cur, es_movil_dir, "dir", clearance=True, margen=2.0)
        contactos = [(m, n) for d, m, n in claros if d < 0.001]
        sueltos = [(d, m, n) for d, m, n in claros if d >= 0.001]
        print("   angulo %+d  (interferencias %d). %d pares en contacto de diseno (distancia 0: pasador-agujero, cara sobre cara) y %d con holgura > 0." % (a, len(malos), len(contactos), len(sueltos)))
        print("      contactos de diseno (d=0): " + ", ".join("%s|%s" % c for c in contactos[:40]))
        print("      holguras < 2 mm (las 16 menores):")
        for d, m, n in sueltos[:16]:
            print("        %6.3f mm   %-26s %s" % (d, m, n))
    print("   [t=%.0fs]" % (time.time() - T0))


def parte_radar():
    print("=" * 110)
    print("C. BARRIDO DEL RADAR (SG90) -90..+90 paso 15, direccion a 0 y a +-40")
    for st in (0.0, 40.0, -40.0):
        for r in range(-90, 91, 15):
            if st == 0.0 and r == 0:
                continue
            if st != 0.0 and r not in (-90, 0, 90):
                continue
            cur = cargar(st, float(r))
            movil = lambda n: es_movil_radar(n) or es_movil_dir(n)
            cambiaron, fijas_movidas, malos, _ = comparar(cur, movil, "radar")
            print("   direccion %+3d radar %+4d: cambiaron %3d | FIJAS movidas: %s | interferencias nuevas: %d  [t=%.0fs]" % (
                st, r, len(cambiaron), fijas_movidas if fijas_movidas else "ninguna", len(malos), time.time() - T0))
            for m, n, v in sorted(malos, key=lambda x: -x[2]):
                print("        CONTACTO radar %+d: %-26s x %-26s %9.3f mm3" % (r, m, n, v))
    # holgura minima del barrido a +-90
    for r in (90, -90):
        cur = cargar(0.0, float(r))
        _, _, malos, claros = comparar(cur, es_movil_radar, "radar", clearance=True, margen=3.0)
        print("   holguras minimas con radar %+d (< 3 mm): %s" % (r, ", ".join("%s-%s %.2f" % (m, n, d) for d, m, n in claros[:8])))


def parte_mesh_dir():
    print("=" * 110)
    print("D. ENGRANE PIÑON/CREMALLERA: barrido FINO de la carrera s (mm, + hacia +X), paso 0.25 mm (el paso del diente es 3.1416 mm)")
    print("   Se mueven solo cremallera y piñon (sin bielas), de -12 a +12 mm, para ver donde deja de engranar bien.")
    print("   s_mm   vol_interseccion_mm3   distancia_min_mm   (dist 0 con vol 0 = contacto de flancos)")
    peor = 0.0
    filas = []
    s_vals = [x * 0.25 for x in range(-48, 49)]
    for s in s_vals:
        cu = K.cuerpos(0.0, 0.0, s_rack=s)
        sp, sr = cu["pinon_dir"][3], cu["cremallera"][3]
        v = volumen_int(sp, sr)
        d = distancia(sp, sr) if v <= UMBRAL else 0.0
        filas.append((s, v, d))
        peor = max(peor, v)
    for s, v, d in filas:
        if abs(s - round(s)) < 1e-9 or v > UMBRAL:
            print("   %+6.2f   %12.4f   %10.4f" % (s, v, d))
    ds = [d for s, v, d in filas if abs(s) <= 7.7]
    print("   -> maximo volumen de interferencia en todo el barrido: %.4f mm3 ; distancia minima piñon-cremallera en |s|<=7.7 mm: %.4f mm ; maxima: %.4f" % (peor, min(ds), max(ds)))
    print("   [t=%.0fs]" % (time.time() - T0))


def rot_eje_x(s, origen, grados):
    """Gira el solido s alrededor de la recta paralela a X por 'origen' (y,z) en 'grados' (regla de la mano derecha respecto a +X)."""
    return s.rotate(cq.Vector(0, origen[0], origen[1]), cq.Vector(1, origen[0], origen[1]), grados)


def parte_mesh_tr():
    print("=" * 110)
    print("E. ENGRANES DE TRACCION 16T m1.5: barrido de fase. Engrane del eje gira +theta y el del motor -theta (relacion 1:1, sentidos opuestos), theta 0..22.5 (un paso)")
    cu = K.cuerpos(0.0, 0.0)
    ge, gm = cu["engrane_eje"][3], cu["engrane_motor"][3]
    pe, pm = cu["prisionero_engrane_eje"][3], cu["prisionero_engrane_motor"][3]
    zA = P.Z_EJE + P.DZ_LLANTA
    ym, zm = P.Y_MOTOR_TR, P.Z_MOTOR_TR + P.DZ_LLANTA
    print("   distancia entre centros (CAD) = %.3f mm ; diametro primitivo = %.1f mm (16T x m1.5) -> %s" % (
        math.hypot(ym, zm - zA), P.DC_TR, "OK (c = d_p)" if abs(math.hypot(ym, zm - zA) - P.DC_TR) < 1e-6 else "REVISAR"))
    print("   theta  vol(eje-motor)  dist(eje-motor)")
    peor, dmin = 0.0, 1e9
    for k in range(0, 31):
        th = k * 22.5 / 30.0
        a = rot_eje_x(ge, (0.0, zA), th)
        b = rot_eje_x(gm, (ym, zm), -th)
        v = volumen_int(a, b)
        d = distancia(a, b) if v <= UMBRAL else 0.0
        peor = max(peor, v)
        if v <= UMBRAL:
            dmin = min(dmin, d)
        if k % 5 == 0 or v > UMBRAL:
            print("   %5.2f  %10.4f  %10.4f" % (th, v, d))
    print("   -> maximo volumen = %.4f mm3 ; separacion minima entre flancos (sin contacto) = %.4f mm" % (peor, dmin))
    # fase 'opuesta' (signos iguales): para comprobar que el montaje con sentidos contrarios es el correcto
    peor2 = 0.0
    for k in range(0, 31, 5):
        th = k * 22.5 / 30.0
        a = rot_eje_x(ge, (0.0, zA), th)
        b = rot_eje_x(gm, (ym, zm), +th)
        peor2 = max(peor2, volumen_int(a, b))
    print("   (control) si ambos giraran en el MISMO sentido el volumen seria %.2f mm3 -> confirma que el modelo solo engrana con sentidos opuestos" % peor2)
    print("   [t=%.0fs]" % (time.time() - T0))


def parte_giro_tras():
    print("=" * 110)
    print("F. GIRO PROPIO: (A) eje + engrane + bujes + ruedas + tornillos giran +theta; (B) engrane de motor + eje del motor + prisionero giran -theta (1:1);")
    print("   theta = 0..345 paso 15; todo lo demas fijo. Se prueban (A,fijo), (B,fijo) y (A,B).")
    cu = K.cuerpos(0.0, 0.0)
    zA = P.Z_EJE + P.DZ_LLANTA
    ym, zm = P.Y_MOTOR_TR, P.Z_MOTOR_TR + P.DZ_LLANTA
    A_ = [n for n in cu if (n in ("eje_trasero", "engrane_eje", "prisionero_engrane_eje") or n.startswith("buje_int_tras") or n.startswith("buje_ext_tras")
                            or n.startswith("rueda_tras") or n.startswith("llanta_tras") or n.startswith("tornillo_buje_tras") or n.startswith("prisionero_buje_tras"))]
    B_ = ["engrane_motor", "eje_motor_tr", "prisionero_engrane_motor"]
    fijo = [n for n in cu if n not in A_ and n not in B_]
    print("   A (%d): %s" % (len(A_), ", ".join(sorted(A_))))
    print("   B (%d): %s" % (len(B_), ", ".join(B_)))
    malos_tot = {}
    for k in range(0, 24):
        th = 15.0 * k
        SA = {g: (rot_eje_x(cu[g][3], (0.0, zA), th) if k else cu[g][3]) for g in A_}
        SB = {g: (rot_eje_x(cu[g][3], (ym, zm), -th) if k else cu[g][3]) for g in B_}
        for grupo, S in (("A", SA), ("B", SB)):
            for g, sg in S.items():
                bg = sg.BoundingBox()
                for f in fijo:
                    if not bb_solapa(bg, cu[f][3].BoundingBox()):
                        continue
                    v = volumen_int(sg, cu[f][3])
                    if v > UMBRAL or v < 0:
                        malos_tot.setdefault((g, f), []).append((th, v))
        for g, sg in SA.items():
            bg = sg.BoundingBox()
            for h_, sh in SB.items():
                if not bb_solapa(bg, sh.BoundingBox()):
                    continue
                v = volumen_int(sg, sh)
                if v > UMBRAL or v < 0:
                    malos_tot.setdefault((g, h_), []).append((th, v))
    if not malos_tot:
        print("   -> sin interferencias en ninguna de las 24 fases (A x fijo, B x fijo, A x B)")
    for (g, f), lst in sorted(malos_tot.items()):
        print("      %-28s x %-28s fases con contacto %d/24 ; vol max %.3f mm3 (theta=%.0f)" % (g, f, len(lst), max(v for _, v in lst), max(lst, key=lambda x: x[1])[0]))
    print("   [t=%.0fs]" % (time.time() - T0))


def parte_limites():
    print("=" * 110)
    print("G. LIMITES de la direccion mas alla de 40 grados: solo cremallera/piñon/bielas colocadas a mano (el lazo cierra hasta el punto muerto).")
    print("   (ver s1b_toggle.py para el limite cinematico exacto; aqui se verifica si algo del CAD choca ANTES de ese limite)")
    # angulos interiores 40..44.4 resolviendo con la formula local (ver s1b)
    import s1b_toggle as T
    for a in (40.25, 40.5, 41.0, 42.0, 43.0, 44.0, 44.7):
        cur = cargar_con_lazo(a)
        if cur is None:
            print("   %.1f: el lazo no cierra" % a)
            continue
        cambiaron, fijas, malos, _ = comparar(cur, es_movil_dir, "dir")
        print("   interior %.1f: interferencias nuevas %d %s" % (a, len(malos), ["%s x %s %.2f" % m for m in malos[:6]]))


def cargar_con_lazo(a):
    """Como giro_signed pero resolviendo el lazo con el solver ancho de s1b_toggle (para angulos > 40)."""
    import s1b_toggle as T
    return T.cargar_lazo(a, cargar_fn=cargar)


if __name__ == "__main__":
    partes = sys.argv[1:] or ["base", "dir", "claros", "radar", "mesh_dir", "mesh_tr", "giro_tras"]
    f = dict(base=parte_base, dir=parte_dir, claros=parte_claros, radar=parte_radar, mesh_dir=parte_mesh_dir, mesh_tr=parte_mesh_tr,
             giro_tras=parte_giro_tras, limites=parte_limites)
    for p in partes:
        f[p]()
    print("FIN  t=%.0fs" % (time.time() - T0))
