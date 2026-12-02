# -*- coding: utf-8 -*-
"""
masas_cm.py - Presupuesto de masas, centro de masa (CM) y estabilidad del DK72-R1 en Python puro (NO usa SolidWorks).

Entradas: las MISMAS piezas y colocaciones del CAD (r1_piezas.py + ensamble_r1.py); masas de metal/PLA por volumen x densidad; masas de
componentes comprados = medidas [RV] o supuestas [S] (rotuladas). El CM de cada pieza se calcula con su geometria (centroide por rebanadas).

Uso:  python masas_cm.py            (escribe resultados_masas_cm.md)
"""
import math
import os
import sys
import numpy as np
from matplotlib.path import Path

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import r1_params as P
import r1_piezas as RP
import ensamble_r1 as AS

G = 9.81
SALIDA = []


def out(s=""):
    print(s)
    SALIDA.append(s)


def centroide_local(p, res=0.4):
    """Centroide local (x, y, z) en mm del solido de la pieza (union de capas, por rebanadas en z)."""
    if p.revolucion is not None:
        perfil, largo = p.revolucion
        xs = np.linspace(0, largo, 4001)
        px = [q[0] for q in perfil]
        pr = [q[1] for q in perfil]
        rr = np.interp(xs, px, pr)
        w = math.pi * rr ** 2
        xc = float((w * xs).sum() / w.sum())
        return (xc, 0.0, 0.0)
    xs_all = [q[0] for c in p.capas for q in c.exterior]
    ys_all = [q[1] for c in p.capas for q in c.exterior]
    x0, x1, y0, y1 = min(xs_all), max(xs_all), min(ys_all), max(ys_all)
    gx = np.arange(x0 + res / 2, x1, res)
    gy = np.arange(y0 + res / 2, y1, res)
    X, Y = np.meshgrid(gx, gy)
    pts = np.column_stack([X.ravel(), Y.ravel()])
    masks = []
    for c in p.capas:
        m = Path(c.exterior + [c.exterior[0]]).contains_points(pts)
        for h in c.huecos:
            m &= ~Path(h + [h[0]]).contains_points(pts)
        masks.append(m)
    cortes = sorted(set([0.0] + [z for c in p.capas for z in c.z_rango()]))
    V = Mx = My = Mz = 0.0
    for za, zb in zip(cortes[:-1], cortes[1:]):
        zm = (za + zb) / 2.0
        act = None
        for c, m in zip(p.capas, masks):
            lo, hi = c.z_rango()
            if lo <= zm <= hi:
                act = m.copy() if act is None else (act | m)
        if act is None:
            continue
        a = act.sum() * res * res
        dv = a * (zb - za)
        V += dv
        Mx += dv * pts[act, 0].mean()
        My += dv * pts[act, 1].mean()
        Mz += dv * zm
    return (Mx / V, My / V, Mz / V)


# --- masas supuestas de componentes comprados (todo [S] salvo lo marcado) ---
MASAS_FIJAS = {  # nombre de instancia -> (masa g, rotulo)
    "tang": (20.0, "[S]"), "l298n": (30.0, "[S]"), "pcb": (45.0, "[S] con componentes"), "hc06": (8.0, "[S]"),
    "vl53_izq": (2.0, "[S]"), "vl53_der": (2.0, "[S]"), "servo_radar": (9.0, "[S]"), "hc_sr04": (9.0, "[S]"),
    "motor_traccion": (P.M_MOTOR_G, "[S] ficha 90-110 g"), "motor_direccion": (P.M_MOTOR_G, "[S] ficha 90-110 g"),
}
# componentes que NO estan en el CAD todavia pero ya tienen su nido (ver REQUISITOS_DISENO_R1.md): (nombre, masa, (x,y,z), rotulo)
EXTRAS = [
    ("arduino_nano_nido", 7.0, (45.0, 52.0, P.Z_PCB1 + 8.0), "[S] Arduino Nano; modelo [D]"),
    ("cableado", 40.0, (0.0, 60.0, 40.0), "[S] distribuido"),
    ("tornilleria_inserts", 45.0, (0.0, 70.0, 35.0), "[S] M3 de acero + insertos de latón, distribuido"),
    ("abrazadera_traccion", 9.4, (54.0, P.Y_MOTOR_TR, P.Z_EJE + 12.0), "[S] tira de acero 10 x 1.2 x 100 mm"),
    ("cuna_traccion_Al", 10.0, (54.0, P.Y_MOTOR_TR, P.Z_EJE - 10.0), "[S] bloque de aluminio 10 mm de ancho"),
    ("abrazadera_direccion", 9.4, (0.0, P.Y_PIN_PINON, 67.0), "[S] tira de acero 10 x 1.2 x 100 mm"),
    ("mensula_L_direccion_Al", 12.0, (0.0, P.Y_PIN_PINON - 16.0, 60.0), "[S] aluminio 3 mm"),
]
ESCENARIOS = {
    "A: baterias medidas (34 g y 60 g, sin asignar: Samsung 60 g, caja azul 34 g)": {"bateria_samsung": 60.0, "caja_azul": 34.0},
    "B: baterias tipicas de su tipo (Samsung 200 g, caja azul 150 g) [S]": {"bateria_samsung": 200.0, "caja_azul": 150.0},
    "C: como B pero la caja azul pesa mas (Samsung 150 g, caja azul 200 g) [S]": {"bateria_samsung": 150.0, "caja_azul": 200.0},
}


