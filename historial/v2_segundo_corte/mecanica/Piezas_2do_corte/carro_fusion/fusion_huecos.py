# fusion_huecos.py - helpers para piezas con agujeros (contorno + agujeros en el MISMO boceto).
# Se elige el perfil con mas lazos (loops): es el que tiene el contorno exterior y todos los
# agujeros interiores. Si el componente ya tiene un cuerpo, la extrusion se une (Join) a el;
# si no, crea el cuerpo nuevo. Medidas en mm.
import adsk.core, adsk.fusion
from fusion_base import MM, _plano


def _solo(comp, inp):
    """Que el corte solo afecte al cuerpo de ESTE componente (si no, Fusion corta tambien tornillos y tuercas de otros
    componentes del ensamble que cruzan la herramienta: ya paso con las tuercas M3 y los tornillos M3x10)."""
    try:
        if comp.bRepBodies.count > 0:
            inp.participantBodies = [comp.bRepBodies.item(0)]
    except Exception:
        pass


def _extruir_con_agujeros(comp, sk, z0, z1):
    mejor = None
    for i in range(sk.profiles.count):
        p = sk.profiles.item(i)
        if mejor is None or p.profileLoops.count > mejor.profileLoops.count:
            mejor = p
    ext = comp.features.extrudeFeatures
    op = (adsk.fusion.FeatureOperations.JoinFeatureOperation if comp.bRepBodies.count > 0
          else adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    inp = ext.createInput(mejor, op)
    inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal((z1 - z0) * MM))
    return ext.add(inp)


def caja_agujeros(comp, x0, y0, x1, y1, z0, z1, agujeros=()):
    """Prisma rectangular con agujeros pasantes verticales: agujeros = [(cx, cy, diametro), ...]."""
    sk = comp.sketches.add(_plano(comp, z0))
    p = adsk.core.Point3D.create
    sk.sketchCurves.sketchLines.addTwoPointRectangle(p(x0 * MM, y0 * MM, 0), p(x1 * MM, y1 * MM, 0))
    for cx, cy, d in agujeros:
        sk.sketchCurves.sketchCircles.addByCenterRadius(p(cx * MM, cy * MM, 0), d / 2 * MM)
    return _extruir_con_agujeros(comp, sk, z0, z1)


def poligono_agujeros(comp, pts, z0, z1, agujeros=(), huecos_poligonales=()):
    """Prisma de contorno poligonal cerrado pts = [(x, y), ...] (mm, sin repetir el primer punto) con
    agujeros circulares [(cx, cy, d), ...] y huecos poligonales [[(x, y), ...], ...].
    Se une (Join) al cuerpo existente o crea el cuerpo nuevo."""
    sk = comp.sketches.add(_plano(comp, z0))
    p = adsk.core.Point3D.create
    puntos = [p(x * MM, y * MM, 0) for x, y in pts]
    for k in range(len(puntos)):
        sk.sketchCurves.sketchLines.addByTwoPoints(puntos[k], puntos[(k + 1) % len(puntos)])
    for hueco in huecos_poligonales:
        hp = [p(x * MM, y * MM, 0) for x, y in hueco]
        for k in range(len(hp)):
            sk.sketchCurves.sketchLines.addByTwoPoints(hp[k], hp[(k + 1) % len(hp)])
    for cx, cy, d in agujeros:
        sk.sketchCurves.sketchCircles.addByCenterRadius(p(cx * MM, cy * MM, 0), d / 2 * MM)
    return _extruir_con_agujeros(comp, sk, z0, z1)


def disco(comp, cx, cy, d, z0, z1):
    """Cilindro vertical macizo de diametro d; se une (Join) al cuerpo existente o crea el cuerpo nuevo."""
    sk = comp.sketches.add(_plano(comp, z0))
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(cx * MM, cy * MM, 0), d / 2 * MM)
    return _extruir_con_agujeros(comp, sk, z0, z1)


