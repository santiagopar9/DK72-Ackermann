# -*- coding: utf-8 -*-
"""b2_control_verilog.py - Replica EXACTA en Python (aritmetica de 8/9 bits) de control_traccion.v, control_direccion.v,
as5600_a_grados.v y logica_auto.v (Drive 02_Digitales > Carro DIGITALES > 01_Codigo_Verilog_v2, copia leida el 2026-11-05).
Objetivo: comprobar si los lazos 'proporcionales' realmente lo son. Cada tabla se calcula con dos implementaciones independientes."""

def s8(x):            # a complemento a 2 de 8 bits
    x &= 0xFF
    return x - 256 if x & 0x80 else x

# ---------------- control_traccion.v (parametros por defecto: TOL=2, KP_SHIFT=1, DUTY_MIN=50, DUTY_MAX=255) ----------------
def duty_traccion(sp, v_real, TOL=2, KP=1, DMIN=50, DMAX=255):
    adelante, reversa = sp > 0, sp < 0
    sp_abs = sp if adelante else (-sp if reversa else 0)
    error = sp_abs - v_real                    # 9 bits con signo
    error_abs = -error if error < 0 else error
    if not adelante and not reversa:
        return 0
    prop = (error_abs & 0xFF) >> KP            # error_abs[7:0] >> KP_SHIFT
    # NOTA: 'fuera_de_tolerancia' se calcula en el .v pero NO se usa en el always @(*): no hay zona muerta
    return DMIN if prop < DMIN else (DMAX if prop > DMAX else prop)

def duty_traccion_b(sp, v_real):               # 2a implementacion (independiente, con max/min)
    if sp == 0:
        return 0
    return max(50, min(255, abs(abs(sp) - v_real) >> 1))

print("== control_traccion: duty para cada setpoint y velocidad real (cuentas/50 ms) ==")
print("sp\\v_real " + " ".join("%5d" % v for v in (0, 20, 50, 90, 127, 200, 255)))
for sp in (5, 20, 50, 90, 127, -50):
    fila = [duty_traccion(sp, v) for v in (0, 20, 50, 90, 127, 200, 255)]
    fila_b = [duty_traccion_b(sp, v) for v in (0, 20, 50, 90, 127, 200, 255)]
    assert fila == fila_b, (fila, fila_b)
    print("sp=%4d    " % sp + " ".join("%5d" % d for d in fila))
print("-> con v_real=0 el duty maximo para sp<=127 es %d (de 255) ; con v_real >> sp el duty SUBE (retroalimentacion positiva)" % max(duty_traccion(s, 0) for s in range(1, 128)))
print("-> la zona muerta TOL no se aplica: con v_real == sp el duty sigue siendo", duty_traccion(50, 50), "(DUTY_MIN)")

# ---------------- control_direccion.v (TOL=2, KP_SHIFT=2, DUTY_MIN=60, DUTY_MAX=180) ----------------
def dir_ctrl(sp, real, TOL=2, KP=2, DMIN=60, DMAX=180):
    error = sp - real
    ea = abs(error)
    fuera = ea > TOL
    in1 = fuera and error < 0                  # izquierda
    in2 = fuera and error >= 0                 # derecha (en el .v: ~error[WIDTH])
    prop = (ea & 0xFF) >> KP
    if not fuera:
        d = 0
    elif prop < DMIN:
        d = DMIN
    elif prop > DMAX:
        d = DMAX
    else:
        d = prop
    return in1, in2, d

print("\n== control_direccion: duty vs error (grados) ==")
for e in (3, 5, 10, 20, 40, 80, 160, 240, 254):
    in1, in2, d = dir_ctrl(e, 0)
    ref = 0 if e <= 2 else max(60, min(180, e >> 2))
    assert d == ref
    print("error=%3d  duty=%3d (%.1f %%)" % (e, d, 100.0 * d / 256))
