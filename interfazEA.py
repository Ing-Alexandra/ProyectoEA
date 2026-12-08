import math
import random
import tkinter as tk
from tkinter import messagebox, simpledialog

import serial
import serial.tools.list_ports
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageTk

LANCZOS = getattr(Image, "Resampling", Image).LANCZOS
W, H = 1040, 688
BAUDIOS = 9600

# Paleta
FONDO_A = (201, 173, 194)       # degradado exterior
FONDO_B = (219, 194, 207)
CREMA = (244, 235, 223)         # ventana y botones
ROSA_TARJETA = (221, 201, 208)  # tarjetas claras
MAUVE = (150, 122, 146)
CUBO_A = (221, 201, 200)           # tarjeta del cubo (morado)
CUBO_B = (221, 201, 200)
TINTA = (90, 66, 88)            # texto e iconos
CORAL = (222, 86, 106)
AMBAR = (240, 176, 72)
MENTA = (94, 177, 176)


def hexa(c):
    return "#%02X%02X%02X" % c


FUENTE = "Segoe UI"

VENT_BOX = (22, 22, W - 22, H - 22)
CUBO_BOX = (50, 98, W - 50, 388)
EFECTOS_BOX = (50, 402, 650, 638)
PRUEBAS_BOX = (666, 402, W - 50, 638)

POWER_BOX = (W - 50 - 36, 46, W - 50, 82)
CONECTAR_BOX = (POWER_BOX[0] - 10 - 112, 46, POWER_BOX[0] - 10, 82)
PORT_BOX = (CONECTAR_BOX[0] - 10 - 176, 46, CONECTAR_BOX[0] - 10, 82)

