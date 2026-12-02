# -*- coding: utf-8 -*-
"""
s1b_toggle.py - AGENTE A, tarea 1 (continuacion): limite cinematico (punto muerto) del lazo biela-brazo, margen sobre los 40 grados
y busqueda paramerica de una geometria con margen sano. Solo calculo (usa r1_params, no modifica nada).

El solver P._resolver del CAD busca la raiz en [-0.2, 1.2] rad: sirve hasta ~68 grados a la derecha pero NO para guinadas negativas
< -11.5 grados (por eso ensamble_r1 solo soporta giro a la derecha). Aqui se escribe un solver de continuacion sin ese limite.
"""
import math
import sys
sys.path.insert(0, "/home/claude/cad_r3/informes/scripts_fisica")
import common as K
from common import P, E


def lazo(L=P.L, X_PIV=P.X_PIV, ARM_R=P.ARM_R, ALFA=P.ARM_ALFA, E_RACK=P.E_RACK, BIELA=None):
    """Devuelve funciones del lazo (4 barras) para una geometria dada. BIELA=None -> derivada como en r1_params."""
    if BIELA is None:
        BIELA = X_PIV - ARM_R * math.sin(ALFA) - E_RACK
    yr = -ARM_R * math.cos(ALFA)        # y del pasador de cremallera relativo a L (la cremallera esta detras del eje)

    def _interseccion(C1, r1, C2, r2, P0):
        """interseccion de dos circulos; elige el punto del mismo lado (signo del producto cruz) que P0. None si no se cortan."""
        dx, dy = C2[0] - C1[0], C2[1] - C1[1]
        d = math.hypot(dx, dy)
        if d > r1 + r2 + 1e-12 or d < abs(r1 - r2) - 1e-12:
            return None
        a_ = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
        h = math.sqrt(max(r1 * r1 - a_ * a_, 0.0))
        mx, my = C1[0] + a_ * dx / d, C1[1] + a_ * dy / d
        cands = [(mx + h * dy / d, my - h * dx / d), (mx - h * dy / d, my + h * dx / d)]
        cr0 = dx * (P0[1] - C1[1]) - dy * (P0[0] - C1[0])
        for p in cands:
            cr = dx * (p[1] - C1[1]) - dy * (p[0] - C1[0])
            if cr * cr0 >= 0:
                return p
        return cands[0]

    P0d = (X_PIV - ARM_R * math.sin(ALFA), -ARM_R * math.cos(ALFA))
    P0i = (-X_PIV + ARM_R * math.sin(ALFA), -ARM_R * math.cos(ALFA))

    def resolver(s):
        """(dl_der, dl_izq) en grados (horario +) para la carrera s (mm, + hacia +X; s<0 = giro a la derecha). None si el lazo no cierra."""
        pd = _interseccion((X_PIV, 0.0), ARM_R, (E_RACK + s, yr), BIELA, P0d)
        pi_ = _interseccion((-X_PIV, 0.0), ARM_R, (-E_RACK + s, yr), BIELA, P0i)
        dd = di_ = None
        if pd is not None:
            th = math.atan2(-(pd[0] - X_PIV) / ARM_R, -pd[1] / ARM_R)
            dd = math.degrees(th - ALFA)
        if pi_ is not None:
            th = math.atan2((pi_[0] + X_PIV) / ARM_R, -pi_[1] / ARM_R)
            di_ = math.degrees(ALFA - th)
        return dd, di_

    def palanca(dl_der, dl_izq, s):
        """brazos x u_biela (mm) de la rueda derecha e izquierda."""
        out = []
        for lado, dl in (("d", dl_der), ("i", dl_izq)):
            if lado == "d":
                ar = (-ARM_R * math.sin(ALFA + math.radians(dl)), -ARM_R * math.cos(ALFA + math.radians(dl)))
                pin = (X_PIV + ar[0], ar[1]); rk = (E_RACK + s, yr)
            else:
                ar = (ARM_R * math.sin(ALFA - math.radians(dl)), -ARM_R * math.cos(ALFA - math.radians(dl)))
                pin = (-X_PIV + ar[0], ar[1]); rk = (-E_RACK + s, yr)
            u = (pin[0] - rk[0], pin[1] - rk[1]); n = math.hypot(*u); u = (u[0] / n, u[1] / n)
            out.append(abs(ar[0] * u[1] - ar[1] * u[0]))
        return out

    def s_para_interior(di):
        """|s| (derecha) con interior (derecha) = di grados."""
        lo, hi = 0.0, 30.0
        for _ in range(70):
            mid = 0.5 * (lo + hi)
            d, _i = resolver(-mid)
            if d is None or d > di:
                hi = mid
            else:
                lo = mid
        return 0.5 * (lo + hi)
    return dict(BIELA=BIELA, resolver=resolver, palanca=palanca, s_para_interior=s_para_interior)


def s_toggle(G):
    """Mayor |s| (derecha) para el que el lazo aun cierra, y el angulo interior en ese punto."""
    lo, hi = 0.0, 30.0
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        d, i = G["resolver"](-mid)
        if d is None or i is None:
            hi = mid
        else:
            lo = mid
    d, i = G["resolver"](-lo)
    return lo, d, i


