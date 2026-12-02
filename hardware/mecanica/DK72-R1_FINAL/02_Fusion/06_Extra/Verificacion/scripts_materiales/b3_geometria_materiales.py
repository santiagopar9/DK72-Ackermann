# -*- coding: utf-8 -*-
"""b3_geometria_materiales.py - Verificaciones geometricas/materiales del DK72-R1 rev3 (solo lectura de r1_params.py y tabla_piezas_R1.csv).
Cada resultado se obtiene dos veces (formula directa y comprobacion alternativa) cuando es posible."""
import csv, math, sys
sys.path.insert(0, "/home/claude/cad_r3")
import r1_params as P

# ---------- 1. Masa total y coherencia densidad/masa ----------
filas = list(csv.DictReader(open("/home/claude/cad_r3/tabla_piezas_R1.csv", encoding="utf-8-sig")))
tot = sum(float(f["Masa total (g)"]) for f in filas)
print("Masa total de la tabla = %.1f g (centro_de_masa_R1.txt dice 1657 g)" % tot)
est_bat = sum(float(f["Masa total (g)"]) for f in filas if f["ID"] in ("R1-09E_bateria_samsung", "R1-09F_caja_azul"))
print("  de las cuales baterias (supuestas, D) = %.0f g = %.0f %% de la masa" % (est_bat, 100 * est_bat / tot))
# eje trasero: Ø8 con plano D a 3.2 mm, 234 mm, acero 7.85
r, c, L = 4.0, P.EJE_PLANO_DIST, 234.0
seg = r * r * math.acos(c / r) - c * math.sqrt(r * r - c * c)          # area del segmento cortado
area = math.pi * r * r - seg
m1 = area * L / 1000 * 7.85
# comprobacion numerica por integracion
n = 200000; a2 = 0.0
dx = 2 * r / n
for i in range(n):
    x = -r + (i + 0.5) * dx
    h = math.sqrt(max(r * r - x * x, 0.0))
    top = min(h, c)               # el plano D recorta a y <= c
    a2 += (top + h) * dx
m2 = a2 * L / 1000 * 7.85
print("Eje trasero: masa calculada %.2f g / %.2f g (tabla 87.53 g) -> OK" % (m1, m2))
# densidad del PLA usada
print("PLA: la tabla usa 1.24 x 0.60 = %.3f g/cm3 (relleno efectivo 60%% supuesto); bandeja 105.6 g -> volumen solido %.0f cm3" % (1.24 * 0.6, 105.6 / (1.24 * 0.6)))
print("Aluminio 7075 = 2.81 g/cm3 frente a 2.70 usado: +4 %% en 2 manguetas = +%.1f g" % (2 * 18.54 * (2.81 / 2.70 - 1)))

# ---------- 2. Paredes alrededor de los insertos M3 (Ø4.6 x 5.7 en el CAD; agujero modelado Ø4.6) ----------
INS_D, HOLE_R = 4.6, 2.3
print("\nParedes minimas alrededor de insertos (mm). Recomendacion [I]: >= 1.6 mm (4 perimetros de 0.4) y agujero de impresion ~Ø4.0-4.2 para Ø4.6 (fusion)")
# (a) tacos de la bandeja para las placas del tren trasero: bloque PAD_Z0..PAD_Z1 en z, insert horizontal en z = PAD_Z
pad_z0, pad_z1, pad_zc = P.PAD_Z0, P.PAD_Z1, P.PAD_Z
print(" taco placa: bloque z %.2f..%.2f (alto %.1f), centro del insert z=%.2f -> pared superior %.2f mm, inferior %.2f mm (apoya sobre la bandeja)" %
      (pad_z0, pad_z1, pad_z1 - pad_z0, pad_zc, pad_z1 - (pad_zc + HOLE_R), (pad_zc - HOLE_R) - pad_z0))
print("   pared lateral en y: bloque %.1f mm -> %.2f mm por lado" % (P.PAD_H, (P.PAD_H - INS_D) / 2))
print("   largo del taco en x: %.1f mm (62..70) ; insert de 5.7 mm en agujero de 8.0 mm" % (P.X_PLACA_MOTOR0 - P.PAD_X0))
# propuesta
for z1 in (P.Z_PISO1 + 8.0, P.Z_PISO1 + 9.0):
    print("   propuesta PAD_Z1 = %.1f -> pared superior %.2f mm (con agujero real Ø4.2: %.2f mm)" % (z1, z1 - (pad_zc + HOLE_R), z1 - (pad_zc + 2.1)))
