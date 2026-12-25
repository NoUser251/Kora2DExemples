"""Gera imagens/ e sons/ a partir de assets/PlatformerAssets. Rode: python gerar_assets.py (precisa de pillow e numpy)."""
import json, shutil, wave
from pathlib import Path
import numpy as np
from PIL import Image

PROJ = Path(__file__).resolve().parents[1]
SRC = PROJ.parents[1] / "assets" / "PlatformerAssets"
IMG, SND = PROJ / "imagens", PROJ / "sons"
IMG.mkdir(exist_ok=True), SND.mkdir(exist_ok=True)
META = {}

def open_(p):
    return Image.open(SRC / p).convert("RGBA")

def creature(name, frame_w, anims):
    """Recorta todas as animações com a mesma caixa: centrada em x (para espelhar) e com os pés embaixo."""
    sheets = {a: open_(p) for a, (p, *_) in anims.items()}
    boxes = [s.crop((i, 0, i + frame_w, s.height)).getbbox() for s in sheets.values() for i in range(0, s.width, frame_w)]
    boxes = [b for b in boxes if b]
    half = max(max(frame_w / 2 - b[0], b[2] - frame_w / 2) for b in boxes)
    left, right = int(frame_w / 2 - half), int(frame_w / 2 + half + .5)
    top, bottom = min(b[1] for b in boxes), max(b[3] for b in boxes)
    w, h = right - left, bottom - top
    for a, (_, fps, loop) in anims.items():
        s = sheets[a]
        n = s.width // frame_w
        out = Image.new("RGBA", (w * n, h))
        for i in range(n):
            out.paste(s.crop((i * frame_w + left, top, i * frame_w + right, bottom)), (i * w, 0))
        out.save(IMG / f"{name}_{a}.png")
        META[f"{name}_{a}"] = {"w": w, "h": h, "n": n, "fps": fps, "loop": loop}

H = "jogador/individual_sheets/male_hero-%s.png"
creature("heroi", 128, {"parado": (H % "idle", 10, True), "correr": (H % "run", 16, True), "pular": (H % "jump", 16, False),
                        "cair": (H % "fall", 10, False), "atacar": (H % "combo_1", 14, False)})
M = "inimigos/Monsters Creatures Fantasy 2/"
creature("slime", 156, {"andar": (M + "Slime/walk.png", 8, True), "morrer": (M + "Slime/death.png", 18, False)})
creature("rato", 70, {"andar": (M + "Rat/run.png", 12, True), "morrer": (M + "Rat/rat-death.png", 14, False)})
creature("morcego", 87, {"andar": (M + "Bat/fly.png", 14, True), "morrer": (M + "Bat/death.png", 10, False)})
creature("mimico", 146, {"fechado": (M + "Mimic/Idle_closed.png", 1, True), "acordar": (M + "Mimic/transform.png", 10, False),
                         "andar": (M + "Mimic/walk.png", 10, True), "morrer": (M + "Mimic/death.png", 12, False)})
D = "inimigos/Flying Demon 2D Pixel Art/Sprites/with_outline/"
creature("demonio", 81, {"andar": (D + "FLYING.png", 8, True), "atacar": (D + "ATTACK.png", 12, False),
                         "morrer": (D + "DEATH.png", 14, False)})

shutil.copy(SRC / "inimigos/Flying Demon 2D Pixel Art/Sprites/projectile.png", IMG / "bola.png")
shutil.copy(SRC / "mapa/Textures/TX Tileset Ground.png", IMG / "chao.png")
shutil.copy(SRC / "mapa/Textures/TX FX Torch Flame.png", IMG / "chama.png")

def piece(name, image, box):
    part = image.crop(box)
    part = part.crop(part.getbbox())
    part.save(IMG / f"{name}.png")
    META[name] = {"w": part.width, "h": part.height}

props = open_("mapa/Textures/TX Village Props.png")
for name, box in {"arvore1": (690, 465, 815, 610), "arvore2": (830, 445, 990, 610), "arbusto1": (355, 570, 415, 610),
                  "arbusto2": (450, 570, 545, 610), "grama": (388, 468, 418, 483), "girassol": (868, 255, 893, 320),
                  "caixa": (40, 16, 90, 66), "barril": (192, 26, 226, 66), "placa": (386, 18, 416, 66),
                  "pedra": (813, 355, 852, 386), "cerca": (252, 92, 324, 130), "espinho": (797, 114, 835, 130),
                  "abobora": (573, 95, 612, 130), "bandeira": (640, 222, 672, 288)}.items():
    piece(name, props, box)

chest = open_("mapa/Textures/TX Chest Animation.png").crop((0, 192, 448, 256))
box = [chest.crop((i * 64, 0, i * 64 + 64, 64)).getbbox() for i in range(7)]
x0, y0, x1, y1 = min(b[0] for b in box), min(b[1] for b in box), max(b[2] for b in box), max(b[3] for b in box)
out = Image.new("RGBA", ((x1 - x0) * 7, y1 - y0))
for i in range(7):
    out.paste(chest.crop((i * 64 + x0, y0, i * 64 + x1, y1)), (i * (x1 - x0), 0))
