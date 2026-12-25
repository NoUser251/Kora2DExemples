class Script:
    def update(self, dt):
        if abs(self.node.x) > 540 or abs(self.node.y) > 345:  # saiu da tela
            self.game.destroy(self.node)