def corte_vertical(comp, z0, z1, circulos=(), poligonos=()):
    """Corta (quita material) entre z0 y z1: circulos = [(cx, cy, d), ...] y poligonos = [[(x, y), ...], ...]."""
    sk = comp.sketches.add(_plano(comp, z0))
    p = adsk.core.Point3D.create
    for cx, cy, d in circulos:
        sk.sketchCurves.sketchCircles.addByCenterRadius(p(cx * MM, cy * MM, 0), d / 2 * MM)
    for poli in poligonos:
        hp = [p(x * MM, y * MM, 0) for x, y in poli]
        for k in range(len(hp)):
            sk.sketchCurves.sketchLines.addByTwoPoints(hp[k], hp[(k + 1) % len(hp)])
    perfiles = adsk.core.ObjectCollection.create()
    for i in range(sk.profiles.count):
        perfiles.add(sk.profiles.item(i))
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(perfiles, adsk.fusion.FeatureOperations.CutFeatureOperation)
    _solo(comp, inp)
    inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal((z1 - z0) * MM))
    return ext.add(inp)


def corte_anillo(comp, z0, z1, d_ext, d_int, cx=0.0, cy=0.0):
    """Corta un anillo vertical (bolsillo anular) entre z0 y z1, de diametro exterior d_ext e interior d_int."""
    sk = comp.sketches.add(_plano(comp, z0))
    p = adsk.core.Point3D.create
    sk.sketchCurves.sketchCircles.addByCenterRadius(p(cx * MM, cy * MM, 0), d_ext / 2 * MM)
    sk.sketchCurves.sketchCircles.addByCenterRadius(p(cx * MM, cy * MM, 0), d_int / 2 * MM)
    anillo_perfil = None
    for i in range(sk.profiles.count):
        pr = sk.profiles.item(i)
        if anillo_perfil is None or pr.profileLoops.count > anillo_perfil.profileLoops.count:
            anillo_perfil = pr
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(anillo_perfil, adsk.fusion.FeatureOperations.CutFeatureOperation)
    _solo(comp, inp)
    inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal((z1 - z0) * MM))
    return ext.add(inp)


def corte_caja(comp, x0, y0, x1, y1, z0, z1):
    """Corte rectangular vertical (quita material) entre z0 y z1."""
    sk = comp.sketches.add(_plano(comp, z0))
    p = adsk.core.Point3D.create
    sk.sketchCurves.sketchLines.addTwoPointRectangle(p(x0 * MM, y0 * MM, 0), p(x1 * MM, y1 * MM, 0))
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(sk.profiles.item(0), adsk.fusion.FeatureOperations.CutFeatureOperation)
    _solo(comp, inp)
    inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal((z1 - z0) * MM))
    return ext.add(inp)


def _plano_x(comp, x):
    """Plano paralelo al YZ situado en X = x (mm). Comprueba que quedo en el lado correcto."""
    for signo in (1, -1):
        inp = comp.constructionPlanes.createInput()
        inp.setByOffset(comp.yZConstructionPlane, adsk.core.ValueInput.createByReal(signo * x * MM))
        pl = comp.constructionPlanes.add(inp)
        if abs(pl.geometry.origin.x / MM - x) < 0.01:
            return pl
        pl.deleteMe()
    raise RuntimeError("No se pudo crear el plano en X=%s" % x)


def _a_boceto(sk, x, y, z):
    """Convierte un punto del modelo (mm) a coordenadas del boceto (cm) sin depender de la orientacion."""
    q = sk.modelToSketchSpace(adsk.core.Point3D.create(x * MM, y * MM, z * MM))
    return adsk.core.Point3D.create(q.x, q.y, 0)


