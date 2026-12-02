# -*- coding: utf-8 -*-
"""pieza_r1_09_motores_ruedas_electronica.py - Genera los STEP del grupo 09 del DK72-R1 (CadQuery) en la carpeta step/.
Uso:  python pieza_r1_09_motores_ruedas_electronica.py
Las piezas se definen en r1_piezas.py (grupo09); aqui solo se construyen y se exportan."""
import r1_piezas as RP
import cq_comun as C

if __name__ == "__main__":
    ok = C.generar_grupo(RP.grupo09())
    print("GRUPO 09:", "OK" if ok else "REVISAR")
