# -*- coding: utf-8 -*-
"""render_vistas.py - Todas las vistas del DK72-R1 (ortogonales, isometricas, direccion girada, interior, detalles y explosionado) en PNG.
Uso: python3 render_vistas.py [carpeta_salida]    (vtk fuera de pantalla; colores = los del STEP)"""
import sys, os, math
import numpy as np, vtk
from vtk.util import numpy_support as ns
from PIL import Image, ImageDraw, ImageFont
import ensamble_r1_cq as A, ensamble_r1 as E, cq_comun as C, r1_piezas as RP, r3_herrajes as HR, r1_params as P

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/cad_r3/vistas"
os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080

piezas = {p.id: p for p in RP.todas()}
for pid, *_ in E.colocaciones(0.0):
    if pid.startswith("R1-H-") and pid not in piezas:
        piezas[pid] = HR.pieza_herraje(pid)
_mallas = {}


def malla(pid):
    """Malla vtk de la pieza en su sistema local (se calcula una sola vez)."""
    if pid in _mallas:
        return _mallas[pid]
    s = C.pieza_a_cq(piezas[pid]).val()
    vs, tr = s.tessellate(0.2, 0.3)
    pts = np.array([[v.x, v.y, v.z] for v in vs]); tri = np.array(tr)
    pd = vtk.vtkPolyData(); p = vtk.vtkPoints(); p.SetData(ns.numpy_to_vtk(pts, deep=True)); pd.SetPoints(p)
    ca = vtk.vtkCellArray()
    for t in tri:
        ca.InsertNextCell(3, [int(t[0]), int(t[1]), int(t[2])])
    pd.SetPolys(ca)
    n = vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.SetFeatureAngle(35); n.Update()
    _mallas[pid] = n.GetOutput()
    return _mallas[pid]


def escena(angulo=0.0, radar=0.0, ocultar=(), explosion=0.0, opacidad=None, piso=True):
    """Devuelve (renderer, ventana, limites). 'ocultar': subcadenas de nombre de instancia que no se dibujan."""
    ren = vtk.vtkRenderer(); ren.SetBackground(0.97, 0.97, 0.98)
    win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(W, H); win.SetMultiSamples(8)
    lista = []
    for pid, nombre, R, t, o in E.colocaciones(angulo, radar):
        if pid in piezas and pid.startswith("R1-H-") is False or pid.startswith("R1-H-"):
            pass
        lista.append((pid, nombre, R, t))
    # la lista de A.colocaciones aplica el HC-06 vertical
    lista = [(pid, n, R, t) for (pid, n, R, t) in A.colocaciones(angulo)]
    if radar:
        lista = []
        for pid, nombre, R, t, o in E.colocaciones(angulo, radar):
            if nombre == "hc06":
                R, t = E.rz(90.0), (-47.0, 74.5, P.Z_PCB1 + P.DZ_LLANTA)
            lista.append((pid, nombre, R, t))
    centro = np.array([0.0, 100.0, 50.0])
    b = np.array([1e9, 1e9, 1e9, -1e9, -1e9, -1e9])
    for pid, nombre, R, t in lista:
        if any(k in nombre for k in ocultar):
            continue
        m = vtk.vtkPolyDataMapper(); m.SetInputData(malla(pid)); a = vtk.vtkActor(); a.SetMapper(m)
        r, g, bl = A.color_de(piezas[pid], nombre)
        pr = a.GetProperty(); pr.SetColor(r, g, bl); pr.SetSpecular(0.35); pr.SetSpecularPower(30)
        if opacidad and any(k in nombre for k in opacidad[0]):
            pr.SetOpacity(opacidad[1])
        M = vtk.vtkMatrix4x4()
        tt = np.array(t, dtype=float)
        if explosion:
            c = tt - centro
            tt = tt + explosion * np.array([c[0] * 0.55, c[1] * 0.45, (tt[2] - 30.0) * 1.6])
        for i in range(3):
            for j in range(3):
                M.SetElement(i, j, R[i][j])
            M.SetElement(i, 3, tt[i])
        tf = vtk.vtkTransform(); tf.SetMatrix(M); a.SetUserTransform(tf)
        ren.AddActor(a)
        bb = a.GetBounds()
        b[:3] = np.minimum(b[:3], [bb[0], bb[2], bb[4]]); b[3:] = np.maximum(b[3:], [bb[1], bb[3], bb[5]])
    if piso:
        d = vtk.vtkDiskSource(); d.SetInnerRadius(0); d.SetOuterRadius(max(b[3] - b[0], b[4] - b[1]) * 0.62); d.SetCircumferentialResolution(120); d.Update()
        m = vtk.vtkPolyDataMapper(); m.SetInputConnection(d.GetOutputPort()); a = vtk.vtkActor(); a.SetMapper(m)
        a.GetProperty().SetColor(0.78, 0.80, 0.84); a.GetProperty().SetAmbient(0.35); a.GetProperty().SetDiffuse(0.35); a.GetProperty().SetSpecular(0)
        a.SetPosition((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, -0.2)
        ren.AddActor(a)
    vtk.vtkLightKit().AddLightsToRenderer(ren)
    return ren, win, b


def foto(ren, win, nombre, titulo, pos, foco, up, paralela=None, angulo_vista=30):
    cam = ren.GetActiveCamera()
    cam.SetFocalPoint(*foco); cam.SetPosition(*pos); cam.SetViewUp(*up)
    if paralela:
        cam.ParallelProjectionOn(); cam.SetParallelScale(paralela)
    else:
        cam.ParallelProjectionOff(); cam.SetViewAngle(angulo_vista)
    ren.ResetCameraClippingRange()
    win.Render()
    f = vtk.vtkWindowToImageFilter(); f.SetInput(win); f.Update()
    wr = vtk.vtkPNGWriter(); ruta = os.path.join(OUT, nombre + ".png"); wr.SetFileName(ruta); wr.SetInputConnection(f.GetOutputPort()); wr.Write()
    im = Image.open(ruta).convert("RGB"); d = ImageDraw.Draw(im)
    try:
        fn = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34); fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    except Exception:
        fn = fs = ImageFont.load_default()
    d.text((30, 20), titulo, fill=(20, 20, 25), font=fn)
    d.text((30, H - 40), "DK72-R1 rev3 | llantas de caucho, insertos de laton | unidades: mm", fill=(90, 90, 100), font=fs)
    im.save(ruta)
    print("  ", ruta)
    return ruta


