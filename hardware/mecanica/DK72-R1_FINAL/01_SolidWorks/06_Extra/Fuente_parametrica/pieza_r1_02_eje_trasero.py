# -*- coding: utf-8 -*-
"""pieza_r1_02_eje_trasero.py - Genera los STEP del grupo 02 del DK72-R1 (CadQuery) en la carpeta step/.
Uso:  python pieza_r1_02_eje_trasero.py
Las piezas se definen en r1_piezas.py (grupo02); aqui solo se construyen y se exportan."""
import r1_piezas as RP
import cq_comun as C

if __name__ == "__main__":
    ok = C.generar_grupo(RP.grupo02())
    print("GRUPO 02:", "OK" if ok else "REVISAR")
