# -*- coding: utf-8 -*-
"""
construir_todo_sw.py - SCRIPT MAESTRO del DK72-R1 en SolidWorks (pywin32).

QUE HACE (por bloques, en el orden de ORDEN_NOCHE.md):
    B1 tren trasero      : chumaceras + rodamientos, eje trasero, engranes 16T, placas y separadores
    B2 direccion         : cremallera, piñon, bielas, pivotes, semiejes, manguetas, placas de direccion
    B3 estructura        : bandeja base y deck de computo
    B4 componentes       : motores, ruedas, baterias, PCB, L298N, Tang Nano, HC-06, 2 VL53L0X, radar (servo + HC-SR04)
    B5 ensamble          : ensamble por posicionamiento, guarda DK72-R1_ensamble.SLDASM y exporta imagenes a imagenes_solidworks\
                           (isometrica, superior, lateral, frontal y la direccion a 0 / 35 / 40 grados)

NO SE DETIENE si una pieza falla: registra el error en log_construccion.txt y sigue con la siguiente. Al final escribe
resultado_construccion.json con el estado de cada pieza (OK / FALLO / SALTADA) y deja el resumen en pantalla.
Cada pieza se verifica por VOLUMEN contra SolidWorks (sb.verificar_volumen) antes de guardarse; si no coincide, NO se guarda como valida.

SEGURIDAD: se conecta SOLO a un SolidWorks que YA esta abierto (GetActiveObject). Nunca lo inicia ni toca procesos del sistema.
Si SolidWorks no esta abierto, el script termina con un mensaje (codigo 2) sin hacer nada.

USO:
    python construir_todo_sw.py                    # todo: B1..B5 con SolidWorks abierto
    python construir_todo_sw.py --seco             # SOLO Python: verifica volumenes, contornos y colocaciones (no necesita SolidWorks)
    python construir_todo_sw.py --bloques B1,B2    # solo esos bloques
    python construir_todo_sw.py --sin-ensamble     # salta B5
    python construir_todo_sw.py --solo-ensamble    # solo B5 (usa los .SLDPRT ya generados)
"""
import json
import os
import sys
import time
import traceback

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import r1_params as P
import r1_piezas as RP
import ensamble_r1 as AS

BLOQUES = [("B1", "Tren trasero (chumaceras, eje, engranes 16T, placas)", ["01", "02", "03", "04"]),
           ("B2", "Direccion (cremallera, piñon, bielas, manguetas, placas)", ["05", "06", "07"]),
           ("B3", "Estructura (bandeja base y deck de computo)", ["08"]),
           ("B4", "Componentes (motores, ruedas, baterias, electronica, sensores, radar)", ["09"])]

LOG = []
ARCHIVO_LOG = os.path.join(AQUI, "log_construccion.txt")


