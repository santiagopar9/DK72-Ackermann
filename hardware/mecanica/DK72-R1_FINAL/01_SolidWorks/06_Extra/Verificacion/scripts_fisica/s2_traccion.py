# -*- coding: utf-8 -*-
"""
s2_traccion.py - AGENTE A, tareas 2 y 3: traccion, dinamica, estabilidad y resistencia basica. SOLO LEE el CAD y la tabla de masas.
Rotulos:  RV = leido/medido en el CAD o calculado solo con datos del CAD ;  I = interpretacion ; S = supuesto (rango rotulado) ; D = desconocido
(para los D se da formula y tabla de barrido).
"""
import csv
import math
import sys
sys.path.insert(0, "/home/claude/cad_r3/informes/scripts_fisica")
import common as K
from common import P, E

G = 9.81
CSV = "/home/claude/cad_r3/tabla_piezas_R1.csv"

print("=" * 110)
print("1. MASA Y CENTRO DE MASA recalculados desde el CAD (colocaciones a 0 grados + masa por pieza de tabla_piezas_R1.csv)")
masas = {}
with open(CSV, encoding="utf-8-sig") as f:
    for row in csv.reader(f):
        if row[0] == "ID":
            continue
        masas[row[0]] = (float(row[5]), row[8], row[9])
cu = K.cuerpos(0.0, 0.0)
M = sx = sy = sz = 0.0
grupos = {}
dat = []
for n, (pid, R, t, s) in cu.items():
    m = masas[pid][0]
    c = s.Center()
    dat.append((n, pid, m, c.x, c.y, c.z))
    M += m; sx += m * c.x; sy += m * c.y; sz += m * c.z
cx, cy, cz = sx / M, sy / M, sz / M
print("   masa total = %.1f g [S] ; CG = (x %.2f, y %.2f desde el eje trasero, z %.2f sobre el piso) mm [RV metodo / S masas]" % (M, cx, cy, cz))
print("   centro_de_masa_R1.txt dice: masa 1657, x=4.5, y=82.9, z=42.6 -> discrepancia: dx %.2f dy %.2f dz %.2f mm" % (cx - 4.5, cy - 82.9, cz - 42.6))
# camino alterno: el piso esta DZ_LLANTA mas abajo -> verifica que z=42.6 ya incluye los 3 mm (z del CG sin DZ_LLANTA seria cz - 3)
print("   (el CG ya incluye el desplazamiento DZ_LLANTA = %.1f mm de la llanta: sin el seria z = %.2f)" % (P.DZ_LLANTA, cz - P.DZ_LLANTA))
fr_tras = (P.L - cy) / P.L
print("   reparto estatico: eje trasero %.1f %% (%.2f N) ; delantero %.1f %% (%.2f N) ; por rueda trasera %.2f N, delantera %.2f N" % (
    100 * fr_tras, fr_tras * M * G / 1000, 100 * (1 - fr_tras), (1 - fr_tras) * M * G / 1000, fr_tras * M * G / 2000, (1 - fr_tras) * M * G / 2000))
# el CG lateral: x
print("   desplazamiento lateral del CG: %.2f mm (hacia +X = derecha). Efecto: la rueda derecha carga %.2f %% mas que la izquierda" % (cx, 100 * 2 * cx / P.VIA))

# sensibilidad a las masas [D] de baterias
print("   sensibilidad del CG a las masas [D] de las baterias (Samsung %.0f g, caja azul %.0f g; la nota de la tabla dice que la Samsung podria pesar 34 o 60 g):" % (
    masas["R1-09E_bateria_samsung"][0], masas["R1-09F_caja_azul"][0]))
for fs, fa in ((1.0, 1.0), (0.3, 1.0), (0.3, 0.5), (1.5, 1.5)):
    M2 = sx2 = sy2 = sz2 = 0.0
    for n, pid, m, x, y, z in dat:
        if pid == "R1-09E_bateria_samsung":
            m = m * fs
        if pid == "R1-09F_caja_azul":
            m = m * fa
        M2 += m; sx2 += m * x; sy2 += m * y; sz2 += m * z
    print("      Samsung x%.1f, azul x%.1f : masa %.0f g, CG y=%.1f z=%.1f -> carga trasera %.1f %%" % (fs, fa, M2, sy2 / M2, sz2 / M2, 100 * (P.L - sy2 / M2) / P.L))

