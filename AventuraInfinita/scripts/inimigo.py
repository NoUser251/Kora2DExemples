"""Um script para todos os inimigos (e a bola de fogo). Sem física: o gerador já diz onde cada um anda."""
import math, random

# vida, pontos, meia largura, meia altura do corpo, cor das partículas
TIPOS = {"slime": (1, 100, 26, 18, "#7bd43a"), "rato": (1, 150, 36, 18, "#9aa3b5"),
         "morcego": (1, 200, 30, 22, "#b23b5e"), "demonio": (2, 350, 38, 50, "#ff5a36"),
         "mimico": (3, 500, 40, 30, "#c99a5b"), "bola": (1, 25, 18, 14, "#ff9f1c")}


class Script:
    sleep_offscreen = True
    tipo = None
    chefe = False

    def virar_chefe(self, vida):
        self.chefe, self.vida, self.pontos, self.mw, self.mh = True, vida, 3000, 70, 90
        self.game.ctrl.vida_chefe = vida
        for k in ("width", "height"):
            self.node.components["Sprite"][k] *= 1.8

    def configurar(self, tipo, x0, x1):
        c, n = self.game.ctrl, self.node
        self.tipo, self.x0, self.x1 = tipo, x0, x1
        self.vida, self.pontos, self.mw, self.mh, self.cor = TIPOS[tipo]
        self.lado, self.t, self.golpe, self.morto = random.choice((-1, 1)), random.random() * 6, 0, False
        self.tonto, self.recarga, self.estado = 0.0, 1.5, "andar"
        self.base_x, self.base_y = n.x, n.y
        if tipo == "bola":
            n.components["Sprite"] = c.sprite("bola", 72, 48)
            n.components.pop("Animation", None)
            return
        inicial = "fechado" if tipo == "mimico" else "andar"
        nomes = [k.split("_")[1] for k in c.meta if k.startswith(tipo + "_")]
        m = c.meta[f"{tipo}_{inicial}"]
        n.components["Sprite"] = c.sprite(f"{tipo}_{inicial}", m["w"] * 2, m["h"] * 2)
        n.components["Animation"] = {**c.anim(f"{tipo}_{inicial}"),
                                     "animations": {k: c.anim(f"{tipo}_{k}") for k in nomes}}
        self.estado = inicial
        if tipo not in ("morcego", "demonio"):        # de chão: y passa a ser o centro, com os pés no piso
            n.y -= m["h"] - 2
        self.base_y = n.y

    def centro(self):
        """Centro do corpo (a folha tem folga acima em alguns)."""
        dy = self.node.components["Sprite"]["height"] / 2 - self.mh
        return self.node.x, self.node.y + (dy if self.tipo not in ("bola", "morcego", "demonio") else 0)

    def update(self, dt):
        g, c, n = self.game, self.game.ctrl, self.node
        if self.tipo is None or self.morto or c.estado in ("menu",):
            return
        p, pc = c.player, c.pc
        dx, dy = p.x - n.x, p.y - n.y
        self.t += dt
        self.tonto -= dt
        if self.tipo == "bola":
            n.x += self.vx * dt
            n.y += self.vy * dt
            if int(self.t * 30) % 2:
                g.burst(n.x, n.y, "#ff9f1c", 1, speed=40, life=.3, size=8, gravity=0, glow=True)
            if self.t > self.fim:
                return g.destroy(n)
        elif self.tonto <= 0:
            getattr(self, "mover_" + self.tipo)(dt, dx, dy)
        if self.tipo != "bola":
            vira = -1 if self.tipo == "demonio" else 1          # o desenho do demônio olha para a esquerda
            n.scale_x = self.lado * vira
            n.modulate = "#ff5555" if self.tonto > 0 else "#ffffff"
        if c.estado != "jogando":
            return

        cx, cy = self.centro()
        golpe = pc.area_golpe()
        if golpe and self.golpe != pc.golpe and abs(cx - golpe[0]) < self.mw + golpe[2] \
                and abs(cy - golpe[1]) < self.mh + golpe[3]:
            self.golpe = pc.golpe
            return self.apanhar(pc.lado)
        if self.tipo == "mimico" and self.estado != "andar":
            return
        if abs(p.x - cx) < self.mw + 12 and abs(p.y - cy) < self.mh + 34:
            caindo = p.components["Rigidbody"]["vy"] > 80 and p.y + 38 < cy + self.mh * .6
            if caindo and self.tipo != "bola":
                pc.quicar()
                self.apanhar(pc.lado, pisao=True)
            elif self.tonto <= 0:
                pc.ferir(cx)
                if self.tipo == "bola":
                    g.destroy(n)

    def patrulhar(self, dt, vel):
        n = self.node
        n.x += self.lado * vel * dt
        if n.x <= self.x0 or n.x >= self.x1:
            n.x = max(self.x0, min(self.x1, n.x))
            self.lado *= -1

    def mover_slime(self, dt, dx, dy):
        self.patrulhar(dt, 55)

    def mover_rato(self, dt, dx, dy):
        ve = abs(dx) < 300 and abs(dy) < 70
        if ve:
            self.lado = 1 if dx > 0 else -1
        x = self.node.x + self.lado * (220 if ve else 90) * dt
        if ve and not self.x0 < x < self.x1:
            return                                            # para na beirada em vez de cair
        self.patrulhar(dt, 220 if ve else 90)

    def mover_morcego(self, dt, dx, dy):
        n = self.node
        n.x = self.base_x + math.sin(self.t * 1.1) * 150
        mergulho = 80 if abs(dx) < 180 else 0
        self.base_y += (0 if not mergulho else (self.game.ctrl.player.y - self.base_y) * dt * .8)
        n.y = self.base_y + math.sin(self.t * 4) * 28
        self.lado = 1 if math.cos(self.t * 1.1) > 0 else -1

    def mover_demonio(self, dt, dx, dy):
        g, n = self.game, self.node
        self.lado = 1 if dx > 0 else -1
        n.y = self.base_y + math.sin(self.t * 2) * 20
        self.recarga -= dt
        if abs(dx) > 620:
            return
        if self.recarga < .5 and self.estado == "andar":     # avisa antes de atirar
            self.estado = "atacar"
            g.animate(n, "atacar", restart=True)
            g.ring(n.x, n.y, "#ff5a36", 60, .45)
        if self.recarga <= 0:
            self.recarga, self.estado = 2.4, "andar"
            g.animate(n, "andar")
            for desvio in ((-.3, 0, .3) if self.chefe else (0,)):   # chefe atira em leque
                bola = g.ctrl.inimigo("bola", n.x + self.lado * 40, n.y, 0, 0)
                b, a = g.scripts[bola], math.atan2(dy, dx) + desvio
                b.vx, b.vy, b.t, b.fim = math.cos(a) * 330, math.sin(a) * 330, 0, 3.0
                bola.rotation = math.degrees(a) - 180
            g.play_sound("sons/fogo.wav")

    def mover_mimico(self, dt, dx, dy):
        g, n = self.game, self.node
        if self.estado == "fechado":
            if abs(dx) < 110 and abs(dy) < 90:
                self.estado = "acordar"
                g.animate(n, "acordar")
                g.popup(n.x, n.y - 50, "!", "#ff5d73")
                g.shake(8)
                g.play_sound("sons/bau.wav")
                g.after(.75, self.acordado)
        elif self.estado == "andar":
            self.lado = 1 if dx > 0 else -1
            if abs(dx) > 12:
                n.x = max(self.x0, min(self.x1, n.x + self.lado * 130 * dt))
            chao = g.ctrl.mapa["chao"]
            col = int((n.x + self.lado * 30) // 64)
            linha = round((n.y + n.components["Sprite"]["height"] / 2) / 64)
            if 0 <= col < len(chao) and chao[col] != linha and (col, linha) not in g.ctrl.mapa["plats"]:
                n.x -= self.lado * 130 * dt

    def acordado(self):
        if not self.morto:
            self.estado = "andar"
            self.game.animate(self.node, "andar")

    def apanhar(self, lado, pisao=False):
        g, c, n = self.game, self.game.ctrl, self.node
        x, y = self.centro()
        self.vida -= 1
        g.hitstop(.07)
        g.shake(6)
        g.burst(x, y, self.cor, 16, speed=280)
        g.burst(x, y, "#ffffff", 6, speed=200, life=.2, glow=True)
        g.play_sound("sons/pisao.wav" if pisao else "sons/acerto.wav")
        if self.vida > 0:
            self.tonto = .12 if self.chefe else .35
            if not self.chefe:
                g.tween(n, {"x": n.x + lado * 45}, .15)
                self.base_x += lado * 45
            if self.tipo == "mimico" and self.estado == "fechado":
                self.tonto, self.estado = 0.0, "andar"
                g.animate(n, "andar")
            return
        self.morto = True
        if self.chefe:
            c.chefe = None
            g.shake(20)
            g.flash("#ffffff", .3)
            g.popup(x, y - 90, "CHEFE DERROTADO!", "#ffe08a")
        c.pc.combo += 1
        c.pontuar(self.pontos * max(1, c.pc.combo), x, y - 30)
        g.ring(x, y, "#ffffff", 80, .3)
        if self.tipo == "bola":
            return g.destroy(n)
        n.modulate = "#ffffff"
        g.animate(n, "morrer", restart=True)
        g.add_effect(n, "Squash").play(amount=.3)
        g.tween(n, {"opacity": 0.0}, .7, "linear", done=lambda: g.destroy(n))