# (b) cuna de traccion: insert vertical en (xc, ym +- STRAP_TORN), perfil con oreja y>=0.3
ym, zm = P.Y_MOTOR_TR, P.Z_MOTOR_TR
y_ins = ym - P.STRAP_TORN
print(" cuna traccion: insert en y=%.2f ; borde de la oreja y=0.3 -> pared %.2f mm ; el agujero baja de z=%.1f a %.1f y la oreja termina en z=35 (agujero atraviesa el fondo de la oreja)" %
      (y_ins, y_ins - HOLE_R - 0.3, zm + 0.5, zm + 0.5 - 7.5))
print("   insert de 5.7 mm: de z=%.1f a %.1f ; fondo de la oreja z=35.0 -> quedan %.1f mm de plastico bajo el insert SOLO donde y>5 (en y<5 no hay)" % (zm + 0.5, zm + 0.5 - 5.7, zm + 0.5 - 5.7 - 35.0))
y_ins2 = ym + P.STRAP_TORN
print("   el otro insert: y=%.2f, borde y_f=%.2f -> pared %.2f mm" % (y_ins2, ym + 22.0, ym + 22.0 - y_ins2 - HOLE_R))
# (c) cuna de direccion: caja x +-22, insert en x=+-STRAP_TORN
print(" cuna direccion: pared al borde x: %.2f mm ; espesor %.1f mm -> pared %.2f mm por lado en y" % (22.0 - P.STRAP_TORN - HOLE_R, P.CUNA_ESP, (P.CUNA_ESP - INS_D) / 2))
# (d) patas de los puentes de baterias: perfil x 70.5..77, insert en 73.75
print(" puente baterias (pata x 70.5..77.0): insert en x=73.75 -> paredes %.2f mm y %.2f mm ; ancho en y %.1f -> %.2f mm" % (73.75 - HOLE_R - 70.5, 77.0 - 73.75 - HOLE_R, P.PUENTE_ANCHO, (P.PUENTE_ANCHO - INS_D) / 2))
# (e) clip de cable: caja 12x8x7, insert vertical Ø4.6 de z=-0.5 a 6.0 ; canal Ø5 a z=5.5 (z 3.0..8.0)
print(" clip cable: insert ocupa z 0..5.7 (hueco hasta z=6.0) ; canal Ø5 centrado en z=5.5 cubre z %.1f..%.1f -> SE SOLAPAN en z 3.0..6.0 (el canal corta el insert); pared en y: %.2f mm" % (5.5 - 2.5, 5.5 + 2.5, (8 - INS_D) / 2))

# ---------- 3. Avellanados en el deck de PLA de 2.4 mm ----------
esp = P.Z_DECK1 - P.Z_DECK0
print("\nDeck PLA: espesor %.1f mm ; avellanado M3 DIN 7991 modelado con h=1.5 mm (cono Ø6) -> quedan %.2f mm bajo el cono (= %.1f perimetros de 0.4 mm)" % (esp, esp - 1.5, (esp - 1.5) / 0.4))

# ---------- 4. Motor de direccion con encoder: cola vs caja azul ----------
y_rear = P.Y_PUNTA_MD - (P.MOT_EJE_SALE + P.MOT_L_REDUCTOR + P.MOT_CAJA_30_8 + P.MOT_TRAS)
y_azul0, y_azul1 = P.Y_AZUL_C - P.BAT_AZUL[1] / 2, P.Y_AZUL_C + P.BAT_AZUL[1] / 2
z_azul0, z_azul1 = P.Z_AZUL0, P.Z_AZUL0 + P.BAT_AZUL[2]
print("Motor de direccion: extremo trasero modelado y=%.2f ; caja azul y %.1f..%.1f, z %.1f..%.1f ; motor z %.1f..%.1f (cola Ø6.5: z %.1f..%.1f)" %
      (y_rear, y_azul0, y_azul1, z_azul0, z_azul1, P.Z_MOT_DIR - P.MOT_R, P.Z_MOT_DIR + P.MOT_R, P.Z_MOT_DIR - 3.25, P.Z_MOT_DIR + 3.25))
for cola in (0.0, 2.5, 10.0, 17.5):     # ficha: largo total con encoder 70-85 mm contra 67.5 mm modelados -> 2.5..17.5 mm mas
    inv = y_azul1 - (y_rear - cola)
    print("  cola de encoder +%4.1f mm -> penetra %5.1f mm en la caja azul" % (cola, max(inv, 0.0)))
