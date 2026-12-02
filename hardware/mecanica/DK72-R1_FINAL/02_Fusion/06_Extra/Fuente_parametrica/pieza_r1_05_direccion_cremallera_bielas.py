# -*- coding: utf-8 -*-
"""pieza_r1_05_direccion_cremallera_bielas.py - Genera los STEP del grupo 05 del DK72-R1 (CadQuery) en la carpeta step/.
Uso:  python pieza_r1_05_direccion_cremallera_bielas.py
Las piezas se definen en r1_piezas.py (grupo05); aqui solo se construyen y se exportan."""
import r1_piezas as RP
import cq_comun as C

if __name__ == "__main__":
    ok = C.generar_grupo(RP.grupo05())
    print("GRUPO 05:", "OK" if ok else "REVISAR")
