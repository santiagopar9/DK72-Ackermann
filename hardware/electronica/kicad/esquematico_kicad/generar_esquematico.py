# -*- coding: utf-8 -*-
"""
Generador del esquematico KiCad del carrito Ackermann.

Lee la netlist verificada de la PCB (netlist_carrito.json de cotizacion_3)
y escribe PCB_carrito_final.kicad_sch con:
  - los mismos designadores (U1, J1..J12, R1, R2, R4, R5, C1, C2, TP1..TP4, H1..H4)
  - los mismos footprints que la placa
  - los mismos nombres de red (etiquetas globales, para que "Actualizar PCB
    desde el esquematico" no renombre nada)
Nada de esto inventa conexiones: todo sale del JSON. Los nombres de pin de los
conectores salen de la tabla PINES_CONECTOR, que sigue los numeros de pad de la
placa (no el texto de la serigrafia).

Uso:  python generar_esquematico.py <netlist_carrito.json> <salida.kicad_sch>
"""
import json
import re
import sys
import uuid

LIB = r"C:\Program Files\KiCad\10.0\share\kicad\symbols"
PROYECTO = "PCB_carrito_final"
ROOT = str(uuid.uuid4())


def uid():
    return str(uuid.uuid4())


def g(v):
    """Ajusta a la rejilla de conexion de 1.27 mm."""
    return round(round(v / 1.27) * 1.27, 2)


# ----------------------------------------------------------------------------
# Extraccion de simbolos de las librerias oficiales de KiCad
# ----------------------------------------------------------------------------
def extraer(libreria, nombre):
    t = open(f"{LIB}\\{libreria}.kicad_sym", encoding="utf-8").read()
    i = t.find(f'(symbol "{nombre}"')
    if i < 0:
        raise SystemExit(f"simbolo {libreria}:{nombre} no encontrado")
    d, j = 0, i
    while True:
        c = t[j]
        if c == "(":
            d += 1
        elif c == ")":
            d -= 1
            if d == 0:
                break
        j += 1
    txt = t[i:j + 1]
    if "(extends" in txt:
        raise SystemExit(f"{libreria}:{nombre} usa extends, no soportado")
    return txt.replace(f'(symbol "{nombre}"', f'(symbol "{libreria}:{nombre}"', 1)


def pines_de(txt):
    """Devuelve {numero: (x, y, angulo)} de un simbolo de libreria."""
    res = {}
    for m in re.finditer(
            r'\(pin\s+\w+\s+\w+\s*\(at\s+([-\d.]+)\s+([-\d.]+)\s+(\d+)\)\s*\(length\s+[\d.]+\)(?:(?!\(number).)*?\(number\s+"([^"]+)"',
            txt, re.S):
        res[m.group(4)] = (float(m.group(1)), float(m.group(2)), int(m.group(3)))
    return res


# ----------------------------------------------------------------------------
# Simbolos propios (conectores con nombre de pin y la Tang Nano 9K)
# ----------------------------------------------------------------------------
FUENTE = "(effects (font (size 1.27 1.27)))"
FUENTE_OCULTA = "(effects (font (size 1.27 1.27)) (hide yes))"


def sym_propio(nombre, descripcion, pines, caja, prefijo):
    """pines: lista (numero, nombre, tipo, x, y, angulo, largo). caja: (x1,y1,x2,y2)."""
    x1, y1, x2, y2 = caja
    corto = nombre.split(":")[1]
    s = f'(symbol "{nombre}"\n'
    s += "(pin_names (offset 1.016))\n(exclude_from_sim no)\n(in_bom yes)\n(on_board yes)\n"
    s += "(duplicate_pin_numbers_are_jumpers no)\n"
    s += f'(property "Reference" "{prefijo}" (at {x1} {y1 + 1.27} 0) {FUENTE})\n'
    s += f'(property "Value" "{corto}" (at {x1} {y2 - 1.27} 0) {FUENTE})\n'
    s += f'(property "Footprint" "" (at 0 0 0) {FUENTE_OCULTA})\n'
    s += f'(property "Datasheet" "" (at 0 0 0) {FUENTE_OCULTA})\n'
    s += f'(property "Description" "{descripcion}" (at 0 0 0) {FUENTE_OCULTA})\n'
    s += f'(symbol "{corto}_0_1"\n'
    s += f"(rectangle (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.254) (type default)) (fill (type background)))\n)\n"
    s += f'(symbol "{corto}_1_1"\n'
    for num, nom, tipo, x, y, ang, largo in pines:
        s += (f'(pin {tipo} line (at {x} {y} {ang}) (length {largo}) '
              f'(name "{nom}" {FUENTE}) (number "{num}" {FUENTE}))\n')
    s += ")\n)"
    return s