# masas por grupo
print("   masa por tipo (g): ", end="")
tipos = {}
for n, pid, m, x, y, z in dat:
    k = "comprados/envolventes [S/D]" if masas[pid][1] in ("S",) and masas[pid][2].startswith("valor") else "calculados CAD (volumen x densidad)"
    tipos[k] = tipos.get(k, 0) + m
print(", ".join("%s: %.0f" % kv for kv in tipos.items()))

m_kg = M / 1000.0
W = m_kg * G
h = cz / 1000.0
Lm = P.L / 1000.0
yb = (P.L - cy) / 1000.0         # distancia CG - eje delantero
ya = cy / 1000.0                 # distancia CG - eje trasero
t_half = P.X_RUEDA / 1000.0
r_roll = P.LLANTA_D_EXT / 2.0 / 1000.0

print("=" * 110)
print("2. TRACCION: reduccion, velocidad y fuerza en el piso")
print("   engrane de eje %dT / engrane de motor %dT, modulo %.1f, distancia entre centros %.3f mm (= d_p %.1f) -> relacion i = %.3f [RV]" % (
    P.Z_DIENTES, P.Z_DIENTES, P.MOD_TR, math.hypot(P.Y_MOTOR_TR, P.Z_MOTOR_TR - P.Z_EJE), P.DC_TR, 1.0))
print("   radio de rodadura r = Ø%.0f/2 = %.0f mm [S: caucho de %.0f mm es [D]; con carga baja ~0.5 mm]" % (P.LLANTA_D_EXT, r_roll * 1000, P.LLANTA_E))
print("   Motor JGA25-130: la tabla/params solo dicen '130' en el nombre (rpm nominales a la tension nominal del vendedor [I]); tension, par, corriente: [D].")
print("   %8s %10s %10s" % ("rpm", "v (m/s)", "v (km/h)"))
for rpm in (50, 80, 100, 130):
    v = 2 * math.pi * rpm / 60.0 * r_roll
    print("   %8d %10.3f %10.2f" % (rpm, v, v * 3.6))
print("   -> a 130 rpm la velocidad maxima en recta es %.2f m/s (%.1f km/h) [I, depende de la tension y la carga]" % (2 * math.pi * 130 / 60 * r_roll, 2 * math.pi * 130 / 60 * r_roll * 3.6))
print("   Fuerza de traccion F = eta*T/r (eta = %.2f engrane de acero [S]) para par de salida T [D]:" % 0.95)
print("   %12s %10s %12s %14s" % ("T (kg.cm)", "T (N.m)", "F (N)", "F/(m g)"))
for kgcm in (1, 2, 3, 5, 8):
    T = kgcm * 0.0980665
    F = 0.95 * T / r_roll
    print("   %12.1f %10.3f %12.2f %14.3f" % (kgcm, T, F, F / W))

print("   Limite de traccion (eje trasero con %.1f %% del peso, ambas ruedas) con mu del caucho [S] rango 0.4 .. 1.0:" % (100 * fr_tras))
print("   %5s %12s %14s %14s %16s %12s" % ("mu", "F_max (N)", "a_max (m/s2)", "pend. tan", "pend. (grados)", "v_derrape(R=0.265)"))
for mu in (0.4, 0.6, 0.8, 1.0):
    Nr = fr_tras * W
    Fmax = mu * Nr
    # con transferencia de carga: a = mu g (ya/L... ) -> Nr(a) = W*(yb/L) + m a h/L  (yb = distancia CG-eje delantero)
    a_max = mu * G * (yb / Lm) / (1 - mu * h / Lm)
    tan_th = mu * (yb / Lm) / (1 - mu * h / Lm)
    v_sk = math.sqrt(mu * G * 0.265)
    print("   %5.1f %12.2f %14.2f %14.3f %16.1f %12.2f" % (mu, Fmax, a_max, tan_th, math.degrees(math.atan(tan_th)), v_sk))
