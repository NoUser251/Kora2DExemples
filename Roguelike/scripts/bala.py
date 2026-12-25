class Script:
    def start(self):
        self.viva = True

    def update(self, dt):
        x, y = self.node.world_pos()
        if any(bx < x < bx + w and by < y < by + h for bx, by, w, h in self.game.blocos):
            self.game.burst(x, y, "#fff3b0", 5, life=0.2)
            self.sumir()

    def on_collision(self, other):
        if self.viva and other in self.game.inimigos:
            self.game.scripts[other].ferir(self.game.partida["dano"])
            self.sumir()

    def sumir(self):
        self.viva = False
        self.game.destroy(self.node)