def agujero_x_simetrico(comp, x_plano, cy, cz, d, largo_total):
    """Agujero horizontal (eje X) centrado en el plano x_plano, de largo_total mm repartido a ambos lados."""
    sk = comp.sketches.add(_plano_x(comp, x_plano))
    sk.sketchCurves.sketchCircles.addByCenterRadius(_a_boceto(sk, x_plano, cy, cz), d / 2 * MM)
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(sk.profiles.item(0), adsk.fusion.FeatureOperations.CutFeatureOperation)
    _solo(comp, inp)
    inp.setSymmetricExtent(adsk.core.ValueInput.createByReal(largo_total * MM), True)
    return ext.add(inp)


def _plano_y(comp, y):
    """Plano paralelo al XZ situado en Y = y (mm). Comprueba que quedo en el lado correcto."""
    for signo in (1, -1):
        inp = comp.constructionPlanes.createInput()
        inp.setByOffset(comp.xZConstructionPlane, adsk.core.ValueInput.createByReal(signo * y * MM))
        pl = comp.constructionPlanes.add(inp)
        if abs(pl.geometry.origin.y / MM - y) < 0.01:
            return pl
        pl.deleteMe()
    raise RuntimeError("No se pudo crear el plano en Y=%s" % y)


def poligono_y(comp, pts_xz, y0, y1, probe_xz):
    """Prisma de contorno poligonal en el plano XZ (pts_xz = [(x, z), ...], mm) extruido a lo largo de Y entre y0 e y1.
    Se une al cuerpo existente o crea el cuerpo nuevo. probe_xz = (x, z) de un punto dentro del contorno; se usa
    con pointContainment para comprobar el sentido de la extrusion (se prueba en los dos sentidos)."""
    ym = (y0 + y1) / 2.0
    for signo in (1, -1):
        sk = comp.sketches.add(_plano_y(comp, y0))
        puntos = [_a_boceto(sk, x, y0, z) for (x, z) in pts_xz]
        for k in range(len(puntos)):
            sk.sketchCurves.sketchLines.addByTwoPoints(puntos[k], puntos[(k + 1) % len(puntos)])
        perfil = None
        for i in range(sk.profiles.count):
            pr = sk.profiles.item(i)
            if perfil is None or pr.profileLoops.count > perfil.profileLoops.count:
                perfil = pr
        ext = comp.features.extrudeFeatures
        op = (adsk.fusion.FeatureOperations.JoinFeatureOperation if comp.bRepBodies.count > 0
              else adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        inp = ext.createInput(perfil, op)
        inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal(signo * (y1 - y0) * MM))
        try:
            feat = ext.add(inp)
        except RuntimeError:
            sk.deleteMe()
            continue
        pt = adsk.core.Point3D.create(probe_xz[0] * MM, ym * MM, probe_xz[1] * MM)
        dentro = comp.bRepBodies.item(0).pointContainment(pt) == adsk.fusion.PointContainment.PointInsidePointContainment
        if dentro and comp.bRepBodies.count == 1:
            return feat
        feat.deleteMe()
        sk.deleteMe()
    raise RuntimeError("El prisma en Y entre %s y %s no quedo en el lado esperado" % (y0, y1))


def corte_circulos_y(comp, y_cara, circulos_xz, prof, hacia_menos_y):
    """Agujeros ciegos horizontales a lo largo de Y: circulos_xz = [(x, z, d), ...] en mm, desde la cara en Y = y_cara hacia
    adentro (hacia -Y si hacia_menos_y, si no hacia +Y), profundidad prof. Prueba los dos sentidos y comprueba con
    pointContainment que quito material."""
    ym = y_cara - (prof / 2.0 if hacia_menos_y else -prof / 2.0)
    x0, z0 = circulos_xz[0][0], circulos_xz[0][1]
    for signo in (1, -1):
        sk = comp.sketches.add(_plano_y(comp, y_cara))
        for (x, z, d) in circulos_xz:
            sk.sketchCurves.sketchCircles.addByCenterRadius(_a_boceto(sk, x, y_cara, z), d / 2 * MM)
        perfiles = adsk.core.ObjectCollection.create()
        for i in range(sk.profiles.count):
            perfiles.add(sk.profiles.item(i))
        ext = comp.features.extrudeFeatures
        inp = ext.createInput(perfiles, adsk.fusion.FeatureOperations.CutFeatureOperation)
        _solo(comp, inp)
        inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal(signo * prof * MM))
        try:
            feat = ext.add(inp)
        except RuntimeError:
            sk.deleteMe()
            continue
        pc = comp.bRepBodies.item(0).pointContainment(adsk.core.Point3D.create(x0 * MM, ym * MM, z0 * MM))
        if pc == adsk.fusion.PointContainment.PointOutsidePointContainment:
            return feat
        feat.deleteMe()
        sk.deleteMe()
    raise RuntimeError("Los agujeros en Y = %s no quedaron en el lado esperado" % y_cara)


