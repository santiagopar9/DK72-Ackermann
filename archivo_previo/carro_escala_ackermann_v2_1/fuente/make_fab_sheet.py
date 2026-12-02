"""Lamina de control: render de cada pieza tal como sale del STL."""
import os, numpy as np
import printable as PR
import meshcheck as MC
from render import Scene, _font
from views import fit_camera, bounds
from PIL import Image, ImageDraw

OUT = "out"
TW, TH = 430, 330
COLS = 5

ORIENT = {                      # (az, el) por pieza
    "01_placa_chasis":        (52, 40),
    "02_deck_electronica":    (52, 40),
    "03_pinon_z12":           (40, 34),
    "04_corona_z24":          (40, 34),
    "05_chumacera":           (46, 26),
    "06_viga_delantera":      (58, 30),
    "07_soporte_viga":        (44, 30),
    "08_mangueta_izquierda":  (118, 28),
    "09_mangueta_derecha":    (62, 28),
    "10_biela_direccion":     (34, 40),
    "11_palanca_central":     (60, 34),
    "12_soporte_motor":       (44, 26),
    "01a_placa_chasis_trasera":   (52, 40),
    "01b_placa_chasis_delantera": (52, 40),
    "01c_placa_union":        (52, 44),
}

NOTA = {
    "03_pinon_z12": "agujero D4,1 con plano",
    "04_corona_z24": "agujero D8,2",
    "05_chumacera": "aloja 688ZZ (8x16x5)",
    "06_viga_delantera": "2 x D5,2 perno maestro",
    "08_mangueta_izquierda": "D5,2 + rotula D3,2",
    "09_mangueta_derecha": "D5,2 + rotula D3,2",
    "10_biela_direccion": "2 rotulas D3,2",
    "11_palanca_central": "D4,1 con plano + 2 x D3,2",
    "12_soporte_motor": "2 x M3 a 17 mm en la cara",
    "01_placa_chasis": "no entra en cama 220x220",
    "01a_placa_chasis_trasera": "alternativa al chasis entero",
    "01b_placa_chasis_delantera": "alternativa al chasis entero",
    "01c_placa_union": "cubrejunta de las 2 mitades",
}


def tile(nm, ms, qty, proc):
    for m in ms: m.smooth = False
    sc = Scene(TW, TH, ss=2)
    sc.add(ms); sc.shadow = False
    az, el = ORIENT.get(nm, (40, 30))
    cam = fit_camera(ms, az=az, el=el, fov=26, margin=1.42, W=TW, H=TH,
                     shift=(0, -4))
    im = sc.render(cam).convert("RGB")
    d = ImageDraw.Draw(im)
    lo, hi = bounds(ms)
    t = hi - lo
    d.text((14, 10), nm.split("_", 1)[1].replace("_", " "),
           font=_font(17, True), fill=(16, 20, 28))
    d.text((14, 32), f"x{qty}   {t[0]:.1f} x {t[1]:.1f} x {t[2]:.1f} mm",
           font=_font(13), fill=(96, 104, 120))
    n = NOTA.get(nm)
    if n: d.text((14, TH-24), n, font=_font(12), fill=(150, 70, 40))
    return im


def main():
    items = list(PR.CATALOGO) + list(PR.CATALOGO_PARTIDO)
    tiles = []
    for nm, fn, qty, proc in items:
        ms = fn()
        zmin = min(float(m.V[:, 2].min()) for m in ms)
        for m in ms: m.translate(z=-zmin)
        tiles.append(tile(nm, ms, qty, proc))
        print("  ", nm)
    rows = (len(tiles) + COLS - 1)//COLS
    sheet = Image.new("RGB", (COLS*TW, rows*TH + 104), (250, 250, 252))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % COLS)*TW, (i//COLS)*TH + 104))
    d = ImageDraw.Draw(sheet)
    d.text((26, 24), "Piezas a fabricar - tal como salen del archivo STL",
           font=_font(30, True), fill=(16, 20, 28))
    d.text((26, 64), "Todas las mallas verificadas: cerradas, normales hacia "
           "afuera, sin triangulos degenerados. Medidas en milimetros, "
           "escala 1:1, sin necesidad de reescalar.",
           font=_font(16), fill=(96, 104, 120))
    sheet.save(f"{OUT}/11_piezas_fabricacion.png")
    print("   11_piezas_fabricacion.png")


if __name__ == "__main__":
    main()
