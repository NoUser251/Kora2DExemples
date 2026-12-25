import random

# nome do botão: (texto, função que altera a partida)
UPGRADES = [
    ("Força: +1 de dano", lambda p: p.update(dano=p["dano"] + 1)),
    ("Gatilho rápido: recarga 20% menor", lambda p: p.update(recarga=p["recarga"] * 0.8)),
    ("Botas: +30 de velocidade", lambda p: p.update(velocidade=p["velocidade"] + 30)),
    ("Tiro múltiplo: +1 projétil", lambda p: p.update(tiros=p["tiros"] + 1)),
    ("Coração: +1 de vida máxima", lambda p: p.update(vida_max=p["vida_max"] + 1, vida=p["vida"] + 1)),
    ("Poção: recupera toda a vida", lambda p: p.update(vida=p["vida_max"])),
]


class Script:
    def start(self):
        if "Button" not in self.node.components:  # o título sorteia as 3 opções
            self.game.opcoes = random.sample(UPGRADES, 3)
            self.indice = None
        else:
            self.indice = int(self.node.name[-1])
            texto = "%d. %s" % (self.indice + 1, self.game.opcoes[self.indice][0])
            self.node.components["Button"]["text"] = texto

    def update(self, dt):
        if self.indice is not None and self.input.pressed(str(self.indice + 1)):
            self.on_click()

    def on_click(self):
        if self.indice is None or self.game.next_scene:  # só uma escolha
            return
        self.game.opcoes[self.indice][1](self.game.partida)
        self.game.partida["andar"] += 1
        self.game.change_scene("jogo.json")
