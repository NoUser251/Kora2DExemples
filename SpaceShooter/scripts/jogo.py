"""Controla a partida: estrelas, ondas, placar, combo, pausa e fim de jogo.

Online: o host simula tudo e manda 30 fotos por segundo; o cliente só desenha e envia a própria nave."""
import json
import math
import os
import random

INIMIGOS = ("Inimigo1", "Inimigo2", "Inimigo3", "Inimigo4")
TEMPO_COMBO = 2.5  # segundos para emendar o próximo abate
CORES = ("#ffffff", "#ff9a9a", "#9aff9a", "#ffe08a", "#d0a0ff", "#8affff", "#ffb070", "#a0b8ff")
EFEITOS = ("burst", "ring", "popup", "shake", "flash", "play_sound")  # repetidos na tela dos clientes
OBJETOS = ("Tiro", "TiroInimigo", "Inimigo1", "Inimigo2", "Inimigo3", "Inimigo4", "Chefe",
           "Poder", "Turbo", "Escudo", "Bomba", "Vida")
HUD = ("Aviso", "Chefao")


class Script:
    when_paused = True

    def start(self):
        g = self.game
        g.pontos, g.onda, g.fim = 0, 0, False
        g.chefe = None
        g.play_music("sons/musica.wav")
        self.alarme, self.pontos_antes = 0.0, 0
        g.combo, g.combo_tempo = 0, 0.0
        self.fila, self.espera = [], 1.0
        self.mostrado = 0
        self.dobra = 1.0  # velocidade das estrelas: sobe entre as ondas
        self.estrelas, self.cometa = [], 0.0
        g.effect("Tela", "Shader").enabled = False
        g.after(0, self.criar_estrelas)  # depois que a cena terminou de entrar
        self.naves, self.copias, self.envio, self.ultimo_id = {}, {}, 0.0, 0
        self.cliente = g.rede.ativo and not g.rede.host
        g.eventos = []
        if g.rede.host and not hasattr(g, "originais"):  # o Game é o mesmo entre as cenas: instala uma vez
            g.originais = {nome: getattr(g, nome) for nome in EFEITOS}
            for nome, original in g.originais.items():
                def gravar(*a, _nome=nome, _original=original, **k):
                    if len(g.eventos) < 100:
                        g.eventos.append([_nome, a, k])
                    _original(*a, **k)
                setattr(g, nome, gravar)

    def criar_estrelas(self):
        for i in range(70):
            tamanho = random.choice((2, 2, 3, 4))
            no = self.game.root.add(type(self.node)("Estrela", random.uniform(-512, 512), random.uniform(-320, 320),
                                                    z_index=-10, opacity=tamanho / 4))
            no.add_component("Sprite")
            no.components["Sprite"].update(width=tamanho, height=tamanho,
                                           color=random.choice(("#cfe8ff", "#cfe8ff", "#ffe8c2", "#d8c2ff")))
            self.estrelas.append((no, tamanho, tamanho * 30))

    def abate(self, pontos, x, y):
        """Soma os pontos com o multiplicador do combo."""
        g = self.game
        if g.fim:  # míssil ainda no ar não muda o placar já salvo
            return
        g.combo += 1
        g.combo_tempo = TEMPO_COMBO
        vezes = min(5, 1 + g.combo // 5)
        g.pontos += pontos * vezes
        g.popup(x, y, "+%d" % (pontos * vezes), "#ffd166" if vezes == 1 else "#ff9f1c", "fontes/BoldPixels.ttf")
        if g.combo % 5 == 0 and vezes <= 5:
            self.pulsar("Combo", 40, 26)

    def perder_combo(self):
        self.game.combo = 0

    def distorcer(self, tempo=0.25):
        """Separa as cores da tela por um instante."""
        efeito = self.game.effect("Tela", "Shader")
        efeito.enabled = True
        self.game.after(tempo, lambda: setattr(efeito, "enabled", False))

    def pulsar(self, nome, grande, normal):
        rotulo = self.game.find(nome).components["Label"]
        rotulo["size"] = grande
        self.game.tween(rotulo, {"size": normal}, 0.35, "volta")

    def nova_onda(self):
        g = self.game
        g.onda += 1
        self.dobra = 9.0
        if g.onda % 5 == 0:
            self.fila = ["Chefe"]
            self.espera = 2.2
            g.play_sound("sons/alerta.wav")
            self.avisar("!! CHEFÃO !!", 2.2)
            for i in range(4):
                g.after(i * 0.5, lambda: (g.flash("#5a0010", 0.2), g.shake(7), self.pulsar("Aviso", 64, 44)))
        else:
            tipos = INIMIGOS[:min(g.onda, 4)]  # um tipo novo por onda
            self.fila = [random.choice(tipos) for _ in range(5 + g.onda * 2)]
            self.espera = 1.2
            self.avisar("Onda %d" % g.onda)
            g.play_sound("sons/onda.wav")
            self.pulsar("Aviso", 90, 44)

    def avisar(self, texto, tempo=1.5):
        rotulo = self.game.find("Aviso").components["Label"]
        rotulo["text"] = texto
        if tempo:
            self.game.after(tempo, lambda: rotulo["text"] == texto and rotulo.update(text=""))

    def texto(self, nome, valor):
        self.game.find(nome).components["Label"]["text"] = valor

    def mover_estrelas(self, dt):
        self.dobra += (1.0 - self.dobra) * min(1, dt * 2)
        for no, tamanho, velocidade in self.estrelas:
            no.y += velocidade * self.dobra * dt
            no.components["Sprite"]["height"] = tamanho * max(1.0, self.dobra * 1.5)  # risco de velocidade
            if no.y > 330:
                no.x, no.y = random.uniform(-512, 512), -330
        self.cometa -= dt
        if self.cometa <= 0:
            self.cometa = random.uniform(2, 6)
            getattr(self.game, "originais", {}).get("burst", self.game.burst)(random.uniform(-500, 500), random.uniform(-300, 0), "#bde0fe", 6,
                            speed=40, life=0.8, size=3, gravity=900, glow=True)

    def on_rede(self, msg):
        g, evento, de = self.game, msg.get("evento"), msg.get("de")
        if evento == "caiu":
            g.pause(False)
            g.change_scene("SpaceShooter.json")
        elif not g.rede.host:
            if msg.get("cmd") in ("jogo", "menu"):
                g.change_scene("jogo.json" if msg["cmd"] == "jogo" else "SpaceShooter.json")
            elif "foto" in msg:
                self.aplicar(msg)
        elif evento == "saiu":
            nave = self.naves.pop(de, None)
            if nave:
                g.destroy(nave)
        elif "nave" in msg and de in g.rede.jogadores:
            if de not in self.naves:
                self.naves[de] = self.nova_nave(de)
            g.scripts[self.naves[de]].receber(msg)

    def nova_nave(self, numero):
        g = self.game
        base = g.find("Player")
        dados = base.to_dict()
        dados.update(name="Nave%d" % numero, x=base.x, y=base.y, visible=True, modulate=CORES[numero % len(CORES)])
        for filho in dados["children"]:
            if filho["name"] == "Propulsor":
                filho["visible"] = True
        nave = type(base)(**dados)
        g.root.add(nave)
        g._enter(nave)
        g.scripts[nave].dono_rede = numero
        return nave

    def fotografar(self):
        """No host: tudo o que os clientes precisam desenhar."""
        g = self.game
        objetos, naves = [], []
        for no in g.root.children:
            if no.name in OBJETOS and len(objetos) < 500:
                if not hasattr(no, "rid"):
                    self.ultimo_id += 1
                    no.rid = self.ultimo_id
                v = no.components["Rigidbody"]
                parado = g.fim
                objetos.append([no.rid, no.name, round(no.x), round(no.y), round(no.rotation), round(no.scale_x, 2),
                                0 if parado else round(v["vx"]), 0 if parado else round(v["vy"]),
                                no.modulate, "Material" in no.components])
        for numero, no in [(0, g.find("Player")), *self.naves.items()]:
            s = g.scripts[no]
            naves.append([numero, round(no.x), round(no.y), round(no.rotation), round(no.scale_x, 2),
                          s.vidas, s.bombas, s.escudo, round(s.invencivel, 2), s.turbo > 0])
        g.rede.enviar({"foto": objetos, "naves": naves, "efeitos": g.eventos, "pontos": g.pontos,
                       "onda": g.onda, "combo": g.combo, "fim": g.fim,
                       "hud": [g.find(n).components["Label"]["text"] for n in HUD]})
        g.eventos = []

    def criar_copia(self, nome):
        """No cliente: o prefab sem script nem colisor; a física só move entre uma foto e outra."""
        g = self.game
        with open(os.path.join(g.dir, "prefabs/%s.json" % nome), encoding="utf-8") as f:
            dados = json.load(f)
        for tipo in ("Script", "BoxCollider"):
            dados["components"].pop(tipo, None)
        no = type(self.node)(**dados)
        g.root.add(no)
        g._enter(no)
        return no

    def aplicar(self, foto):
        g = self.game
        try:
            vistos = set()
            for rid, nome, x, y, giro, escala, vx, vy, cor, piscando in foto["foto"]:
                if nome not in OBJETOS:  # o nome vira caminho de arquivo
                    continue
                no = self.copias.get(rid) or self.criar_copia(nome)
                self.copias[rid] = no
                vistos.add(rid)
                no.x, no.y, no.rotation, no.scale_x, no.scale_y, no.modulate = x, y, giro, escala, escala, cor
                no.components["Rigidbody"].update(vx=vx, vy=vy)
                if piscando:
                    no.components["Material"] = {"file": "branco.kora"}
                else:
                    no.components.pop("Material", None)
            for rid in set(self.copias) - vistos:
                g.destroy(self.copias.pop(rid))

            presentes = set()
            for numero, x, y, giro, escala, vidas, bombas, escudo, invencivel, turbo in foto["naves"]:
                eu = numero == g.rede.id
                if eu:
                    no = g.find("Player")
                else:
                    presentes.add(numero)
                    if numero not in self.naves:
                        self.naves[numero] = self.nova_nave(numero)
                    no = self.naves[numero]
                    no.x, no.y, no.rotation, no.scale_x = x, y, giro, escala
                s = g.scripts[no]
                morreu = vidas <= 0 < s.vidas
                if eu and vidas < s.vidas:
                    g.flash("#8a0a24", 0.2)
                s.vidas, s.bombas, s.escudo, s.invencivel = vidas, bombas, escudo, invencivel
                s.turbo = 1.0 if turbo else 0.0
                if not eu:
                    s.aparencia()
                if morreu:
                    no.visible = no.find("Propulsor").visible = False
                    g.effect(no.find("Propulsor"), "Particles").enabled = False
            for numero in set(self.naves) - presentes:
                g.destroy(self.naves.pop(numero))

            for nome, args, opcoes in foto["efeitos"]:
                if nome in EFEITOS:
                    getattr(g, nome)(*args, **opcoes)

            if foto["onda"] != g.onda:
                self.dobra = 9.0
            g.pontos, g.onda, g.combo = int(foto["pontos"]), int(foto["onda"]), int(foto["combo"])
            for nome, valor in zip(HUD, foto["hud"]):
                self.texto(nome, str(valor))
            if foto["fim"] and not g.fim:
                g.fim = True
                g.save("recorde", max(g.pontos, g.load("recorde", 0)))
        except (KeyError, TypeError, ValueError, AttributeError) as erro:
            print("Foto inválida do host:", erro)

    def placar(self, dt):
        g = self.game
        player = g.scripts[g.find("Player")]
        if g.pontos > self.mostrado:  # o placar sobe contando
            self.mostrado = min(g.pontos, self.mostrado + max(7, int((g.pontos - self.mostrado) * dt * 10)))
        self.texto("Pontos", "Pontos %d" % (g.pontos if g.fim else self.mostrado))
        self.texto("Onda", "Onda %d" % max(g.onda, 1))
        self.texto("Vidas", "Vidas " + "♥" * max(0, player.vidas))
        self.texto("Combo", "COMBO %d  x%d" % (g.combo, min(5, 1 + g.combo // 5)) if g.combo > 1 else "")
        self.texto("Bombas", "Bombas %d" % player.bombas)
        if g.pontos > self.pontos_antes:  # o placar "pula" a cada ponto
            self.pulsar("Pontos", 34, 26)
        self.pontos_antes = g.pontos
        self.alarme -= dt
        if player.vidas == 1 and not g.fim and self.alarme <= 0:  # última vida: coração bate
            self.alarme = 0.9
            self.pulsar("Vidas", 38, 26)

    def update(self, dt):
        g = self.game
        if self.cliente:
            self.mover_estrelas(dt)
            return self.placar(dt)
        if g.rede.host:
            self.envio -= dt
            if self.envio <= 0:
                self.envio = 1 / 30
                self.fotografar()
        if g.fim:
            if self.input.pressed("enter"):
                g.pause(False)
                g.rede.enviar({"cmd": "jogo"})
                g.change_scene("jogo.json")
            elif self.input.pressed("m"):
                g.pause(False)
                g.rede.enviar({"cmd": "menu"})
                g.change_scene("SpaceShooter.json")
            return
        if self.input.pressed("p") and not g.rede.ativo:  # online não pausa
            g.pause(not g.paused)
            self.avisar("PAUSA" if g.paused else "", 0)
        if g.paused:
            return
        self.mover_estrelas(dt)

        g.combo_tempo -= dt
        if g.combo_tempo <= 0:
            self.perder_combo()
        self.placar(dt)
        chefe = g.chefe
        self.texto("Chefao", "CHEFÃO " + "|" * max(0, chefe.vida * 40 // chefe.vida_max) if chefe else "")
        if all(g.scripts[n].vidas <= 0 for n in g.group("player")):
            return self.acabar()

        self.espera -= dt
        if self.fila:
            if self.espera <= 0:
                nome = self.fila.pop()
                x = 0 if nome == "Chefe" else random.uniform(-440, 440)
                g.spawn("prefabs/%s.json" % nome, x, -420 if nome == "Chefe" else -350)
                self.espera = max(0.35, 1.1 - g.onda * 0.05)
        elif not g.group("inimigo") and self.espera <= 0:
            self.nova_onda()

    def acabar(self):
        g = self.game
        g.fim = True
        recorde = max(g.pontos, g.load("recorde", 0))
        g.save("recorde", recorde)
        self.texto("Pontos", "Pontos %d" % g.pontos)
        self.avisar("FIM DE JOGO", 0)
        g.play_sound("sons/fim.wav")
        self.pulsar("Aviso", 100, 44)
        self.texto("Chefao", "%d pontos (recorde %d)   ENTER: de novo   M: menu" % (g.pontos, recorde))
        g.after(1.0, g.pause)
