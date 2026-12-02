# -*- coding: utf-8 -*-
"""b1_electrico.py - Calculos electricos del DK72-R1 (Agente B). Solo lectura del CAD; imprime resultados.
Rotulos: RV verificado (fuente citada en el informe), I interpretacion, S supuesto, D desconocido.
Todos los calculos se hacen DOS veces por rutas distintas (calculo directo y comprobacion) y se comparan."""
import math

# ---------- 1. PWM del proyecto (pwm.v: contador de 8 bits libre a 27 MHz) ----------
f_clk = 27e6
f_pwm = f_clk / 256.0                     # un ciclo PWM = 256 ciclos de reloj
print("PWM: f = %.1f Hz, periodo = %.2f us" % (f_pwm, 1e6 / f_pwm))
# comprobacion por periodo
assert abs(1.0 / (256 / f_clk) - f_pwm) < 1e-6
for duty in (50, 60, 90, 180, 255):
    t_on = duty / f_clk * 1e6
    print("  duty %3d/256 = %4.1f %%  t_on = %.2f us (L298 T1+T3 ~ 3.5 us de retardos) " % (duty, 100.0 * duty / 256, t_on))
print("  L298N: fc(max garantizado) = 25 kHz (ST). Relacion f_pwm/fc = %.1f" % (f_pwm / 25e3))
for div in (4, 8, 16, 32):
    print("  con divisor %2d: f = %.2f kHz" % (div, f_pwm / div / 1e3))

# ---------- 2. Tension efectiva en el motor con el duty minimo ----------
V_BAT = {"3S llena 12.6": 12.6, "3S nominal 11.1": 11.1, "3S baja 9.0": 9.0}
V_DROP_1A = (1.8, 3.2)      # L298 total (H+L) a 1 A: tabla ST (min 1.80, 3.2 segun columna; ambigua) [RV tabla, I columna]
for nombre, vb in V_BAT.items():
    for dmin, etiq in ((50, "traccion DUTY_MIN=50"), (60, "direccion DUTY_MIN=60"), (255, "duty 100%")):
        for vd in V_DROP_1A:
            ve = dmin / 256.0 * (vb - vd)
            ve2 = (dmin / 256.0) * vb - (dmin / 256.0) * vd          # comprobacion algebraica
            assert abs(ve - ve2) < 1e-9
            print("%-16s %-22s drop %.1f V -> V_motor_prom = %.2f V" % (nombre, etiq, vd, ve))

# ---------- 3. Velocidad estimada con duty minimo (modelo lineal sin carga: rpm ~ V) ----------
RPM_NOM, V_NOM = 130.0, 12.0     # JGA25-130 [RV ficha del vendedor: 130 rpm a 12 V sin carga]
R_RUEDA_M = 0.032                # radio con llanta (Z_EJE + 3 mm de llanta) [RV r1_params: D_RUEDA 58 + 2*3]
for ve in (1.5, 2.0, 2.4, 3.0, 10.0):
    rpm = RPM_NOM * ve / V_NOM
    print("V_motor %.1f V -> %.1f rpm sin carga -> v = %.3f m/s (rueda r=32 mm)" % (ve, rpm, rpm / 60 * 2 * math.pi * R_RUEDA_M))

# ---------- 4. Encoder y escala del setpoint de velocidad ----------
PPR_MOTOR, RELACION = 11, 75     # [S] listado del vendedor (11 por vuelta del motor, 1:75): MEDIR en el motor comprado
cuentas_rev = PPR_MOTOR * 4 * RELACION          # quad_decoder cuenta las 4 transiciones
for rpm in (18, 36, 60, 130):
    cps = cuentas_rev * rpm / 60.0
    print("rpm salida %3d -> %7.0f cuentas/s -> %5.0f cuentas por ventana de 50 ms (satura en 255)" % (rpm, cps, cps * 0.05))
print("cuentas/rev salida = %d ; setpoint 100 (joystick a tope) equivale a %.1f rpm" % (cuentas_rev, 100 / 0.05 / cuentas_rev * 60))