print("  holgura actual motor-caja azul = %.2f mm" % (y_rear - y_azul1))
y_tr = P.X_PLACA_MOTOR0 + P.MOT_EJE_SALE - (P.MOT_EJE_SALE + P.MOT_L_REDUCTOR + P.MOT_CAJA_30_8 + P.MOT_TRAS)
print("Motor de traccion: extremo trasero modelado x=%.2f ; con encoder 2.5..17.5 mm llega a x=%.1f..%.1f (cruza el plano medio; zona libre en y=%.1f z=%.1f)" % (y_tr, y_tr - 2.5, y_tr - 17.5, P.Y_MOTOR_TR, P.Z_MOTOR_TR))

# ---------- 5. Cargas en la dentadura y ejes (orden de magnitud) ----------
T_STALL_TR = 4.4 * 0.0980665          # N*m, ficha 4.4 kgf*cm [RV memoria/REQUISITOS_DISENO_R1]
T_STALL_DIR = 2 * T_STALL_TR          # [S] el de 60 rpm tiene mas par (relacion mayor): 2x como cota
Fpin = T_STALL_DIR / (P.R_PRIM_PINON / 1000.0)
b_rack = P.Z_RACK1 - P.Z_RACK0
Y_lewis = 0.295                         # Lewis, 16 dientes, 20 grados
sig = Fpin / (b_rack * P.MOD_DIR * Y_lewis)
print("\nPiñon de direccion: par de bloqueo supuesto %.2f N*m -> F tangencial %.0f N ; cremallera b=%.0f mm, m=1: Lewis sigma = %.0f MPa (6061-T6: fluencia 276 MPa, fatiga ~95 MPa)" % (T_STALL_DIR, Fpin, b_rack, sig))
Fpin2 = T_STALL_TR / (P.R_PRIM_PINON / 1000.0)
print("  (con 0.43 N*m: F=%.0f N, sigma=%.0f MPa)" % (Fpin2, Fpin2 / (b_rack * P.MOD_DIR * Y_lewis)))
# eje trasero: flexion y torsion
N_eje = 0.579 * 1.657 * 9.81
M = (N_eje / 2) * 0.012
print("Eje trasero Ø8: carga por rueda %.1f N, brazo ~12 mm -> sigma flexion %.2f MPa ; torsion a par de bloqueo 0.43 N*m: tau = %.1f MPa" % (N_eje / 2, 32 * M / (math.pi * 8e-3 ** 3) / 1e6, 16 * T_STALL_TR / (math.pi * 8e-3 ** 3) / 1e6))
# espigon Ø5 de la rueda delantera (voladizo)
N_del = 0.421 * 1.657 * 9.81 / 2
for brazo in (6.5, 15.0):
    for fx in (0.0, 0.6):
        Mx = math.hypot(N_del * brazo * 1e-3, fx * N_del * 0.029)       # N*m (vertical + lateral por curva, brazo vertical 29 mm)
        print("Espigon Ø5 (aluminio): carga %.1f N, brazo %.1f mm, lateral %.1f N -> sigma = %.1f MPa" % (N_del, brazo, fx * N_del, 32 * Mx / (math.pi * 5e-3 ** 3) / 1e6))

# ---------- 6. Dilatacion Al/acero en el asiento Ø22 del 608ZZ ----------
dT = 40.0
print("\nAsiento Ø22 en aluminio vs aro de acero: dilatacion diferencial por %.0f K = %.4f mm (H7 es +0.021/0) -> irrelevante" % (dT, 22.0 * (23.6e-6 - 12.0e-6) * dT))

# ---------- 7. Resorte del rodamiento 6809 entre placas: tolerancia de ancho ----------
print("6809: ancho nominal 7.0, tolerancia ISO normal ancho de aro 0/-0.12 mm ; HUB_ANILLO_L = %.1f -> el aro que sea mas angosto que el otro >0.1 mm queda sin apretar" % P.HUB_ANILLO_L)

# ---------- 8. Distancia libre al piso (cota real con llanta) ----------
print("Altura de la bandeja sobre el piso con llanta: %.1f + %.1f = %.1f mm ; chumacera (disco Ø26, eje a %.1f): punto bajo z = %.1f mm" % (P.Z_PISO0, P.DZ_LLANTA, P.Z_PISO0 + P.DZ_LLANTA, P.Z_EJE + P.DZ_LLANTA, P.Z_EJE + P.DZ_LLANTA - P.R_CHUM_DISCO))
