# -*- coding: utf-8 -*-
"""DK72-R1 - Ensamble MOVIL en Autodesk Fusion.
Importa el STEP final (mismos colores que SolidWorks), agrupa las piezas en cuerpos rigidos y crea las uniones y los enlaces
de movimiento: giras el PIÑON de la direccion y la CREMALLERA, las BIELAS y las MANGUETAS se mueven; giras el ENGRANE del motor de
traccion y el EJE TRASERO gira con el; el RADAR gira +-90. Todo se lee de fusion_spec.json (generado desde r1_params.py, la misma
fuente que el STEP de SolidWorks).  Registro en fusion_log.txt (junto a este script)."""
import adsk.core, adsk.fusion, traceback, json, os, math

AQUI = os.path.dirname(os.path.abspath(__file__))
LOG = []


def log(*a):
    LOG.append(" ".join(str(x) for x in a))
    try:
        open(os.path.join(AQUI, "fusion_log.txt"), "w", encoding="utf-8").write("\n".join(LOG))
    except Exception:
        pass


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        spec = json.load(open(os.path.join(AQUI, "fusion_spec.json"), encoding="utf-8"))
        yup = (app.preferences.generalPreferences.defaultModelingOrientation == adsk.core.DefaultModelingOrientations.YUpModelingOrientation)
        M = spec["M_SW"] if yup else [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
        step = "DK72-R1_ensamble_SW_0.step" if yup else "DK72-R1_ensamble_0.step"
        log("Orientacion Y arriba:", yup, "| STEP:", step)

        def mapear(v):          # mm del carro -> cm de Fusion
            return [sum(M[i][k] * v[k] for k in range(3)) / 10.0 for i in range(3)]

        # ---------- 1. importar ----------
        opts = app.importManager.createSTEPImportOptions(os.path.join(AQUI, step))
        doc = app.importManager.importToNewDocument(opts)
        design = doc.products.itemByProductType("DesignProductType")
        design = adsk.fusion.Design.cast(design)
        # Los puntos de construccion (para las uniones) exigen diseno PARAMETRICO; el STEP importado llega en modo directo.
        try:
            design.designType = adsk.fusion.DesignTypes.ParametricDesignType
            log("designType -> Parametrico, valor actual:", design.designType)
        except Exception as e_dt:
            log("designType no cambiado:", e_dt)
        root = design.rootComponent
        # Asegura el entorno DISENO (Solid) y el componente raiz activo: sin esto Fusion responde "Environment is not supported"
        try:
            ui = app.userInterface
            log("Workspace activo:", ui.activeWorkspace.id)
            if ui.activeWorkspace.id != "FusionSolidEnvironment":
                ui.workspaces.itemById("FusionSolidEnvironment").activate()
                log("Workspace -> FusionSolidEnvironment")
            design.activateRootComponent()
            log("Edit object:", design.activeEditObject.name if design.activeEditObject else None)
        except Exception as e_ws:
            log("Workspace/raiz:", e_ws)
        occs = list(root.allOccurrences)
        log("Ocurrencias importadas:", len(occs))

        # ---------- 2. casar cada instancia del CAD con su ocurrencia ----------
        # Fusion nombra TODAS las copias de una misma pieza con el nombre de la primera instancia (nombre:1, nombre:2, ...),
        # asi que se casa por (pieza, posicion): componente = nombre de la primera instancia de ese pid, y la ocurrencia mas cercana.
        inst = spec["instancias"]
        primera = {}
        for n, d in inst.items():
            primera.setdefault(d["pid"], n)
        usado = set()
        mapa = {}
        for n, d in inst.items():
            p = mapear(d["pos"])
            mejor, md = None, 1e9
            for c in occs:
                if id(c) in usado or c.component.name != primera[d["pid"]]:
                    continue
                t = c.transform.translation
                dist = math.sqrt((t.x - p[0]) ** 2 + (t.y - p[1]) ** 2 + (t.z - p[2]) ** 2)
                if dist < md:
                    mejor, md = c, dist
            if mejor is not None and md < 0.02:
                usado.add(id(mejor))
                mapa[n] = mejor
        # Pasada de rescate: lo que no casó por posición se asigna a la ocurrencia libre más cercana de la MISMA pieza (se informa la distancia).
        for n, d in inst.items():
            if n in mapa:
                continue
            p = mapear(d["pos"])
            mejor, md = None, 1e9
            for c in occs:
                if id(c) in usado or c.component.name != primera[d["pid"]]:
                    continue
                t = c.transform.translation
                dist = math.sqrt((t.x - p[0]) ** 2 + (t.y - p[1]) ** 2 + (t.z - p[2]) ** 2)
                if dist < md:
                    mejor, md = c, dist
            if mejor is not None:
                usado.add(id(mejor))
                mapa[n] = mejor
                log("Rescate:", n, "->", mejor.name, "distancia %.2f mm" % (md * 10))
        log("Instancias casadas:", len(mapa), "de", len(inst))
        faltan = [n for n in inst if n not in mapa]
        log("Sin casar:", faltan[:40])

        # Fusion deja FIJA (grounded) la primera pieza del STEP importado (eje_trasero): se libera para que el eje trasero pueda girar;
        # luego solo el chasis queda fijo.
        for oc in occs:
            try:
                if oc.isGroundToParent:
                    oc.isGroundToParent = False
                    log("Liberada pieza 'fija al padre' por defecto:", oc.name)
                if oc.isGrounded:
                    oc.isGrounded = False
                    log("Liberada pieza fija por defecto:", oc.name)
            except Exception as e_g:
                log("No se pudo liberar", oc.name, e_g)

        # ---------- 3. cuerpos rigidos ----------
        grupos = spec["grupos"]
        rep = {}
        for g, nombres in grupos.items():
            ocs = [mapa[n] for n in nombres if n in mapa]
            if not ocs:
                continue
            rep[g] = ocs[0]
            if len(ocs) >= 2:
                col = adsk.core.ObjectCollection.create()
                for o in ocs:
                    col.add(o)
                try:
                    rg = root.rigidGroups.add(col, False)
                    rg.name = "RG_" + g
                except Exception as e:
                    log("Rigid group fallo", g, e)
        # el chasis queda fijo (grounded)
        base = None
        for n in grupos["chasis"]:
            if n in mapa and ("placa_dir_inf" in n or "bandeja" in n):
                base = mapa[n]
                break
        base = base or rep["chasis"]
        base.isGrounded = True
        rep["chasis"] = base

        # ---------- 4. uniones (as-built: respetan la posicion actual) ----------
        direcciones = {(1, 0, 0): "X", (0, 1, 0): "Y", (0, 0, 1): "Z"}
        D = {"X": adsk.fusion.JointDirections.XAxisJointDirection, "Y": adsk.fusion.JointDirections.YAxisJointDirection,
             "Z": adsk.fusion.JointDirections.ZAxisJointDirection}
        juntas = {}
        for j in spec["juntas"]:
            try:
                a, b = rep[j["a"]], rep[j["b"]]
                o = mapear(j["origen"])
                # eje del carro -> eje de Fusion
                e = [sum(M[i][k] * j["eje"][k] for k in range(3)) for i in range(3)]
                idx = max(range(3), key=lambda i: abs(e[i]))
                signo = 1 if e[idx] > 0 else -1
                dirn = D["XYZ"[idx]]
                # Este entorno de Fusion NO admite geometria de construccion ("Environment is not supported"), asi que el origen
                # de cada union se toma de geometria REAL del modelo:
                #  - giro: arista CIRCULAR (agujero, eje, buje) cuyo centro este lo mas cerca posible del eje de giro y cuya normal
                #    sea paralela a el -> JointGeometry.createByCurve (origen = centro, eje Z = normal del circulo)
                #  - desliza: la direccion la fija el eje global X/Y/Z; la posicion no importa -> un vertice cualquiera de la pieza
                geo = None
                usar_z = False
                cands = []
                for gname in (j["b"], j["a"]):
                    for nm in grupos[gname]:
                        if nm in mapa and gname != "chasis":
                            cands.append(mapa[nm])
                if j["tipo"] == "giro":
                    mejor_e, mejor_d = None, 1e9
                    for oc in cands:
                        for body in oc.bRepBodies:
                            for ed in body.edges:
                                g = ed.geometry
                                c3 = adsk.core.Circle3D.cast(g) or adsk.core.Arc3D.cast(g)
                                if c3 is None:
                                    continue
                                nrm = c3.normal
                                par = abs(nrm.x * e[0] + nrm.y * e[1] + nrm.z * e[2])
                                if par < 0.99:
                                    continue
                                c = c3.center
                                # distancia del centro a la recta del eje que pasa por o
                                v = (c.x - o[0], c.y - o[1], c.z - o[2])
                                dot = v[0] * e[0] + v[1] * e[1] + v[2] * e[2]
                                perp = math.sqrt(max(0.0, v[0] ** 2 + v[1] ** 2 + v[2] ** 2 - dot * dot))
                                d = perp + 0.001 * abs(dot)
                                if d < mejor_d:
                                    mejor_e, mejor_d = ed, d
                    if mejor_e is None or mejor_d > 0.3:
                        raise RuntimeError("sin arista circular cerca del eje (mejor d=%.3f cm)" % mejor_d)
                    geo = adsk.fusion.JointGeometry.createByCurve(mejor_e, adsk.fusion.JointKeyPointTypes.CenterKeyPoint)
                    usar_z = True
                    log("  origen por arista circular, desviacion %.3f mm" % (mejor_d * 10))
                else:
                    vtx = None
                    for oc in cands:
                        for body in oc.bRepBodies:
                            if body.vertices.count:
                                vtx = body.vertices.item(0)
                                break
                        if vtx:
                            break
                    geo = adsk.fusion.JointGeometry.createByPoint(vtx)
                inp = root.asBuiltJoints.createInput(a, b, geo)
                if usar_z:
                    dirn = D["Z"]
                if j["tipo"] == "giro":
                    inp.setAsRevoluteJointMotion(dirn)
                else:
                    inp.setAsSliderJointMotion(dirn)
                jt = root.asBuiltJoints.add(inp)
                jt.name = j["nombre"]
                jm = jt.jointMotion
                if "limite_deg" in j:
                    lo, hi = j["limite_deg"]
                    jm.rotationLimits.isMinimumValueEnabled = True
                    jm.rotationLimits.isMaximumValueEnabled = True
                    jm.rotationLimits.minimumValue = math.radians(lo)
                    jm.rotationLimits.maximumValue = math.radians(hi)
                if "limite_mm" in j:
                    lo, hi = j["limite_mm"]
                    if signo < 0:
                        lo, hi = -hi, -lo
                    jm.slideLimits.isMinimumValueEnabled = True
                    jm.slideLimits.isMaximumValueEnabled = True
                    jm.slideLimits.minimumValue = lo / 10.0
                    jm.slideLimits.maximumValue = hi / 10.0
                juntas[j["nombre"]] = jt
                log("Union OK:", j["nombre"], "eje", "XYZ"[idx], "signo", signo)
            except Exception:
                log("Union FALLO:", j["nombre"], traceback.format_exc())

        # ---------- 5. enlaces de movimiento ----------
        # comprobacion previa: el eje trasero debe girar solo, antes de enlazarlo
        try:
            m_ = juntas["J_eje_trasero"].jointMotion
            for gr in (10, 30, 90, 0):
                m_.rotationValue = math.radians(gr)
                log("PRE-ENLACE eje trasero pedido %d deg -> leido %.2f deg" % (gr, math.degrees(m_.rotationValue)))
        except Exception:
            log("PRE-ENLACE fallo", traceback.format_exc())
        for en in spec["enlaces"]:
            try:
                j1, j2 = juntas[en["j1"]], juntas[en["j2"]]
                if en["tipo"] == "giro_desliza":
                    mi = root.motionLinks.createInput(j1, j2)
                    mi.valueOne = adsk.core.ValueInput.createByString("360 deg")
                    mi.valueTwo = adsk.core.ValueInput.createByString("%.4f mm" % en["mm_por_vuelta"])
                    mi.isReversed = True
                    ml = root.motionLinks.add(mi)
                    ml.name = en["nombre"]
                    log("Enlace OK:", en["nombre"])
                else:
                    # giro-giro: se prueban variantes de signo hasta que el segundo eje REALMENTE responda (engranes externos: sentido opuesto)
                    ok = False
                    for v2, rev in (("%.4f deg" % (360.0 * en["relacion"]), True), ("%.4f deg" % (360.0 * en["relacion"]), False),
                                    ("%.4f deg" % (-360.0 * en["relacion"]), False)):
                        mi = root.motionLinks.createInput(j1, j2)
                        mi.valueOne = adsk.core.ValueInput.createByString("360 deg")
                        mi.valueTwo = adsk.core.ValueInput.createByString(v2)
                        mi.isReversed = rev
                        ml = root.motionLinks.add(mi)
                        ml.name = en["nombre"]
                        j1.jointMotion.rotationValue = math.radians(90)
                        lec = math.degrees(j2.jointMotion.rotationValue)
                        j1.jointMotion.rotationValue = 0.0
                        log("  variante enlace", en["nombre"], v2, "invertido" if rev else "directo", "-> 90 deg da", round(lec, 2))
                        if abs(abs(lec) - 90.0) < 0.5:
                            ok = True
                            log("Enlace OK:", en["nombre"], "(%s, %s) lectura %.2f deg" % (v2, "invertido" if rev else "directo", lec))
                            break
                        ml.deleteMe()
                    if not ok:
                        log("Enlace FALLO: ninguna variante respondio", en["nombre"])
            except Exception:
                log("Enlace FALLO:", en["nombre"], traceback.format_exc())

        # ---------- 6. prueba de movimiento ----------
        # (a) direccion: el piñon gira y la cremallera, bielas y manguetas deben seguirlo (recorrido valido de la cremallera: +-8.1 mm
        #     = +-58 grados de piñon; mas alla Fusion no aplica el valor porque se sale del limite).
        # Referencia del CAD (r1_params._resolver): cremallera 6.283 mm -> rueda interior 26.94 / exterior 20.69 grados.
        try:
            jp = juntas["J_pinon_direccion"].jointMotion
            jc = juntas["J_cremallera"].jointMotion
            jd = juntas["J_pivote_der"].jointMotion
            ji = juntas["J_pivote_izq"].jointMotion
            for gr in (0, 20, 45, 58, 0, -45, -58, 0):
                jp.rotationValue = math.radians(gr)
                log("PRUEBA piñon %d deg -> cremallera %.3f mm | mangueta der %.2f deg | mangueta izq %.2f deg" %
                    (gr, jc.slideValue * 10.0, math.degrees(jd.rotationValue), math.degrees(ji.rotationValue)))
        except Exception:
            log("PRUEBA direccion FALLO", traceback.format_exc())
        # (b) traccion: el engrane del motor gira 90 grados y el eje trasero debe girar -90 (1:1 invertido, engranes externos 16T/16T)
        try:
            jm1 = juntas["J_engrane_motor"].jointMotion
            jm2 = juntas["J_eje_trasero"].jointMotion
            log("Enlaces de movimiento en el diseno:", root.motionLinks.count)
            for gr in (0, 90, 180, 0):
                jm1.rotationValue = math.radians(gr)
                log("PRUEBA engrane motor pedido %d deg, leido %.2f deg -> eje trasero %.2f deg" %
                    (gr, math.degrees(jm1.rotationValue), math.degrees(jm2.rotationValue)))
            # sentido inverso: gira el eje trasero y mira el engrane del motor
            for gr in (60, 0):
                jm2.rotationValue = math.radians(gr)
                log("PRUEBA eje trasero pedido %d deg, leido %.2f deg -> engrane motor %.2f deg" %
                    (gr, math.degrees(jm2.rotationValue), math.degrees(jm1.rotationValue)))
        except Exception:
            log("PRUEBA traccion FALLO", traceback.format_exc())
        # (c) radar +-90
        try:
            jr = juntas["J_radar"].jointMotion
            for gr in (90, -90, 0):
                jr.rotationValue = math.radians(gr)
                log("PRUEBA radar %d deg -> lectura %.2f deg" % (gr, math.degrees(jr.rotationValue)))
        except Exception:
            log("PRUEBA radar FALLO", traceback.format_exc())

        try:
            vp = app.activeViewport
            try:
                root.isJointsFolderLightBulbOn = False   # oculta los simbolos de las uniones en la captura (se pueden volver a mostrar en "Relaciones")
            except Exception:
                pass
            vp.goHome()
            vp.fit()
            vp.saveAsImageFile(os.path.join(AQUI, "fusion_vista_iso.png"), 1920, 1080)
        except Exception:
            log("Vista fallo", traceback.format_exc())
        try:
            eo = design.exportManager.createFusionArchiveExportOptions(os.path.join(AQUI, "DK72-R1_ensamble_movil.f3d"))
            design.exportManager.execute(eo)
            log("F3D exportado")
        except Exception:
            log("F3D fallo", traceback.format_exc())
        log("FIN")
        ui.messageBox("DK72-R1 movil listo.\nGira el pinon de direccion (Uniones > J_pinon_direccion) y la cremallera, bielas y manguetas se mueven.\nRevisa fusion_log.txt")
    except Exception:
        log("ERROR", traceback.format_exc())
        if ui:
            ui.messageBox("Fallo:\n" + traceback.format_exc())