def ackermann_err(di, do, K=P.K_PIV, L=P.L):
    ideal = math.degrees(math.atan(1.0 / (1.0 / math.tan(math.radians(di)) + K / L)))
    return do - ideal


def evalua(G, etiqueta="", K_=P.K_PIV, L_=P.L, verbose=False):
    st, dt, it = s_toggle(G)
    # carrera para 40 grados interiores
    lo, hi = 0.0, st
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        d, i = G["resolver"](-mid)
        if d < 40.0:
            lo = mid
        else:
            hi = mid
    s40 = 0.5 * (lo + hi)
    d40, i40 = G["resolver"](-s40)
    # palanca minima (0..40) y errores Ackermann
    pal_min, err_max = 1e9, 0.0
    for a in [x * 0.5 for x in range(1, 81)]:
        lo, hi = 0.0, st
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            d, i = G["resolver"](-mid)
            if d < a:
                lo = mid
            else:
                hi = mid
        s = 0.5 * (lo + hi)
        d, i = G["resolver"](-s)
        pd, pi_ = G["palanca"](d, i, -s)
        pal_min = min(pal_min, pd, pi_)
        err_max = max(err_max, abs(ackermann_err(d, i, K_, L_)))
    pd40, pi40 = G["palanca"](d40, i40, -s40)
    return dict(etq=etiqueta, BIELA=G["BIELA"], s_tog=st, di_tog=dt, s40=s40, margen_s=st - s40, margen_deg=dt - 40.0,
                lever40=pd40, lever40_ext=pi40, pal_min=pal_min, err40=ackermann_err(d40, i40, K_, L_), err_max=err_max)


def cargar_lazo(a, cargar_fn):
    """Para el barrido de limites en s4: coloca el CAD con interior = a grados usando el solver ancho (a puede ser > 40)."""
    G = lazo()
    lo, hi = 0.0, 30.0
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        d, i = G["resolver"](-mid)
        if d is None:
            hi = mid
        elif d > a:
            hi = mid
        else:
            lo = mid
    s = 0.5 * (lo + hi)
    d, i = G["resolver"](-s)
    if d is None or abs(d - a) > 0.05:
        return None
    # parchea los solvers de r1_params solo durante esta llamada
    orig = (P._resolver, P.carrera_para_interior)
    P._resolver = lambda ss: G["resolver"](ss)
    P.carrera_para_interior = lambda ang: s
    try:
        return cargar_fn(float(a), 0.0)
    finally:
        P._resolver, P.carrera_para_interior = orig


