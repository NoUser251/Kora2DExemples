"""Autoteste sem janela: python ferramentas/testar.py [pasta_para_capturas]"""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(PROJ)))
from PySide6.QtWidgets import QApplication
from engine import load_script
from run import GameWindow

import random
random.seed(int(os.environ.get("SEMENTE", 1)))
app = QApplication([])
gerar = load_script(os.path.join(PROJ, "scripts/jogo.py")).gerar
for semente in range(300):
    for fase in (1, 2, 3, 6, 20):
        m = gerar(fase, semente)
        chao = m["chao"]
        assert len(chao) == m["largura"] and None not in chao[:9] + chao[-10:]
        vao, antes = 0, chao[0]
        for topo in chao:
            if topo is None:
                vao += 1
                continue
            assert vao <= 4 and antes - topo <= 2, (semente, fase, vao, antes, topo)
            vao, antes = 0, topo
        assert m == gerar(fase, semente)

win = GameWindow(PROJ)
view = win.game_view
view.timer.stop()
win.resize(1280, 720)
win.show()
g = view.game
g.save_path = os.path.join("/tmp" if os.path.isdir("/tmp") else PROJ, "teste_save.json")
g.data = {}
fotos = sys.argv[1] if len(sys.argv) > 1 else None

def passo(n=1, segurar=()):
    for k in segurar:
        g.input.press(k)
    for _ in range(n):
        g.update(1 / 60)
    for k in segurar:
        g.input.release(k)

def foto(nome):
    if fotos:
        app.processEvents()
        view.grab().save(os.path.join(fotos, nome + ".png"))

passo(60)
foto("1_menu")
passo(1, ["enter"])
passo(60)
assert g.ctrl.estado == "jogando"
foto("2_inicio")
passo(1, ["p"])
assert g.paused and g.ctrl.estado == "pausa"
passo(30)
foto("3_pausa")
passo(1, ["p"])
assert not g.paused

# robô: corre, pula diante de buraco/degrau e ataca; vida infinita para atravessar as fases
import random
feitas, parado, x_antes, fotos_jogo = 0, 0, 0, 0
for quadro in range(60 * 500):
    c = g.ctrl
    if c.estado == "jogando":
        c.partida["vida"] = 4
        p = c.player
        col = int((p.x + 70) // 64)
        chao = c.mapa["chao"]
        aqui = (p.y + 38) / 64
        perigo = col < len(chao) and (chao[col] is None or chao[col] < aqui - .2) \
            or any(0 < x - p.x < 90 for x, _ in c.mapa["espinhos"])
        g.input.keys = {"right"}
        if (perigo and p.on_floor) or (not p.on_floor and p.components["Rigidbody"]["vy"] > 0 and quadro % 7 == 0):
            g.input.press("space")
            pulo_ate = quadro + 22
        if quadro < locals().get("pulo_ate", 0):
            g.input.keys.add("space")
        if quadro % 20 == 0:
            g.input.press("j")
        if quadro % 500 == 250 and fotos_jogo < 6:
            fotos_jogo += 1
            foto(f"4_jogo{fotos_jogo}")
    else:
        g.input.keys = set()
        if c.estado == "upgrade" and quadro % 60 == 0:
            g.input.press("enter")
    fase = c.partida["fase"]
    passo()
    g.input.release("j")
    g.input.release("enter")
    feitas = g.partida["fase"] - 1
    if feitas >= 2:
        break
print("fases concluídas pelo robô:", feitas, "| pontos:", g.partida["pontos"], "| x:", round(g.ctrl.player.x))
assert feitas >= 2

# chefe na fase 5: trava a chegada até ser derrotado
passo(90)
g.input.keys = set()
g.partida["fase"] = 4
g.ctrl.vencer()
passo(150)
assert g.ctrl.estado == "upgrade"
foto("8_melhoria")
passo(1, ["enter"])
passo(90)
c = g.ctrl
assert c.partida["fase"] == 5 and c.chefe and c.partida["upg"]
foto("7_chefe_inicio")
c.player.x, c.player.y = c.mapa["saida"][0] - 420, c.mapa["saida"][1] - 40
passo(60)
foto("7_chefe")
chefe = g.scripts[c.chefe]
while c.chefe:
    chefe.apanhar(1)
assert c.chefe is None
c.player.x, c.player.y = 160, 470   # longe da chegada

# demônio, mímico e bola de fogo de perto
passo(90)
c, p = g.ctrl, g.ctrl.player
c.partida["vida"] = 5
g.input.keys = set()
for k, tipo in enumerate(("demonio", "mimico", "morcego", "slime", "rato")):
    c.inimigo(tipo, p.x + 90 + k * 80, p.y + (38 if tipo in ("mimico", "slime", "rato") else -90), p.x - 100, p.x + 600)
passo(100)
foto("5_inimigos")
for _ in range(400):
    if c.estado == "jogando":
        c.partida["vida"] = 5
    passo(1)

c.partida["vida"] = 1
c.pc.invencivel = 0
c.pc.ferir(p.x + 10)
passo(150)
assert g.ctrl.estado == "fim" and g.load("recorde")["pontos"] > 0
foto("6_fim")
passo(1, ["enter"])
passo(40)
assert g.ctrl.estado == "jogando" and g.partida["fase"] == 1 and g.partida["vida"] == 4
passo(1, ["shift"])
passo(3)
assert g.ctrl.pc.dash > 0
os.remove(g.save_path)
print("TUDO OK")