print("   Vuelco hacia atras (wheelie) en pendiente: tan(theta) = y_cg/h = %.2f -> %.1f grados (no limita)" % (ya / h, math.degrees(math.atan(ya / h))))
print("   Con el motor como limite: sin(theta) = (F - F_rodadura)/(m g). F_rodadura = Crr m g, Crr [S] 0.02-0.05 -> %.2f - %.2f N" % (0.02 * W, 0.05 * W))

print("=" * 110)
print("3. ESTABILIDAD EN CURVA (modelo de cuerpo rigido, CG a h = %.1f mm, via de contacto t = %.0f mm)" % (cz, P.VIA))
ssf = t_half / h
print("   factor de estabilidad estatico t/(2h) = %.2f (el vuelco ocurre a a_lat = %.2f g ; el derrape a mu g = 0.4 .. 1.0 g) -> primero DERRAPA, no vuelca [RV formula]" % (ssf, ssf))
print("   %8s %10s %12s %12s %14s %14s" % ("int(deg)", "R_cg (mm)", "v_vuelco", "v_derrape(mu=.6)", "v_derrape(mu=1)", "a_lat a 0.44m/s"))
for a in (10, 20, 30, 35, 40):
    col = {n: (pid, R, t) for (pid, n, R, t, o) in K.colocaciones_signed(a)}
    pd, Rd, td = col["dd_rueda"]
    pi_, Ri, ti = col["di_rueda"]
    dd = (Rd[0][2], Rd[1][2]); di = (Ri[0][2], Ri[1][2])
    det = dd[0] * (-di[1]) - dd[1] * (-di[0])
    bx, by = ti[0] - td[0], ti[1] - td[1]
    al = (bx * (-di[1]) - by * (-di[0])) / det
    icr = (td[0] + al * dd[0], td[1] + al * dd[1])
    R_cg = math.hypot(icr[0] - cx, icr[1] - cy)
    v_v = math.sqrt(G * (R_cg / 1000.0) * ssf)
    v_s6 = math.sqrt(0.6 * G * R_cg / 1000.0)
    v_s10 = math.sqrt(1.0 * G * R_cg / 1000.0)
    print("   %8d %10.1f %12.2f %12.2f %14.2f %14.3f g" % (a, R_cg, v_v, v_s6, v_s10, (0.44 ** 2) / (R_cg / 1000.0) / G))
print("   -> a la velocidad maxima (0.44 m/s a 130 rpm) la aceleracion lateral es < 0.1 g: sin riesgo de vuelco ni derrape [RV formula / S velocidad]")

print("=" * 110)
print("4. GIRO CON EJE TRASERO RIGIDO (sin diferencial): ambas ruedas traseras van clavadas al mismo eje (prisioneros en el plano D)")
print("   %8s %10s %10s %10s %12s %14s" % ("int(deg)", "R_int_rueda", "R_ext_rueda", "R_centro", "dif v (+-%)", "par de arrastre*"))
Nr_rueda = fr_tras * W / 2.0
for a in (10, 20, 30, 35, 40):
    col = {n: (pid, R, t) for (pid, n, R, t, o) in K.colocaciones_signed(a)}
    pd, Rd, td = col["dd_rueda"]
    pi_, Ri, ti = col["di_rueda"]
    dd = (Rd[0][2], Rd[1][2]); di = (Ri[0][2], Ri[1][2])
    det = dd[0] * (-di[1]) - dd[1] * (-di[0])
    bx, by = ti[0] - td[0], ti[1] - td[1]
    al = (bx * (-di[1]) - by * (-di[0])) / det
    icr_x = td[0] + al * dd[0]
    Rc = abs(icr_x)
    Ri_ = Rc - P.X_RUEDA
    Ro_ = Rc + P.X_RUEDA
    dif = (Ro_ - Ri_) / (2 * Rc)
    # *par de guinada que se opone al giro si ambas ruedas traseras saturan su friccion (mu=0.6): 2 * mu*N_rueda * (via/2)
    Myaw = 2 * 0.6 * Nr_rueda * t_half
    print("   %8d %10.1f %10.1f %10.1f %12.1f %12.3f N.m" % (a, Ri_, Ro_, Rc, 100 * dif, Myaw))
