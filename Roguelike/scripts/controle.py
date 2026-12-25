"""Monta cada andar: paredes, obstáculos aleatórios e inimigos."""
import random


class Script:
    def start(self):
        if not getattr(self.game, "partida", None):  # self.game sobrevive à troca de cena
            self.game.partida = {"andar": 1, "vida": 5, "vida_max": 5, "dano": 1,
                                 "velocidade": 230, "recarga": 0.4, "tiros": 1, "abates": 0}
        self.game.inimigos, self.game.blocos = [], []
        self.limpo = False
        self.game.after(0, self.montar)  # cria os nós depois que a cena terminou de entrar

    def bloco(self, x, y, w, h):
        no = self.game.root.add(type(self.node)("Bloco", x, y))
        no.add_component("Sprite")
        no.add_component("BoxCollider")
        no.components["Sprite"].update(width=w, height=h, color="#5c6784")
        no.components["BoxCollider"].update(width=w, height=h)
        self.game.blocos.append(no.rect())

    def montar(self):
        for parede in ((0, -240, 980, 20), (0, 300, 980, 20), (-480, 30, 20, 520), (480, 30, 20, 520)):
            self.bloco(*parede)
        # posições em grade, sem a coluna do meio, onde o jogador nasce
        vagas = [(x, y) for x in (-300, -160, 160, 300) for y in (-110, 30, 170)]
        for x, y in random.sample(vagas, random.randint(3, 6)):
            self.bloco(x, y, 60, 60)
        andar = self.game.partida["andar"]
        tipos = ["Slime", "Morcego", "Tanque"][:andar]  # um tipo novo por andar
        for _ in range(2 + andar):
            x = random.choice((-1, 1)) * random.uniform(365, 440)
            y = random.uniform(-180, 240)
            self.game.inimigos.append(self.game.spawn("prefabs/%s.json" % random.choice(tipos), x, y))

    def update(self, dt):
        p = self.game.partida
        hud = self.game.find("HUD").components["Label"]
        hud["text"] = "Andar %d   Vida %d/%d   Inimigos %d" % (
            p["andar"], p["vida"], p["vida_max"], len(self.game.inimigos))
        if self.game.blocos and not self.game.inimigos and not self.limpo and p["vida"] > 0:
            self.limpo = True
            self.game.popup(0, -60, "Sala limpa!", "#ffd166")
            self.game.after(1.2, self.avancar)

    def avancar(self):
        if self.game.partida["vida"] > 0:
            self.game.change_scene("upgrade.json")