RW, RH = 440, 290                       # zona donde se dibuja el cubo
CUBO_POS = (CUBO_BOX[0] + (CUBO_BOX[2] - CUBO_BOX[0] - RW) // 2, CUBO_BOX[1])

BTN = 64                                # imagen de cada boton
DIAM = 54                               # diametro del circulo

# velocidad de la vista previa (el llenado real tarda casi un minuto)
PREV_VEL = {9: 8.0}


def fuente(px, negrita=True):
    return (FUENTE, -px, "bold" if negrita else "normal")

class Matriz:
    """Cubo 8x8x8. Indice = (z * 8 + y) * 8 + x."""

    def __init__(self):
        self.d = bytearray(512)

    def limpiar(self):
        self.d = bytearray(512)

    def todo(self):
        self.d = bytearray(b"\x01") * 512

    def led(self, x, y, z):
        x, y, z = int(x), int(y), int(z)
        if 0 <= x < 8 and 0 <= y < 8 and 0 <= z < 8:
            self.d[(z * 8 + y) * 8 + x] = 1

    def ver(self, ms):
        return bytes(self.d), ms


def plano(m, eje, valor):
    """Enciende el plano donde la coordenada 'eje' (0=x, 1=y, 2=z) vale 'valor'."""
    for z in range(8):
        for y in range(8):
            for x in range(8):
                if (x, y, z)[eje] == valor:
                    m.led(x, y, z)


def sim_pisos(m, _):
    for piso in range(8):
        m.limpiar()
        plano(m, 2, piso)
        yield m.ver(500)


def sim_filas(m, _):
    for fila in range(8):
        m.limpiar()
        plano(m, 0, fila)
        yield m.ver(500)


def sim_columnas(m, _):
    for col in range(8):
        m.limpiar()
        plano(m, 1, col)
        yield m.ver(500)


def sim_piso_esp(m, v):
    plano(m, 2, v)
    yield m.ver(3000)


def sim_fila_esp(m, v):
    plano(m, 0, v)
    yield m.ver(3000)


def sim_columna_esp(m, v):
    plano(m, 1, v)
    yield m.ver(3000)


def sim_todo(m, _):
    m.todo()
    while True:                      # se queda encendido hasta apagar
        yield m.ver(200)


def sim_llenado(m, _):
    m.limpiar()
    for z in range(8):
        for y in range(8):
            for x in range(8):
                m.led(x, y, z)
                yield m.ver(100)
    yield m.ver(1000)


def sim_lluvia(m, _=None):
    gotas = [[random.randrange(8), random.randrange(8), random.randrange(8)]
             for _i in range(20)]
    for _frame in range(70):
        m.limpiar()
        for g in gotas:
            x, y, z = g
            m.led(x, y, z)
            if z < 7:
                m.led(x, y, z + 1)
            if z == 0:
                g[0], g[1], g[2] = random.randrange(8), random.randrange(8), 7
            else:
                g[2] -= 1
        yield m.ver(70)


def sim_explosion(m, _=None):
    def dist(x, y, z):
        return abs(x - 3) + abs(y - 3) + abs(z - 3)

    for radio in range(13):
        m.limpiar()
        for z in range(8):
            for y in range(8):
                for x in range(8):
                    if dist(x, y, z) == radio:
                        m.led(x, y, z)
        yield m.ver(100)

    m.todo()
    yield m.ver(250)

    for radio in range(12, -1, -1):
        m.limpiar()
        for z in range(8):
            for y in range(8):
                for x in range(8):
                    if dist(x, y, z) >= radio:
                        m.led(x, y, z)
        yield m.ver(80)
    m.limpiar()


def sim_lluvia_explosion(m, _):
    m.limpiar()
    yield from sim_lluvia(m)
    yield m.ver(300)
    yield from sim_explosion(m)
    yield m.ver(300)
    yield from sim_lluvia(m)


def sim_onda_diagonal(m, _):
    for _vuelta in range(3):
        for fase in range(22):
            m.limpiar()
            for z in range(8):
                for y in range(8):
                    for x in range(8):
                        if (x + y + z) in (fase, fase - 1, fase - 2):
                            m.led(x, y, z)
            yield m.ver(65)
        for fase in range(21, -1, -1):
            m.limpiar()
            for z in range(8):
                for y in range(8):
                    for x in range(8):
                        if (x + y + z) in (fase, fase + 1, fase + 2):
                            m.led(x, y, z)
            yield m.ver(65)


def sim_cubos(m, _):
    def frame(radio):
        m.limpiar()
        for z in range(8):
            for y in range(8):
                for x in range(8):
                    dist = max(abs(x - 3), abs(y - 3), abs(z - 3))
                    if dist in (radio, radio + 1):
                        m.led(x, y, z)
        return m.ver(180)

    for _rep in range(4):
        for radio in range(4):
            yield frame(radio)
        for radio in range(3, -1, -1):
            yield frame(radio)


def sim_tormenta(m, _):
    for _evento in range(28):
        cx, cy, cz = (random.randrange(8) for _i in range(3))
        m.todo()
        yield m.ver(35)
        m.limpiar()

        for radio in range(4):
            m.limpiar()
            for z in range(8):
                for y in range(8):
                    for x in range(8):
                        dist = abs(x - cx) + abs(y - cy) + abs(z - cz)
                        if dist in (radio, radio + 1):
                            m.led(x, y, z)
            yield m.ver(65)

        for _chispa in range(5):
            m.limpiar()
            for _led in range(45):
                m.led(random.randrange(8), random.randrange(8), random.randrange(8))
            yield m.ver(45)

        m.limpiar()
        yield m.ver(30)


CORAZON = [0b00000000, 0b00011000, 0b00111100, 0b01111110,
           0b11111111, 0b11111111, 0b11111111, 0b01100110]


def corazon_volumen(m, y0, y1):
    for y in range(y0, y1 + 1):
        for z in range(8):
            for x in range(8):
                if (CORAZON[z] >> x) & 1:
                    m.led(x, y, z)


def corazon_girado(m, ang):
    c, s = math.cos(ang), math.sin(ang)
    for z in range(8):
        for u in range(8):
            if (CORAZON[z] >> u) & 1:
                d = u - 3.5
                m.led(3.5 + d * c + 0.5, 3.5 + d * s + 0.5, z)


def sim_corazones(m, _):
    for i in range(14):                      # cruza el cubo
        y = i if i < 8 else 14 - i
        m.limpiar()
        corazon_volumen(m, y, y)
        yield m.ver(90)

    for paso in range(48):                   # gira dos vueltas
        m.limpiar()
        corazon_girado(m, paso * 0.2618)
        yield m.ver(60)

    for _latido in range(4):                 # late en 3D
        for g in (2, 4, 6, 8, 6, 4, 2):
            y0 = 4 - g // 2
            m.limpiar()
            corazon_volumen(m, y0, y0 + g - 1)
            yield m.ver(80)


def en_cascara(x, y, z, cx, cy, cz, r):
    d2 = (x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2
    return r * r - r < d2 <= r * r + r


def sim_fuegos(m, _):
    for _cohete in range(5):
        cx, cy, cz = random.randrange(1, 7), random.randrange(1, 7), random.randrange(4, 7)

        for z in range(cz + 1):
            m.limpiar()
            m.led(cx, cy, z)
            if z > 0:
                m.led(cx, cy, z - 1)
            yield m.ver(55)

        for r in range(1, 5):
            m.limpiar()
            for z in range(8):
                for y in range(8):
                    for x in range(8):
                        if en_cascara(x, y, z, cx, cy, cz, r):
                            m.led(x, y, z)
            yield m.ver(90)

        for caida in range(1, 6):
            m.limpiar()
            for z in range(8):
                for y in range(8):
                    for x in range(8):
                        if (z - caida >= 0 and en_cascara(x, y, z, cx, cy, cz, 4)
                                and random.randrange(3) != 0):
                            m.led(x, y, z - caida)
            yield m.ver(90)

        m.limpiar()
        yield m.ver(150)


def sim_ondas(m, _):
    for t in range(90):
        m.limpiar()
        fase = t * 0.35
        for y in range(8):
            for x in range(8):
                dist = math.hypot(x - 3.5, y - 3.5)
                alt = 3.5 + 3.5 * math.sin(dist * 1.1 - fase)
                m.led(x, y, alt + 0.5)
        yield m.ver(60)


def plano_girado(m, ang, torsion):
    for z in range(8):
        a = ang + z * torsion
        c, s = math.cos(a), math.sin(a)
        for i in range(-7, 8):
            d = i * 0.5
            m.led(3.5 + d * c + 0.5, 3.5 + d * s + 0.5, z)


def sim_aspas(m, _):
    for paso in range(36):
        m.limpiar()
        plano_girado(m, paso * 0.2618, 0)
        yield m.ver(60)
    for paso in range(36):
        m.limpiar()
        plano_girado(m, paso * 0.2618, 0.35)
        yield m.ver(60)


def esfera(m, R):
    m.limpiar()
    minimo, maximo = (R - 1) ** 2, (R + 1) ** 2
    for z in range(8):
        for y in range(8):
            for x in range(8):
                d2 = (2 * x - 7) ** 2 + (2 * y - 7) ** 2 + (2 * z - 7) ** 2
                if minimo <= d2 <= maximo:
                    m.led(x, y, z)


def sim_esfera(m, _):
    for _rep in range(3):
        for R in range(1, 13):
            esfera(m, R)
            yield m.ver(50)
        for R in range(11, 1, -1):
            esfera(m, R)
            yield m.ver(50)


def sim_rebote(m, _):
    px, py, pz = 0, 2, 4
    vx, vy, vz = 1, 1, -1
    for paso in range(130):
        m.limpiar()
        for dz in range(2):
            for dy in range(2):
                for dx in range(2):
                    m.led(px + dx, py + dy, pz + dz)
        yield m.ver(70)

        px += vx
        if px <= 0 or px >= 6:
            vx = -vx
        if paso % 3 != 0:
            py += vy
            if py <= 0 or py >= 6:
                vy = -vy
        if paso % 2 == 0:
            pz += vz
            if pz <= 0 or pz >= 6:
                vz = -vz

def _l(d, pts, w, fg):
    d.line(pts, fill=fg, width=w, joint="curve")
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=fg)


def ico_corazon(d, cx, cy, r, w, fg, bg):
    k = r / 17.0
    pts = []
    for i in range(90):
        t = 2 * math.pi * i / 90
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * k, cy - (y + 2.5) * k))
    d.polygon(pts, fill=fg)