Nf = (1 - fr_tras) * W
print("   * si las dos ruedas traseras patinan al maximo (mu=0.6): M_opuesto = 2*mu*N_rueda*(via/2) = %.3f N.m. Par de guinada maximo que pueden dar las 2 delanteras: mu*N_del*L = %.3f N.m (mu=.6)" % (
    2 * 0.6 * Nr_rueda * t_half, 0.6 * Nf * Lm))
print("   -> el eje rigido consume ~%.0f %% de la capacidad de giro de las ruedas delanteras si las traseras saturan (S): el carro SUBVIRA (radio real > radio de Ackermann)" % (100 * 2 * 0.6 * Nr_rueda * t_half / (0.6 * Nf * Lm)))

print("=" * 110)
print("5. FUERZAS DE LA DIRECCION (parado, rueda sin rodar: la huella arrastra en un arco de radio SCRUB = %.0f mm alrededor del pivote)" % P.SCRUB)
Nrd = (1 - fr_tras) * W / 2.0
print("   carga por rueda delantera N = %.2f N [RV]" % Nrd)
print("   %5s %14s %16s %16s %18s %18s" % ("mu", "par kingpin (N.m)", "F_biela 0deg (N)", "F_biela 40deg (N)", "F_cremallera 40deg", "par piñon 40deg (kg.cm)"))
lev0, lev40_i, lev40_e = P.ARM_R * math.cos(P.ARM_ALFA), 2.38, 19.95      # de s1b_toggle (palancas medidas en el CAD, mm)
for mu in (0.4, 0.6, 0.8, 1.0):
    Tk = mu * Nrd * P.SCRUB / 1000.0               # N.m por rueda (arrastre de la huella)
    Fb0 = Tk / (lev0 / 1000.0)
    Fbi = Tk / (lev40_i / 1000.0)
    Fbe = Tk / (lev40_e / 1000.0)
    # componente de cada biela a lo largo de la cremallera (X): ~cos(13 deg) la interior a 40 grados, ~1 la otra
    F_rack = Fbi * math.cos(math.radians(13.2)) + Fbe * math.cos(math.radians(2.0))
    Tp = F_rack * P.R_PRIM_PINON / 1000.0
    print("   %5.1f %14.4f %16.2f %16.2f %18.2f %18.2f" % (mu, Tk, Fb0, Fbi, F_rack, Tp / 0.0980665))
print("   (modelo: par de arrastre de la huella = mu*N*SCRUB por rueda; el par de giro propio de la huella es mucho menor por huella de ~7 mm [S]. Los 2.38 y 19.95 mm son las palancas del CAD a 40 grados.)")