if __name__ == "__main__":
    print("=" * 110)
    print("1. LIMITE CINEMATICO DEL LAZO ACTUAL (r1_params: ARM_R=%.0f, ARM_ALFA=%.0f, E_RACK=%.0f, BIELA_L=%.1f)" % (P.ARM_R, math.degrees(P.ARM_ALFA), P.E_RACK, P.BIELA_L))
    G = lazo()
    r = evalua(G, "actual")
    print("   carrera para 40 grados interiores : s40 = %.4f mm" % r["s40"])
    print("   punto muerto (lazo deja de cerrar): s   = %.4f mm  (interior = %.2f grados, exterior = %.2f)" % (r["s_tog"], r["di_tog"], G["resolver"](-r["s_tog"])[1]))
    print("   MARGEN carrera 40 -> punto muerto : %.4f mm de cremallera = %.2f grados de piñon = %.2f grados de rueda interior" % (
        r["margen_s"], math.degrees(r["margen_s"] / P.R_PRIM_PINON), r["margen_deg"]))
    print("   CARRERA_MAX declarada en r1_params = %.1f mm  >  carrera de punto muerto %.2f mm  -> %s" % (P.CARRERA_MAX, r["s_tog"], "INALCANZABLE (el mecanismo se traba antes)" if P.CARRERA_MAX > r["s_tog"] else "ok"))
    print("   palanca de la biela interior a 40 grados = %.2f mm (a 0 grados %.2f mm) -> la fuerza en la biela se multiplica x%.1f" % (r["lever40"], P.ARM_R * math.cos(P.ARM_ALFA), P.ARM_R * math.cos(P.ARM_ALFA) / r["lever40"]))
    print("   verificacion algebraica del punto muerto: |pivote - pasador_cremallera| = BIELA_L + ARM_R  ->")
    dy = P.ARM_R * math.cos(P.ARM_ALFA)
    s_alg = math.sqrt((P.BIELA_L + P.ARM_R) ** 2 - dy ** 2) - (P.X_PIV - P.E_RACK)
    print("      s = sqrt((%.1f+%.1f)^2 - %.2f^2) - (%.0f-%.0f) = %.4f mm (coincide con el solver: %.4f)" % (P.BIELA_L, P.ARM_R, dy, P.X_PIV, P.E_RACK, s_alg, r["s_tog"]))
    # tabla de sensibilidad: error de posicion de cremallera -> error de angulo a 40
    print("   sensibilidad a 40 grados: d(interior)/d(s) = ", end="")
    d1, _ = G["resolver"](-(r["s40"] - 0.05)); d2, _ = G["resolver"](-(r["s40"] + 0.05))
    print("%.1f grados por mm de cremallera (a 0 grados: %.1f)" % ((d2 - d1) / 0.10, (G["resolver"](-0.05)[0] - G["resolver"](0.05)[0]) / 0.10))

    print("=" * 110)
    print("2. ERROR DE ACKERMANN y ANGULOS DE DERIVA (slip) con la geometria actual, giro a la derecha")
    print("   Se elige el centro de giro C=(x0, 0) sobre el eje trasero que minimiza el peor angulo de deriva de las dos ruedas delanteras.")
    print("   %5s %7s %7s %8s | %8s %8s | %8s" % ("int", "ext", "ideal", "err", "deriva_i", "deriva_e", "x0_mm"))
    for a in (10, 20, 30, 35, 40):
        s = G["s_para_interior"](a)
        di, do = G["resolver"](-s)
        ideal = math.degrees(math.atan(1.0 / (1.0 / math.tan(math.radians(di)) + P.K_PIV / P.L)))
        best = None
        for x0 in [i * 0.5 for i in range(int(P.X_PIV * 2), 4000)]:
            ti = math.degrees(math.atan2(P.L, x0 - P.X_PIV))
            te = math.degrees(math.atan2(P.L, x0 + P.X_PIV))
            w = max(abs(di - ti), abs(do - te))
            if best is None or w < best[0]:
                best = (w, x0, di - ti, do - te)
        print("   %5.1f %7.2f %7.2f %+8.2f | %+8.2f %+8.2f | %8.1f" % (di, do, ideal, do - ideal, best[2], best[3], best[1]))

    print("=" * 110)
    print("3. BUSQUEDA PARAMETRICA de geometria con margen sano (misma convencion de r1_params; BIELA_L = X_PIV - ARM_R sin(a) - E_RACK; K y L fijos)")
    print("   criterios: punto muerto >= 52 grados, palanca a 40 grados >= 7 mm, |error Ackermann| a 40 <= 1.8 grados, carrera s40 <= 8 mm")
    print("   %6s %6s %6s %6s | %7s %7s %7s | %7s %7s %7s | %7s %7s" % ("ARM_R", "ALFA", "E_RACK", "BIELA", "s40", "s_tog", "tog_deg", "lev40", "lev_min", "palmin", "err40", "errmax"))
    cands = []
    for ARM_R in (16.0, 18.0, 20.0, 22.0, 24.0, 26.0, 28.0, 30.0):
        for alfa in (10.0, 15.0, 17.5, 20.0, 22.5, 25.0, 27.5, 30.0):
            for ER in (24.0, 26.0, 28.0, 30.0, 32.0):
                G2 = lazo(ARM_R=ARM_R, ALFA=math.radians(alfa), E_RACK=ER)
                if G2["BIELA"] < 25.0:
                    continue
                try:
                    r2 = evalua(G2, "")
                except Exception:
                    continue
                cands.append((ARM_R, alfa, ER, r2))
    ok = [c for c in cands if c[3]["di_tog"] >= 52.0 and c[3]["lever40"] >= 7.0 and abs(c[3]["err40"]) <= 1.8 and c[3]["s40"] <= 8.0]
    ok.sort(key=lambda c: (abs(c[3]["err40"]) + 0.15 * abs(c[3]["err_max"]) - 0.1 * c[3]["lever40"]))
    for ARM_R, alfa, ER, r2 in ok[:14]:
        print("   %6.1f %6.1f %6.1f %6.1f | %7.3f %7.3f %7.1f | %7.2f %7.2f %7s | %+7.2f %7.2f" % (
            ARM_R, alfa, ER, r2["BIELA"], r2["s40"], r2["s_tog"], r2["di_tog"], r2["lever40"], r2["pal_min"], "", r2["err40"], r2["err_max"]))
    print("   candidatos que cumplen: %d de %d evaluados" % (len(ok), len(cands)))
    print("   referencia actual:")
    r0 = evalua(lazo())
    print("   %6.1f %6.1f %6.1f %6.1f | %7.3f %7.3f %7.1f | %7.2f %7.2f %7s | %+7.2f %7.2f" % (
        P.ARM_R, math.degrees(P.ARM_ALFA), P.E_RACK, r0["BIELA"], r0["s40"], r0["s_tog"], r0["di_tog"], r0["lever40"], r0["pal_min"], "", r0["err40"], r0["err_max"]))
    print("=" * 110)
    print("4. Cuanto margen da bajar la exigencia: lever/margen si el maximo fuera 35 o 30 grados con la geometria actual")
    for a in (30, 35, 38, 40):
        s = G["s_para_interior"](a)
        d, i = G["resolver"](-s)
        pd, pi_ = G["palanca"](d, i, -s)
        print("   interior %2d: s = %.3f mm ; margen al punto muerto = %.3f mm (%.1f grados de piñon) ; palanca interior %.2f mm" % (
            a, s, r0["s_tog"] - s, math.degrees((r0["s_tog"] - s) / P.R_PRIM_PINON), pd))