def log(msg):
    linea = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    print(linea)
    LOG.append(linea)
    with open(ARCHIVO_LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


def cerrar_documento_activo(sw):
    """Cierra el documento activo (pieza recien construida o fallida) para no acumular ventanas."""
    try:
        doc = sw.ActiveDoc
        if doc is not None:
            sw.CloseDoc(doc.GetTitle())
    except Exception:
        pass


def construir_pieza(sw, p, resultado):
    """Verifica en Python y construye en SolidWorks UNA pieza. Nunca lanza: registra y devuelve el estado."""
    import r1_lib
    v = p.verificar()
    estado = {"id": p.id, "cantidad": p.cantidad, "python_ok": bool(v["ok"]), "vol_formula_mm3": round(v["vol_formula"], 1),
              "vol_trama_mm3": round(v["vol_trama"], 1), "dif_python_pct": round(v["dif_pct"], 3), "solidworks": "SALTADA", "error": ""}
    if not v["ok"]:
        estado["error"] = "verificacion Python: " + "; ".join(v["contornos"] or ["dif volumen"])
        log("SALTADA %s (no pasa la verificacion en Python: %s)" % (p.id, estado["error"]))
        resultado.append(estado)
        return
    if sw is None:
        estado["solidworks"] = "SECO (no se construyo)"
        log("seco   %-30s formula %.1f | trama %.1f | dif %.3f %%" % (p.id, v["vol_formula"], v["vol_trama"], v["dif_pct"]))
        resultado.append(estado)
        return
    t0 = time.time()
    try:
        ok = r1_lib.construir_sw(p, sw=sw)
        estado["solidworks"] = "OK" if ok else "FALLO"
        if not ok:
            estado["error"] = "volumen de SolidWorks no coincide con la formula (o no se pudo guardar)"
    except (Exception, SystemExit) as e:        # sb.* llama sys.exit en errores: tambien se atrapa
        estado["solidworks"] = "FALLO"
        estado["error"] = "%s: %s" % (type(e).__name__, e)
        log("EXCEPCION en %s:\n%s" % (p.id, traceback.format_exc()))
    estado["segundos"] = round(time.time() - t0, 1)
    log("%-7s %-30s %.1f s %s" % (estado["solidworks"], p.id, estado["segundos"], estado["error"]))
    cerrar_documento_activo(sw)
    resultado.append(estado)


def exportar_imagenes(sw, ensamble, comps, carpeta):
    import sw_base as sb
    os.makedirs(carpeta, exist_ok=True)
    vistas = [("isometrica", 7), ("superior", 5), ("lateral", 4), ("frontal", 1)]
    hechas = []
    for nombre, idv in vistas:
        try:
            ensamble.ShowNamedView2("", idv)
            ensamble.ViewZoomtofit2()
            ruta = os.path.join(carpeta, "R1_%s.png" % nombre)
            if sb.capturar_imagen(ensamble, ruta):
                hechas.append(ruta)
        except Exception as e:
            log("ERROR exportando vista %s: %s" % (nombre, e))
    # direccion a 0 / 35 / 40 grados (vista superior)
    for ang in (0, 35, 40):
        try:
            AS.aplicar_angulo(sw, ensamble, comps, float(ang), log=log)
            ensamble.ShowNamedView2("", 5)
            ensamble.ViewZoomtofit2()
            ruta = os.path.join(carpeta, "R1_direccion_%d.png" % ang)
            if sb.capturar_imagen(ensamble, ruta):
                hechas.append(ruta)
        except Exception as e:
            log("ERROR exportando direccion a %d grados: %s" % (ang, e))
    try:
        AS.aplicar_angulo(sw, ensamble, comps, 0.0, log=log)
        ensamble.ShowNamedView2("", 7)
        ensamble.ViewZoomtofit2()
    except Exception:
        pass
    return hechas


def bloque_ensamble(sw, piezas_por_id):
    ruta_piezas = os.path.join(AQUI, "piezas")
    material = {p.id: p.material for p in piezas_por_id.values()}
    try:
        ensamble, comps, faltan = AS.construir_ensamble(sw, ruta_piezas, material_por_id=material, log=log)
    except (Exception, SystemExit) as e:
        log("EXCEPCION construyendo el ensamble:\n%s" % traceback.format_exc())
        return {"ensamble": "FALLO", "error": str(e)}
    if faltan:
        log("FALTAN .SLDPRT (se omitieron del ensamble): %s" % sorted(set(faltan)))
    destino = os.path.join(ruta_piezas, "DK72-R1_ensamble.SLDASM")
    try:
        ensamble.SaveAs3(destino, 0, 2)
        log("Ensamble guardado en %s" % destino)
    except Exception as e:
        log("No se pudo guardar el ensamble automaticamente (%s): guardalo con Ctrl+S" % e)
    imagenes = exportar_imagenes(sw, ensamble, comps, os.path.join(AQUI, "imagenes_solidworks"))
    return {"ensamble": "OK", "componentes": len(comps), "faltan": sorted(set(faltan)), "imagenes": imagenes}


def main(argv):
    seco = "--seco" in argv
    bloques_sel = None
    if "--bloques" in argv:
        bloques_sel = set(argv[argv.index("--bloques") + 1].split(","))
    solo_ensamble = "--solo-ensamble" in argv
    sin_ensamble = "--sin-ensamble" in argv
    open(ARCHIVO_LOG, "w", encoding="utf-8").close()
    log("=== construir_todo_sw.py %s ===" % ("(SECO: solo Python)" if seco else "(SolidWorks)"))
    log("Parametros de diseño: L=%.0f, via=%.0f, motor L reductor=%.1f mm, radar base, VL53 x=%.0f tilt=%.0f" % (P.L, P.VIA, P.MOT_L_REDUCTOR, P.VL53_X, P.VL53_TILT))
    sw = None
    if not seco:
        import r1_sw
        sw = r1_sw.conectar_sin_iniciar()          # termina con codigo 2 si SolidWorks no esta abierto
        log("Conectado a un SolidWorks ya abierto.")
    resultado = []
    piezas_por_id = {}
    for sigla, nombre, grupos in BLOQUES:
        piezas = []
        for g in grupos:
            piezas += dict(RP.GRUPOS)[g]()
        for p in piezas:
            piezas_por_id[p.id] = p
        if solo_ensamble or (bloques_sel and sigla not in bloques_sel):
            continue
        log("--- %s: %s (%d piezas) ---" % (sigla, nombre, len(piezas)))
        for p in piezas:
            construir_pieza(sw, p, resultado)
    resumen_ens = {"ensamble": "NO EJECUTADO"}
    if not seco and not sin_ensamble and (bloques_sel is None or "B5" in bloques_sel or solo_ensamble):
        log("--- B5: ensamble e imagenes ---")
        resumen_ens = bloque_ensamble(sw, piezas_por_id)
    elif seco:
        n = len(AS.colocaciones(0.0))
        for ang in (0, 35, 40):
            AS.colocaciones(float(ang))
        resumen_ens = {"ensamble": "SECO: %d colocaciones validas (det=+1) a 0, 35 y 40 grados" % n}
    ok = sum(1 for r in resultado if r["solidworks"] == "OK")
    fallos = [r["id"] for r in resultado if r["solidworks"] in ("FALLO",)]
    saltadas = [r["id"] for r in resultado if r["solidworks"] == "SALTADA"]
    seco_ok = sum(1 for r in resultado if r["python_ok"])
    log("=== RESUMEN: %d piezas | SolidWorks OK %d | FALLO %d %s | SALTADAS %d %s | Python OK %d ===" % (
        len(resultado), ok, len(fallos), fallos, len(saltadas), saltadas, seco_ok))
    with open(os.path.join(AQUI, "resultado_construccion.json"), "w", encoding="utf-8") as f:
        json.dump({"piezas": resultado, "ensamble": resumen_ens, "seco": seco}, f, indent=1, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
