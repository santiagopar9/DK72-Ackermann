# -*- coding: utf-8 -*-
"""pieza_r1_03_engranes_traccion.py - Genera los STEP del grupo 03 del DK72-R1 (CadQuery) en la carpeta step/.
Uso:  python pieza_r1_03_engranes_traccion.py
Las piezas se definen en r1_piezas.py (grupo03); aqui solo se construyen y se exportan."""
import r1_piezas as RP
import cq_comun as C

if __name__ == "__main__":
    ok = C.generar_grupo(RP.grupo03())
    print("GRUPO 03:", "OK" if ok else "REVISAR")
