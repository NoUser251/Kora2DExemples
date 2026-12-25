"""Movimento com coyote time, buffer, pulo variável, pulo duplo, ataque de espada e dano."""
import random

VEL, PULO, PULO2 = 340, 780, 680
ALTURA = 76


class Script:
    def start(self):
        c = self.game.ctrl
        m = c.meta["heroi_parado"]
        self.visual = c.no("Visual", 0, ALTURA / 2 - m["h"], 3, pai=self.node,
                           Sprite=c.sprite("heroi_parado", m["w"] * 2, m["h"] * 2),
                           Animation={**c.anim("heroi_parado"), "animations": {
                               k: c.anim(f"heroi_{k}") for k in ("parado", "correr", "pular", "cair", "atacar")}})
        self.lado, self.pulos, self.combo, self.golpe = 1, 1, 0, 0
        self.coyote = self.buffer = self.invencivel = self.atacando = self.espera = 0.0
        self.no_chao, self.queda, self.passo, self.travado = True, 0.0, 0.0, 0.0
        self.seguro = self.node.x, self.node.y
        self.upg = c.partida["upg"]
        self.dash = self.recarga_dash = self.rastro = 0.0
        self.dash_no_ar = True

    def esticar(self, quanto):
        self.game.add_effect(self.visual, "Squash").play(amount=quanto)

    def poeira(self, n=10, forca=130):
        self.game.burst(self.node.x, self.node.y + ALTURA / 2, "#e8dcc0", n, speed=forca, life=.35, size=6, gravity=150)

    def update(self, dt):
        g, i, c = self.game, self.input, self.game.ctrl
        corpo = self.node.components["Rigidbody"]
        vivo = c.estado == "jogando"
        direcao = (i.is_down("dir") - i.is_down("esq")) if vivo else 0
        self.travado -= dt
        if direcao and self.travado <= 0:
            self.lado = direcao
        if self.travado <= 0:
            passo = (3200 if self.node.on_floor else 2200) * dt
            corpo["vx"] += max(-passo, min(passo, direcao * (VEL + 35 * self.upg.get("veloz", 0)) - corpo["vx"]))

        if self.node.on_floor:
            self.coyote, self.pulos, self.combo = .10, 1 + self.upg.get("pulo", 0), 0
            self.dash_no_ar = True
            if not self.no_chao:                                   # pousou
                if self.queda > 500:
                    self.esticar(min(.35, self.queda / 2600))
                    self.poeira(16, 200)
                    g.play_sound("sons/pouso.wav")
                    if self.queda > 1000:
                        g.shake(6)
            self.guardar_chao()
        else:
            self.coyote -= dt
        self.no_chao, self.queda = self.node.on_floor, corpo["vy"]

        self.buffer = .12 if vivo and i.pressed("pular") else self.buffer - dt
        if self.buffer > 0 and (self.coyote > 0 or self.pulos > 0):
            if self.coyote > 0:
                corpo["vy"] = -PULO
                self.poeira()
                g.play_sound("sons/pulo.wav")
            else:
                corpo["vy"], self.pulos = -PULO2, self.pulos - 1
                g.ring(self.node.x, self.node.y + 30, "#8ecbff", 55, .25)
                g.burst(self.node.x, self.node.y + 30, "#8ecbff", 14, speed=200, life=.4, glow=True)
                g.play_sound("sons/pulo2.wav")
            self.buffer = self.coyote = 0.0
            self.esticar(-.25)
        if corpo["vy"] < -300 and vivo and not i.is_down("pular") and self.travado <= 0:
            corpo["vy"] = -300                                     # soltar cedo = pulo baixo
        corpo["vy"] = min(corpo["vy"], 1100)

        self.recarga_dash -= dt
        if vivo and i.pressed("dash") and self.recarga_dash <= 0 and (self.node.on_floor or self.dash_no_ar):
            self.dash, self.recarga_dash = .16, .7 - .15 * self.upg.get("dash", 0)
            self.dash_no_ar = self.node.on_floor
            g.shake(3)
            g.play_sound("sons/pulo2.wav")
            self.esticar(-.2)
        if self.dash > 0:
            self.dash -= dt
            corpo["vx"], corpo["vy"] = self.lado * (900.0 if self.dash > 0 else VEL), 0.0
            self.rastro -= dt
            if self.rastro <= 0:
                self.rastro = .035
                self.fantasma()
        self.atacando -= dt
        self.espera -= dt
        if vivo and i.pressed("atacar") and self.espera <= 0:
            self.atacando, self.espera, self.golpe = .2, .32, self.golpe + 1
            g.animate(self.visual, "atacar", restart=True)
            g.play_sound("sons/espada.wav")
            corpo["vx"] += self.lado * 120
            g.burst(self.node.x + self.lado * 60, self.node.y, "#ffffff", 7, speed=170, life=.2, size=5, gravity=0)

        if self.atacando <= 0:
            if not self.node.on_floor:
                g.animate(self.visual, "pular" if corpo["vy"] < 0 else "cair")
            else:
                g.animate(self.visual, "correr" if abs(corpo["vx"]) > 40 else "parado")
        if self.node.on_floor and abs(corpo["vx"]) > 200:
            self.passo -= dt
            if self.passo <= 0:
                self.passo = .16
                self.poeira(3, 60)

        self.visual.scale_x = self.lado
        self.invencivel -= dt
        self.visual.opacity = .35 if self.invencivel > 0 and int(self.invencivel * 14) % 2 else 1.0
        self.visual.modulate = "#ff6b6b" if self.invencivel > .9 else "#ffffff"
        self.node.x = max(20, min(c.largura - 20, self.node.x))
        if self.node.y > 860 and vivo:
            self.cair_no_buraco()

    def fantasma(self):
        c, v = self.game.ctrl, self.visual
        m = c.meta["heroi_correr"]
        n = c.no("Rastro", self.node.x, self.node.y + v.y, 2, Sprite=dict(v.components["Sprite"]),
                 Animation={**c.anim("heroi_correr"), "frames": "4", "columns": m["n"]})
        n.scale_x, n.modulate, n.opacity = self.lado, "#7fd4ff", .6
        self.game.tween(n, {"opacity": 0.0}, .25, "linear", done=lambda: self.game.destroy(n))

    def guardar_chao(self):
        """Ponto de retorno: só onde há chão firme dos dois lados."""
        mapa, col = self.game.ctrl.mapa, int(self.node.x // 64)
        chao = mapa["chao"]
        if 1 <= col < len(chao) - 1 and None not in chao[col - 1:col + 2] \
                and abs(self.node.y + ALTURA / 2 - chao[col] * 64) < 4 \
                and all(abs(self.node.x - x) > 96 for x, _ in mapa["espinhos"]):
            self.seguro = self.node.x, self.node.y

    def cair_no_buraco(self):
        self.invencivel = self.dash = 0
        self.ferir(self.node.x)
        if self.game.ctrl.partida["vida"] > 0:
            self.node.x, self.node.y = self.seguro
            self.node.components["Rigidbody"].update(vx=0.0, vy=0.0)
            self.game.ring(self.node.x, self.node.y, "#8ecbff", 90)

    def area_golpe(self):
        """(x, y, meia largura, meia altura) da espada, ou None."""
        if self.atacando <= .04:
            return None
        extra = 18 * self.upg.get("espada", 0)
        return self.node.x + self.lado * (52 + extra / 2), self.node.y, 50 + extra / 2, 48

    def quicar(self):
        corpo = self.node.components["Rigidbody"]
        corpo["vy"] = -PULO * (.95 if self.input.is_down("pular") else .7)
        self.pulos, self.queda, self.dash_no_ar = 1 + self.upg.get("pulo", 0), 0, True
        self.esticar(-.3)

    def ferir(self, de_x):
        g, c = self.game, self.game.ctrl
        if self.invencivel > 0 or self.dash > 0 or c.estado != "jogando":
            return
        c.partida["vida"] -= 1
        self.invencivel, self.travado, self.combo = 1.2, .22, 0
        self.node.components["Rigidbody"].update(vx=380.0 if self.node.x >= de_x else -380.0, vy=-460.0)
        g.play_sound("sons/dano.wav")
        g.shake(14)
        g.flash("#ff2b4e", .25)
        g.hitstop(.12)
        g.burst(self.node.x, self.node.y, "#ff5d73", 24, speed=300)
        if c.partida["vida"] <= 0:
            self.visual.visible = False
            g.burst(self.node.x, self.node.y, "#ff8fab", 60, speed=420, life=.9, glow=True)
            g.ring(self.node.x, self.node.y, "#ffffff", 180, .5)
            self.node.components["Rigidbody"].update(vx=0.0, vy=0.0, gravity=0.0)
            c.morrer()