# Nombres de pin por numero de pad (segun la placa y el PDF v5, NO segun la
# serigrafia, que en J5/J6/J7 se lee al reves del numero de pad).
PINES_CONECTOR = {
    "J1": ["ENA", "IN1", "IN2", "GND"],
    "J2": ["ENB", "IN3", "IN4", "GND"],
    "J3": ["3V3", "GND", "A", "B"],
    "J4": ["3V3", "GND", "A", "B"],
    "J5": ["VCC", "GND", "SDA", "SCL", "DIR"],
    "J6": ["VIN", "GND", "SCL", "SDA", "XSHUT"],
    "J7": ["VIN", "GND", "SCL", "SDA", "XSHUT"],
    "J8": ["A", "K"],
    "J9": ["A", "K"],
    "J10": ["GND", "I/O", "VCC"],
    "J11": ["VCC", "GND", "TXD", "RXD"],
    "J12": ["IO57", "IO38", "GND"],
}
TITULO_CONECTOR = {
    "J1": "CTRL A (L298N)", "J2": "CTRL B (L298N)", "J3": "ENC TRAS", "J4": "ENC DEL",
    "J5": "AS5600", "J6": "VL53L0X izq", "J7": "VL53L0X der", "J8": "LED izq",
    "J9": "LED der", "J10": "BUZZER", "J11": "HC-06 (antena fuera del borde oeste)", "J12": "GPIO repuesto",
}

# Tang Nano 9K: pad -> IO. Mapeo deducido de la imagen oficial de pines y
# CONSISTENTE con tangnano9k.cst (las 22 señales rutadas cuadran). Los pads de la
# fila A sin conexion en la PCB no tienen nombre confirmado: se dejan "NC".
B_IO = [38, 37, 36, 39, 25, 26, 27, 28, 29, 30, 33, 34, 40, 35, 41, 42, 51, 53, 54, 55, 56, 57, 68, 69]
B_TIPO = {1: "bidirectional", 2: "output", 3: "output", 4: "output", 5: "output", 6: "output",
          7: "output", 8: "bidirectional", 9: "output", 10: "output", 11: "output", 12: "output",
          13: "output", 14: "input", 16: "input", 17: "input", 18: "input", 19: "input",
          20: "output", 21: "output", 22: "bidirectional"}
A_ESPECIAL = {18: "5V", 23: "GND", 24: "3V3"}


def sym_tang():
    pines = []
    top = 29.21
    for i in range(24):
        y = round(top - i * 2.54, 2)
        n = i + 1
        if n in A_ESPECIAL:
            nom, tipo = A_ESPECIAL[n], "passive"
        else:
            nom, tipo = "NC", "no_connect"
        pines.append((f"A{n}", nom, tipo, -25.4, y, 0, 5.08))
        io = B_IO[i]
        if n in B_TIPO:
            nom2, tipo2 = f"IO{io}", B_TIPO[n]
        elif io in (68, 69):
            nom2, tipo2 = f"IO{io} HDMI NO USAR", "no_connect"
        else:
            nom2, tipo2 = f"IO{io} sin usar", "no_connect"
        pines.append((f"B{n}", nom2, tipo2, 25.4, y, 180, 5.08))
    return sym_propio("Carrito:Tang_Nano_9K", "Sipeed Tang Nano 9K en 2 tiras hembra 2.54 mm", pines,
                      (-20.32, 31.75, 20.32, -31.75), "U")