def lista_masas(escenario, con_radar=True, con_extras=True):
    por_id = {p.id: p for p in RP.todas()}
    filas = []
    cache = {}
    for pid, nombre, R, t, opc in AS.colocaciones(0.0):
        if not con_radar and nombre in ("servo_radar", "hc_sr04") or (not con_radar and nombre.startswith("sep13")):
            continue
        p = por_id[pid]
        if pid not in cache:
            cache[pid] = centroide_local(p)
        c = cache[pid]
        cg = AS.aplicar(R, t, c)
        if nombre in escenario:
            m, rot = escenario[nombre], "[S]/[D] escenario"
        elif nombre in MASAS_FIJAS:
            m, rot = MASAS_FIJAS[nombre]
        elif p.masa_fija_g is not None:
            m, rot = p.masa_fija_g, "[RV]" if "rueda" in nombre else "[S]"
        else:
            m, rot = p.masa_g(), {"acero": "[S] 7.85 g/cm3", "aluminio": "[S] 2.70 g/cm3", "PLA": "[S] 60 % relleno"}.get(p.material, "[S]")
        filas.append((nombre, m, cg, rot))
    if con_extras:
        for nombre, m, cg, rot in EXTRAS:
            filas.append((nombre, m, cg, rot))
    return filas


def centro_masa(filas):
    M = sum(f[1] for f in filas)
    cm = tuple(sum(f[1] * f[2][k] for f in filas) / M for k in range(3))
    return M, cm


def tabla_escenario(nombre, esc, detalle=False):
    filas = lista_masas(esc)
    M, cm = centro_masa(filas)
    out("### Escenario %s" % nombre)
    out("")
    if detalle:
        out("| Componente | Masa (g) | x (mm) | y (mm) | z (mm) | Fuente de la masa |")
        out("|---|---:|---:|---:|---:|---|")
        for n, m, c, r in sorted(filas, key=lambda f: -f[1]):
            out("| %s | %.1f | %.1f | %.1f | %.1f | %s |" % (n, m, c[0], c[1], c[2], r))
        out("")
    return filas, M, cm


def estabilidad(M, cm, mu=0.6, etiqueta=""):
    t = P.VIA
    h = cm[2]
    ssf = t / (2.0 * h)
    a_roll = G * ssf
    out("- %s: h_cm = %.1f mm | SSF = t/(2 h) = %.0f/(2 x %.1f) = **%.2f** | aceleracion lateral de vuelco = g x SSF = %.1f m/s2 (deslizamiento: mu g = %.1f m/s2 con mu = %.1f [S])" % (
        etiqueta, h, t, h, ssf, a_roll, mu * G, mu))
    return ssf