def corte_poligono_y(comp, pts_xz, y_cara, prof, hacia_menos_y, probe_xz):
    """Corte con contorno poligonal en el plano XZ (pts_xz en mm), desde la cara en Y = y_cara, profundidad prof."""
    ym = y_cara - (prof / 2.0 if hacia_menos_y else -prof / 2.0)
    for signo in (1, -1):
        sk = comp.sketches.add(_plano_y(comp, y_cara))
        puntos = [_a_boceto(sk, x, y_cara, z) for (x, z) in pts_xz]
        for k in range(len(puntos)):
            sk.sketchCurves.sketchLines.addByTwoPoints(puntos[k], puntos[(k + 1) % len(puntos)])
        ext = comp.features.extrudeFeatures
        inp = ext.createInput(sk.profiles.item(0), adsk.fusion.FeatureOperations.CutFeatureOperation)
        _solo(comp, inp)
        inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal(signo * prof * MM))
        try:
            feat = ext.add(inp)
        except RuntimeError:
            sk.deleteMe()
            continue
        pc = comp.bRepBodies.item(0).pointContainment(adsk.core.Point3D.create(probe_xz[0] * MM, ym * MM, probe_xz[1] * MM))
        if pc == adsk.fusion.PointContainment.PointOutsidePointContainment:
            return feat
        feat.deleteMe()
        sk.deleteMe()
    raise RuntimeError("El corte en Y = %s no quedo en el lado esperado" % y_cara)


def anillo_x(comp, x0, x1, cy, cz, d_ext, d_int):
    """Tubo horizontal (eje X) entre x0 y x1, de diametro exterior d_ext e interior d_int, centrado en (cy, cz).
    Se une (Join) al cuerpo existente. Prueba los dos sentidos de extrusion y comprueba con pointContainment
    que el material quedo entre x0 y x1 y que el componente sigue siendo un solo cuerpo."""
    xm = (x0 + x1) / 2.0
    for signo in (1, -1):
        sk = comp.sketches.add(_plano_x(comp, x0))
        c = _a_boceto(sk, x0, cy, cz)
        sk.sketchCurves.sketchCircles.addByCenterRadius(c, d_ext / 2 * MM)
        sk.sketchCurves.sketchCircles.addByCenterRadius(c, d_int / 2 * MM)
        perfil = None
        for i in range(sk.profiles.count):
            pr = sk.profiles.item(i)
            if perfil is None or pr.profileLoops.count > perfil.profileLoops.count:
                perfil = pr
        ext = comp.features.extrudeFeatures
        op = (adsk.fusion.FeatureOperations.JoinFeatureOperation if comp.bRepBodies.count > 0
              else adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        inp = ext.createInput(perfil, op)
        inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal(signo * (x1 - x0) * MM))
        try:
            feat = ext.add(inp)
        except RuntimeError:
            sk.deleteMe()
            continue
        pt = adsk.core.Point3D.create(xm * MM, (cy + (d_ext + d_int) / 4.0) * MM, cz * MM)
        dentro = comp.bRepBodies.item(0).pointContainment(pt) == adsk.fusion.PointContainment.PointInsidePointContainment
        if dentro and comp.bRepBodies.count == 1:
            return feat
        feat.deleteMe()
        sk.deleteMe()
    raise RuntimeError("El anillo horizontal entre X = %s y %s no quedo en el lado esperado" % (x0, x1))