print("=" * 110)
print("6. RESISTENCIA DE MATERIALES (cargas del CAD; el par del motor T es [D] y se barre)")
# --- eje trasero
E_ACERO = 210e3
d = P.EJE_D
I = math.pi * d ** 4 / 64.0
Z = math.pi * d ** 3 / 32.0
Zd = Z * 0.80      # [S] la seccion D (plano a 3.2 mm del centro) pierde ~20 % de modulo resistente
xb = P.X_CHUM0 + P.ROD_ANCHO / 2.0        # centro del rodamiento 608: 90.5
xr = P.X_RUEDA
xg = P.X_ENG0 + P.ENG_CARA_EJE / 2.0       # centro del engrane de eje
print("   Eje trasero Ø%.0f: I = %.1f mm4, W = %.1f mm3 (seccion D ~%.1f mm3 [S]). Apoyos 608ZZ en x = +-%.1f ; ruedas en x = +-%.0f (voladizo %.1f mm) ; engrane en x = %.1f" % (d, I, Z, Zd, xb, xr, xr - xb, xg))
Nw = fr_tras * W / 2.0
M_vol = Nw * (xr - xb)
print("   a) peso en la rueda: N = %.2f N en voladizo %.1f mm -> M = %.1f N.mm ; sigma = %.2f MPa" % (Nw, xr - xb, M_vol, M_vol / Zd))
Fy = 0.6 * Nw
# cortante lateral en curva: Fy en la huella a 32 mm del eje -> axial + momento
print("   b) lateral en curva (mu=0.6): Fy = %.2f N a r = %.0f mm del eje -> par en el eje M = %.1f N.mm (sigma %.2f MPa)" % (Fy, r_roll * 1000, Fy * r_roll * 1000, Fy * r_roll * 1000 / Zd))
print("   c) engrane de eje: carga tangencial Ft = T/r_p (r_p = %.0f mm), radial Fr = Ft tan20 ; reaccion en los rodamientos y flecha del eje (apoyado, L = %.0f mm, a = %.1f, b = %.1f)" % (P.DC_TR / 2, 2 * xb, xb + xg, xb - xg))
print("      %9s %9s %9s %9s %11s %11s %12s %12s" % ("T(kg.cm)", "Ft (N)", "|F| (N)", "M_max N.mm", "sigma_flex", "tau_torsion", "flecha (mm)", "R_rod_max N"))
Lb = 2 * xb
a_ = xb + xg
b_ = xb - xg
for kgcm in (2, 5, 8, 12):
    T = kgcm * 0.0980665 * 1000.0       # N.mm
    Ft = T / (P.DC_TR / 2.0)
    Fr = Ft * math.tan(math.radians(20))
    Ft_t = math.hypot(Ft, Fr)
    Mmax = Ft_t * a_ * b_ / Lb
    sig = Mmax / Zd
    tau = T / (2 * Zd)       # torsion: Wp = 2 W
    # flecha bajo la carga (aprox del apoyo simple, a>b): y = F a b (a+2b) sqrt(3a(a+2b))/(27 E I L)... se usa la flecha en el punto de carga (F a^2 b^2)/(3 E I L)
    y = Ft_t * a_ ** 2 * b_ ** 2 / (3 * E_ACERO * I * Lb)
    Rmax = Ft_t * a_ / Lb
    print("      %9.1f %9.1f %9.1f %9.0f %11.1f %11.1f %12.4f %12.1f" % (kgcm, Ft, Ft_t, Mmax, sig, tau, y, Rmax))
print("      -> acero Ø8 (sigma_f admisible >> 100 MPa): coeficiente de seguridad > 10 incluso con T = 12 kg.cm. Flecha del eje < 0.02 mm: no afecta el engrane.")
print("   d) Rodamiento 608ZZ: catalogo (SKF 608, de memoria; confirmar): C = 3.45 kN, C0 = 1.37 kN [S]. Carga maxima calculada < 0.15 kN -> P/C0 < 0.11 ; vida L10 >> 1e6 rev.")
print("      Rodamiento 6809-2RS rueda: C y C0 del fabricante [D] (orden 3-5 kN); carga %.1f N por rueda -> sobrado. Lo que SI importa en una rueda-rodamiento es el momento de vuelco por el empuje lateral:" % Nw)
print("      Fy*r = %.1f N.mm sobre un aro de solo 7 mm de ancho -> inclinacion del aro exterior por holgura radial interna (10-25 um [D]) del orden de 0.2-0.5 grados (camber/toe elastico). BAJO." % (Fy * r_roll * 1000))

# --- dientes (Lewis)
print("   e) Dientes (Lewis), Y(16T, 20 grados) = 0.296 [S, tabla estandar], sigma_adm acero 12L14 = 150 MPa, aluminio 6061-T6 = 95 MPa [S, fatiga/seguridad]")
Y = 0.296
def lewis(sig_adm, b, m, Y_):
    return sig_adm * b * m * Y_
