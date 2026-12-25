import math


class Script:
    def start(self):
        self.direcao = (1, 0)
        self.recarga = self.esquiva = self.espera = self.invencivel = 0.0
        self.rastro = self.game.effect("Rastro", "Trail")
        self.rastro.enabled = False

    def tecla(self, *nomes):
        return any(self.input.is_down(n) for n in nomes)

    def update(self, dt):
        meio = self.node.components["BoxCollider"]["width"] / 2  # nunca sai da sala
        self.node.x = max(meio - 470, min(470 - meio, self.node.x))
        self.node.y = max(meio - 230, min(290 - meio, self.node.y))
        p, corpo = self.game.partida, self.node.components["Rigidbody"]
        if p["vida"] <= 0:
            corpo["vx"] = corpo["vy"] = 0
            return
        dx = self.tecla("right", "d") - self.tecla("left", "a")
        dy = self.tecla("down", "s") - self.tecla("up", "w")
        n = math.hypot(dx, dy) or 1
        if dx or dy:
            self.direcao = dx / n, dy / n
        for nome in ("recarga", "esquiva", "espera", "invencivel"):
            setattr(self, nome, max(0.0, getattr(self, nome) - dt))
        if self.input.pressed("shift") and not self.espera:
            self.esquiva, self.espera, self.invencivel = 0.15, 0.8, max(self.invencivel, 0.3)
        self.rastro.enabled = self.esquiva > 0
        if self.esquiva:
            corpo["vx"], corpo["vy"] = self.direcao[0] * 700, self.direcao[1] * 700
        else:
            corpo["vx"], corpo["vy"] = dx / n * p["velocidade"], dy / n * p["velocidade"]
        if self.input.is_down("space") and not self.recarga:
            self.atirar()
        self.node.components["Sprite"]["color"] = "#ffffff" if int(self.invencivel * 12) % 2 else "#4cc9f0"

    def atirar(self):
        p = self.game.partida
        self.recarga = p["recarga"]
        x, y = self.node.world_pos()
        ax, ay = self.direcao  # sem inimigos, atira para onde anda
        if self.game.inimigos:  # mira automática no mais próximo
            alvo = min(self.game.inimigos, key=lambda i: math.dist((x, y), i.world_pos()))
            ax, ay = alvo.x - x, alvo.y - y
        angulo = math.atan2(ay, ax)
        for i in range(p["tiros"]):
            a = angulo + (i - (p["tiros"] - 1) / 2) * 0.22
            bala = self.game.spawn("prefabs/Bala.json", x, y)
            bala.components["Rigidbody"].update(vx=math.cos(a) * 600, vy=math.sin(a) * 600)
        self.game.play_sound("sons/tiro.wav")

    def ferir(self):
        p = self.game.partida
        if self.invencivel or p["vida"] <= 0:
            return
        p["vida"] -= 1
        self.invencivel = 1.0
        self.game.play("Dano")
        self.game.play_sound("sons/dano.wav")
        if p["vida"] <= 0:
            self.node.components["Sprite"]["color"] = "#444444"
            self.game.after(1.0, lambda: self.game.change_scene("fim.json"))