def corte_circulo_x(comp, x_cara, cy, cz, d, prof, hacia_menos_x=True):
    """Agujero ciego horizontal (eje X) de diametro d y profundidad prof, desde la cara en X = x_cara hacia
    adentro. Prueba los dos sentidos del corte y comprueba con pointContainment que quito material."""
    for signo in (1, -1):
        sk = comp.sketches.add(_plano_x(comp, x_cara))
        sk.sketchCurves.sketchCircles.addByCenterRadius(_a_boceto(sk, x_cara, cy, cz), d / 2 * MM)
        ext = comp.features.extrudeFeatures
        inp = ext.createInput(sk.profiles.item(0), adsk.fusion.FeatureOperations.CutFeatureOperation)
        _solo(comp, inp)
        inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal(signo * prof * MM))
        try:
            feat = ext.add(inp)
        except RuntimeError:
            sk.deleteMe()
            continue
        x_prueba = x_cara - (1 if hacia_menos_x else -1) * prof / 2.0
        pc = comp.bRepBodies.item(0).pointContainment(adsk.core.Point3D.create(x_prueba * MM, cy * MM, cz * MM))
        if pc == adsk.fusion.PointContainment.PointOutsidePointContainment:
            return feat
        feat.deleteMe()
        sk.deleteMe()
    raise RuntimeError("El agujero ciego en X = %s no quedo en el lado esperado" % x_cara)


def bolsillo_hex_x(comp, x_cara, cy, cz, r_circ, prof, hacia_menos_x=True):
    """Bolsillo hexagonal (para tuerca) cortado desde la cara en X = x_cara hacia dentro, profundidad prof (mm).
    Comprueba con pointContainment que el corte quedo hacia el lado correcto; si no, lo rehace al reves."""
    import math
    for signo in (1, -1):
        sk = comp.sketches.add(_plano_x(comp, x_cara))
        pts = [_a_boceto(sk, x_cara, cy + r_circ * math.cos(math.radians(60 * k)),
                         cz + r_circ * math.sin(math.radians(60 * k))) for k in range(6)]
        for k in range(6):
            sk.sketchCurves.sketchLines.addByTwoPoints(pts[k], pts[(k + 1) % 6])
        ext = comp.features.extrudeFeatures
        inp = ext.createInput(sk.profiles.item(0), adsk.fusion.FeatureOperations.CutFeatureOperation)
        _solo(comp, inp)
        inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal(signo * prof * MM))
        try:
            feat = ext.add(inp)
        except RuntimeError:
            # el corte salio hacia el lado sin material: Fusion no encuentra cuerpo que cortar; probar el otro sentido
            sk.deleteMe()
            continue
        x_prueba = x_cara - (1 if hacia_menos_x else -1) * prof / 2.0
        pc = comp.bRepBodies.item(0).pointContainment(adsk.core.Point3D.create(x_prueba * MM, cy * MM, cz * MM))
        if pc == adsk.fusion.PointContainment.PointOutsidePointContainment:
            return feat
        feat.deleteMe()
        sk.deleteMe()
    raise RuntimeError("El bolsillo hexagonal no quedo en el lado esperado")


def anillo(comp, cx, cy, d_ext, d_int, z0, z1):
    """Tubo vertical de diametro exterior d_ext e interior d_int."""
    sk = comp.sketches.add(_plano(comp, z0))
    p = adsk.core.Point3D.create
    sk.sketchCurves.sketchCircles.addByCenterRadius(p(cx * MM, cy * MM, 0), d_ext / 2 * MM)
    sk.sketchCurves.sketchCircles.addByCenterRadius(p(cx * MM, cy * MM, 0), d_int / 2 * MM)
    return _extruir_con_agujeros(comp, sk, z0, z1)
