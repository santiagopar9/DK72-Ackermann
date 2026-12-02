# -*- coding: utf-8 -*-
"""
r1_lib.py - Libreria del DK72-R1: geometria 2D en Python puro, descripcion de piezas y verificacion de volumen.

IDEA: cada pieza es una lista de CAPAS (contorno exterior + huecos + profundidad) que se extruyen desde el MISMO
plano (Alzado) hacia +Z (o hacia -Z si inv=True), unidas entre si. Asi cada pieza se puede:
    (1) verificar SIN SolidWorks:  volumen por formula (poligonos) y volumen por trama (segundo metodo independiente),
        contornos cerrados y sin auto-interseccion, caja envolvente;
    (2) construir en SolidWorks con la API ya probada (sw_base.py, con la correccion AddToDB) mediante construir_sw().

Reglas de diseño que cumple el contorno de cada capa:  los huecos estan DENTRO del exterior; las capas se anidan o son
disjuntas (el volumen por formula usa esa regla; la trama lo comprueba de forma independiente).
"""
import math
import os
import sys

import numpy as np
from matplotlib.path import Path

# ---------------------------------------------------------------------------------------------
# Densidades [g/cm3]  (valores de manual de ingenieria; PLA con relleno efectivo supuesto)
# ---------------------------------------------------------------------------------------------
DENSIDAD = {
    "acero": 7.85,
    "aluminio": 2.70,
    "latón": 8.50,
    "caucho": 1.10,
    "PLA": 1.24 * 0.60,       # [S] relleno efectivo 60 % (paredes + nervaduras); pesar para ajustar
    "envolvente": 0.0,        # bloques de referencia: su masa se toma del dato medido/supuesto, no del volumen
    "comprada": 0.0,          # masa real medida o supuesta aparte
}


# ---------------------------------------------------------------------------------------------
# Primitivas 2D (listas de (x, y) en mm)
# ---------------------------------------------------------------------------------------------
def circ(cx, cy, r, n=72):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rrect(x0, y0, x1, y1, rad, n=10):
    """Rectangulo con esquinas redondeadas (antihorario)."""
    pts = []
    for (cx, cy, a0) in ((x1 - rad, y1 - rad, 0.0), (x0 + rad, y1 - rad, 90.0),
                         (x0 + rad, y0 + rad, 180.0), (x1 - rad, y0 + rad, 270.0)):
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return pts


def hexagono(af, cx=0.0, cy=0.0):
    """Hexagono de 'af' mm entre caras (tipo separador hexagonal)."""
    r = af / math.sqrt(3.0)
    return [(cx + r * math.cos(math.radians(60 * k + 30)), cy + r * math.sin(math.radians(60 * k + 30))) for k in range(6)]


