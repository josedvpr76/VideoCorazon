"""
Renderiza la animación del corazón de partículas directamente a un video MP4.
No abre ninguna ventana ni usa turtle/tkinter: dibuja cada frame con OpenCV,
así que es rápido y la duración es exacta.

Requisitos:  pip install opencv-python numpy pillow
Opcional:    ffmpeg instalado (convierte el video a H.264 para que se vea en
             cualquier reproductor, celular y redes sociales).
"""
import math
import os
import random
import shutil
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------- Configuración ----------
FRASE = "Te Amo Maye"
DURACION = 60              # segundos (mínimo 1 minuto)
FPS = 30
W, H = 800, 700
CX, CY = 400, 270
ESC = 14
N_BORDE = 520
N_RELLENO = 520
N_CHISPAS = 45
N_ESTRELLAS = 90
SALIDA = "corazon_morado.mp4"

BG = (13, 0, 8)            # BGR del fondo (#08000d)
TONOS = [(140, 30, 255), (180, 80, 255), (210, 150, 255), (240, 225, 255)]  # RGB
NIV = 24

random.seed(7)
np.random.seed(7)

# ---------- Paleta (guardada en BGR para OpenCV) ----------
PAL = [
    [tuple(int(c * (0.12 + 0.88 * n / (NIV - 1))) for c in (t[2], t[1], t[0]))
     for n in range(NIV)]
    for t in TONOS
]


def punto_corazon(t):
    x = 16 * math.sin(t) ** 3
    y = (13 * math.cos(t) - 5 * math.cos(2 * t)
         - 2 * math.cos(3 * t) - math.cos(4 * t))
    return x, y


# ---------- Partículas del corazón (arrays para calcular todo de golpe) ----------
NB = 12
N = N_BORDE + N_RELLENO
bx = np.zeros(N); by = np.zeros(N); rad = np.zeros(N)
fase = np.random.uniform(0, math.tau, N)
vel = np.random.uniform(1.2, 3.0, N)
amp = np.random.uniform(0.5, 1.8, N)
tono = np.zeros(N, dtype=int)
cub = np.zeros(N, dtype=int)
glow_on = np.zeros(N, dtype=bool)

for i in range(N):
    t = random.uniform(0, math.tau)
    x, y = punto_corazon(t)
    if i < N_BORDE:
        k = random.uniform(0.96, 1.02)
        tono[i] = random.choice((0, 0, 1))
        rad[i] = random.uniform(2.3, 3.8)
        glow_on[i] = random.random() < 0.4
    else:
        k = math.sqrt(random.random()) * 0.93
        tono[i] = 1 if k > 0.6 else (2 if k > 0.3 else 3)
        rad[i] = random.uniform(1.6, 3.0)
    bx[i], by[i] = x * k, y * k
    cub[i] = min(NB - 1, int((1 - k) * NB)) if k <= 1 else 0

# ---------- Chispas ----------
def nueva_chispa(inicial=False):
    t = random.uniform(0, math.tau)
    x, y = punto_corazon(t)
    return [
        x * ESC * random.uniform(0.2, 1.0),
        CY - y * ESC * random.uniform(0.4, 1.0) - (random.uniform(0, 220) if inicial else 0),
        random.uniform(0.5, 1.4) * 60,       # px por segundo
        random.uniform(0, math.tau),
        random.uniform(0.8, 1.8),
    ]


chispas = [nueva_chispa(True) for _ in range(N_CHISPAS)]

# ---------- Estrellas ----------
est_x = np.random.randint(0, W, N_ESTRELLAS)
est_y = np.random.randint(0, H, N_ESTRELLAS)
est_r = np.random.choice([0.6, 0.8, 1.0, 1.3], N_ESTRELLAS)
est_f = np.random.uniform(0, math.tau, N_ESTRELLAS)
est_v = np.random.uniform(0.4, 1.6, N_ESTRELLAS)

