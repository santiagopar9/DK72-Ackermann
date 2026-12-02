# -*- coding: utf-8 -*-
# Articulaciones (joints) y vinculos de movimiento (motion links) del carro Ackermann, sobre el ensamble YA armado
# y abierto en Fusion (ensamble_completo). Medidas en mm. No usa puntos de construccion (este tipo de diseno no los
# permite): usa puntos y lineas de un boceto en Z = 27 como geometria de las articulaciones.
#   1. giro del piñon de direccion (revoluta, eje Y)          <-> deslizamiento de la cremallera (eje X)   [vinculo]
#   2. giro de cada biela alrededor de su pivote (revoluta, eje Z), unida a la cremallera por pasador-ranura
#      (el brazo inclinado = Ackermann)
#   3. giro de cada llanta delantera sobre su eje M4 (revoluta, eje X)
#   4. giro del piñon de traccion (revoluta, eje X)           <-> giro del eje trasero (revoluta, eje X)    [vinculo 1:1]
# Escribe reporte_articulaciones.txt con lo que funciono y los angulos medidos.
import os, sys, math, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
import adsk.core, adsk.fusion
import carro_params as P
importlib.reload(P)
import fusion_huecos
importlib.reload(fusion_huecos)
from fusion_base import MM, _plano
from fusion_huecos import _a_boceto

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "piezas")
Z = P.Z_EJE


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

        # ---- buscar ocurrencias por el nombre de su componente ----
        por_nombre = {}
        for o in root.allOccurrences:
            por_nombre.setdefault(o.component.name, []).append(o)

        def una(nombre):
            return por_nombre[nombre][0]

        def lado(nombre, signo):
            """Ocurrencia del componente 'nombre' cuyo X de traslacion tiene el signo dado (para componentes con 2 usos)."""
            for o in por_nombre[nombre]:
                if (o.transform2.translation.x >= 0) == (signo > 0):
                    return o
            return por_nombre[nombre][0]

        chasis = una("A_Chasis_rev3")
        e_pinon = una("E_Pinon")
        motor_dir = una("Motor_Direccion_JGA25")
        rack = una("D_Cremallera")
        k_motor, k_eje = una("K_Engrane_Motor"), una("K_Engrane_Eje")
        motor_trac = una("Motor_Traccion_JGA25")
        eje = una("M_Eje_Trasero")
        biela = {"Der": una("F_Biela_Der"), "Izq": una("F_Biela_Izq")}
        mangueta = {"Der": una("G_Mangueta_Der"), "Izq": una("G_Mangueta_Izq")}
        llanta = {"Der": lado("H_Llanta_Delantera", 1), "Izq": lado("H_Llanta_Delantera", -1)}
        log.append("Ocurrencias encontradas: %d" % root.allOccurrences.count)

        # ---- boceto de referencia en Z = 27 con los puntos y las lineas de las articulaciones ----
        sk = root.sketches.add(_plano(root, Z))
        sk.name = "Referencias de articulaciones"

        def punto(x, y):
            return sk.sketchPoints.add(_a_boceto(sk, x, y, Z))

        JD = adsk.fusion.JointDirections

        def junta(nombre, occ1, occ2, pt, tipo, direccion=None, linea=None):
            def f():
                geo = adsk.fusion.JointGeometry.createByPoint(pt)
                inp = root.asBuiltJoints.createInput(occ1, occ2, geo)
                if tipo == "rev":
                    inp.setAsRevoluteJointMotion(direccion, None)
                elif tipo == "slider":
                    inp.setAsSliderJointMotion(direccion, None)
                elif tipo == "pinslot":
                    inp.setAsPinSlotJointMotion(JD.ZAxisJointDirection, JD.CustomJointDirection, None, linea)
                j = root.asBuiltJoints.add(inp)
                j.name = nombre
                return j
            return intentar("junta " + nombre, f)

        # ---- direccion ----
        j_pinon = junta("giro del piñon de direccion", e_pinon, motor_dir, punto(0, P.Y_PINON + 4.0), "rev", JD.YAxisJointDirection)
        j_rack = junta("deslizamiento de la cremallera", rack, chasis, punto(0, P.Y_PASADOR), "slider", JD.XAxisJointDirection)
        j_biela = {}
        j_ranura = {}
        for s, nom in ((1, "Der"), (-1, "Izq")):
            pv = punto(s * P.X_PIVOTE, P.Y_PIVOTE)
            pn = punto(s * P.X_PASADOR, P.Y_PASADOR)
            linea = sk.sketchCurves.sketchLines.addByTwoPoints(pv, pn)
            j_biela[nom] = junta("giro del pivote " + nom, biela[nom], chasis, pv, "rev", JD.ZAxisJointDirection)
            j_ranura[nom] = junta("pasador-ranura " + nom, biela[nom], rack, pn, "pinslot", linea=linea)
            junta("giro de la llanta delantera " + nom, llanta[nom], mangueta[nom],
                  punto(s * (P.X_LLANTA_INT + P.ANCHO_LLANTA / 2.0), P.Y_PIVOTE), "rev", JD.XAxisJointDirection)
        # ---- traccion ----
        j_trac = junta("giro del piñon de traccion", k_motor, motor_trac, punto(0, P.Y_MOTOR_TRAC), "rev", JD.XAxisJointDirection)
        j_eje = junta("giro del eje trasero", eje, chasis, punto(0, P.Y_TRAS), "rev", JD.XAxisJointDirection)

        def vincular(nombre, ja, jb, va, vb, invertir):
            def f():
                inp = root.motionLinks.createInput(ja, jb)
                inp.valueOne = va
                inp.valueTwo = vb
                inp.isReversed = invertir
                return root.motionLinks.add(inp)
            return intentar("vinculo de movimiento " + nombre, f)

        if j_pinon and j_rack:
            vincular("piñon de direccion <-> cremallera (10.5 mm por radian)", j_pinon, j_rack, 1.0, 1.05, False)
        if j_trac and j_eje:
            vincular("piñon de traccion <-> eje trasero (1:1, sentidos opuestos)", j_trac, j_eje, 1.0, 1.0, True)

        # ---- pruebas cinematicas ----
        def prueba_direccion():
            j_pinon.jointMotion.rotationValue = 0.5
            lect = ["piñon 0.5 rad (28.6 grados)"]
            if j_rack:
                lect.append("cremallera %.3f mm" % (j_rack.jointMotion.slideValue / MM))
            for nom in ("Der", "Izq"):
                if j_biela.get(nom):
                    lect.append("rueda %s %.2f grados" % (nom, math.degrees(j_biela[nom].jointMotion.rotationValue)))
            j_pinon.jointMotion.rotationValue = 0.0
            return "; ".join(lect)
        if j_pinon:
            r = intentar("prueba: girar el piñon de direccion", prueba_direccion)
            if r:
                log.append("   " + r)

        def prueba_cremallera():
            j_rack.jointMotion.slideValue = 0.75      # 7.5 mm (cm internos)
            lect = []
            for nom in ("Der", "Izq"):
                if j_biela.get(nom):
                    lect.append("rueda %s %.2f grados" % (nom, math.degrees(j_biela[nom].jointMotion.rotationValue)))
            j_rack.jointMotion.slideValue = 0.0
            return "cremallera 7.5 mm: " + "; ".join(lect)
        if j_rack:
            r = intentar("prueba: desplazar la cremallera 7.5 mm", prueba_cremallera)
            if r:
                log.append("   " + r + "   (esperado Ackermann: 19.90 y 15.50 grados)")

        def prueba_traccion():
            j_trac.jointMotion.rotationValue = math.pi / 2.0
            lect = math.degrees(j_eje.jointMotion.rotationValue)
            j_trac.jointMotion.rotationValue = 0.0
            return "piñon de traccion 90 grados -> eje trasero %.2f grados" % lect
        if j_trac and j_eje:
            r = intentar("prueba: girar el piñon de traccion", prueba_traccion)
            if r:
                log.append("   " + r)

        texto = "Articulaciones del carro\n" + "\n".join(log)
        with open(os.path.join(CARPETA, "reporte_articulaciones.txt"), "w", encoding="utf-8") as f:
            f.write(texto + "\n")
        ui.messageBox(texto[:3500])
    except Exception:
        texto = "Fallo en las articulaciones:\n%s\n%s" % (traceback.format_exc(), "\n".join(log))
        try:
            with open(os.path.join(CARPETA, "reporte_articulaciones.txt"), "w", encoding="utf-8") as f:
                f.write(texto + "\n")
        except Exception:
            pass
        ui.messageBox(texto[:3500])
