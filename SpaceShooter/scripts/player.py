import math


class Script:
    velocidade = 380
    recarga = 0.18

    dono_rede = None  # no host: número do jogador remoto que controla esta nave

    def start(self):
        self.pedido = None  # última entrada recebida do jogador remoto
        self.vidas, self.poder, self.bombas = 3, 1, 2
        self.espera = self.invencivel = self.turbo = self.esquiva = self.descanso = 0.0
        self.escudo = False

    def tecla(self, *nomes):
        return any(self.input.is_down(n) for n in nomes)

    def update(self, dt):
        no, g = self.node, self.game
        corpo = no.components["Rigidbody"]
        if self.vidas <= 0:
            corpo["vx"] = corpo["vy"] = 0
            return
        for nome in ("espera", "invencivel", "turbo", "esquiva", "descanso"):
            setattr(self, nome, max(0.0, getattr(self, nome) - dt))
        if self.dono_rede is not None:  # a posição vem do computador de quem joga
            return self.remoto()
        dx = self.tecla("right", "d") - self.tecla("left", "a")
        dy = self.tecla("down", "s") - self.tecla("up", "w")
        n = math.hypot(dx, dy) or 1
        if self.input.pressed("shift") and not self.descanso and (dx or dy):
            self.esquiva, self.descanso = 0.16, 0.9
            self.invencivel = max(self.invencivel, 0.3)
            getattr(g, "originais", {}).get("play_sound", g.play_sound)("sons/esquiva.wav")
            g.burst(no.x, no.y, "#4cc9f0", 14, speed=200, life=0.3, gravity=0, glow=True)
        velocidade = 1100 if self.esquiva else self.velocidade
        corpo["vx"], corpo["vy"] = dx / n * velocidade, dy / n * velocidade
        if self.esquiva:  # rastro da esquiva
            g.burst(no.x, no.y, "#4cc9f0", 6, speed=40, life=0.3, size=12, gravity=0, glow=True)
        no.x = max(-475, min(475, no.x))
        no.y = max(-240, min(280, no.y))

        # a nave inclina para o lado em que anda
        suave = min(1, dt * 12)
        no.rotation += (dx * 14 - no.rotation) * suave
        no.scale_x += (1 - abs(dx) * 0.18 - no.scale_x) * suave
        self.aparencia()

        if g.rede.ativo and not g.rede.host:  # cliente: tiro e bomba são decididos no host
            g.rede.enviar({"nave": [no.x, no.y, no.rotation, no.scale_x], "tiro": self.input.is_down("space"),
                           "bomba": self.input.pressed("b"), "esquiva": self.esquiva > 0}, para=0)
            return
        if self.input.pressed("b"):
            self.bomba()
        if self.input.is_down("space") and not self.espera:
            self.atirar()

    def aparencia(self):
        no = self.node
        no.opacity = 0.35 if int(self.invencivel * 12) % 2 else 1.0
        bolha = no.find("Bolha")
        bolha.visible = self.escudo
        bolha.scale_x = bolha.scale_y = 1 + math.sin(self.game.time * 6) * 0.06

    def receber(self, m):
        """No host: confere o que o jogador remoto mandou (vem de outro computador)."""
        try:
            x, y, giro, escala = (float(v) for v in m["nave"])
        except (KeyError, TypeError, ValueError, OverflowError):
            return
        if not all(map(math.isfinite, (x, y, giro, escala))):
            return
        self.pedido = (max(-475, min(475, x)), max(-240, min(280, y)), giro, max(0.5, min(1, escala)),
                       bool(m.get("tiro")))
        if m.get("bomba") is True:
            self.bomba()
        if m.get("esquiva") is True and not self.descanso:
            self.esquiva, self.descanso = 0.16, 0.9
            self.invencivel = max(self.invencivel, 0.3)

    def remoto(self):
        self.aparencia()
        if self.pedido:
            no = self.node
            no.x, no.y, no.rotation, no.scale_x, tiro = self.pedido
            if tiro and not self.espera:
                self.atirar()

    def atirar(self):
        g = self.game
        self.espera = self.recarga * (0.5 if self.turbo else 1)
        # (desvio em x, ângulo em graus) de cada míssil, por nível da arma
        leque = {1: ((0, 0),), 2: ((-16, 0), (16, 0)), 3: ((0, 0), (-18, -10), (18, 10)),
                 4: ((-12, 0), (12, 0), (-26, -14), (26, 14))}[self.poder]
        for desvio, angulo in leque:
            tiro = g.spawn("prefabs/Tiro.json", self.node.x + desvio, self.node.y - 36)
            a = math.radians(angulo)
            tiro.rotation = angulo
            tiro.components["Rigidbody"].update(vx=math.sin(a) * 760, vy=-math.cos(a) * 760)
        g.burst(self.node.x, self.node.y - 42, "#fff3b0", 3, speed=90, life=0.12, gravity=0, glow=True)
        self.node.y += 2  # coice
        g.effect(self.node, "Squash").play(amount=0.06)
        g.play_sound("sons/tiro.wav")

    def bomba(self):
        """Apaga os tiros inimigos e fere tudo que está na tela."""
        g = self.game
        if not self.bombas or self.vidas <= 0:
            return
        self.bombas -= 1
        g.play_sound("sons/bomba.wav")
        self.invencivel = max(self.invencivel, 1.0)
        for tiro in g.group("tiro_inimigo"):
            g.burst(tiro.x, tiro.y, "#ff70a6", 4, life=0.3, gravity=0)
            g.destroy(tiro)
        for inimigo in g.group("inimigo"):
            g.scripts[inimigo].ferir(12)
        for i, cor in enumerate(("#ffffff", "#ffd166", "#ff9f1c")):
            g.after(i * 0.08, lambda c=cor, r=300 + i * 220: g.ring(self.node.x, self.node.y, c, r, 0.5))
        g.flash("#ffffff", 0.25)
        g.shake(22)
        g.hitstop(0.12)
        g.scripts[g.find("Controle")].distorcer(0.5)

    def on_collision(self, other):
        if self.game.rede.ativo and not self.game.rede.host:
            return
        if self.vidas <= 0 or other not in self.game.root.children:  # nave destruída não pega itens
            return
        if other.in_group("item"):
            self.pegar(other)
        elif other.in_group("tiro_inimigo"):
            if not self.esquiva:
                self.game.destroy(other)
                self.ferir()
        elif other.in_group("inimigo") and self.game.scripts[other].vida > 0:
            if not self.esquiva:
                if other.name != "Chefe":
                    self.game.scripts[other].ferir(99)
                self.ferir()

    def pegar(self, item):
        g = self.game
        cor = "#80ed99"
        if item.name == "Poder":
            self.poder, texto = min(4, self.poder + 1), "Arma +"
        elif item.name == "Escudo":
            self.escudo, texto, cor = True, "Escudo!", "#4cc9f0"
        elif item.name == "Bomba":
            self.bombas, texto, cor = min(5, self.bombas + 1), "Bomba +1", "#ff9f1c"
        elif item.name == "Turbo":
            self.turbo, texto, cor = 8.0, "Tiro rápido!", "#ffd166"
        else:
            self.vidas, texto, cor = min(5, self.vidas + 1), "Vida +1", "#ff6b6b"
        g.pontos += 50
        g.popup(item.x, item.y, texto, cor, "fontes/BoldPixels.ttf")
        g.play_sound("sons/item.wav")
        g.ring(self.node.x, self.node.y, cor, 100)
        g.burst(item.x, item.y, cor, 18, life=0.5, gravity=0, glow=True)
        g.effect(self.node, "Squash").play(amount=0.3)
        g.destroy(item)

    def ferir(self):
        if self.invencivel or self.vidas <= 0:
            return
        g = self.game
        controle = g.scripts[g.find("Controle")]
        self.invencivel = 1.5
        g.play_sound("sons/dano.wav")
        g.shake(16)
        g.hitstop(0.1)
        controle.distorcer()
        if self.escudo:
            self.escudo = False
            g.ring(self.node.x, self.node.y, "#4cc9f0", 140)
            g.burst(self.node.x, self.node.y, "#4cc9f0", 24, gravity=0, glow=True)
            return
        self.vidas -= 1
        self.poder = max(1, self.poder - 1)
        controle.perder_combo()
        if self.dono_rede is None:
            controle.pulsar("Vidas", 40, 24)
            getattr(g, "originais", {}).get("flash", g.flash)("#8a0a24", 0.2)  # só na tela de quem levou
        g.burst(self.node.x, self.node.y, "#ff9f1c", 30, glow=True)
        if self.vidas <= 0:
            self.node.visible = False
            self.node.find("Propulsor").visible = False
            g.effect(self.node.find("Propulsor"), "Particles").enabled = False
            g.burst(self.node.x, self.node.y, "#ff6b6b", 80, speed=420, life=1.0, glow=True)
            g.ring(self.node.x, self.node.y, "#ffffff", 260, 0.6)
            g.shake(28)