def ortho(ren, win, b, nombre, titulo, eje):
    """Vista ortogonal. eje: 'frente','atras','izq','der','arriba','abajo'."""
    c = (b[:3] + b[3:]) / 2.0; ext = b[3:] - b[:3]; D = 1500
    dirs = {"frente": ((0, 1, 0), (0, 0, 1)), "atras": ((0, -1, 0), (0, 0, 1)), "der": ((1, 0, 0), (0, 0, 1)), "izq": ((-1, 0, 0), (0, 0, 1)),
            "arriba": ((0, 0, 1), (0, 1, 0)), "abajo": ((0, 0, -1), (0, -1, 0))}
    v, up = dirs[eje]
    # tamano visible (ancho horizontal, alto vertical) segun la vista
    if eje in ("frente", "atras"): w_, h_ = ext[0], ext[2]
    elif eje in ("der", "izq"): w_, h_ = ext[1], ext[2]
    else: w_, h_ = ext[0], ext[1]
    esc = max(h_ / 2.0, w_ / 2.0 * H / W) * 1.18
    return foto(ren, win, nombre, titulo, c + np.array(v) * D, c, up, paralela=esc)


if __name__ == "__main__":
    # --- 1) ortogonales (sin piso) ---
    ren, win, b = escena(piso=False)
    c = (b[:3] + b[3:]) / 2.0
    print("limites", b)
    for k, (eje, t) in enumerate([("frente", "Vista frontal"), ("atras", "Vista posterior"), ("der", "Vista lateral derecha"),
                                  ("izq", "Vista lateral izquierda"), ("arriba", "Vista superior (planta)"), ("abajo", "Vista inferior")]):
        ortho(ren, win, b, "01%s_%s" % ("abcdef"[k], eje), t, eje)
    # --- 2) isometricas ---
    ren, win, b = escena()
    c = (b[:3] + b[3:]) / 2.0; r = 520
    for k, (nm, tt, az) in enumerate([("frente_der", "Isometrica frontal derecha", 45), ("frente_izq", "Isometrica frontal izquierda", 135),
                                      ("atras_der", "Isometrica posterior derecha", -45), ("atras_izq", "Isometrica posterior izquierda", -135)]):
        a = math.radians(az)
        pos = c + np.array([r * math.cos(a) * 0.8, r * math.sin(a) * 0.8, r * 0.55])
        foto(ren, win, "02%s_iso_%s" % ("abcd"[k], nm), tt, pos, c + np.array([0, 0, -10]), (0, 0, 1))
    # desde abajo
    foto(ren, win, "02e_iso_inferior", "Isometrica inferior (chasis visto desde abajo)", c + np.array([380, 330, -330]), c, (0, 0, 1))
    # frontal baja (a ras del piso)
    foto(ren, win, "02f_frontal_baja", "Perspectiva frontal baja", c + np.array([180, 520, 40]), c + np.array([0, 0, 15]), (0, 0, 1))
    # --- 3) sin deck: se ve el interior ---
    ren, win, b2 = escena(ocultar=("deck_computo",))
    foto(ren, win, "03a_interior_planta", "Interior: sin deck de computo (planta en perspectiva)", c + np.array([0, -60, 560]), c, (0, 1, 0), angulo_vista=32)
    foto(ren, win, "03b_interior_iso", "Interior: sin deck de computo (isometrica)", c + np.array([360, 330, 330]), c, (0, 0, 1))
    ren, win, b2 = escena(ocultar=("deck_computo", "placa_dir_sup", "pcb", "tang", "l298n", "hc06", "bateria", "caja_azul", "puente"))
    foto(ren, win, "03c_chasis_planta", "Chasis: sin deck, electronica, baterias ni placa superior (planta)", c + np.array([0, -40, 560]), c, (0, 1, 0), angulo_vista=32)
    foto(ren, win, "03d_chasis_iso", "Chasis: traccion, direccion y bandeja (isometrica)", c + np.array([360, 330, 330]), c, (0, 0, 1))
    # --- 4) direccion girada ---
    for ang in (35, 40):
        ren, win, b3 = escena(angulo=ang, piso=True)
        foto(ren, win, "04%s_direccion_%d" % ("ab"[(35, 40).index(ang)], ang), "Direccion Ackermann girada %d grados (rueda interior)" % ang,
             c + np.array([0, -30, 560]), c, (0, 1, 0), angulo_vista=32)
    ren, win, b3 = escena(angulo=40, piso=True)
    foto(ren, win, "04c_direccion_40_iso", "Direccion girada 40 grados (isometrica)", c + np.array([380, 420, 260]), c + np.array([0, 40, 0]), (0, 0, 1))
    # radar a 0/+-90
    for rd in (-90, 90):
        ren, win, b3 = escena(radar=rd)
        foto(ren, win, "04%s_radar_%+d" % ("de"[(-90, 90).index(rd)], rd), "Radar HC-SR04 girado %+d grados por el servo SG90" % rd,
             np.array([200, 420, 220]), np.array([0, 200, 70]), (0, 0, 1))
    # --- 5) detalles ---
    ren, win, b = escena()
    foto(ren, win, "05a_detalle_rueda_del_der", "Detalle: rueda delantera derecha (rodamiento 6809 + llanta de caucho + buje)", np.array([260, 300, 120]), np.array([102, 197, 32]), (0, 0, 1), angulo_vista=22)
    foto(ren, win, "05b_detalle_rueda_tras_der", "Detalle: rueda trasera derecha y motor", np.array([260, -140, 130]), np.array([95, 0, 38]), (0, 0, 1), angulo_vista=26)
    foto(ren, win, "05c_detalle_direccion", "Detalle: pinon, cremallera, bielas y manguetas", np.array([0, 90, 300]), np.array([0, 170, 30]), (0, 1, 0), angulo_vista=30)
    foto(ren, win, "05d_detalle_radar", "Detalle: radar HC-SR04 sobre servo SG90", np.array([150, 330, 200]), np.array([0, 205, 85]), (0, 0, 1), angulo_vista=28)
    foto(ren, win, "05e_detalle_vl53", "Detalle: sensores VL53L0X en sus soportes", np.array([70, 330, 100]), np.array([0, 205, 42]), (0, 0, 1), angulo_vista=30)
    foto(ren, win, "05f_detalle_traccion", "Detalle: traccion trasera (motor, reduccion, eje)", np.array([0, -250, 200]), np.array([0, 0, 45]), (0, 0, 1), angulo_vista=34)
    # insertos dorados: bandeja desde arriba, resto traslucido
    ren, win, b = escena(ocultar=("deck_computo", "placa_dir_sup", "pcb", "tang", "l298n", "hc06", "bateria", "caja_azul"))
    foto(ren, win, "05g_insertos_dorados", "Insertos de laton M3 (dorados) en el chasis", c + np.array([150, -20, 330]), c + np.array([0, 20, 0]), (0, 1, 0), angulo_vista=24)
    foto(ren, win, "05h_insertos_cuna_motor", "Insertos de laton: cuna del motor y puente de baterias", c + np.array([140, -60, 130]), c + np.array([0, 15, 20]), (0, 0, 1), angulo_vista=30)
    # --- 6) explosionado ---
    ren, win, b = escena(explosion=1.0, piso=False)
    ce = (b[:3] + b[3:]) / 2.0
    foto(ren, win, "06a_explosionado_iso", "Vista explosionada (isometrica)", ce + np.array([700, 600, 330]), ce, (0, 0, 1), angulo_vista=30)
    foto(ren, win, "06b_explosionado_lateral", "Vista explosionada (lateral)", ce + np.array([900, 0, 20]), ce, (0, 0, 1), angulo_vista=30)
    # --- hoja de contacto con todas las vistas ---
    import glob
    fs = sorted(glob.glob(os.path.join(OUT, "[0-9]*.png")))
    th = [Image.open(f).convert("RGB").resize((640, 360)) for f in fs]
    cols = 4; rows = (len(th) + cols - 1) // cols
    hoja = Image.new("RGB", (cols * 640, rows * 360), (255, 255, 255))
    for i, im in enumerate(th):
        hoja.paste(im, ((i % cols) * 640, (i // cols) * 360))
    hoja.save(os.path.join(OUT, "00_hoja_de_contacto.png"))
    print("OK", len(fs))
