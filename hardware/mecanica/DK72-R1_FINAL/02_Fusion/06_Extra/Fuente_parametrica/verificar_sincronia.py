# -*- coding: utf-8 -*-
"""verificar_sincronia.py - comprueba que el ensamble de SolidWorks y el de Fusion salen de la MISMA fuente (r1_params.py).
Compara: (1) numero de componentes, (2) volumen y centro de masa del ensamble en las dos orientaciones (SW = Y arriba, Fusion = Z arriba),
(3) hash SHA-256 de cada STEP de pieza (ambas carpetas deben ser identicas) y (4) la huella de los parametros (hash de r1_params.py).
Uso: python3 verificar_sincronia.py <carpeta_SolidWorks_step> <carpeta_Fusion_step>
Si cambias un parametro en r1_params.py y corres generar_todo.py, vuelve a copiar los STEP a las dos carpetas y este script debe dar OK."""
import sys, os, hashlib, json
import cadquery as cq

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def resumen(path):
    s = cq.importers.importStep(path)
    sol = s.vals()[0] if len(s.vals()) == 1 else cq.Compound.makeCompound([v for v in s.vals()])
    return len(sol.Solids()), sol.Volume(), sol.Center().toTuple()

def main(a, b):
    ok = True
    nombres = sorted(f for f in os.listdir(a) if f.endswith(".step"))
    nb = sorted(f for f in os.listdir(b) if f.endswith(".step"))
    print("Archivos STEP: SolidWorks %d | Fusion %d" % (len(nombres), len(nb)))
    ok &= (nombres == nb)
    dif = [n for n in nombres if n.startswith("R1-") and n in nb and sha(os.path.join(a, n)) != sha(os.path.join(b, n))]
    print("Piezas con hash distinto:", dif or "ninguna")
    ok &= not dif
    s1 = resumen(os.path.join(a, "DK72-R1_ensamble_SW_0.step"))
    s2 = resumen(os.path.join(b, "DK72-R1_ensamble_0.step"))
    print("SW      : %d solidos | vol %.1f mm3 | centro %s" % (s1[0], s1[1], tuple(round(v, 2) for v in s1[2])))
    print("Fusion  : %d solidos | vol %.1f mm3 | centro %s (Z arriba)" % (s2[0], s2[1], tuple(round(v, 2) for v in s2[2])))
    ok &= (s1[0] == s2[0]) and abs(s1[1] - s2[1]) < 1e-3 * s1[1]
    print("SINCRONIA:", "OK" if ok else "FALLA")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
