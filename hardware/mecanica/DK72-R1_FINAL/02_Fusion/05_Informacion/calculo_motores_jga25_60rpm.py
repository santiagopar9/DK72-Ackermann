# -*- coding: utf-8 -*-
"""Calculo de traccion y direccion con el datasheet del JGA25-370 de 60 rpm (1:210).
Datos [RV] de la ficha tecnica de Santiago: 60 rpm sin carga, 5.0 kg.cm de par maximo, 110 mA sin carga, 12 V.
Corriente de bloqueo 2.2 A a 12 V (tabla Seeed, mismo motor base) [S: se asume igual para 60 rpm].
Todo lo demas viene del CAD (r1_params) o es supuesto [S]."""
import math, sys
sys.path.insert(0, "/home/claude/cad_r3")
import r1_params as P

g = 9.81
KGCM = 0.0980665                      # 1 kg.cm = 0.0980665 N.m
T_MAX = 5.0 * KGCM                    # par de bloqueo del motor [N.m]
RPM = 60.0
I_BLOQ, I_VACIO, V = 2.2, 0.110, 12.0

M = 1.657                             # masa del carro [kg] (tabla del CAD) [S]
CARGA_TR = 0.579                      # fraccion de peso sobre el eje trasero (CAD)
MU = 0.6                              # llanta-piso [S]
CRR = 0.03                            # resistencia a la rodadura [S]
R_RUEDA = (P.ROD_RUEDA_D_EXT / 2 + P.LLANTA_E) / 1000.0     # radio de rodadura [m]
ETA = 0.90                            # eficiencia engrane 16T-16T [S]
REL = 1.0                             # engranes motor/eje: 16T / 16T (iguales)

print("Radio de rodadura: %.1f mm (rodamiento %.0f + caucho %.1f)" % (R_RUEDA * 1e3, P.ROD_RUEDA_D_EXT, P.LLANTA_E))
# ---- TRACCION -----------------------------------------------------------
F_rueda = T_MAX * REL * ETA / R_RUEDA            # fuerza maxima en el piso con el motor en bloqueo [N]
F_adh = MU * M * g * CARGA_TR                    # limite de adherencia del eje trasero (solo ahi hay traccion) [N]
F_rod = CRR * M * g                              # resistencia a la rodadura [N]
v = 2 * math.pi * RPM / 60 * R_RUEDA             # velocidad sin carga [m/s]
print("TRACCION: F motor (bloqueo) %.2f N | adherencia eje trasero %.2f N | rodadura %.2f N" % (F_rueda, F_adh, F_rod))
print("  El carro esta limitado por ADHERENCIA (patina antes de bloquear el motor): %s" % (F_adh < F_rueda))
F_util = min(F_rueda, F_adh) - F_rod
print("  Aceleracion maxima ~ %.2f m/s2 | velocidad sin carga %.3f m/s (%.1f km/h)" % (F_util / M, v, v * 3.6))
# pendiente maxima subible (adherencia): tan(theta) = F_adh/(m g cos) - crr aprox
th = math.degrees(math.atan(F_adh / (M * g) - CRR))
print("  Pendiente maxima por adherencia ~ %.1f grados" % th)
# comprobacion cruzada con potencia electrica: P_mec = T*omega
omega = 2 * math.pi * RPM / 60
print("  Potencia mecanica a par de bloqueo/2: %.2f W | corriente tipica a media carga ~ %.2f A" % (T_MAX / 2 * omega, (I_VACIO + I_BLOQ) / 2))

# ---- DIRECCION ----------------------------------------------------------
R_PINON = P.R_PRIM_PINON / 1000.0 if P.R_PRIM_PINON > 1 else P.R_PRIM_PINON   # 16T m1 -> 8 mm
F_crem = T_MAX / R_PINON                         # fuerza en la cremallera con el motor en bloqueo [N]
F_biela_cr = 17.6                                # carga critica de pandeo de la biela (informe A) [N]
print("DIRECCION: radio primitivo piñon %.1f mm | fuerza cremallera en bloqueo %.1f N (%.1f N por biela)" % (R_PINON * 1e3, F_crem, F_crem / 2))
print("  Par que pide la direccion a 40 grados: 0.5-2.1 kg.cm (informe A) -> margen %.1f a %.1f veces" % (5.0 / 2.1, 5.0 / 0.5))
print("  Biela pandea si F por biela > %.1f N -> en BLOQUEO (tope mecanico) pandea: %s" % (F_biela_cr, F_crem / 2 > F_biela_cr))
# par maximo permitido para no pandear la biela y duty equivalente (par ~ proporcional a corriente ~ al duty a motor frenado)
T_perm = F_biela_cr * 2 * R_PINON
print("  Par maximo para no pandear: %.2f N.m = %.2f kg.cm -> %.0f %% del bloqueo (limitar corriente/PWM al llegar al tope)" % (T_perm, T_perm / KGCM, 100 * T_perm / T_MAX))