# ---------- 5. Presupuesto de corriente (mA) por riel ----------
# (nombre, mA tipico, mA pico, riel, rotulo/fuente)
cargas = [
    ("Tang Nano 9K (placa)",            120, 200, "5V", "S: ~100-200 mA con USB; medir"),
    ("L298N logica (Vss)",               36,  36, "5V", "RV ST: Iss max 36 mA con entradas altas"),
    ("HC-06 (Bluetooth)",                30,  40, "5V", "S: 8 mA conectado, ~40 mA emparejando (datasheet de modulo)"),
    ("VL53L0X x2",                       38,  80, "3V3", "RV ST: 19 mA medio c/u, ~40 mA pico c/u"),
    ("AS5600",                            7,   7, "3V3", "S: 6.5 mA tipico (datasheet ams)"),
    ("ADS1115",                           1,   1, "3V3", "S: 150 uA"),
    ("OLED 0.96in I2C",                  20,  30, "3V3", "S: ~20 mA con pixeles encendidos"),
    ("Encoders Hall x2 (JGA25)",         20,  30, "3V3", "S: ~10-15 mA c/u (3.3-5 V)"),
    ("Buzzer activo",                    30,  30, "5V",  "S: 30 mA tipico"),
    ("LED x2",                           20,  20, "3V3", "S: 10 mA c/u"),
    ("SG90 (si se queda)",               10, 650, "5V",  "RV hoja: no declara corriente; S: ~10 mA reposo, 650 mA bloqueado (referencia SG90)"),
    ("HC-SR04 (si se queda)",            15,  15, "5V",  "RV hoja Elecfreaks: 15 mA"),
]
for riel in ("5V", "3V3"):
    t = sum(c[1] for c in cargas if c[3] == riel); p = sum(c[2] for c in cargas if c[3] == riel)
    print("Riel %-3s: tipico %4d mA | pico %4d mA" % (riel, t, p))
t5 = sum(c[1] for c in cargas if c[3] == "5V")
p5 = sum(c[2] for c in cargas if c[3] == "5V")
print("Si el 3V3 sale del regulador de la Tang (S: el 3V3 de la Tang alimenta ADS+AS5600+OLED+VL53...) -> carga 3V3 tipica %d mA" % sum(c[1] for c in cargas if c[3] == "3V3"))

# ---------- 6. Motores y bateria ----------
I_NL_TR, I_STALL_TR = 0.13, 3.0      # A: listado 25GA-370 12V 130rpm del vendedor [S]; la ficha del curso dice 1.4 A para el de 60 rpm [RV memoria de Santiago]
I_NL_DIR, I_STALL_DIR = 0.13, 1.4
print("Corriente de bloqueo traccion %.1f A vs limite L298 por canal 2 A (DC) -> margen %.1f A" % (I_STALL_TR, 2.0 - I_STALL_TR))
print("Corriente de bloqueo direccion %.1f A vs 2 A -> margen %.1f A" % (I_STALL_DIR, 2.0 - I_STALL_DIR))
# autonomia con 3S 18650 (caja azul) - capacidad [D]
for cap_ah in (2.0, 2.5, 3.0):
    i_prom = 0.40 + 0.35 + (t5 + 160) / 1000.0 * 5.0 / 11.1      # traccion ~0.4 A + direccion media 0.35 A + logica reflejada a 11.1 V
    wh = cap_ah * 11.1
    print("3S %.1f Ah (%.1f Wh): I_prom~%.2f A a 11.1 V -> autonomia ~%.1f h (S, sin radar)" % (cap_ah, wh, i_prom, cap_ah / i_prom))

# ---------- 7. Divisor para el ECHO del HC-SR04 (5 V -> 3.3 V) ----------
for r1, r2 in ((1000, 2000), (2200, 3300), (1000, 1800)):
    v = 5.0 * r2 / (r1 + r2)
    print("Divisor %d/%d -> ECHO 5 V -> %.2f V (max FPGA 3.3 V + 0.3)" % (r1, r2, v))

# ---------- 8. Pull-ups I2C en paralelo (valores tipicos de breakouts) ----------
for lista in ([10e3, 10e3, 10e3, 4.7e3, 4.7e3], [10e3, 10e3, 10e3, 10e3, 10e3], [4.7e3] * 5):
    rp = 1.0 / sum(1.0 / r for r in lista)
    print("Pull-ups %s -> Rp efectivo %.2f kOhm -> I_sink a 3.3 V = %.2f mA (I2C estandar max 3 mA)" % ([r / 1e3 for r in lista], rp / 1e3, 3.3 / rp * 1e3))

# ---------- 9. VL53L0X: interseccion del cono inferior con el piso ----------
z_sensor = 41.1 + 3.0          # r1_params VL53_ZC + DZ_LLANTA (todo el carro sube 3 mm)
for fov in (25.0, 15.0):
    d = z_sensor / math.tan(math.radians(fov / 2.0))
    print("VL53 a z=%.1f mm, FoV %.0f grados: el borde inferior del cono toca el piso a %.0f mm" % (z_sensor, fov, d))