# ---------- Texto (se dibuja una vez como máscara) ----------
def cargar_fuente(tam):
    rutas = [
        "C:/Windows/Fonts/georgiaz.ttf",
        "/System/Library/Fonts/Supplemental/Georgia Bold Italic.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerifCondensed-BoldItalic.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    ]
    for r in rutas:
        if os.path.exists(r):
            return ImageFont.truetype(r, tam)
    return ImageFont.load_default(size=tam)


mascara_img = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(mascara_img)
d.text((CX, 610), FRASE, font=cargar_fuente(46), fill=255, anchor="mm")
mask = np.asarray(mascara_img, dtype=np.float32)[..., None] / 255.0
mask_glow = cv2.GaussianBlur(mask[..., 0], (0, 0), 7)[..., None]

SH = 4                      # subpíxel para movimiento suave
S = 1 << SH


def circulo(img, x, y, r, color):
    cv2.circle(img, (int(x * S), int(y * S)), max(1, int(r * S)),
               color, -1, cv2.LINE_AA, SH)


def render(frame_idx):
    t = frame_idx / FPS
    ciclo = (t * 0.7) % 1.0

    # pulso del latido por cubo
    pulsos = np.empty(NB)
    for b in range(NB):
        c = (ciclo - 0.10 * (1 - b / NB)) % 1.0
        pulsos[b] = (math.exp(-((c - 0.12) * 7) ** 2) * 0.055
                     + math.exp(-((c - 0.34) * 7) ** 2) * 0.035)
    pu = pulsos[cub]

    s = ESC * (1 + pu)
    a = t * vel + fase
    xs = CX + bx * s + np.sin(a) * amp
    ys = CY - by * s + np.cos(a) * amp
    rs = rad * (1 + pu * 2.5)
    lvl = ((0.55 + 0.45 * np.sin(t * 2.5 + fase)) * (NIV - 1) + pu * 35).astype(int)
    lvl = np.clip(lvl, 0, NIV - 1)

    capa = np.zeros((H, W, 3), np.uint8)
    halo = np.zeros((H, W, 3), np.uint8)

    # estrellas
    br = 0.5 + 0.5 * np.sin(t * est_v + est_f)
    for i in range(N_ESTRELLAS):
        circulo(capa, est_x[i], est_y[i], est_r[i], PAL[2][int(1 + br[i] * 8)])

    # halos del contorno
    color_halo = PAL[0][8]
    for i in np.nonzero(glow_on)[0]:
        circulo(halo, xs[i], ys[i], rs[i] * 2.6, color_halo)

    # chispas
    for c in chispas:
        c[1] -= c[2] / FPS
        c[0] += math.sin(t * 2 + c[3]) * 0.5 * (60 / FPS)
        vida = (c[1] - 30) / (CY + 20)
        if vida <= 0:
            c[:] = nueva_chispa()
            vida = 1
        circulo(capa, c[0], c[1], c[4], PAL[2][max(0, min(NIV - 1, int(vida * (NIV - 1))))])

    # partículas del corazón
    for i in range(N):
        circulo(capa, xs[i], ys[i], rs[i], PAL[tono[i]][lvl[i]])

    # halo difuso + capa de partículas sobre el fondo
    halo = cv2.GaussianBlur(halo, (0, 0), 7)
    img = np.empty((H, W, 3), np.uint8)
    img[:] = BG
    img = cv2.add(img, halo)
    img = cv2.add(img, capa)

    # texto con brillo que late
    brillo = int(16 + 7 * math.sin(t * 2.2) + pulsos[0] * 12)
    brillo = max(0, min(NIV - 1, brillo))
    col_txt = np.array(PAL[2][brillo], np.float32)
    col_glow = np.array(PAL[0][max(0, brillo - 6)], np.float32)
    f = img.astype(np.float32)
    f += mask_glow * col_glow * 0.9
    f = f * (1 - mask) + mask * col_txt
    return np.clip(f, 0, 255).astype(np.uint8)


def main():
    total = DURACION * FPS
    tmp = "_tmp_" + SALIDA
    out = cv2.VideoWriter(tmp, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    for i in range(total):
        out.write(render(i))
        if i % FPS == 0:
            print(f"\rRenderizando: {i // FPS}/{DURACION} s", end="", flush=True)
    out.release()
    print()

    # Re-codificar a H.264 si hay ffmpeg (mejor compatibilidad)
    if shutil.which("ffmpeg"):
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", tmp,
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
             "-movflags", "+faststart", SALIDA],
            check=True)
        os.remove(tmp)
    else:
        os.replace(tmp, SALIDA)
    print(f"Video creado: {SALIDA} ({DURACION} s, {FPS} fps)")


if __name__ == "__main__":
    main()