# -*- coding: utf-8 -*-
"""pieza_r1_08_bandeja_y_deck.py - Genera los STEP del grupo 08 del DK72-R1 (CadQuery) en la carpeta step/.
Uso:  python pieza_r1_08_bandeja_y_deck.py
Las piezas se definen en r1_piezas.py (grupo08); aqui solo se construyen y se exportan."""
import r1_piezas as RP
import cq_comun as C

if __name__ == "__main__":
    ok = C.generar_grupo(RP.grupo08())
    print("GRUPO 08:", "OK" if ok else "REVISAR")