def sym_conector(ref, nombres):
    n = len(nombres)
    pines = []
    for i, nom in enumerate(nombres):
        y = round((n - 1) / 2 * 2.54 - i * 2.54, 2)
        tipo = "power_in" if False else "passive"
        pines.append((str(i + 1), nom, tipo, -7.62, y, 0, 5.08))
    alto = (n - 1) / 2 * 2.54 + 2.54
    nombre = f"Carrito:Borne_{n}p_" + "_".join(re.sub(r"[^A-Za-z0-9]", "", x) for x in nombres)
    return nombre, sym_propio(nombre, "Conector de tornillo / header", pines,
                              (-2.54, round(alto, 2), 10.16, round(-alto, 2)), "J")


# ----------------------------------------------------------------------------
# Escritura del esquematico
# ----------------------------------------------------------------------------
class Hoja:
    def __init__(self):
        self.cuerpo = []
        self.libs = {}
        self.n_pwr = 0
        self.n_flg = 0
        self.flags_puestos = set()

    def add(self, s):
        self.cuerpo.append(s)

    def wire(self, x1, y1, x2, y2):
        self.add(f"(wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})) "
                 f"(stroke (width 0) (type default)) (uuid \"{uid()}\"))")

    def label_global(self, nombre, x, y, dir_):
        if dir_ == "izq":
            ang, just = 180, "right"
        else:
            ang, just = 0, "left"
        self.add(f'(global_label "{nombre}" (shape bidirectional) (at {x:.2f} {y:.2f} {ang}) '
                 f'(fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {just})) '
                 f'(uuid "{uid()}") (property "Intersheet References" "${{INTERSHEET_REFS}}" '
                 f'(at {x:.2f} {y:.2f} 0) (hide yes) (effects (font (size 1.27 1.27)) (justify {just}))))')

    def texto(self, s, x, y, tam=1.27, negrita=False):
        s = s.replace('"', "'")
        b = " bold" if negrita else ""
        self.add(f'(text "{s}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) '
                 f'(effects (font (size {tam} {tam}){b}) (justify left bottom)) (uuid "{uid()}"))')

    def simbolo(self, lib_id, x, y, rot, ref, valor, footprint, pines, dnp=False,
                pos_ref=None, pos_val=None, ocultar_ref=False, ocultar_val=False, just_val="left"):
        px, py = pos_ref if pos_ref else (x, y - 5)
        vx, vy = pos_val if pos_val else (x, y + 5)
        hr = " (hide yes)" if ocultar_ref else ""
        hv = " (hide yes)" if ocultar_val else ""
        s = (f'(symbol (lib_id "{lib_id}") (at {x:.2f} {y:.2f} {rot}) (unit 1) '
             f'(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp {"yes" if dnp else "no"}) '
             f'(uuid "{uid()}")\n')
        s += (f'(property "Reference" "{ref}" (at {px:.2f} {py:.2f} 0) '
              f'(effects (font (size 1.27 1.27)) (justify left){hr}))\n')
        s += (f'(property "Value" "{valor}" (at {vx:.2f} {vy:.2f} 0) '
              f'(effects (font (size 1.27 1.27)) (justify {just_val}){hv}))\n')
        s += f'(property "Footprint" "{footprint}" (at {x:.2f} {y:.2f} 0) {FUENTE_OCULTA})\n'
        s += f'(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {FUENTE_OCULTA})\n'
        for p in pines:
            s += f'(pin "{p}" (uuid "{uid()}"))\n'
        s += (f'(instances (project "{PROYECTO}" (path "/{ROOT}" (reference "{ref}") (unit 1))))\n)')
        self.add(s)

    def potencia(self, red, x, y, dir_, mostrar=False):
        """Simbolo de alimentacion con el cuerpo extendiendose hacia 'dir_'."""
        if red == "GND":
            rot = {"abajo": 0, "der": 90, "arriba": 180, "izq": 270}[dir_]
        else:
            rot = {"arriba": 0, "izq": 90, "abajo": 180, "der": 270}[dir_]
        self.n_pwr += 1
        ref = f"#PWR{self.n_pwr:02d}"
        off = {"izq": (-4.5, 0), "der": (4.5, 0), "arriba": (0, -4.5), "abajo": (0, 4.5)}[dir_]
        just = "right" if dir_ == "izq" else "left"
        self.simbolo(f"power:{red}", x, y, rot, ref, red, "", ["1"], pos_ref=(x, y), pos_val=(x + off[0], y + off[1]),
                     ocultar_ref=True, ocultar_val=not mostrar, just_val=just)
        if red not in self.flags_puestos:
            self.flags_puestos.add(red)
            self.n_flg += 1
            self.simbolo("power:PWR_FLAG", x, y, 0, f"#FLG{self.n_flg:02d}", "PWR_FLAG", "", ["1"],
                         pos_ref=(x, y), pos_val=(x, y), ocultar_ref=True, ocultar_val=True)

    def conectar(self, x, y, dir_, red, largo=None, mostrar_pot=False):
        """Dibuja el tramo de cable desde el pin hasta una etiqueta o simbolo de alimentacion."""
        dx, dy = {"izq": (-1, 0), "der": (1, 0), "arriba": (0, -1), "abajo": (0, 1)}[dir_]
        es_pot = red in ("GND", "+3V3", "+5V")
        l = largo if largo else (2.54 if es_pot else 5.08)
        x2, y2 = x + dx * l, y + dy * l
        self.wire(x, y, x2, y2)
        if es_pot:
            self.potencia(red, x2, y2, dir_, mostrar_pot)
        else:
            self.label_global(red, x2, y2, "izq" if dir_ == "izq" else "der")