for nombre, b, m, sig in (("piñon de direccion 16T m1 (cara %.0f mm)" % P.PINON_CARA_H, P.PINON_CARA_H, P.MOD_DIR, 150.0),
                          ("engrane de motor 16T m1.5 (cara %.0f mm)" % P.ENG_CARA_MOTOR, P.ENG_CARA_MOTOR, P.MOD_TR, 150.0),
                          ("engrane de eje 16T m1.5 (cara %.0f mm)" % P.ENG_CARA_EJE, P.ENG_CARA_EJE, P.MOD_TR, 150.0)):
    Ft = lewis(sig, b, m, Y)
    rp = m * P.Z_DIENTES / 2.0
    print("      %-46s Ft_adm = %6.1f N -> par adm = %5.2f N.m = %5.1f kg.cm" % (nombre, Ft, Ft * rp / 1000.0, Ft * rp / 1000.0 / 0.0980665))
# diente de la cremallera de aluminio (viga empotrada: ancho en raiz medido del perfil)
ta = math.tan(math.radians(20))
p_ = math.pi * P.MOD_DIR
hw_raiz = p_ / 4.0 + 1.25 * P.MOD_DIR * ta
t_raiz = 2 * hw_raiz
h_d = 2.25 * P.MOD_DIR
b_c = P.PINON_CARA_H   # zona de contacto = cara del piñon (5 mm)
F_cr = 95.0 * b_c * t_raiz ** 2 / (6.0 * h_d)
print("      diente de cremallera Al (raiz %.2f mm, altura %.2f mm, contacto %.0f mm; carga en la punta): Ft_adm = %.0f N" % (t_raiz, h_d, b_c, F_cr))
# Hertz piñon/cremallera
rho = P.R_PRIM_PINON * math.sin(math.radians(20))
Estar = 1.0 / ((1 - 0.3 ** 2) / 210e3 + (1 - 0.33 ** 2) / 69e3)
for F in (20, 60, 150):
    p0 = math.sqrt(F * Estar / (math.pi * b_c * rho))
    print("      contacto Hertz piñon-cremallera con Ft = %3d N : p0 = %.0f MPa (6061-T6 Al: aprox 2.8*sigma_y = 770 MPa admisible estatico; vida de fatiga menor)" % (F, p0))

# --- biela
print("   f) Biela de acero 8 x 3 mm, L = %.0f mm entre centros (agujeros Ø3.2)" % P.BIELA_L)
b_w, t_w, Lb_ = 8.0, 3.0, P.BIELA_L
A_net = (b_w - 3.2) * t_w
I_in = t_w * b_w ** 3 / 12.0     # pandeo en el plano del carro
I_out = b_w * t_w ** 3 / 12.0    # pandeo fuera del plano (por la espesor de 3 mm)
for K_, etiq in ((1.0, "articulada-articulada (arandela+tuerca sin restriccion)"), (0.7, "parcialmente empotrada (apriete de la tuerca) [S]")):
    Pcr_in = math.pi ** 2 * E_ACERO * I_in / (K_ * Lb_) ** 2
    Pcr_out = math.pi ** 2 * E_ACERO * I_out / (K_ * Lb_) ** 2
    print("      Euler K=%.1f %-55s Pcr dentro del plano = %.0f N ; FUERA del plano = %.1f N" % (K_, etiq, Pcr_in, Pcr_out))
print("      traccion: A_neta = %.1f mm2 -> a sigma_y(acero a confirmar, 250 MPa [S]) soporta %.0f N" % (A_net, 250 * A_net))
print("      carga en la biela interior a 40 grados (tabla 5, mu 0.6-1.0): ver columna F_biela 40deg ; RETORNO al centro = COMPRESION (el piñon empuja la biela)")