out.save(IMG / "bau.png")
META["bau"] = {"w": x1 - x0, "h": y1 - y0, "n": 7}

UI = next((SRC / "ui").glob("*/01_TravelBookLite/Sprites"))
for name, file in {"coracao": "IconHeart01a", "coracao_vazio": "IconHeart01i", "moeda": "IconCoin01a",
                   "energia": "IconEnergy01a", "energia_vazia": "IconEnergy01g", "botao": "Frame01a",
                   "botao_sel": "FrameSelect01a", "livro": "BookCover01a", "popup": "Popup01a", "barra": "Bar01a",
                   "estrela": "IconStar01a"}.items():
    shutil.copy(UI / f"UI_TravelBook_{file}.png", IMG / f"{name}.png")
    w, h = Image.open(IMG / f"{name}.png").size
    META[name] = {"w": w, "h": h}

L = next((SRC / "mapa").glob("Glacial*")) / "Layers"
for name, file in {"montanhas": "glacial_mountains_lightened", "nuvens": "clouds_bg", "nuvens_frente": "clouds_mg_1_lightened"}.items():
    layer = Image.open(L / f"{file}.png").convert("RGBA").resize((1280, 720), Image.NEAREST)
    layer = layer.crop((0, layer.getbbox()[1], 1280, 720))  # sem o topo transparente: menos pixels por quadro
    layer.save(IMG / f"{name}.png")
    META[name] = {"w": 1280, "h": layer.height}

(PROJ / "imagens" / "folhas.json").write_text(json.dumps(META, indent=1))

# ---------- sons sintetizados (os assets não trazem áudio) ----------
R = 22050
rng = np.random.default_rng(7)

def write(name, data):
    with wave.open(str(SND / f"{name}.wav"), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(R)
        f.writeframes((np.clip(data, -1, 1) * 32767).astype("<i2").tobytes())

def tone(f0, f1, secs, kind="square", vol=.25, noise=0.0):
    n = int(R * secs)
    phase = np.cumsum(np.linspace(f0, f1, n)) / R
    wav = np.sign(np.sin(2 * np.pi * phase)) if kind == "square" else 2 * np.abs(2 * (phase % 1) - 1) - 1
    wav = wav * (1 - noise) + rng.uniform(-1, 1, n) * noise
    env = np.minimum(1, np.arange(n) / 80) * np.linspace(1, 0, n) ** 1.5
    return wav * env * vol

def seq(*parts):
    return np.concatenate(parts)

write("pulo", tone(260, 560, .16, vol=.18))
write("pulo2", tone(420, 880, .18, "tri", .4))
write("pouso", tone(140, 60, .09, "tri", .4, .5))
write("moeda", seq(tone(990, 990, .06, vol=.14), tone(1320, 1320, .14, vol=.14)))
write("espada", tone(900, 200, .14, vol=.22, noise=.85))
write("acerto", tone(300, 90, .12, vol=.4, noise=.45))
write("pisao", tone(520, 110, .18, "tri", .55, .2))
write("dano", tone(220, 60, .35, vol=.3, noise=.25))
write("fogo", tone(180, 420, .3, "tri", .35, .7))
write("bau", seq(*(tone(f, f, .08, vol=.15) for f in (523, 659, 784, 1047))))
write("portal", seq(*(tone(f, f * 1.02, .11, "tri", .45) for f in (392, 523, 659, 784, 1047))))
write("clique", tone(700, 900, .06, vol=.15))
write("foco", tone(500, 500, .03, vol=.09))
write("fim", seq(*(tone(f, f * .96, .24, vol=.18) for f in (392, 330, 262, 196))))

def nota(midi):
    return 440 * 2 ** ((midi - 69) / 12)

step = .15
song = np.zeros(int(R * step * 64))
for bar, root in enumerate((57, 53, 60, 55)):  # Am F C G
    third = 3 if root == 57 else 4
    for i in range(16):
        at = int(R * step * (bar * 16 + i))
        def add(x):
            end = min(len(song), at + len(x))
            song[at:end] += x[:end - at]
        if i % 2 == 0:
            f = nota(root - 24 + (12 if i % 4 == 2 else 0))
            add(tone(f, f, step * 1.8, "tri", .32))
        f = nota(root + (0, third, 7, 12, 7, third, 12, 7)[i % 8])
        add(tone(f, f, step * .9, vol=.055))
        if i % 4 == 0:
            add(tone(120, 40, .08, "tri", .35))
        elif i % 4 == 2:
            add(tone(4000, 4000, .04, vol=.06, noise=1))
write("musica", song)
print("ok", len(META), "folhas")
