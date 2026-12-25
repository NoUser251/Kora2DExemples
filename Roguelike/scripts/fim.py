class Script:
    def start(self):
        p = self.game.partida
        if "Label" in self.node.components:
            recorde = max(p["andar"], self.game.load("recorde", 0))
            self.game.save("recorde", recorde)
            self.node.components["Label"]["text"] = "Andar %d · %d abates · Recorde: %d" % (
                p["andar"], p["abates"], recorde)

    def update(self, dt):
        if "Button" in self.node.components and self.input.pressed("enter"):
            self.on_click()

    def on_click(self):
        if "Button" in self.node.components:
            self.game.change_scene("Roguelike.json")