# --- mangueta / espigon
print("   g) Espigon Ø5 de la mangueta (aluminio 6061, sigma_adm 95 MPa [S]); carga vertical N_del = %.2f N en la mitad de la rueda a %.1f mm de la pierna" % (Nrd, P.X_RUEDA - P.LEG_X1))
Mst = Nrd * (P.X_RUEDA - P.LEG_X1)
Zst = math.pi * P.STUB_D ** 3 / 32.0
print("      M = %.1f N.mm ; sigma = %.2f MPa ; con factor dinamico x5 (golpe) = %.1f MPa -> Cs = %.0f" % (Mst, Mst / Zst, 5 * Mst / Zst, 95.0 / (5 * Mst / Zst)))
print("      pierna 4 x 11 mm, lateral Fy (mu 1.0) a ~%.0f mm de altura: sigma = %.1f MPa" % (P.Z_EJE + P.DZ_LLANTA - 5.0, (Nrd * 1.0 * (P.Z_EJE + P.DZ_LLANTA) * 1.0) / (4.0 * 11 ** 2 / 6.0)))

# --- vigas PLA
print("   h) PLA [S]: E = 3000 MPa (XY), sigma_adm = 20 MPa (impresion 3D, ancho de capa); NO es dato del CAD")
E_PLA = 3000.0
# guia de cremallera: presion de apoyo
for Ft in (20, 60, 150):
    Fn = Ft * math.tan(math.radians(20)) + 0.3
    area = (2 * P.GUIA_X) * (P.GUIA_Y1 - 1.5 - P.GUIA_Y0)
    print("      guia de cremallera: Ft_piñon = %3d N -> componente radial %.1f N sobre %.0f mm2 = %.3f MPa (PLA admite >10) OK" % (Ft, Fn, area, Fn / area))
# bandeja: viga apoyada entre tacos traseros (y ~ 19) y separadores delanteros (y ~ L)
Lviga = P.L - 19.0
w = W * 1.0 / Lviga                # N/mm distribuido (toda la masa)
b_b, t_b = 140.0, P.Z_PISO1 - P.Z_PISO0
# costillas laterales 2 mm x 11 mm dentro de la seccion: inercia del canal
I_pl = b_b * t_b ** 3 / 12.0
# 2 costillas perimetrales de 2 x 11 mm a +-70 mm de la linea media, altura sobre la placa
h_r, e_r = P.Z_COSTILLA1 - P.Z_PISO1, 2.0
A_r = h_r * e_r
yc_r = t_b / 2.0 + h_r / 2.0 + t_b / 2.0
I_ribs_own = 2 * (e_r * h_r ** 3 / 12.0)
A_pl = b_b * t_b
y_r = t_b / 2.0 + h_r / 2.0
y_n = (2 * A_r * y_r) / (A_pl + 2 * A_r)
I_tot = I_pl + A_pl * y_n ** 2 + I_ribs_own + 2 * A_r * (y_r - y_n) ** 2
d_max = 5 * w * Lviga ** 4 / (384 * E_PLA * I_tot)
M_b = w * Lviga ** 2 / 8
sig_b = M_b * (y_n + t_b / 2.0) / I_tot
print("      bandeja como viga (apoyos y~19 y y~%.0f, L = %.0f mm, carga = peso total %.1f N, I = %.0f mm4 con placa + 2 costillas): flecha %.2f mm ; sigma = %.2f MPa ; con x3 dinamico: %.2f mm / %.1f MPa" % (
    P.L, Lviga, W, I_tot, d_max, sig_b, 3 * d_max, 3 * sig_b))
# soporte del servo: placa 4 mm sobre 2 mastiles
print("      placa del servo/radar (PLA 4 mm, 50 x 23): peso servo+radar 20 g; a 5 g dinamicos %.2f N sobre 2 mastiles de acero M3 (13 mm): trivial" % (0.020 * 9.81 * 5))
print("   i) Torsion de reaccion del motor de traccion (par T) sobre la placa de aluminio: 2xM3 a %.0f mm: F por tornillo = T/(2*8.5 mm) -> T = 5 kg.cm: %.0f N (cortante M3: > 3 kN) OK" % (P.MOT_M3_SEP, 5 * 98.0665 / (P.MOT_M3_SEP)))