def ico_fuegos(d, cx, cy, r, w, fg, bg):
    for i in range(10):
        a = 2 * math.pi * i / 10 - math.pi / 2
        largo = 0.95 * r if i % 2 == 0 else 0.68 * r
        _l(d, [(cx + 0.3 * r * math.cos(a), cy + 0.3 * r * math.sin(a)),
               (cx + largo * math.cos(a), cy + largo * math.sin(a))], w, fg)
    d.ellipse((cx - 0.14 * r, cy - 0.14 * r, cx + 0.14 * r, cy + 0.14 * r), fill=fg)


def ico_ondas(d, cx, cy, r, w, fg, bg):
    for fila in (-0.55, 0.0, 0.55):
        pts = []
        for i in range(41):
            u = i / 20.0 - 1
            pts.append((cx + u * 0.95 * r,
                        cy + fila * r + 0.2 * r * math.sin(u * math.pi * 1.7)))
        _l(d, pts, w, fg)


def ico_aspas(d, cx, cy, r, w, fg, bg):
    for k in range(3):
        a = 2 * math.pi * k / 3 - math.pi / 2
        pts = []
        for t in range(0, 360, 15):
            tt = math.radians(t)
            ex, ey = 0.5 * r * math.cos(tt), 0.2 * r * math.sin(tt)
            px = 0.52 * r * math.cos(a) + ex * math.cos(a) - ey * math.sin(a)
            py = 0.52 * r * math.sin(a) + ex * math.sin(a) + ey * math.cos(a)
            pts.append((cx + px, cy + py))
        d.polygon(pts, fill=fg)
    q = 0.17 * r
    d.ellipse((cx - q, cy - q, cx + q, cy + q), fill=bg, outline=fg, width=max(2, w // 2))


def ico_esfera(d, cx, cy, r, w, fg, bg):
    R = 0.95 * r
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=fg, width=w)
    d.ellipse((cx - R, cy - 0.34 * R, cx + R, cy + 0.34 * R), outline=fg, width=max(2, w - 2))
    d.ellipse((cx - 0.34 * R, cy - R, cx + 0.34 * R, cy + R), outline=fg, width=max(2, w - 2))


def ico_cubo(d, cx, cy, r, w, fg, bg):
    R = 0.95 * r
    v = [(cx + R * math.cos(math.radians(-90 + 60 * i)),
          cy + R * math.sin(math.radians(-90 + 60 * i))) for i in range(6)]
    _l(d, v + [v[0]], w, fg)
    for i in (1, 3, 5):
        _l(d, [(cx, cy), v[i]], w, fg)


def _gota(d, x, y, s, fg):
    """Gota de lluvia con punta arriba; (x, y) = centro aproximado."""
    punta = (x, y - 1.4 * s)
    cy, R = y + 0.4 * s, 0.8 * s
    beta = math.degrees(math.acos(R / (1.8 * s)))
    pts = [punta]
    for i in range(0, 41):
        th = math.radians(beta + (360 - 2 * beta) * i / 40)
        pts.append((x + R * math.sin(th), cy - R * math.cos(th)))
    d.polygon(pts, fill=fg)


def ico_lluvia(d, cx, cy, r, w, fg, bg):
    for dx, dy, k in ((0.0, -0.5, 0.36), (-0.62, 0.0, 0.3), (0.62, 0.0, 0.3),
                      (-0.3, 0.6, 0.3), (0.3, 0.6, 0.3)):
        _gota(d, cx + dx * r, cy + dy * r, k * r, fg)



def ico_onda(d, cx, cy, r, w, fg, bg):
    u = math.sqrt(0.5)
    for o in (-0.62, 0.0, 0.62):
        px, py = cx + u * o * r, cy + u * o * r
        hl = math.sqrt(max(0.0, 1 - o * o)) * 0.92 * r
        _l(d, [(px - u * hl, py + u * hl), (px + u * hl, py - u * hl)], w, fg)


def ico_cubos(d, cx, cy, r, w, fg, bg):
    for a in (0.95, 0.62):
        d.rectangle((cx - a * r, cy - a * r, cx + a * r, cy + a * r), outline=fg, width=w)
    a = 0.28 * r
    d.rectangle((cx - a, cy - a, cx + a, cy + a), fill=fg)


def ico_tormenta(d, cx, cy, r, w, fg, bg):
    rel = [(0.16, -1), (-0.53, 0.1), (-0.05, 0.1), (-0.26, 1),
           (0.58, -0.21), (0.1, -0.21), (0.42, -1)]
    d.polygon([(cx + x * r, cy + y * r) for x, y in rel], fill=fg)


def _puntos(d, cx, cy, r, w, fg, llenos):
    paso, rad = 0.66 * r, 0.2 * r
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            x, y = cx + i * paso, cy + j * paso
            caja = (x - rad, y - rad, x + rad, y + rad)
            if llenos(i, j):
                d.ellipse(caja, fill=fg)
            else:
                d.ellipse(caja, outline=fg, width=max(2, w // 2))


def ico_llenado(d, cx, cy, r, w, fg, bg):
    _puntos(d, cx, cy, r, w, fg, lambda i, j: j >= 0)


def ico_todo(d, cx, cy, r, w, fg, bg):
    _puntos(d, cx, cy, r, w, fg, lambda i, j: True)


def ico_fila_esp(d, cx, cy, r, w, fg, bg):
    _puntos(d, cx, cy, r, w, fg, lambda i, j: j == -1)


def ico_col_esp(d, cx, cy, r, w, fg, bg):
    _puntos(d, cx, cy, r, w, fg, lambda i, j: i == -1)


def _rombo(cx, cy, r, o):
    return [(cx - 0.95 * r, cy + o), (cx, cy + o - 0.32 * r),
            (cx + 0.95 * r, cy + o), (cx, cy + o + 0.32 * r)]


def ico_pisos(d, cx, cy, r, w, fg, bg, lleno=None):
    for o in (-0.6, 0.0, 0.6):
        pts = _rombo(cx, cy, r, o * r)
        if lleno == o:
            d.polygon(pts, fill=fg)
        else:
            _l(d, pts + [pts[0]], w, fg)


def ico_piso_esp(d, cx, cy, r, w, fg, bg):
    ico_pisos(d, cx, cy, r, w, fg, bg, lleno=0.0)


def ico_filas(d, cx, cy, r, w, fg, bg):
    for f in (-0.55, 0.0, 0.55):
        _l(d, [(cx - 0.85 * r, cy + f * r), (cx + 0.85 * r, cy + f * r)], w, fg)


def ico_columnas(d, cx, cy, r, w, fg, bg):
    for f in (-0.55, 0.0, 0.55):
        _l(d, [(cx + f * r, cy - 0.85 * r), (cx + f * r, cy + 0.85 * r)], w, fg)


# (id Arduino, nombre, descripcion, icono, pide numero, simulacion)
EFECTOS = [
    (16, "Corazones", "Un corazón cruza el cubo, gira y late en 3D.", ico_corazon, None, sim_corazones),
    (17, "Fuegos artificiales", "Cohetes que suben, explotan y caen en chispas.", ico_fuegos, None, sim_fuegos),
    (18, "Ondas de agua", "Una superficie ondulante que se propaga desde el centro.", ico_ondas, None, sim_ondas),
    (19, "Aspas giratorias", "Un plano vertical que gira y se retuerce.", ico_aspas, None, sim_aspas),
    (20, "Esfera pulsante", "Una esfera que se expande y se contrae.", ico_esfera, None, sim_esfera),
    (21, "Cubo rebotando", "Un cubito que rebota por todo el espacio.", ico_cubo, None, sim_rebote),
    (10, "Lluvia y explosión", "Gotas que caen y una explosión que llena el cubo.", ico_lluvia, None, sim_lluvia_explosion),
    (12, "Onda diagonal", "Una onda que cruza el cubo en diagonal.", ico_onda, None, sim_onda_diagonal),
    (13, "Cubos concéntricos", "Paredes de cubos que se expanden y se contraen.", ico_cubos, None, sim_cubos),
    (15, "Tormenta de energía", "Destellos y descargas desde puntos al azar.", ico_tormenta, None, sim_tormenta),
    (9, "Llenado", "Se enciende LED por LED hasta llenar el cubo.", ico_llenado, None, sim_llenado),
    (8, "Todo encendido", "Los 512 LED encendidos hasta que presiones Apagar.", ico_todo, None, sim_todo),
]

PRUEBAS = [
    (1, "Probar pisos", "Enciende cada piso, uno por uno.", ico_pisos, None, sim_pisos),
    (2, "Probar filas", "Enciende cada fila, una por una.", ico_filas, None, sim_filas),
    (3, "Probar columnas", "Enciende cada columna, una por una.", ico_columnas, None, sim_columnas),
    (5, "Piso específico", "Enciende el piso que elijas (0 a 7).", ico_piso_esp, "el piso", sim_piso_esp),
    (6, "Fila específica", "Enciende la fila que elijas (0 a 7).", ico_fila_esp, "la fila", sim_fila_esp),
    (7, "Columna específica", "Enciende la columna que elijas (0 a 7).", ico_col_esp, "la columna", sim_columna_esp),
]

def gradiente(w, h, c1, c2, modo="diag"):
    g = Image.linear_gradient("L")
    mv = g.resize((w, h))
    mh = g.rotate(90, expand=True).resize((w, h))
    if modo == "h":
        mask = mh
    elif modo == "v":
        mask = mv
    else:
        mask = ImageChops.add(mh, mv, scale=2)
    return Image.composite(Image.new("RGB", (w, h), c2),
                           Image.new("RGB", (w, h), c1), mask)


def mascara_redondeada(w, h, r, ss=4):
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), radius=r * ss, fill=255)
    return m.resize((w, h), LANCZOS)


def _sombra(bg, box, r, dx, dy, color, blur, alpha):
    x0, y0, x1, y1 = box
    m = Image.new("L", bg.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((x0 + dx, y0 + dy, x1 + dx, y1 + dy), radius=r, fill=alpha)
    bg.paste(color, mask=m.filter(ImageFilter.GaussianBlur(blur)))


def _tarjeta(bg, box, r, cara):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if not isinstance(cara, Image.Image):
        cara = Image.new("RGB", (w, h), cara)
    bg.paste(cara, (x0, y0), mascara_redondeada(w, h, r))


def construir_fondo():
    bg = gradiente(W, H, FONDO_A, FONDO_B, "v")

    # ventana crema
    _sombra(bg, VENT_BOX, 30, 0, 10, (120, 90, 115), 16, 70)
    x0, y0, x1, y1 = VENT_BOX
    bg.paste(CREMA, (x0, y0), mascara_redondeada(x1 - x0, y1 - y0, 30))

    # tarjeta del cubo
    x0, y0, x1, y1 = CUBO_BOX
    cw, ch = x1 - x0, y1 - y0
    _tarjeta(bg, CUBO_BOX, 24, gradiente(cw, ch, CUBO_A, CUBO_B))

    # tarjetas de botones
    _tarjeta(bg, EFECTOS_BOX, 24, ROSA_TARJETA)
    _tarjeta(bg, PRUEBAS_BOX, 24, ROSA_TARJETA)
    return bg


def pastilla_plana(w, h, color):
    img = Image.new("RGBA", (w, h), tuple(color) + (0,))
    img.putalpha(mascara_redondeada(w, h, h // 2))
    return img


def _icono_power(d, cx, cy, r, w, color):
    d.arc((cx - r, cy - r, cx + r, cy + r), start=-50, end=230, fill=color, width=int(w))
    d.line((cx, cy - r - w / 2, cx, cy - 0.05 * r), fill=color, width=int(w))


def boton_power(hover=False):
    """Boton de apagar: circulo discreto, solo con contorno e icono."""
    d = POWER_BOX[2] - POWER_BOX[0]
    S = 4
    L = d * S
    capa = Image.new("RGBA", (L, L), (0, 0, 0, 0))
    dr = ImageDraw.Draw(capa)
    if hover:
        dr.ellipse((0, 0, L - 1, L - 1), fill=tuple(ROSA_TARJETA) + (255,))
    dr.ellipse((S, S, L - S, L - S), outline=tuple(MAUVE) + (255,), width=int(1.6 * S))
    _icono_power(dr, L / 2, L / 2 + S * 0.5, 7 * S, 2 * S, tuple(TINTA) + (255,))
    return capa.resize((d, d), LANCZOS)


def bases_boton():
    """Fondos planos del boton circular: normal, hover y seleccionado (x4)."""
    S = 4
    L = BTN * S
    c = L // 2
    r = DIAM * S // 2

    def disco(relleno, aro=None):
        capa = Image.new("RGBA", (L, L), (0, 0, 0, 0))
        dr = ImageDraw.Draw(capa)
        caja = (c - r, c - r, c + r, c + r)
        dr.ellipse(caja, fill=tuple(relleno) + (255,))
        if aro:
            dr.ellipse(caja, outline=tuple(aro) + (255,), width=int(2.2 * S))
        return capa

    # (fondo, color del icono, color "hueco" del icono)
    return [(disco(CREMA), TINTA, CREMA),
            (disco(CREMA, CORAL), TINTA, CREMA),
            (disco(CORAL), CREMA, CORAL)]


def imagenes_boton(drawer, bases):
    S = 4
    L = BTN * S
    salida = []
    for base, fg, hueco in bases:
        capa = Image.new("RGBA", (L, L), (0, 0, 0, 0))
        drawer(ImageDraw.Draw(capa), L // 2, L // 2, 15 * S, int(2.6 * S), fg, hueco)
        salida.append(Image.alpha_composite(base, capa).resize((BTN, BTN), LANCZOS))
    return salida


def distribucion():
    """Centro de cada boton: lista de (id, cx, cy)."""
    pos = []

    def cuadricula(box, cols, ids):
        x0, y0, x1, _ = box
        celda = (x1 - x0 - 24) / cols
        for k, num in enumerate(ids):
            fila, col = divmod(k, cols)
            pos.append((num, x0 + 12 + celda * (col + 0.5), y0 + 56 + fila * 100))

    cuadricula(EFECTOS_BOX, 6, [p[0] for p in EFECTOS])
    cuadricula(PRUEBAS_BOX, 3, [p[0] for p in PRUEBAS])
    return pos

class RenderCubo:
    U = 20.5        # pixeles por unidad
    F = 30.0        # distancia focal (perspectiva suave)
    ELEV = 0.50     # inclinacion de la camara

    def __init__(self, fondo):
        self.fondo = fondo
        self.pts = [(i % 8 - 3.5, (i // 8) % 8 - 3.5, i // 64 - 3.5) for i in range(512)]
        self.ce, self.se = math.cos(self.ELEV), math.sin(self.ELEV)
        esq = [(sx * 3.85, sy * 3.85, sz * 3.85)
               for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        self.esquinas = esq
        self.aristas = [(a, b) for a in range(8) for b in range(a + 1, 8)
                        if sum(1 for u, v in zip(esq[a], esq[b]) if u != v) == 1]

    def _proy(self, x, y, z, c, s):
        xr = x * c - y * s
        yr = x * s + y * c
        y2 = yr * self.ce - z * self.se
        z2 = yr * self.se + z * self.ce
        k = self.F / (self.F + y2)
        return RW / 2 + xr * k * self.U, RH / 2 + 4 - z2 * k * self.U, y2, k

    def render(self, datos, ang):
        c, s = math.cos(ang), math.sin(ang)
        img = self.fondo.copy()
        d = ImageDraw.Draw(img)

        # estructura del cubo (siempre visible, aunque este apagado)
        pe = [self._proy(x, y, z, c, s) for x, y, z in self.esquinas]
        for a, b in self.aristas:
            br = 1 - 0.45 * min(max(((pe[a][2] + pe[b][2]) / 2 + 5) / 10, 0), 1)
            d.line((pe[a][0], pe[a][1], pe[b][0], pe[b][1]),
                   fill=(int(140 * br), int(120 * br), int(190 * br)), width=1)

        proy = []
        for i, (x, y, z) in enumerate(self.pts):
            sx, sy, y2, k = self._proy(x, y, z, c, s)
            proy.append((y2, i, sx, sy, k))
        proy.sort(reverse=True)               # primero los lejanos

        # una sola pasada de lejos a cerca, con colores solidos (sin brillos)
        for y2, i, sx, sy, k in proy:
            if datos[i]:
                r = 4.0 * k
                d.ellipse((sx - r, sy - r, sx + r, sy + r),
                          fill=(50, 120, 255), outline=(30, 80, 205))
            else:
                br = 1 - 0.4 * min(max((y2 + 5) / 10, 0), 1)
                r = 2.0 * k
                d.ellipse((sx - r, sy - r, sx + r, sy + r),
                          fill=(int(168 * br), int(150 * br), int(214 * br)))
        return img


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CUBO DE LEDS")
        self.resizable(False, False)
        self.configure(bg=hexa(FONDO_B))

        self.ser = None
        self.puerto = ""
        self.hover = None
        self.angulo = 0.6
        self.girando = True
        self.sucio = True
        self._refs = []
        self.info = {p[0]: p for p in EFECTOS + PRUEBAS}

        # patron real (el que se envia al cubo)
        self.activo = None
        self.gen = None
        self.job = None
        self.datos = bytes(512)

        # vista previa al pasar el mouse
        self.prev_num = None
        self.prev_gen = None
        self.prev_job = None
        self.prev_datos = bytes(512)
        self.prev_val = 0
        self.hover_job = None

        self.cv = tk.Canvas(self, width=W, height=H, bg=hexa(FONDO_B),
                            highlightthickness=0, bd=0)
        self.cv.pack()

        self.fondo = construir_fondo()
        self._poner_imagen(0, 0, self.fondo, "nw")

        self._barra_superior()
        self._zona_cubo()
        self._botones()

        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self._render()

    def _poner_imagen(self, x, y, pil, anchor="center", tags=()):
        tk_img = ImageTk.PhotoImage(pil)
        self._refs.append(tk_img)
        return self.cv.create_image(x, y, image=tk_img, anchor=anchor, tags=tags), tk_img

    def _clicable(self, tag, accion, entra=None, sale=None):
        def al_entrar(_e):
            self.cv.config(cursor="hand2")
            if entra:
                entra()

        def al_salir(_e):
            self.cv.config(cursor="")
            if sale:
                sale()

        self.cv.tag_bind(tag, "<Button-1>", lambda _e: accion())
        self.cv.tag_bind(tag, "<Enter>", al_entrar)
        self.cv.tag_bind(tag, "<Leave>", al_salir)

    def _cancelar(self, job):
        if job is not None:
            self.after_cancel(job)

    def _barra_superior(self):
        self.cv.create_text(VENT_BOX[0] + 28, 64, text="CUBO DE LEDS", anchor="w",
                            fill=hexa(TINTA), font=fuente(22))

        # puerto
        px0, py0, px1, py1 = PORT_BOX
        cy = (py0 + py1) / 2
        self._poner_imagen(px0, py0, pastilla_plana(px1 - px0, py1 - py0, ROSA_TARJETA),
                           "nw", ("puerto",))
        self.punto = self.cv.create_oval(px0 + 16, cy - 4, px0 + 24, cy + 4,
                                         fill=hexa((190, 165, 185)), outline="",
                                         tags=("puerto",))
        self.t_puerto = self.cv.create_text(px0 + 34, cy, text="Puerto", anchor="w",
                                            fill=hexa(TINTA), font=fuente(13, False),
                                            tags=("puerto",))
        self.cv.create_polygon(px1 - 26, cy - 2, px1 - 17, cy - 2, px1 - 21.5, cy + 3,
                               fill=hexa(TINTA), outline="", tags=("puerto",))
        self._clicable("puerto", self._abrir_menu_puertos)

        # conectar
        cx0, cy0, cx1, cy1 = CONECTAR_BOX
        self._poner_imagen(cx0, cy0, pastilla_plana(cx1 - cx0, cy1 - cy0, MAUVE),
                           "nw", ("conectar",))
        self.t_conectar = self.cv.create_text((cx0 + cx1) / 2, (cy0 + cy1) / 2,
                                              text="Conectar", fill=hexa(CREMA),
                                              font=fuente(13, False), tags=("conectar",))
        self._clicable("conectar", self._alternar_conexion)

        # apagar (discreto)
        ax0, ay0, _, _ = POWER_BOX
        item, _ = self._poner_imagen(ax0, ay0, boton_power(False), "nw", ("apagar",))
        t_hover = ImageTk.PhotoImage(boton_power(True))
        t_normal = self._refs[-1]
        self._refs.append(t_hover)
        self._clicable("apagar", self._apagar,
                       lambda: self.cv.itemconfigure(item, image=t_hover),
                       lambda: self.cv.itemconfigure(item, image=t_normal))

    def _abrir_menu_puertos(self):
        puertos = [p.device for p in serial.tools.list_ports.comports()]
        menu = tk.Menu(self, tearoff=0)
        if not puertos:
            menu.add_command(label="(no hay puertos)", state="disabled")
        for p in puertos:
            menu.add_command(label=p, command=lambda p=p: self._elegir_puerto(p))
        x, y = self.winfo_pointerxy()
        try:
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def _elegir_puerto(self, p):
        self.puerto = p
        self.cv.itemconfigure(self.t_puerto, text=p)

    def _alternar_conexion(self):
        if self.ser:
            self.ser.close()
            self.ser = None
            self._conexion_visual("off")
            return
        if not self.puerto:
            messagebox.showwarning("Sin puerto", "Elige primero el puerto del Arduino.")
            return
        try:
            self.ser = serial.Serial(self.puerto, BAUDIOS, timeout=1)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir el puerto:\n{e}")
            return
        self._conexion_visual("espera")        # el Arduino se reinicia al conectar
        self.after(2000, lambda: self._conexion_visual("on") if self.ser else None)

    def _conexion_visual(self, estado):
        texto = {"off": "Conectar", "espera": "Conectando…", "on": "Desconectar"}[estado]
        color = hexa(MENTA) if estado == "on" else hexa((190, 165, 185))
        self.cv.itemconfigure(self.t_conectar, text=texto)
        self.cv.itemconfigure(self.punto, fill=color)

    def _zona_cubo(self):
        x0, y0 = CUBO_POS
        fondo_cubo = self.fondo.crop((x0, y0, x0 + RW, y0 + RH))
        self.render3d = RenderCubo(fondo_cubo)
        _, self.cubo_tk = self._poner_imagen(
            x0, y0, self.render3d.render(self.datos, self.angulo), "nw", ("cubo",))
        self.cv.tag_bind("cubo", "<Button-1>", lambda _e: self._alternar_giro())

    def _alternar_giro(self):
        self.girando = not self.girando

    def _render(self):
        if self.girando:
            self.angulo += 0.016
            self.sucio = True
        if self.sucio:
            datos = self.prev_datos if self.prev_num is not None else self.datos
            self.cubo_tk.paste(self.render3d.render(datos, self.angulo))
            self.sucio = False
        self.after(40, self._render)

    def _botones(self):
        bases = bases_boton()
        self.btn_imgs, self.btn_item, self.btn_lbl = {}, {}, {}

        for num, cx, cy in distribucion():
            nombre, _desc, icono, _pide, _sim = self.info[num][1:]
            tk_imgs = []
            for pil in imagenes_boton(icono, bases):
                t = ImageTk.PhotoImage(pil)
                self._refs.append(t)
                tk_imgs.append(t)
            self.btn_imgs[num] = tk_imgs

            tag = f"b{num}"
            self.btn_item[num] = self.cv.create_image(cx, cy, image=tk_imgs[0], tags=(tag,))
            self.btn_lbl[num] = self.cv.create_text(
                cx, cy + DIAM // 2 + 8, text=nombre, anchor="n", justify="center",
                width=92, fill=hexa(TINTA), font=fuente(12, False), tags=(tag,))
            self._clicable(tag, lambda n=num: self._elegir(n),
                           lambda n=num: self._hover_entra(n), self._hover_sale)

    def _refrescar_botones(self):
        for num, item in self.btn_item.items():
            estado = 2 if self.activo == num else (1 if self.hover == num else 0)
            self.cv.itemconfigure(item, image=self.btn_imgs[num][estado])
            self.cv.itemconfigure(self.btn_lbl[num],
                                  fill=hexa(CORAL if self.activo == num else TINTA))

    def _hover_entra(self, num):
        self.hover = num
        self._refrescar_botones()
        self._cancelar(self.hover_job)
        self.hover_job = self.after(120, lambda: self._iniciar_preview(num))

    def _hover_sale(self):
        self.hover = None
        self._cancelar(self.hover_job)
        self.hover_job = None
        self._parar_preview()
        self._refrescar_botones()

    def _iniciar_preview(self, num):
        self.hover_job = None
        self.prev_num = num
        self.prev_val = 0
        self._nuevo_gen_preview()
        self._paso_preview()

    def _nuevo_gen_preview(self):
        _n, _nombre, _desc, _ico, pide, sim = self.info[self.prev_num]
        self.prev_gen = sim(Matriz(), self.prev_val if pide else None)
        self.prev_val = (self.prev_val + 1) % 8

    def _paso_preview(self):
        if self.prev_num is None:
            return
        try:
            self.prev_datos, ms = next(self.prev_gen)
        except StopIteration:                    # reinicia con una breve pausa
            self._nuevo_gen_preview()
            self.prev_datos, ms = bytes(512), 300
        self.sucio = True
        vel = PREV_VEL.get(self.prev_num, 1.0)
        self.prev_job = self.after(max(1, int(ms / vel)), self._paso_preview)

    def _parar_preview(self):
        self._cancelar(self.prev_job)
        self.prev_job = None
        self.prev_num = None
        self.prev_gen = None
        self.prev_datos = bytes(512)
        self.sucio = True

    def _elegir(self, num):
        _num, nombre, _desc, _icono, pide, sim = self.info[num]
        valor = None
        if pide:
            valor = simpledialog.askinteger(nombre, f"Introduce {pide} (0 a 7):",
                                            minvalue=0, maxvalue=7, parent=self)
            if valor is None:
                return

        self._cancelar(self.hover_job)
        self.hover_job = None
        self._parar_preview()
        self._parar_sim()
        self.activo = num
        self.gen = sim(Matriz(), valor)
        self._refrescar_botones()
        self._paso_sim()
        self._enviar(num, valor)

    def _paso_sim(self):
        if self.gen is None:
            return
        try:
            self.datos, ms = next(self.gen)
        except StopIteration:
            self._parar_sim()
            return
        self.sucio = True
        self.job = self.after(max(1, int(ms)), self._paso_sim)

    def _parar_sim(self):
        self._cancelar(self.job)
        self.job = None
        self.gen = None
        self.activo = None
        self.datos = bytes(512)
        self.sucio = True
        self._refrescar_botones()

    def _apagar(self):
        self._cancelar(self.hover_job)
        self.hover_job = None
        self._parar_preview()
        self._parar_sim()
        self._enviar(0)


    def _enviar(self, num, valor=None):
        if not self.ser:
            return
        try:
            self.ser.write(f"{num}\n".encode())
            if valor is not None:
                # el Arduino primero pide el numero y luego lo espera
                self.after(400, lambda: self._enviar_valor(valor))
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _enviar_valor(self, valor):
        try:
            if self.ser:
                self.ser.write(f"{valor}\n".encode())
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _cerrar(self):
        for job in (self.job, self.prev_job, self.hover_job):
            self._cancelar(job)
        if self.ser:
            self.ser.close()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()