def transformar(px, py, rot):
    return (px, -py) if rot == 0 else (-px, py)


def saliente(angulo, rot):
    """Direccion hacia afuera de un pin de libreria (angulo apunta al cuerpo)."""
    a = {0: "izq", 90: "abajo", 180: "der", 270: "arriba"}[angulo]  # sobre la hoja, rot 0
    if rot == 180:
        a = {"izq": "der", "der": "izq", "arriba": "abajo", "abajo": "arriba"}[a]
    return a


def main(ruta_json, ruta_sch):
    d = json.load(open(ruta_json, encoding="utf-8"))
    comp = {c["ref"]: c for c in d["components"]}
    pin_red = {}
    for red, pines in d["nets"].items():
        for p in pines:
            r, n = p.split(".")
            pin_red[(r, n)] = red

    h = Hoja()

    # ---- simbolos de libreria necesarios
    lib_txt = {}
    for lib, nom in [("Device", "R"), ("Device", "C"), ("Device", "C_Polarized"),
                     ("Connector", "TestPoint"), ("Mechanical", "MountingHole"),
                     ("power", "+5V"), ("power", "+3V3"), ("power", "GND"), ("power", "PWR_FLAG")]:
        lib_txt[f"{lib}:{nom}"] = extraer(lib, nom)
    pins_lib = {k: pines_de(v) for k, v in lib_txt.items()}
    lib_txt["Carrito:Tang_Nano_9K"] = sym_tang()

    # ---- U1 (Tang Nano 9K)
    U = (g(110.0), g(150.0))
    c = comp["U1"]
    h.simbolo("Carrito:Tang_Nano_9K", U[0], U[1], 0, "U1", c["value"], c["footprint"],
              [f"{f}{i}" for f in "AB" for i in range(1, 25)],
              pos_ref=(U[0] - 20.32, U[1] - 34), pos_val=(U[0] - 20.32, U[1] + 36))
    for i in range(24):
        y = U[1] - round(29.21 - i * 2.54, 2)
        n = i + 1
        for fila, x_pin, dir_ in (("A", U[0] - 25.4, "izq"), ("B", U[0] + 25.4, "der")):
            red = pin_red.get((("U1"), f"{fila}{n}"))
            if red:
                h.conectar(x_pin, y, dir_, red, 5.08 if red not in ("GND", "+3V3", "+5V") else 2.54, mostrar_pot=True)

    # ---- conectores J1..J12
    simbolos_con = {}
    cols = {1: g(215.0), 2: g(295.0)}
    cursor = {1: 28.0, 2: 28.0}
    orden = [("J1", 1), ("J2", 1), ("J3", 1), ("J4", 1), ("J5", 1), ("J6", 1),
             ("J7", 2), ("J8", 2), ("J9", 2), ("J10", 2), ("J11", 2), ("J12", 2)]
    for ref, col in orden:
        nombres = PINES_CONECTOR[ref]
        lib_id, txt = sym_conector(ref, nombres)
        lib_txt[lib_id] = txt
        n = len(nombres)
        alto = (n - 1) * 2.54 + 5.08
        x = cols[col]
        y = g(cursor[col] + 7 + alto / 2)
        cursor[col] = y + alto / 2 + 9
        c = comp[ref]
        h.simbolo(lib_id, x, y, 0, ref, c["value"], c["footprint"], [str(i + 1) for i in range(n)],
                  pos_ref=(x - 2.54, y - alto / 2 - 5.5), pos_val=(x - 2.54, y - alto / 2 - 2.8),
                  ocultar_val=True)
        h.texto(TITULO_CONECTOR[ref], x + 2.0, y - alto / 2 - 4.3, 1.27, True)
        for i in range(n):
            yp = y - round((n - 1) / 2 * 2.54 - i * 2.54, 2)
            red = pin_red.get((ref, str(i + 1)))
            if red:
                h.conectar(x - 7.62, yp, "izq", red)

    # ---- pasivos, puntos de prueba y agujeros
    x3 = g(375.0)
    y = g(40.0)
    for ref in ("R1", "R2", "R4", "R5"):
        c = comp[ref]
        rot = 180 if ref in ("R4", "R5") else 0
        h.simbolo("Device:R", x3, y, rot, ref, c["value"], c["footprint"], ["1", "2"], dnp=c["dnp"],
                  pos_ref=(x3 + 6.0, y - 2), pos_val=(x3 + 6.0, y + 2))
        for num, (px, py, ang) in pins_lib["Device:R"].items():
            ox, oy = transformar(px, py, rot)
            red = pin_red.get((ref, num))
            if red:
                h.conectar(x3 + ox, y + oy, saliente(ang, rot), red, 3.81 if red[0] not in "+G" else 2.54, mostrar_pot=True)
        y = g(y + 32)
    for ref, lib in (("C1", "Device:C_Polarized"), ("C2", "Device:C")):
        c = comp[ref]
        h.simbolo(lib, x3, y, 0, ref, c["value"], c["footprint"], ["1", "2"], dnp=c["dnp"],
                  pos_ref=(x3 + 6.0, y - 2), pos_val=(x3 + 6.0, y + 2))
        for num, (px, py, ang) in pins_lib[lib].items():
            ox, oy = transformar(px, py, 0)
            red = pin_red.get((ref, num))
            if red:
                h.conectar(x3 + ox, y + oy, saliente(ang, 0), red, 2.54, mostrar_pot=True)
        y = g(y + 32)
    x4 = g(340.0)
    y4 = g(40.0)
    for ref in ("TP1", "TP2", "TP3", "TP4"):
        c = comp[ref]
        lib = "Connector:TestPoint"
        h.simbolo(lib, x4, y4, 0, ref, c["value"], c["footprint"], ["1"],
                  pos_ref=(x4 + 2.2, y4 - 1), pos_val=(x4 + 2.2, y4 + 1.5))
        for num, (px, py, ang) in pins_lib[lib].items():
            ox, oy = transformar(px, py, 0)
            red = pin_red.get((ref, num))
            if red:
                h.conectar(x4 + ox, y4 + oy, saliente(ang, 0), red, 2.54 if red[0] in "+G" else 3.81, mostrar_pot=True)
        y4 = g(y4 + 22)
    for k, ref in enumerate(("H1", "H2", "H3", "H4")):
        c = comp[ref]
        h.simbolo("Mechanical:MountingHole", g(370.0), g(215.0 + k * 12), 0, ref, c["value"], c["footprint"], [],
                  pos_ref=(374, 215.0 + k * 12), pos_val=(381, 215.0 + k * 12))

    # ---- textos de ayuda
    h.texto("CARRITO ACKERMANN - PCB logica para Tang Nano 9K", 12, 18, 2.54, True)
    h.texto("U1: Tang Nano 9K (se enchufa en 2 tiras hembra). Fila A = header de alimentacion, fila B = header de señales.", 12, 24)
    h.texto("Pad -> IO de la fila B: deducido de la imagen oficial y consistente con tangnano9k.cst. Pads A sin nombre confirmado: NC.", 12, 29)
    notas = [
        "NOTAS DE DISEÑO (iguales a la placa cotizacion_3):",
        "1. El 12 V y la potencia de motores NO pasan por esta placa. J1/J2 solo llevan control al L298N y el GND comun.",
        "2. Solo U1.A18 (5V) alimenta al HC-06 (J11.1). Ningun pin de la FPGA ve 5 V.",
        "3. R4, R5 (pull-up I2C 4.7k), C1 (100uF) y C2 (100nF): pads opcionales, SIN poblar (DNP). Van en paralelo.",
        "4. J5.5 (DIR del AS5600) va a GND: fija el sentido de giro.",
        "5. Los nombres de pin siguen el NUMERO DE PAD de la placa (J6/J7: pad 1 VIN ... pad 5 XSHUT; J5: pad 1 VCC ... pad 5 DIR). Compararlos con la serigrafia al cablear.",
        "6. J10 buzzer: pad 1 GND, pad 2 I/O (IO39), pad 3 VCC (3V3). Verificar con el modulo real.",
        "7. J12: IO57, IO38, GND. IO68/IO69 son HDMI (HDMI_CKN/CKP): NO usar. IO41 y IO38 (switch_fuente) no son un paro real.",
        "8. LED: IO55/IO56 -> 330 ohm -> anodo (J8.1/J9.1); catodo (J8.2/J9.2) a GND. Activo en alto.",
        "PENDIENTE (no esta en la placa): pull-downs 10k en ENA/ENB, resistencias serie en encoders.",
    ]
    for i, t in enumerate(notas):
        h.texto(t, 12, 232 + i * 5.2, 1.27, i == 0)

    # ---- ensamblar archivo
    out = "(kicad_sch\n\t(version 20250610)\n\t(generator \"eeschema\")\n\t(generator_version \"9.99\")\n"
    out += f'\t(uuid "{ROOT}")\n\t(paper "A3")\n'
    out += ('\t(title_block (title "Carrito Ackermann - PCB logica") (date "2026-10-06") '
            '(rev "cotizacion_3") (company "UMNG - Electronica Digital") '
            '(comment 1 "Esquematico derivado de netlist_carrito.json (26 redes, 27 componentes)") '
            '(comment 2 "Debe coincidir pad por pad con PCB_carrito_final.kicad_pcb"))\n')
    out += "\t(lib_symbols\n" + "\n".join(lib_txt.values()) + "\n\t)\n"
    out += "\n".join(h.cuerpo) + "\n"
    out += '\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)\n'
    open(ruta_sch, "w", encoding="utf-8").write(out)
    # biblioteca con los simbolos propios, para que KiCad los resuelva
    propios = [v.replace('(symbol "Carrito:', '(symbol "', 1) for k, v in lib_txt.items() if k.startswith("Carrito:")]
    cabecera = ('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "kicad_symbol_editor")\n'
                '\t(generator_version "10.0")\n')
    lib = cabecera + "\n".join(propios) + "\n)\n"
    import os
    open(os.path.join(os.path.dirname(os.path.abspath(ruta_sch)), "Carrito.kicad_sym"), "w", encoding="utf-8").write(lib)
    print("escrito", ruta_sch, "-", len(out), "bytes")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