def forma_d(d, a_lado_a_lado, cx=0.0, cy=0.0, n=48):
    """Circulo de diametro d con un plano: 'a_lado_a_lado' mide del plano al punto opuesto. Plano hacia +Y."""
    r = d / 2.0
    y_plano = a_lado_a_lado - r            # distancia del centro al plano
    ang = math.acos(y_plano / r)           # medio angulo del casquete cortado
    a0 = math.pi / 2 + ang
    a1 = 2 * math.pi + math.pi / 2 - ang
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def envolvente_convexa(puntos):
    """Casco convexo (cadena monotona), antihorario."""
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in puntos))
    if len(pts) <= 2:
        return pts

    def cruz(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    inf = []
    for p in pts:
        while len(inf) >= 2 and cruz(inf[-2], inf[-1], p) <= 0:
            inf.pop()
        inf.append(p)
    sup = []
    for p in reversed(pts):
        while len(sup) >= 2 and cruz(sup[-2], sup[-1], p) <= 0:
            sup.pop()
        sup.append(p)
    return inf[:-1] + sup[:-1]


def area(pts):
    """Area por la formula del cordon (mm2), siempre positiva."""
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def trasladar(pts, dx, dy):
    return [(x + dx, y + dy) for x, y in pts]


def espejo_x(pts):
    """Espejo en X (invierte el orden para conservar el sentido)."""
    return [(-x, y) for x, y in reversed(pts)]


def rotar(pts, deg, cx=0.0, cy=0.0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


# ---------------------------------------------------------------------------------------------
# Engranajes (evolvente, igual que la pieza DIR-03 ya verificada) y cremallera
# ---------------------------------------------------------------------------------------------
def _inv(a):
    return math.tan(a) - a


def perfil_engrane(modulo, z, ang_pres=20.0, puntos_flanco=14, holgura=0.1):
    """Contorno exterior de un engrane recto de evolvente (sin desplazamiento de perfil), centrado en el origen.
    Devuelve (puntos, dict de radios).
    CORRECCION rev2 (Santiago vio que el piñon no engranaba): la version anterior tenia el SIGNO de la evolvente invertido
    (flanco izquierdo th0 - delta + inv - ab) y el diente salia delgado en la raiz y ancho en la punta. El diente correcto en
    un radio r tiene semi-angulo  delta_p + inv(alpha) - inv(r)  alrededor de su eje th0:
        flanco izq.: th0 - delta - inv_p + ab      flanco der.: th0 + delta + inv_p - ab      (ab = angulo polar de la evolvente en r)
    'holgura' = juego total [mm] sobre el espesor del diente en la primitiva (0.1 -> 0.05 por flanco)."""
    alpha = math.radians(ang_pres)
    r_p = modulo * z / 2.0
    r_b = r_p * math.cos(alpha)
    r_a = r_p + modulo
    r_f = r_p - 1.25 * modulo
    r_ini = max(r_b, r_f)
    paso = 2 * math.pi / z
    delta = (math.pi * modulo / 2.0 - holgura) / r_p / 2.0     # semi-angulo del diente en la primitiva (con juego)
    inv_p = _inv(alpha)
    t_ini = math.sqrt(max((r_ini / r_b) ** 2 - 1.0, 0.0))
    t_max = math.sqrt((r_a / r_b) ** 2 - 1.0)
    ts = [t_ini + (t_max - t_ini) * i / (puntos_flanco - 1) for i in range(puntos_flanco)]

    def inv_ra(t):
        x = r_b * (math.cos(t) + t * math.sin(t))
        y = r_b * (math.sin(t) - t * math.cos(t))
        return math.hypot(x, y), math.atan2(y, x)
    perfil = [inv_ra(t) for t in ts]
    pts = []
    for d in range(z):
        th0 = d * paso
        izq0 = th0 - delta - inv_p                      # angulo del arranque del flanco izquierdo (circulo base)
        der0 = th0 + delta + inv_p
        if r_ini > r_f + 1e-9:                          # tramo radial base -> raiz
            pts.append((r_f * math.cos(izq0), r_f * math.sin(izq0)))
        for r, ab in perfil:
            a = th0 - delta - inv_p + ab
            pts.append((r * math.cos(a), r * math.sin(a)))
        for r, ab in reversed(perfil):
            a = th0 + delta + inv_p - ab
            pts.append((r * math.cos(a), r * math.sin(a)))
        if r_ini > r_f + 1e-9:
            pts.append((r_f * math.cos(der0), r_f * math.sin(der0)))
        # arco de raiz hasta el diente siguiente
        a1, a2 = der0, th0 + paso - delta - inv_p
        for k in range(1, 4):
            a = a1 + (a2 - a1) * k / 4.0
            pts.append((r_f * math.cos(a), r_f * math.sin(a)))
    return pts, dict(r_p=r_p, r_b=r_b, r_a=r_a, r_f=r_f)


def perfil_cremallera(modulo, largo, n_dientes, h_barra, ang_pres=20.0):
    """Cremallera de dientes trapezoidales (flancos rectos = exactos para cremallera). Linea primitiva en y = 0,
    dientes hacia +Y, barra por debajo de la raiz. Dientes centrados en x = 0; fuera de la zona dentada la parte
    superior queda en la linea de raiz (el piñon nunca llega ahi).  Devuelve la lista de puntos (antihorario)."""
    p = math.pi * modulo
    ta = math.tan(math.radians(ang_pres))
    y_raiz = -1.25 * modulo
    y_tope = modulo
    x_ini = -n_dientes * p / 2.0
    sup = []   # de izquierda a derecha por la cara superior
    sup.append((-largo / 2.0, y_raiz))
    sup.append((x_ini, y_raiz))
    for i in range(n_dientes):
        xc = x_ini + p * (i + 0.5)
        # semiancho del diente a la altura y: p/4 - y*tan(ang)
        hw_raiz = p / 4.0 - y_raiz * ta
        hw_tope = p / 4.0 - y_tope * ta
        sup += [(xc - hw_raiz, y_raiz), (xc - hw_tope, y_tope), (xc + hw_tope, y_tope), (xc + hw_raiz, y_raiz)]
    sup.append((largo / 2.0, y_raiz))
    abajo = [(largo / 2.0, y_raiz - h_barra), (-largo / 2.0, y_raiz - h_barra)]
    # orden antihorario: abajo-izq -> abajo-der -> arriba derecha -> ... -> arriba izquierda
    return [(-largo / 2.0, y_raiz - h_barra), (largo / 2.0, y_raiz - h_barra)] + list(reversed(sup))


# ---------------------------------------------------------------------------------------------
# Verificaciones de contorno
# ---------------------------------------------------------------------------------------------
def _seg_cruzan(a, b, c, d):
    def ccw(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])
    d1, d2 = ccw(a, b, c), ccw(a, b, d)
    d3, d4 = ccw(c, d, a), ccw(c, d, b)
    return (d1 * d2 < -1e-12) and (d3 * d4 < -1e-12)


def auto_interseccion(pts):
    """True si el contorno se corta a si mismo (segmentos no adyacentes que se cruzan)."""
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            c, d = pts[j], pts[(j + 1) % n]
            if _seg_cruzan(a, b, c, d):
                return True
    return False


# ---------------------------------------------------------------------------------------------
# Pieza
# ---------------------------------------------------------------------------------------------
class Capa:
    def __init__(self, exterior, huecos=(), prof=1.0, inv=False):
        self.exterior = list(exterior)
        self.huecos = [list(h) for h in huecos]
        self.prof = float(prof)
        self.inv = bool(inv)

    def area_neta(self):
        return area(self.exterior) - sum(area(h) for h in self.huecos)

    def z_rango(self):
        return (-self.prof, 0.0) if self.inv else (0.0, self.prof)


class Pieza:
    """Una pieza del R1.
    id/nombre: rotulos. material: clave de DENSIDAD. capas: lista de Capa. revolucion: (perfil[(x,r)], largo) para
    solidos de revolucion (envolvente de motor). vol_formula: funcion() -> mm3 (primer metodo). masa_fija_g: masa medida
    o supuesta para componentes comprados/envolventes."""

    def __init__(self, id, nombre, material, capas=None, revolucion=None, vol_formula=None, masa_fija_g=None,
                 cantidad=1, comprada=False, notas="", rol="", tol_pct=1.0, taladros=None):
        self.taladros = taladros or []   # [((x,y,z) inicio, (dx,dy,dz) direccion, radio, largo)] cilindros que se RESTAN (ejes distintos de la extrusion)
        self.id = id
        self.nombre = nombre
        self.material = material
        self.capas = capas or []
        self.revolucion = revolucion
        self.vol_formula = vol_formula
        self.masa_fija_g = masa_fija_g
        self.cantidad = cantidad
        self.comprada = comprada
        self.notas = notas
        self.rol = rol
        self.tol_pct = tol_pct

    # ---- volumen por formula (metodo 1)
    def volumen_formula(self):
        if self.vol_formula is not None:
            return self.vol_formula()
        if self.revolucion is not None:
            perfil = self.revolucion[0]
            v = 0.0
            for (x1, r1), (x2, r2) in zip(perfil[:-1], perfil[1:]):
                h = x2 - x1
                if h > 0:
                    v += math.pi * h / 3.0 * (r1 * r1 + r1 * r2 + r2 * r2)
            return v
        return sum(c.area_neta() * c.prof for c in self.capas)

    # ---- volumen por trama (metodo 2, independiente: integra la union de capas por rebanadas en z)
    def volumen_trama(self, res=0.25):
        if self.revolucion is not None:
            perfil = self.revolucion[0]
            v = 0.0
            xs = np.linspace(perfil[0][0], perfil[-1][0], 20001)
            px = [p[0] for p in perfil]
            pr = [p[1] for p in perfil]
            rr = np.interp(xs, px, pr)
            # el perfil tiene tramos verticales (mismo x): np.interp los resuelve con el ultimo valor; la suma
            # numerica converge igual al integral de pi r^2 dx
            return float(np.trapezoid(math.pi * rr ** 2, xs)) if hasattr(np, "trapezoid") else float(np.trapz(math.pi * rr ** 2, xs))
        xs_all = [p[0] for c in self.capas for p in c.exterior]
        ys_all = [p[1] for c in self.capas for p in c.exterior]
        x0, x1, y0, y1 = min(xs_all), max(xs_all), min(ys_all), max(ys_all)
        gx = np.arange(x0 + res / 2, x1, res)
        gy = np.arange(y0 + res / 2, y1, res)
        X, Y = np.meshgrid(gx, gy)
        puntos = np.column_stack([X.ravel(), Y.ravel()])
        mascaras = []
        for c in self.capas:
            m = Path(c.exterior + [c.exterior[0]]).contains_points(puntos)
            for h in c.huecos:
                m &= ~Path(h + [h[0]]).contains_points(puntos)
            mascaras.append(m)
        cortes = sorted(set([0.0] + [z for c in self.capas for z in c.z_rango()]))
        vol = 0.0
        for za, zb in zip(cortes[:-1], cortes[1:]):
            zm = (za + zb) / 2.0
            activa = None
            for c, m in zip(self.capas, mascaras):
                lo, hi = c.z_rango()
                if lo <= zm <= hi:
                    activa = m.copy() if activa is None else (activa | m)
            if activa is not None:
                vol += activa.sum() * res * res * (zb - za)
        # cortes[0] puede ser negativo (capas inv): ya incluidos en 'cortes'
        return float(vol)

    # ---- caja envolvente local (mm): xmin, ymin, zmin, xmax, ymax, zmax
    def caja_local(self):
        if self.revolucion is not None:
            perfil, largo = self.revolucion
            rmax = max(r for _x, r in perfil)
            x_cuerpo = min(x for x, r in perfil if abs(r - rmax) < 1e-9)   # caja del CUERPO (sin el eje delgado)
            return (x_cuerpo, -rmax, -rmax, largo, rmax, rmax)
        xs = [p[0] for c in self.capas for p in c.exterior]
        ys = [p[1] for c in self.capas for p in c.exterior]
        zlo = min(c.z_rango()[0] for c in self.capas)
        zhi = max(c.z_rango()[1] for c in self.capas)
        return (min(xs), min(ys), zlo, max(xs), max(ys), zhi)

    def contornos_ok(self):
        malos = []
        for i, c in enumerate(self.capas):
            if auto_interseccion(c.exterior):
                malos.append("capa %d: exterior se cruza" % i)
            for j, h in enumerate(c.huecos):
                if auto_interseccion(h):
                    malos.append("capa %d hueco %d se cruza" % (i, j))
                # el hueco debe quedar dentro del exterior
                dentro = Path(c.exterior + [c.exterior[0]]).contains_points(h)
                if not bool(np.all(dentro)):
                    malos.append("capa %d hueco %d sale del exterior" % (i, j))
        return malos

    def masa_g(self):
        if self.masa_fija_g is not None:
            return self.masa_fija_g
        return self.volumen_formula() / 1000.0 * DENSIDAD[self.material]

    def resolucion_auto(self):
        """Paso de la trama: fino para piezas chicas (0.02 mm), grueso para bandejas (0.3 mm)."""
        if self.revolucion is not None:
            return 0.25
        c = self.caja_local()
        dim = max(c[3] - c[0], c[4] - c[1])
        menor = min(c[3] - c[0], c[4] - c[1])
        return max(0.02, min(0.3, dim / 900.0, menor / 60.0))

    def verificar(self, res=None):
        v1 = self.volumen_formula()
        v2 = self.volumen_trama(res if res else self.resolucion_auto())
        dif = abs(v1 - v2) / v1 * 100.0 if v1 else 0.0
        return dict(vol_formula=v1, vol_trama=v2, dif_pct=dif, contornos=self.contornos_ok(),
                    ok=(dif <= max(self.tol_pct, 0.0) + 0.0 and not self.contornos_ok()))


class PiezaCQ(Pieza):
    """Pieza construida directamente con CadQuery (rev3): 'builder' es una funcion sin argumentos que devuelve un cq.Workplane en el
    sistema LOCAL de la pieza. El volumen sale del propio solido (no hay formula independiente: la verificacion es la interferencia booleana)."""

    def __init__(self, id, nombre, material, builder, **kw):
        super().__init__(id, nombre, material, capas=[], **kw)
        self.builder = builder
        self._wp = None

    def cq(self):
        if self._wp is None:
            self._wp = self.builder()
        return self._wp

    def volumen_formula(self):
        return sum(s.Volume() for s in self.cq().solids().vals())

    def volumen_trama(self, res=0.25):
        return self.volumen_formula()

    def caja_local(self):
        bb = self.cq().val().BoundingBox()
        return (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)

    def contornos_ok(self):
        return []

    def verificar(self, res=None):
        v = self.volumen_formula()
        return dict(vol_formula=v, vol_trama=v, dif_pct=0.0, contornos=[], ok=len(self.cq().solids().vals()) == 1)


# ---------------------------------------------------------------------------------------------
# Ejecucion de una lista de piezas: verificacion Python + (opcional) construccion en SolidWorks
# ---------------------------------------------------------------------------------------------
def construir_sw(pieza, carpeta_png=None, sw=None):
    """Construye UNA pieza en SolidWorks (debe estar ABIERTO; no se inicia). Devuelve True si el volumen coincide."""
    import sw_base as sb
    import r1_sw
    sw = sw or r1_sw.conectar_sin_iniciar()
    modelo = sb.nueva_pieza(sw)
    esperado = pieza.volumen_formula()
    if pieza.revolucion is not None:
        perfil, largo = pieza.revolucion
        gestor = sb.abrir_boceto(modelo, 0)
        gestor.CreateCenterLine(0.0, 0.0, 0.0, sb.mm(largo), 0.0, 0.0)
        sb.poligono(gestor, perfil)
        sb.cerrar_boceto(modelo)
        sb.revolucionar(modelo)
    else:
        for capa in pieza.capas:
            gestor = sb.abrir_boceto(modelo, 0)
            sb.poligono(gestor, capa.exterior)
            for h in capa.huecos:
                sb.poligono(gestor, h)
            sb.cerrar_boceto(modelo)
            r1_sw.extruir(modelo, capa.prof, invertir=capa.inv, z_esperado=capa.z_rango())
    sb.terminar(modelo)
    ok = sb.verificar_volumen(modelo, esperado, tolerancia_pct=max(pieza.tol_pct, 1.0))
    if not ok:
        print("VERIFICACION FALLIDA (%s): no se guarda como valida." % pieza.id)
        return False
    ruta = sb.guardar(modelo, pieza.id)
    carpeta = carpeta_png or os.path.dirname(ruta)
    sb.capturar_imagen(modelo, os.path.join(carpeta, pieza.id + ".png"))
    return True


def ejecutar(piezas, argv=None):
    """Punto de entrada de cada script:  python pieza_r1_xx.py            -> verifica y construye en SolidWorks
                                          python pieza_r1_xx.py --seco    -> solo verificacion en Python"""
    argv = sys.argv[1:] if argv is None else argv
    seco = "--seco" in argv
    todo_ok = True
    for p in piezas:
        v = p.verificar()
        print("[%s] %s | material %s | vol formula %.1f mm3 | vol trama %.1f mm3 | dif %.3f %% | masa %.1f g | %s" % (
            p.id, p.nombre, p.material, v["vol_formula"], v["vol_trama"], v["dif_pct"], p.masa_g(),
            "OK" if v["ok"] else "REVISAR " + "; ".join(v["contornos"])))
        todo_ok &= v["ok"]
        if seco:
            continue
        if not v["ok"]:
            print("  -> se omite la construccion en SolidWorks por fallo de la verificacion en Python.")
            continue
        todo_ok &= construir_sw(p)
    return todo_ok