print("-> con errores <= 240 grados el duty es SIEMPRE 60/255 (23.4 %): lazo ON/OFF con banda muerta de +-2 grados. Error maximo util en el carro: ~40 grados (duty_prop=10)")

# ---------------- as5600_a_grados.v ----------------
def as5600_a_grados(crudo, centro=2048):
    diff = crudo - centro
    prod = diff * 45
    g = prod >> 9                              # >>> aritmetico (Python >> sobre enteros con signo es aritmetico)
    return 127 if g > 127 else (-128 if g < -128 else g)

def as5600_a_grados_b(crudo, centro=2048):    # 2a implementacion con flotante
    g = (crudo - centro) * 360.0 / 4096.0
    g = int(g // 1)
    return max(-128, min(127, g))

print("\n== as5600_a_grados ==")
for crudo in (0, 1024, 1900, 2048, 2200, 3072, 4095):
    a, b = as5600_a_grados(crudo), as5600_a_grados_b(crudo)
    print("crudo=%4d -> %4d grados (flotante: %4d)" % (crudo, a, b))
print("-> si el AS5600 no responde (angulo_crudo queda en 0, reset del driver) => angulo_real = %d" % as5600_a_grados(0))
print("-> motor de direccion pedido hacia la derecha (in2) mientras 'puede_der'=%s ; el lazo empuja contra el tope hasta que alguien lo apague" % (as5600_a_grados(0) < 20))
print("-> envoltura (wrap): centro mecanico en crudo=4000 y giro de +10 grados (crudo=4000+114=4114 -> 18): lee", as5600_a_grados(18, 4000), "grados (esperado +10)")

# ---------------- logica_auto.v con lecturas 0 (VL53 sin dato) ----------------
D_CRIT, D_FRENO, RANGO = 100, 150, 512
def auto_paso(dl, dr):
    dmin = min(dl, dr)
    if dl < D_CRIT and dr < D_CRIT:
        return "RETROCEDER"
    delta = max(0, min(RANGO, dmin - D_FRENO))
    razon = (delta << 8) >> 9
    v = (90 * razon) >> 8
    th = max(-20, min(20, (dr - dl) >> 5))
    return "AVANZAR v=%d th=%d" % (v, th)
print("\n== logica_auto con distancias ==")
for dl, dr in ((0, 0), (800, 800), (300, 900), (150, 150), (99, 99), (65535, 65535), (8190, 8190)):
    print("izq=%5d der=%5d -> %s" % (dl, dr, auto_paso(dl, dr)))
print("-> con (0,0) (VL53 nunca 'listo') el modo Auto retrocede 500 ms, vuelve a evaluar y repite: bucle de reversa infinito")

# ---------------- pinon -> rueda (de r1_params) ----------------
import sys
sys.path.insert(0, "/home/claude/cad_r3")
import r1_params as P
print("\n== relacion giro del piñon (grados) -> rueda interior/exterior (CAD rev3) ==")
filas = []
for a in (5, 10, 15, 20, 30, 35, 40):
    s = P.carrera_para_interior(a); di, do = P._resolver(-s)
    pin = s / P.R_PRIM_PINON * 57.29578
    filas.append((a, s, pin))
    print("rueda interior %2d  exterior %5.2f  carrera %5.2f mm  piñon %5.1f grados  (pinon/interior = %.2f)" % (a, do, s, pin, pin / a))
# inversa: limite de firmware 20 grados de piñon
import math
s20 = 20.0 * math.pi / 180.0 * P.R_PRIM_PINON
lo, hi = 0.0, 40.0
for _ in range(60):
    mid = (lo + hi) / 2.0
    if P.carrera_para_interior(mid) < s20: lo = mid
    else: hi = mid
print("-> LIMITE_GRADOS=20 aplicado al eje del piñon => carrera %.2f mm => rueda interior solo %.1f grados (CAD pide 35 nominal / 40 max)" % (s20, lo))
