import math
import random
import time
import tkinter as tk

# ---------- Configuración ----------
FRASE = "Te Amo Maye"
W, H = 800, 700
CX, CY = 400, 270          # posición del centro del corazón
ESC = 14                   # tamaño del corazón
N_BORDE = 520              # partículas del contorno
N_RELLENO = 520            # partículas del interior
N_CHISPAS = 45             # chispas que suben
N_ESTRELLAS = 90           # estrellas de fondo
FPS_MS = 16                # ~60 fps

BG = "#08000d"

# ---------- Paleta precalculada (evita calcular colores cada frame) ----------
TONOS = [(140, 30, 255), (180, 80, 255), (210, 150, 255), (240, 225, 255)]
NIV = 24


def hexcol(rgb, f):
    return "#%02x%02x%02x" % (int(rgb[0] * f), int(rgb[1] * f), int(rgb[2] * f))


PAL = [[hexcol(t, 0.12 + 0.88 * n / (NIV - 1)) for n in range(NIV)] for t in TONOS]

# ---------- Ventana ----------
root = tk.Tk()
root.title("Para Maye")
root.resizable(False, False)
canvas = tk.Canvas(root, width=W, height=H, bg=BG, highlightthickness=0)
canvas.pack()


def punto_corazon(t):
    x = 16 * math.sin(t) ** 3
    y = (13 * math.cos(t)
         - 5 * math.cos(2 * t)
         - 2 * math.cos(3 * t)
         - math.cos(4 * t))
    return x, y


# ---------- Estrellas de fondo ----------
estrellas = []
for _ in range(N_ESTRELLAS):
    x, y = random.randint(0, W), random.randint(0, H)
    r = random.choice((0.6, 0.8, 1.0, 1.3))
    it = canvas.create_oval(x - r, y - r, x + r, y + r,
                            fill=PAL[2][random.randint(2, 8)], outline="")
    estrellas.append(it)

# ---------- Partículas del corazón ----------
NB = 12  # cubos de distancia para que la onda del latido viaje desde el centro
particulas = []
glows = []

for i in range(N_BORDE + N_RELLENO):
    t = random.uniform(0, math.tau)
    x, y = punto_corazon(t)
    if i < N_BORDE:
        k = random.uniform(0.96, 1.02)           # contorno
        tono = random.choice((0, 0, 1))
        rad = random.uniform(2.3, 3.8)
    else:
        k = math.sqrt(random.random()) * 0.93    # relleno uniforme
        tono = 1 if k > 0.6 else (2 if k > 0.3 else 3)
        rad = random.uniform(1.6, 3.0)
    p = {
        "bx": x * k, "by": y * k,
        "ph": random.uniform(0, math.tau),
        "vel": random.uniform(1.2, 3.0),
        "amp": random.uniform(0.5, 1.8),
        "rad": rad, "tono": tono,
        "cub": min(NB - 1, int((1 - k) * NB)) if k <= 1 else 0,
        "last": -1,
    }
    # halo suave detrás de parte del contorno (da sensación de brillo)
    if i < N_BORDE and random.random() < 0.4:
        p["glow"] = canvas.create_oval(0, 0, 1, 1, fill=PAL[0][3], outline="")
    else:
        p["glow"] = None
    particulas.append(p)

# Los glows se crearon primero de forma intercalada; los mandamos al fondo
for p in particulas:
    if p["glow"]:
        canvas.tag_lower(p["glow"])
for p in particulas:
    p["item"] = canvas.create_oval(0, 0, 1, 1, fill=PAL[p["tono"]][NIV // 2], outline="")

# ---------- Chispas ----------
def nueva_chispa(inicial=False):
    t = random.uniform(0, math.tau)
    x, y = punto_corazon(t)
    return {
        "x": x * ESC * random.uniform(0.2, 1.0),
        "y": CY - y * ESC * random.uniform(0.4, 1.0) - (random.uniform(0, 220) if inicial else 0),
        "vy": random.uniform(0.5, 1.4),
        "ph": random.uniform(0, math.tau),
        "r": random.uniform(0.8, 1.8),
    }


chispas = []
for _ in range(N_CHISPAS):
    c = nueva_chispa(True)
    c["item"] = canvas.create_oval(0, 0, 1, 1, fill=PAL[2][5], outline="")
    c["last"] = -1
    chispas.append(c)

# ---------- Texto ----------
FUENTE = ("Georgia", 34, "bold italic")
ty = 610
sombras = [canvas.create_text(CX + dx, ty + dy, text=FRASE, font=FUENTE, fill=PAL[0][4])
           for dx, dy in ((-2, 0), (2, 0), (0, 2), (0, -2))]
texto = canvas.create_text(CX, ty, text=FRASE, font=FUENTE, fill=PAL[2][18])

# ---------- Animación ----------
t0 = time.perf_counter()
sin, cos, exp = math.sin, math.cos, math.exp
coords, itemconfig = canvas.coords, canvas.itemconfig


def frame():
    t = time.perf_counter() - t0
    ciclo = (t * 0.7) % 1.0

    # pulso del latido por cubo (la onda sale del centro hacia el borde)
    pulsos = []
    for b in range(NB):
        c = (ciclo - 0.10 * (1 - b / NB)) % 1.0
        pulsos.append(exp(-((c - 0.12) * 7) ** 2) * 0.055
                      + exp(-((c - 0.34) * 7) ** 2) * 0.035)

    for p in particulas:
        pu = pulsos[p["cub"]]
        s = ESC * (1 + pu)
        a = t * p["vel"] + p["ph"]
        x = CX + p["bx"] * s + sin(a) * p["amp"]
        y = CY - p["by"] * s + cos(a) * p["amp"]
        r = p["rad"] * (1 + pu * 2.5)
        coords(p["item"], x - r, y - r, x + r, y + r)

        g = p["glow"]
        if g:
            r2 = r * 2.6
            coords(g, x - r2, y - r2, x + r2, y + r2)

        lvl = int((0.55 + 0.45 * sin(t * 2.5 + p["ph"])) * (NIV - 1) + pu * 35)
        if lvl >= NIV:
            lvl = NIV - 1
        if lvl != p["last"]:
            p["last"] = lvl
            itemconfig(p["item"], fill=PAL[p["tono"]][lvl])

    for c in chispas:
        c["y"] -= c["vy"]
        c["x"] += sin(t * 2 + c["ph"]) * 0.5
        vida = (c["y"] - 30) / (CY + 20)
        if vida <= 0:
            c.update(nueva_chispa())
            vida = 1
        lvl = max(0, min(NIV - 1, int(vida * (NIV - 1))))
        r = c["r"]
        coords(c["item"], c["x"] - r, c["y"] - r, c["x"] + r, c["y"] + r)
        if lvl != c["last"]:
            c["last"] = lvl
            itemconfig(c["item"], fill=PAL[2][lvl])

    # parpadeo de unas pocas estrellas por frame
    for it in random.sample(estrellas, 3):
        itemconfig(it, fill=PAL[2][random.randint(1, 9)])

    # texto con brillo
    brillo = int(16 + 7 * sin(t * 2.2) + pulsos[0] * 12)
    brillo = max(0, min(NIV - 1, brillo))
    itemconfig(texto, fill=PAL[2][brillo])
    for sh in sombras:
        itemconfig(sh, fill=PAL[0][max(0, min(NIV - 1, brillo - 10))])

    root.after(FPS_MS, frame)


frame()
root.mainloop()