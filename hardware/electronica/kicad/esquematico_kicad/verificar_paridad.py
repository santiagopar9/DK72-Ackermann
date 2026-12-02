# -*- coding: utf-8 -*-
"""Compara la netlist del esquematico con netlist_carrito.json (la de la PCB).
Uso: python verificar_paridad.py <netlist_carrito.json> <sch.net>"""
import json, re, sys
j = json.load(open(sys.argv[1], encoding="utf-8"))
pcb = {n: set(p) for n, p in j["nets"].items()}
txt = open(sys.argv[2], encoding="utf-8").read()
sch = {}
for m in re.finditer(r'\(net\s+\(code\s+"?\d+"?\)\s+\(name\s+"([^"]*)"\)(.*?)(?=\n\s*\(net\s+\(code|\Z)', txt, re.S):
    nombre = m.group(1).lstrip("/")
    if nombre.startswith("unconnected-"):
        continue
    nodos = set(f"{a}.{b}" for a, b in re.findall(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', m.group(2)))
    if nodos:
        sch.setdefault(nombre, set()).update(nodos)
ok = True
print(f"redes con conexion: esquematico={len(sch)}  PCB={len(pcb)}")
for n in sorted(set(pcb) | set(sch)):
    if pcb.get(n) != sch.get(n):
        ok = False
        print("DIFERENCIA en", n, "\n   PCB:", sorted(pcb.get(n) or []), "\n   SCH:", sorted(sch.get(n) or []))
refs_sch = set(re.findall(r'\(comp\s+\(ref\s+"([^"]+)"\)', txt))
refs_pcb = {c["ref"] for c in j["components"]}
fp = dict(re.findall(r'\(comp\s+\(ref\s+"([^"]+)"\).*?\(footprint\s+"([^"]*)"\)', txt, re.S))
mal_fp = [(c["ref"], c["footprint"], fp.get(c["ref"])) for c in j["components"] if fp.get(c["ref"]) != c["footprint"]]
print(f"componentes: sch={len(refs_sch)} pcb={len(refs_pcb)} faltan={sorted(refs_pcb - refs_sch)} sobran={sorted(refs_sch - refs_pcb)}")
print("footprints distintos:", mal_fp)
total = sum(len(v) for v in pcb.values())
print(f"pads conectados verificados: {total}")
print("PARIDAD COMPLETA: esquematico == PCB" if ok and not mal_fp and refs_sch == refs_pcb else "HAY DIFERENCIAS")
