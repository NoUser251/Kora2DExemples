"""Os quatro inimigos e o chefão. O nome do nó diz qual é."""
import math
import random

TIPOS = {  # nome: (vida, velocidade, pontos, segundos entre tiros; 0 = não atira, cor da explosão)
    "Inimigo1": (3, 90, 100, 2.6, "#ff6b6b"),   # desce reto e atira para baixo
    "Inimigo2": (2, 130, 150, 0, "#80ed99"),    # ziguezague
    "Inimigo3": (1, 190, 200, 0, "#b8f26e"),    # persegue o jogador
    "Inimigo4": (6, 110, 300, 2.2, "#ff5d8f"),  # para no alto e atira mirando
    "Chefe": (120, 90, 5000, 1.1, "#6ef2d6"),
}


class Script:
    def start(self):
        self.vida, self.velocidade, self.pontos, self.cadencia, self.cor = TIPOS[self.node.name]
        if self.node.name == "Chefe":
            self.vida += 8 * self.game.onda  # cada chefão aguenta mais
            self.game.chefe = self
        else:  # aparece crescendo
            self.node.scale_x = self.node.scale_y = 0.2
            self.game.tween(self.node, {"scale_x": 1.0, "scale_y": 1.0}, 0.4, "volta")
        self.vida_max = self.vida
        self.tempo = random.uniform(0, 6)
        self.espera = random.uniform(0.8, 2.0)
        self.parada = random.uniform(-220, -80)
        self.salva = 0
        self.furioso = False

    def update(self, dt):
        nome, no = self.node.name, self.node
        corpo = no.components["Rigidbody"]
        if self.vida <= 0:  # chefão morrendo: treme no lugar
            corpo["vx"], corpo["vy"] = random.uniform(-200, 200), random.uniform(-200, 200)
            return
        player = min((p for p in self.game.group("player") if p.visible),
                     key=lambda p: math.hypot(p.x - no.x, p.y - no.y), default=self.game.find("Player"))
        self.tempo += dt
        vx, vy = 0, self.velocidade
        if nome == "Inimigo2":
            vx = math.sin(self.tempo * 3) * 220
            no.rotation = math.cos(self.tempo * 3) * 15
        elif nome == "Inimigo3":
            if no.y < player.y - 60:  # passando do jogador, segue reto
                vx = max(-160, min(160, (player.x - no.x) * 2))
            no.rotation = -vx * 0.12
        elif nome == "Inimigo4" and self.tempo < 12 and no.y >= self.parada:
            vx, vy = math.sin(self.tempo) * 90, 0
        elif nome == "Chefe" and no.y >= -150:
            vx, vy = max(-220, min(220, (math.sin(self.tempo * 0.7) * 340 - no.x) * 2)), 0
        corpo["vx"], corpo["vy"] = vx, vy

        self.espera -= dt
        if self.cadencia and self.espera <= 0 and -320 < no.y < 150:
            self.espera = self.cadencia * (0.6 if self.furioso else 1)
            self.atirar(player)
        if no.y > 380:
            self.game.destroy(no)

    def atirar(self, player):
        mira = math.atan2(player.y - self.node.y, player.x - self.node.x)
        baixo = math.pi / 2
        if self.node.name == "Inimigo1":
            angulos = [baixo]
        elif self.node.name == "Inimigo4":
            angulos = [mira]
        else:  # chefão: alterna um leque e uma rajada mirada
            self.salva += 1
            angulos = ([baixo + i * 0.3 for i in range(-4, 5)] if self.salva % 2
                       else [mira - 0.15, mira, mira + 0.15])
            if self.furioso:
                angulos += [baixo - 1.4, baixo + 1.4]
        x, y = self.node.x, self.node.y + self.node.components["Sprite"]["height"] * 0.35
        for a in angulos:
            tiro = self.game.spawn("prefabs/TiroInimigo.json", x, y)
            tiro.rotation = math.degrees(a) + 90
            tiro.components["Rigidbody"].update(vx=math.cos(a) * 260, vy=math.sin(a) * 260)
        self.game.burst(x, y, "#ff70a6", 8, speed=120, life=0.2, gravity=0, glow=True)
        self.game.effect(self.node, "Squash").play()

    def on_collision(self, other):
        # o `parent` continua apontando para a raiz depois do destroy: confira a lista
        if self.vida <= 0 or not other.in_group("tiro") or other not in self.game.root.children:
            return
        x, y = other.x, other.y
        self.game.destroy(other)
        if self.node.y < -330:  # ainda fora da tela
            return
        self.game.burst(x, y, "#fff3b0", 6, speed=260, life=0.18, gravity=0, style="spark", glow=True)
        self.game.play_sound("sons/acerto.wav")
        self.ferir(1)

    def ferir(self, dano):
        if self.vida <= 0 or self.node.y < -330:
            return
        g = self.game
        self.vida -= dano
        self.piscar()
        g.effect(self.node, "Squash").play()
        if self.node.name != "Chefe":
            self.node.y -= 3  # empurrão do tiro
        elif not self.furioso and self.vida <= self.vida_max / 2:
            self.furioso = True
            self.node.modulate = "#ff9a9a"
            g.popup(self.node.x, self.node.y, "FURIOSO!", "#ff4d6d", "fontes/BoldPixels.ttf")
            g.play_sound("sons/alerta.wav")
            g.shake(14)
            g.ring(self.node.x, self.node.y, "#ff4d6d", 300, 0.5)
        if self.vida <= 0:
            self.morrer()

    def piscar(self):
        no = self.node
        if "Material" in no.components:
            return
        no.components["Material"] = {"file": "branco.kora"}
        self.game.after(0.06, lambda: no.components.pop("Material", None))

    def explodir(self, x, y, tamanho):
        g = self.game
        g.burst(x, y, self.cor, int(16 * tamanho), speed=300, life=0.6, gravity=200, glow=True)
        g.burst(x, y, "#ffd166", int(8 * tamanho), speed=420, life=0.3, gravity=0, style="spark", glow=True)
        g.burst(x, y, "#5c6784", int(6 * tamanho), speed=180, life=0.8, size=9, style="square")
        g.ring(x, y, "#ffffff", 50 * tamanho, 0.25)

    def morrer(self):
        g, no = self.game, self.node
        if no.name == "Chefe":
            return self.morte_do_chefe()
        g.scripts[g.find("Controle")].abate(self.pontos, no.x, no.y)
        self.explodir(no.x, no.y, 1)
        g.play_sound("sons/explosao.wav")
        g.shake(5)
        g.hitstop(0.03)
        if random.random() < 0.18:
            item = random.choice(("Poder", "Poder", "Turbo", "Escudo", "Bomba", "Vida"))
            g.spawn("prefabs/%s.json" % item, no.x, no.y)
        g.destroy(no)

    def morte_do_chefe(self):
        g, no = self.game, self.node
        controle = g.scripts[g.find("Controle")]
        for tiro in g.group("tiro_inimigo"):
            g.destroy(tiro)
        g.hitstop(0.25)

        def estouro():
            self.explodir(no.x + random.uniform(-90, 90), no.y + random.uniform(-90, 90), 1.5)
            self.piscar()
            g.shake(9)
            g.play_sound("sons/acerto.wav")

        def fim():
            self.explodir(no.x, no.y, 5)
            g.play_sound("sons/chefe.wav")
            for i in range(3):
                g.ring(no.x, no.y, "#ffd166", 200 + i * 160, 0.5 + i * 0.15)
            g.flash("#ffffff", 0.5)
            g.shake(30)
            g.hitstop(0.2)
            controle.distorcer(0.8)
            controle.abate(self.pontos, no.x, no.y)
            for i, nome in enumerate(("Poder", "Vida", "Bomba", "Escudo")):
                g.spawn("prefabs/%s.json" % nome, no.x - 105 + i * 70, no.y)
            g.chefe = None
            g.destroy(no)

        for i in range(12):
            g.after(i * 0.12, estouro)
        g.after(1.6, fim)
