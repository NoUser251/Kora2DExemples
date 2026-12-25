import math


class Script:
    def start(self):
        self.tempo = 0.0

    def update(self, dt):
        no = self.node
        player = min((p for p in self.game.group("player") if p.visible),
                     key=lambda p: math.hypot(p.x - no.x, p.y - no.y), default=self.game.find("Player"))
        self.tempo += dt
        no.scale_x = no.scale_y = 1 + math.sin(self.tempo * 7) * 0.1  # pulsa para chamar atenção
        corpo = no.components["Rigidbody"]
        dx, dy = player.x - no.x, player.y - no.y
        d = math.hypot(dx, dy)
        if player.visible and 0 < d < 150:  # ímã
            corpo["vx"], corpo["vy"] = dx / d * 420, dy / d * 420
        else:
            corpo["vx"], corpo["vy"] = math.sin(self.tempo * 2) * 40, 100
        if no.y > 345:
            self.game.destroy(no)
