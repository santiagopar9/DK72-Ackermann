# -*- coding: utf-8 -*-
"""
r1_sw.py - Extensiones sobre sw_base.py (copia de la libreria ya verificada de Renata_Entrega, con la correccion AddToDB).

Diferencias respecto a sw_base.py, TODAS pensadas para no arrancar ni tocar procesos:
    * conectar_sin_iniciar(): usa GetActiveObject -> SOLO se conecta a un SolidWorks que YA esta abierto.
      (sw_base.conectar() usa Dispatch, que ARRANCARIA SolidWorks si no estuviera abierto; aqui no se usa.)
    * extruir(..., invertir=True): extrusion hacia -Z (para engranes con cuello, que crecen a ambos lados del plano).
      Despues de extruir se compara la caja de la pieza con la esperada; si el sentido salio al reves, se deshace y se repite.
    * nuevo_ensamble(): crea un ensamble con la plantilla por defecto.
"""
import sys
import pywintypes
import win32com.client
import sw_base as sb


def conectar_sin_iniciar():
    try:
        sw = win32com.client.GetActiveObject("SldWorks.Application")
    except pywintypes.com_error:
        print("SolidWorks NO esta abierto. Abrelo (pantalla de inicio) y vuelve a correr este script.")
        print("Este script nunca inicia SolidWorks por su cuenta.")
        sys.exit(2)
    sw.Visible = True
    return sw


def caja_pieza_mm(modelo):
    """Caja de la pieza activa en mm (xmin, ymin, zmin, xmax, ymax, zmax) o None si la API no la entrega."""
    try:
        c = modelo.GetPartBox(True)
        if c is None:
            return None
        return tuple(v * 1000.0 for v in c)
    except Exception:
        return None


def _argumentos_extrusion(prof_mm, invertir):
    return [
        True, False, bool(invertir),       # Sd, Flip, Dir (Dir=True invierte el sentido de la extrusion)
        0, 0,                               # T1, T2 (ciega)
        sb.mm(prof_mm), 0.0,                # D1, D2
        False, False, False, False,         # Dchk1, Dchk2, Ddir1, Ddir2
        0.0, 0.0,                           # Dang1, Dang2
        False, False,                       # OffsetReverse1, OffsetReverse2
        False, False,                       # TranslateSurface1, TranslateSurface2
        True, True, True,                   # Merge y banderas de seleccion
        0, 0.0, False                       # T0, StartOffset, FlipStartOffset
    ]


def extruir(modelo, prof_mm, invertir=False, z_esperado=None):
    """Extruye el ultimo boceto. z_esperado=(zmin, zmax) de ESTA capa para comprobar el sentido (opcional)."""
    for sentido in ([invertir, not invertir] if z_esperado else [invertir]):
        base = _argumentos_extrusion(prof_mm, sentido)
        resultado = None
        for cantidad in (23, 22, 24, 21):
            args = base[:cantidad]
            while len(args) < cantidad:
                args.append(False)
            modelo.ClearSelection2(True)
            modelo.FeatureByPositionReverse(0).Select2(False, 0)
            try:
                resultado = modelo.FeatureManager.FeatureExtrusion2(*args)
            except pywintypes.com_error as error:
                print("  extrusion con %d argumentos: error COM %s" % (cantidad, error.args[0]))
                continue
            if resultado is not None:
                print("  extrusion con %d argumentos: funciono (invertir=%s)" % (cantidad, sentido))
                break
        if resultado is None:
            print("La extrusion fallo con todas las cantidades de argumentos.")
            sys.exit(1)
        if not z_esperado:
            return resultado
        caja = caja_pieza_mm(modelo)
        if caja is None:
            print("  (aviso) no se pudo leer la caja de la pieza: el sentido de la extrusion queda SIN comprobar.")
            return resultado
        zmin, zmax = caja[2], caja[5]
        lo, hi = z_esperado
        # la caja es de TODA la pieza (capas previas incluidas): basta con que contenga la capa nueva
        if zmin <= lo + 0.05 and zmax >= hi - 0.05:
            return resultado
        print("  sentido de extrusion al reves (caja z %.2f..%.2f, se esperaba cubrir %.2f..%.2f): se deshace y se repite." % (zmin, zmax, lo, hi))
        modelo.EditUndo2(1)
    print("No se logro el sentido de extrusion esperado.")
    sys.exit(1)


def nuevo_ensamble(sw):
    """Ensamble nuevo con la plantilla por defecto (9 = swDefaultTemplateAssembly)."""
    plantilla = sw.GetUserPreferenceStringValue(9)
    if not plantilla:
        print("No hay plantilla de ensamble por defecto configurada.")
        sys.exit(1)
    sw.NewDocument(plantilla, 0, 0.0, 0.0)
    return sw.ActiveDoc
