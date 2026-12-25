import math
import random

TIPOS = {  # nome: (vida, velocidade)
    "Slime": (2, 80),
    "Morcego": (1, 150),
    "Tanque": (6, 55),
}


class Script:
    def start(self):
        vida, self.velocidade = TIPOS[self.node.name]
        self.vida = vida + self.game.partida["andar"] // 4  # fica mais duro com o tempo
        self.atraso = 0.8  # tempo para o jogador reagir
        self.desvio, self.lado, self.anterior = 0.0, 1, None

    def update(self, dt):
        corpo = self.node.components["Rigidbody"]
        meio = self.node.components["BoxCollider"]["width"] / 2  # nunca sai da sala
        self.node.x = max(meio - 470, min(470 - meio, self.node.x))
        self.node.y = max(meio - 230, min(290 - meio, self.node.y))
        jogador = self.game.find("Player")
        self.atraso -= dt
        if self.atraso > 0 or self.game.partida["vida"] <= 0:
            corpo["vx"] = corpo["vy"] = 0
            return
        dx, dy = jogador.x - self.node.x, jogador.y - self.node.y
        n = math.hypot(dx, dy) or 1
        vx, vy = dx / n, dy / n
        # quase não andou: está preso num bloco, então contorna por um lado
        if self.anterior and math.dist(self.anterior, (self.node.x, self.node.y)) < self.velocidade * dt * 0.3:
            self.desvio, self.lado = 0.6, random.choice((-1, 1))
        self.anterior = self.node.x, self.node.y
        if self.desvio > 0:
            self.desvio -= dt
            vx, vy = -vy * self.lado, vx * self.lado
        corpo["vx"], corpo["vy"] = vx * self.velocidade, vy * self.velocidade
        alcance = (self.node.components["BoxCollider"]["width"] + 34) / 2 + 4
        if abs(dx) < alcance and abs(dy) < alcance:
            self.game.scripts[jogador].ferir()

    def ferir(self, dano):
        if self.vida <= 0:
            return
        self.vida -= dano
        self.game.effect(self.node, "Squash").play()
        self.game.popup(self.node.x, self.node.y - 20, str(dano))
        self.game.play_sound("sons/acerto.wav")
        if self.vida <= 0:
            self.game.play(self.node.find("Morte"))
            self.game.partida["abates"] += 1
            self.game.inimigos.remove(self.node)
            self.game.destroy(self.node)
