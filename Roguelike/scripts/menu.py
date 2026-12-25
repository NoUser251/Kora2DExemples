class Script:
    def update(self, dt):
        if self.input.pressed("enter"):
            self.on_click()

    def on_click(self):
        self.game.partida = None  # partida nova: o controle recria
        self.game.change_scene("jogo.json")