def main():
    out("# Resultados de masas_cm.py (Python puro, sin SolidWorks)")
    out("")
    out("Centro de masa respecto al sistema del carro: x lateral (+ derecha), y desde el EJE TRASERO hacia el frente, z desde el PISO. "
        "Objetivo de la bitacora: 45 %% de la carga adelante => CM a 0.45 x L = %.0f mm del eje trasero; |x| < 2 mm." % (0.45 * P.L))
    out("")
    resumen = {}
    for nom, esc in ESCENARIOS.items():
        filas, M, cm = tabla_escenario(nom, esc, detalle=nom.startswith("B"))
        W = M * G / 1000.0
        f_front = cm[1] / P.L
        out("- Masa total %.0f g (peso %.2f N) | CM: x = %+.1f mm, y = %.1f mm (%.0f %% de la longitud, objetivo 45 %% = %.0f mm), z = %.1f mm" % (M, W, cm[0], cm[1], 100 * f_front, 0.45 * P.L, cm[2]))
        out("- Carga por eje: delantero %.0f %% (%.2f N), trasero %.0f %% (%.2f N); por rueda delantera %.2f N, trasera %.2f N (si x = 0)" % (
            100 * f_front, W * f_front, 100 * (1 - f_front), W * (1 - f_front), W * f_front / 2, W * (1 - f_front) / 2))
        # sin radar
        f2 = lista_masas(esc, con_radar=False)
        M2, cm2 = centro_masa(f2)
        out("- Sin radar (servo + HC-SR04 + mastil): masa %.0f g, z_cm = %.1f mm -> el radar sube el CM %.1f mm y lo mueve %.1f mm hacia adelante" % (
            M2, cm2[2], cm[2] - cm2[2], cm[1] - cm2[1]))
        resumen[nom] = (M, cm, cm2)
        estabilidad(M, cm, etiqueta="con radar")
        out("")
    # ---- escenario B: detalle de estabilidad dinamica
    nomB = [k for k in ESCENARIOS if k.startswith("B")][0]
    M, cm, cm2 = resumen[nomB]
    out("## Estabilidad dinamica (escenario B)")
    out("")
    mu = 0.6
    for R_giro, ang in ((P.radio_giro(35.0) / 1000.0, 35), (P.radio_giro(40.0) / 1000.0, 40)):
        v_slide = math.sqrt(mu * G * R_giro)
        v_roll = math.sqrt(G * (P.VIA / (2 * cm[2])) * R_giro)
        out("- Giro a %d grados interiores, R = %.2f m: velocidad limite por DESLIZAMIENTO = sqrt(mu g R) = %.2f m/s; por VUELCO = sqrt(g SSF R) = %.2f m/s. "
            "Velocidad de diseño (100 rpm, Ø64) = 0.34 m/s -> aceleracion lateral v2/R = %.2f m/s2 (%.1f %% de mu g)." % (
                ang, R_giro, v_slide, v_roll, 0.335 ** 2 / R_giro, 100 * (0.335 ** 2 / R_giro) / (mu * G)))
    a_lat = 0.335 ** 2 / (P.radio_giro(35.0) / 1000.0)
    dN_lat = (M / 1000.0) * a_lat * (cm[2] / 1000.0) / (P.VIA / 1000.0)
    out("- Transferencia de carga lateral en el giro: dN = m a_y h / t = %.3f kg x %.2f m/s2 x %.3f m / %.3f m = %.3f N (de un peso de %.2f N, o sea %.1f %%)" % (
        M / 1000.0, a_lat, cm[2] / 1000.0, P.VIA / 1000.0, dN_lat, M * G / 1000.0, 100 * dN_lat / (M * G / 1000.0)))
    for a in (1.0, 2.0, 4.0):
        dNf = (M / 1000.0) * a * (cm[2] / 1000.0) / (P.L / 1000.0)
        out("- Frenado con a = %.1f m/s2 [S entrada]: transferencia de carga al eje delantero dN = m a h / L = %.3f N (%.0f %% del peso estatico trasero)" % (
            a, dNf, 100 * dNf / (M * G / 1000.0 * (1 - cm[1] / P.L))))
    a_lift = G * (P.L - cm[1]) / cm[2]
    a_nose = G * cm[1] / cm[2]
    out("- Aceleracion de frenado que levantaria la cola (cabeceo) = g (L - y_cm)/h = %.1f m/s2; aceleracion que levantaria el frente = g y_cm/h = %.1f m/s2 (el motor entrega ~2 m/s2 ideal [RV calculo])" % (a_lift, a_nose))
    out("")
    # ---- mejoras
    out("## Cuanto mejoran las decisiones de diseño (escenario B)")
    out("")
    filasB = lista_masas(ESCENARIOS[nomB])
    MB, cmB = centro_masa(filasB)
    # motor de direccion horizontal (z = 32 en vez de ~85)
    f = [list(x) for x in filasB]
    for x in f:
        if x[0] == "motor_direccion":
            z_old = x[2][2]
            x[2] = (x[2][0], x[2][1], P.Z_EJE)
    Mn, cmn = centro_masa([tuple(x) for x in f])
    out("- Motor de direccion horizontal en vez de vertical (z de %.0f a %.0f mm): z_cm baja %.1f mm (de %.1f a %.1f) y SSF pasa de %.2f a %.2f" % (
        z_old, P.Z_EJE, cmB[2] - cmn[2], cmB[2], cmn[2], P.VIA / (2 * cmB[2]), P.VIA / (2 * cmn[2])))
    # caja azul al piso y Samsung encima (escenario B: Samsung 200 g arriba)
    f = [list(x) for x in filasB]
    z_s = [x[2][2] for x in f if x[0] == "bateria_samsung"][0]
    z_a = [x[2][2] for x in f if x[0] == "caja_azul"][0]
    for x in f:
        if x[0] == "bateria_samsung":
            x[2] = (x[2][0], x[2][1], z_a)
        if x[0] == "caja_azul":
            x[2] = (x[2][0], x[2][1], z_s)
    Mn, cmn = centro_masa([tuple(x) for x in f])
    out("- Intercambiar el orden de las baterias (la Samsung de 200 g arriba): z_cm sube %.1f mm; con la mas pesada abajo (como esta) es lo mejor" % (cmn[2] - cmB[2]))
    # quitar radar
    out("- Quitar el radar: z_cm baja %.1f mm" % (cmB[2] - resumen[nomB][2][2]))
    out("")
    # ---- balanceo lateral y longitudinal: propuesta
    out("## Balanceo: el CM sale corrido hacia la derecha (+x) por el motor de traccion y sus engranes (todo del lado derecho)")
    out("")
    def con_cambios(esc, cambios):
        filas = [list(x) for x in lista_masas(esc)]
        for x in filas:
            if x[0] in cambios:
                dx, dy = cambios[x[0]]
                x[2] = (x[2][0] + dx, x[2][1] + dy, x[2][2])
        return centro_masa([tuple(x) for x in filas])
    for nom, esc in ESCENARIOS.items():
        M0, c0 = centro_masa(lista_masas(esc))
        pasos = [("A. Samsung 6 mm a la izquierda y caja azul 30 mm a la izquierda", {"bateria_samsung": (-6.0, 0.0), "caja_azul": (-30.0, 0.0)}),
                 ("B. = A + HC-06 reubicado a x = -46 (franja izquierda de la PCB)", {"bateria_samsung": (-6.0, 0.0), "caja_azul": (-30.0, 0.0), "hc06": (-80.0, 57.0)}),
                 ("C. = B + Samsung y caja azul 4 mm hacia atras (y)", {"bateria_samsung": (-6.0, -4.0), "caja_azul": (-30.0, -4.0), "hc06": (-80.0, 57.0)})]
        out("- %s: sin cambios x = %+.1f, y = %.1f mm" % (nom.split(":")[0], c0[0], c0[1]))
        for t, cam in pasos:
            M1, c1 = con_cambios(esc, cam)
            out("    %s -> x = %+.1f mm, y = %.1f mm (%.0f %% delante), z = %.1f mm" % (t, c1[0], c1[1], 100 * c1[1] / P.L, c1[2]))
    out("")
    out("Margenes de esas reubicaciones: la Samsung (140 mm) corrida 6 mm queda a 2 mm de la costilla izquierda (x = -78); la caja azul (92 mm) corrida 30 mm "
        "queda en x de -76 a +16, dentro de la huella de la Samsung (x de -76 a +64). El corrimiento hacia atras de 4 mm exige mover los 2 separadores de 38 mm del deck de y = 42 a y = 38? NO: "
        "chocarian con el motor de traccion (y hasta 36.5); se mueven a y = 6 y y = 108 (ver REQUISITOS_DISENO_R1.md).")
    out("")
    with open(os.path.join(AQUI, "resultados_masas_cm.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(SALIDA) + "\n")


if __name__ == "__main__":
    main()
