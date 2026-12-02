# -*- coding: utf-8 -*-
# Vinculos de movimiento (motion links) y pruebas cinematicas sobre las articulaciones ya creadas por
# articulaciones.py (el ensamble sigue abierto en Fusion). Mide la POSICION REAL de las piezas (matriz de cada
# ocurrencia) ademas de los valores de las articulaciones. Escribe reporte_vinculos.txt.
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import adsk.core, adsk.fusion

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "piezas")
MM = 0.1


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    log = []
    try:
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent

        def intentar(nombre, fn):
            try:
                r = fn()
                log.append("OK    " + nombre)
                return r
            except Exception:
                log.append("FALLO " + nombre + ": " + traceback.format_exc().strip().splitlines()[-1])
                return None

        js = {}
        for j in root.asBuiltJoints:
            js[j.name] = j
        log.append("Articulaciones: " + ", ".join(sorted(js.keys())))
        for n, j in sorted(js.items()):
            try:
                log.append("   %s: bloqueada=%s suprimida=%s tipo=%s" % (n, j.isLocked, j.isSuppressed, j.jointMotion.jointType))
            except Exception:
                log.append("   %s: (no se pudo leer el estado)" % n)
        log.append("Vinculos de movimiento existentes: %d" % root.motionLinks.count)

        def occ_de(nombre_comp, signo=None):
            for o in root.allOccurrences:
                if o.component.name == nombre_comp:
                    if signo is None or (o.transform2.translation.x >= 0) == (signo > 0):
                        return o
            return None

        rack = occ_de("D_Cremallera")
        bielas = {"Der": occ_de("F_Biela_Der"), "Izq": occ_de("F_Biela_Izq")}
        eje = occ_de("M_Eje_Trasero")
        k_eje = occ_de("K_Engrane_Eje")
        pinon = occ_de("E_Pinon")

        def angulo_z(o):
            """Giro (grados) de la ocurrencia alrededor de Z, leido de su matriz."""
            m = o.transform2
            return math.degrees(math.atan2(m.getCell(1, 0), m.getCell(0, 0)))

        def angulo_x(o):
            """Giro (grados) de la ocurrencia alrededor de X, leido de su matriz."""
            m = o.transform2
            return math.degrees(math.atan2(m.getCell(2, 1), m.getCell(1, 1)))

        def pose():
            p = []
            if rack:
                p.append("cremallera x=%.3f mm" % (rack.transform2.translation.x / MM))
            for n in ("Der", "Izq"):
                if bielas[n]:
                    p.append("biela %s %.2f gr" % (n, angulo_z(bielas[n])))
            return "; ".join(p)

        j_pinon = js.get("giro del piñon de direccion")
        j_rack = js.get("deslizamiento de la cremallera")
        j_trac = js.get("giro del piñon de traccion")
        j_eje = js.get("giro del eje trasero")
        log.append("Pose inicial: " + pose())

        # ---- vinculos de movimiento (la API pide ValueInput) ----
        VI = adsk.core.ValueInput

        def vincular(nombre, ja, jb, va, vb, invertir):
            def f():
                inp = root.motionLinks.createInput(ja, jb)
                inp.valueOne = VI.createByReal(va)
                inp.valueTwo = VI.createByReal(vb)
                inp.isReversed = invertir
                return root.motionLinks.add(inp)
            return intentar("vinculo " + nombre, f)

        if j_pinon and j_rack:
            vincular("piñon de direccion <-> cremallera (1 rad = 1.05 cm)", j_pinon, j_rack, 1.0, 1.05, False)
        if j_trac and j_eje:
            vincular("piñon de traccion <-> eje trasero (1:1, sentidos opuestos)", j_trac, j_eje, 1.0, 1.0, True)
        log.append("Vinculos de movimiento ahora: %d" % root.motionLinks.count)

        # ---- pruebas ----
        def mover(nombre, joint, tipo, valor):
            def f():
                if tipo == "rot":
                    joint.jointMotion.rotationValue = valor
                    leido = joint.jointMotion.rotationValue
                else:
                    joint.jointMotion.slideValue = valor
                    leido = joint.jointMotion.slideValue
                return leido
            return intentar(nombre, f)

        if j_rack:
            leido = mover("desplazar la cremallera 7.5 mm", j_rack, "slide", 0.75)
            log.append("   valor leido: %s | %s" % (leido, pose()))
            log.append("   (Ackermann esperado: biela Der -19.90 / Izq +15.50 grados respecto de la inicial)")
            mover("regresar la cremallera a 0", j_rack, "slide", 0.0)
            log.append("   %s" % pose())
        if j_pinon:
            leido = mover("girar el piñon de direccion 0.5 rad", j_pinon, "rot", 0.5)
            log.append("   valor leido: %s | %s | piñon %.2f gr (X)" % (leido, pose(), angulo_x(pinon) if pinon else 0))
            mover("regresar el piñon de direccion a 0", j_pinon, "rot", 0.0)
        if j_trac and j_eje:
            leido = mover("girar el piñon de traccion 90 grados", j_trac, "rot", math.pi / 2.0)
            log.append("   eje trasero %.2f gr, engrane del eje %.2f gr" %
                       (angulo_x(eje) if eje else 0, angulo_x(k_eje) if k_eje else 0))
            mover("regresar el piñon de traccion a 0", j_trac, "rot", 0.0)

        texto = "Vinculos y pruebas\n" + "\n".join(log)
        with open(os.path.join(CARPETA, "reporte_vinculos.txt"), "w", encoding="utf-8") as f:
            f.write(texto + "\n")
        ui.messageBox(texto[:3500])
    except Exception:
        texto = "Fallo en los vinculos:\n%s\n%s" % (traceback.format_exc(), "\n".join(log))
        try:
            with open(os.path.join(CARPETA, "reporte_vinculos.txt"), "w", encoding="utf-8") as f:
                f.write(texto + "\n")
        except Exception:
            pass
        ui.messageBox(texto[:3500])
