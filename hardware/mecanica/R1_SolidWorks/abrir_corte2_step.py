# -*- coding: utf-8 -*-
"""
abrir_corte2_step.py - Intenta abrir en SolidWorks el ensamble STEP del Corte 2 (exportado desde Fusion) para mostrar "el carro del Corte 2"
en el mismo programa que el R1.

ESTADO: NO PROBADO (SolidWorks no estaba abierto cuando se escribio). Es una conveniencia: si falla, hacelo a mano:
    Archivo -> Abrir -> tipo de archivo "STEP AP203/214/242 (*.step)" -> carro_completo_chasis_partido.step -> Opciones: "Importar como ensamblaje".

SEGURIDAD: solo se conecta a un SolidWorks que YA esta abierto. Solo LEE el archivo STEP; no lo modifica ni lo mueve.
Uso:  python abrir_corte2_step.py
"""
import os
import sys
import win32com.client
import pywintypes

RUTA_STEP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Piezas_2do_corte",
                                          "carro_fusion", "final", "carro_completo_chasis_partido.step"))


def main():
    if not os.path.exists(RUTA_STEP):
        print("No existe el STEP:", RUTA_STEP)
        return 1
    try:
        sw = win32com.client.GetActiveObject("SldWorks.Application")
    except pywintypes.com_error:
        print("SolidWorks NO esta abierto. Abrilo y volve a correr este script (nunca lo inicio yo).")
        return 2
    sw.Visible = True
    # 1 = swDocPART, 2 = swDocASSEMBLY ; opciones 1 = swOpenDocOptions_Silent
    for tipo in (2, 1):
        try:
            err = win32com.client.VARIANT(16387, 0)   # VT_BYREF | VT_I4
            warn = win32com.client.VARIANT(16387, 0)
            doc = sw.OpenDoc6(RUTA_STEP, tipo, 1, "", err, warn)
            if doc is not None:
                print("Abierto como documento tipo %d." % tipo)
                doc.ViewZoomtofit2()
                return 0
        except Exception as e:
            print("OpenDoc6 con tipo %d fallo: %s" % (tipo, e))
    print("No se pudo abrir por API: usa Archivo -> Abrir manualmente (ver cabecera del script).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
