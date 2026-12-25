"""Controlador da cena: menu, fases procedurais, câmera, parallax, HUD, pausa e fim de jogo."""
import json, math, os, random

TILE, CHAO, FUNDO = 64, 8, 13          # bloco em px, linha padrão do chão, última linha preenchida
TELA_W, TELA_H = 1280, 720
ESC = 2                                # escala da pixel art
# nome, céu, tinta do fundo, tinta do terreno, partículas do ar
TEMAS = [("Vale", "#57b7fb", "#ffffff", "#ffffff", "#ffffff"), ("Entardecer", "#f59a6b", "#ffc2a1", "#ffd9c2", "#ffd166"),
         ("Noite", "#1d2350", "#6a74b8", "#a9b2e8", "#c8ff7a"), ("Pântano", "#6f9a8b", "#b8d8b0", "#d4eab4", "#9be36b")]
# chave, rótulo, máximo de vezes
MELHORIAS = [("vida", "Coração extra", 3), ("espada", "Espada longa", 3), ("veloz", "Botas velozes", 3),
             ("pulo", "Pulo extra", 1), ("ima", "Ímã de moedas", 2), ("dash", "Dash rápido", 2)]


def gerar(fase, semente):
    """Monta uma fase. Python puro e determinístico: mesma fase+semente = mesmo mapa."""
    rng = random.Random(semente * 1000 + fase)
    largura = min(70 + fase * 10, 180)
    chao, plats, moedas, espinhos, inimigos, baus, decor = [], [], [], [], [], [], []
    topo = CHAO

    def trecho(n, altura):
        chao.extend([altura] * n)
        return len(chao) - n

    def enfeitar(ini, n, altura):
        for c in range(ini, ini + n):
            x, y = (c + .5) * TILE, altura * TILE
            r = rng.random()
            if r < .35:
                decor.append(("grama", x + rng.uniform(-20, 20), y, 4))
            elif r < .50:
                decor.append((rng.choice(["arbusto1", "arbusto2", "girassol", "pedra", "cerca", "abobora"]), x, y, -3))
            elif r < .56:
                decor.append((rng.choice(["arvore1", "arvore2"]), x, y, -5))
            elif r < .60:
                decor.append((rng.choice(["caixa", "barril"]), x, y, -2))

    trecho(9, topo)
    enfeitar(2, 7, topo)
    decor.append(("placa", 6.5 * TILE, topo * TILE, -1))
    tipos = ["slime", "slime", "rato"]
    if fase >= 2:
        tipos += ["morcego", "morcego"]
    if fase >= 3:
        tipos += ["demonio"]

    while len(chao) < largura - 20:           # sobra sempre 10+ colunas para a chegada
        sorte = rng.random()
        if sorte < .24 and chao[-1] is not None:          # buraco com arco de moedas
            vao = rng.randint(2, min(2 + fase // 2, 4))
            ini = trecho(vao, None)
            for k in range(vao + 1):
                t = k / vao
                moedas.append(((ini + k) * TILE, topo * TILE - 90 - math.sin(t * math.pi) * 90))
            topo = max(5, min(9, topo + rng.choice([-1, 0, 0, 1, 2])))
            trecho(3, topo)                                # sempre há onde pousar
        else:
            topo = max(5, min(9, topo + rng.choice([-2, -1, 0, 0, 1, 2])))
            n = rng.randint(5, 10)
            ini = trecho(n, topo)
            enfeitar(ini, n, topo)
            x0, x1 = ini * TILE, (ini + n) * TILE
            if rng.random() < .45:                        # plataforma flutuante
                w, p = rng.randint(3, min(4, n - 1)), ini + 1
                linha = topo - 3
                plats.extend((p + i, linha) for i in range(w))
                moedas.extend(((p + i + .5) * TILE, linha * TILE - 34) for i in range(w))
                if rng.random() < .3:
                    baus.append(((p + w / 2) * TILE, linha * TILE, rng.random() < min(.2 + fase * .05, .5)))
            elif rng.random() < .5:
                moedas.extend(((ini + 1 + i + .5) * TILE, topo * TILE - 40) for i in range(min(4, n - 2)))
            if n >= 7 and rng.random() < .15 + min(fase, 6) * .05:
                c = ini + n // 2
                espinhos.append((c * TILE + TILE / 2, topo * TILE))
            elif n >= 6 and rng.random() < .18:
                baus.append(((ini + n - 1.5) * TILE, topo * TILE, rng.random() < .2 and fase > 1))
            for _ in range(rng.randint(0, 1 + (fase >= 3 and n >= 8))):
                tipo = rng.choice(tipos)
                x = rng.uniform(x0 + 64, x1 - 40)
                y = topo * TILE - (150 if tipo == "morcego" else 190 if tipo == "demonio" else 0)
                inimigos.append((tipo, x, y, x0 + 24, x1 - 24))

    fim = trecho(largura - len(chao), topo)
    enfeitar(fim, 3, topo)
    return {"largura": largura, "chao": chao, "plats": plats, "moedas": moedas, "espinhos": espinhos,
            "inimigos": inimigos, "baus": baus, "decor": decor, "saida": ((largura - 4) * TILE, topo * TILE)}


class Script:
    when_paused = True

    # ---------- construção de nós ----------
    def no(self, nome, x, y, z=0, pai=None, **componentes):
        n = self.game.spawn("prefabs/Vazio.json", x, y)
        n.name, n.z_index = nome, z
        n.components.update(componentes)
        if pai:
            self.game.root.children.remove(n)
            pai.add(n)
        return n

    def sprite(self, img, w, h, color="#ffffff", repeat=0.0):
        return {"shape": "rect", "width": float(w), "height": float(h), "color": color,
                "image": f"imagens/{img}.png" if img else "", "repeat": repeat}

    def peca(self, nome, x, pe_y, z, escala=ESC):
        """Imagem apoiada pelo pé."""
        m = self.meta[nome]
        w, h = m["w"] * escala, m["h"] * escala
        return self.no(nome, x, pe_y - h / 2, z, Sprite=self.sprite(nome, w, h))

    def anim(self, folha):
        m = self.meta[folha]
        return {"image": f"imagens/{folha}.png", "frames": "", "fps": m["fps"], "columns": m["n"],
                "rows": 1, "loop": m["loop"]}

    def texto(self, t, x, y, tam=24, cor="#ffffff", z=120, contorno=4.0):
        return self.no("Texto", x, y, z, Label={"text": t, "size": float(tam), "color": cor, "font": "",
                                               "screen": True, "outline": contorno, "outline_color": "#1b1420"})

    # ---------- início ----------
    def start(self):
        g = self.game
        g.ctrl = self
        g.input.map("pausa", "p", "\x1b", "pad_start")
        g.input.map("atacar", "j", "k", "x", "mouse_left", "pad_x")
        g.input.map("pular", "space", "w", "up", "pad_a")
        g.input.map("dash", "shift", "l", "pad_b")
        g.input.map("esq", "left", "a", "pad_left")
        g.input.map("dir", "right", "d", "pad_right")
        g.input.map("cima", "up", "w", "pad_up")
        g.input.map("baixo", "down", "s", "pad_down")
        g.input.map("ok", "enter", "space", "pad_a")
        with open(os.path.join(g.dir, "imagens/folhas.json"), encoding="utf-8") as f:
            self.meta = json.load(f)
        g.play_music("sons/musica.wav")
        self.partida = getattr(g, "partida", None)
        self.botoes, self.sel, self.overlay, self.estado = [], 0, [], "menu"
        self.moedas, self.baus, self.chamas, self.hud = [], [], [], {}
        self.relogio, self.mouse_antes = 0.0, None
        self.fundos = [(self.no("Fundo", 640, TELA_H - self.meta[img]["h"] / 2, z,
                                Sprite=self.sprite(img, 3 * TELA_W, self.meta[img]["h"], repeat=1.0)), fator, vento)
                       for img, fator, vento, z in (("nuvens", .08, 6, -30), ("montanhas", .18, 0, -29),
                                                     ("nuvens_frente", .35, 14, -28))]
        fase = self.partida["fase"] if self.partida else 1
        self.mapa = gerar(fase, self.partida["semente"] if self.partida else 3)
        self.largura = self.mapa["largura"] * TILE
        self.tema = TEMAS[(fase - 1) // 2 % len(TEMAS)]
        self.chefe = None
        self.ceu = self.no("Ceu", 640, 360, -31, Sprite=self.sprite("", 2000, 900, self.tema[1]))
        for n, _, _ in self.fundos:
            n.modulate = self.tema[2]
        self.construir()
        for n in g.root.children:
            if n.z_index > -28 and n.name != "Ceu":
                n.modulate = self.tema[3]
        self.camera = self.no("Camera", 640, TELA_H / 2, Camera={
            "zoom": 1.0, "smooth": 0.0, "look": 0.0, "min_x": 0.0, "max_x": float(self.largura),
            "min_y": 0.0, "max_y": float(TELA_H)})
        self.olhar = 0.0
        if self.partida:
            self.comecar_fase()
        else:
            self.menu()

    def construir(self):
        m = self.mapa
        chao = []
        extra = 12  # sobra além das bordas, para a câmera nunca ver o fim do mundo
        for c in range(-extra, m["largura"] + extra):
            topo = m["chao"][max(0, min(m["largura"] - 1, c))]
            if topo is not None:
                chao.extend([c, l] for l in range(topo, FUNDO))
        base = {"tile": float(TILE), "color": "#6a7385", "image": "imagens/chao.png", "source": 32.0, "column": 0.0}
        self.no("Chao", 0, 0, 0, Tilemap={**base, "row": 0.0, "tiles": chao})
        # o colisor de tamanho zero só liga o "one_way"; o nó fica bem longe para ele não atrapalhar
        self.no("Plataformas", 0, -100 * TILE, 0,
                Tilemap={**base, "row": 12.0, "tiles": [[c, l + 100] for c, l in m["plats"]]},
                BoxCollider={"shape": "rect", "width": 0.0, "height": 0.0, "trigger": False, "one_way": True,
                             "layer": "", "ignore": ""})
        for nome, x, y, z in m["decor"]:
            self.peca(nome, x, y + 4, z)
        for x, y in m["espinhos"]:
            self.peca("espinho", x, y + 2, 1)

    def povoar(self):
        m = self.mapa
        ico = self.meta["moeda"]
        for x, y in m["moedas"]:
            self.moedas.append(self.no("Moeda", x, y, 1, Sprite=self.sprite("moeda", ico["w"] * 2.5, ico["h"] * 2.5)))
        b = self.meta["bau"]
        for x, y, mimico in m["baus"]:
            if mimico:
                self.inimigo("mimico", x, y, x - 200, x + 200)
                continue
            n = self.no("Bau", x, y - b["h"], 1, Sprite=self.sprite("bau", b["w"] * ESC, b["h"] * ESC),
                        Animation={"frames": "0", "fps": 1.0, "columns": b["n"], "rows": 1,
                                   "animations": {"abrir": {"frames": "", "fps": 14, "columns": b["n"], "rows": 1,
                                                            "loop": False, "image": "imagens/bau.png"}}})
            self.baus.append(n)
        for dado in m["inimigos"]:
            self.inimigo(*dado)
        sx, sy = m["saida"]
        self.peca("bandeira", sx, sy + 4, -1, 3)
        for dx in (-60, 60):
            self.peca("caixa", sx + dx, sy, -2, 1)
            self.chamas.append(self.no("Chama", sx + dx, sy - 104, 1, Sprite=self.sprite("chama", 128, 128),
                                       Animation={"frames": ",".join(map(str, range(34))), "fps": 24.0,
                                                  "columns": 6, "rows": 6}))
            self.chamas[-1].modulate = "#ffae42"

    def inimigo(self, tipo, x, y, x0, x1):
        n = self.game.spawn("prefabs/Inimigo.json", x, y)
        self.game.scripts[n].configurar(tipo, x0, x1)
        return n

    def comecar_fase(self):
        self.estado = "jogando"
        self.povoar()
        self.player = self.game.spawn("prefabs/Player.json", 2.5 * TILE, CHAO * TILE - 40)
        self.pc = self.game.scripts[self.player]
        self.montar_hud()
        if self.partida["fase"] % 5 == 0:
            sx, sy = self.mapa["saida"]
            self.chefe = self.inimigo("demonio", sx - 250, sy - 130, sx - 600, sx)
            self.game.scripts[self.chefe].virar_chefe(8 + self.partida["fase"])
            self.texto("CHEFE", 0, 270, 22, "#ff8fab")
            for nome, cor, z in (("chefe_trilho", "#2b1d28", 100), ("chefe_vida", "#ef476f", 101)):
                self.hud[nome] = self.no("Hud", 0, 0, z, Sprite=self.sprite("", 400, 14, cor))
        self.game.popup(3.5 * TILE, 5 * TILE, f"FASE {self.partida['fase']}: {self.tema[0]}", "#ffe08a")

    def nova_partida(self):
        self.game.partida = {"fase": 1, "vida": 4, "max": 5, "upg": {}, "moedas": 0, "pontos": 0, "semente": random.randrange(10 ** 6)}
        self.game.change_scene("AventuraInfinita.json")

    def sair_para_menu(self):
        self.game.partida = None
        self.game.change_scene("AventuraInfinita.json")

    def fechar_jogo(self):
        from PySide6.QtWidgets import QApplication
        QApplication.quit()

    # ---------- telas ----------
    def limpar_tela(self):
        for n in self.overlay:
            self.game.destroy(n)
        self.overlay, self.botoes = [], []

    def painel(self, titulo, subtitulo, opcoes, veu=True):
        """Livro com título e botões; serve para menu, pausa e fim."""
        self.limpar_tela()
        self.sel, self.relogio = 0, 0.0
        itens = self.overlay
        cx = self.camera.x if hasattr(self, "camera") else 640
        if veu:
            itens.append(self.no("Veu", cx, 360, 90, Sprite=self.sprite("", 2000, 1000, "#0d0a14")))
            itens[-1].opacity = .55
        itens.append(self.no("Livro", cx, 360, 91, Sprite=self.sprite("livro", 224 * 3.4, 160 * 3.4)))
        itens.append(self.texto(titulo, 0, -180, 52, "#ffe08a", 130, 7.0))
        itens.append(self.texto(subtitulo, 0, -118, 22, "#ffffff", 130))
        for i, (rotulo, acao) in enumerate(opcoes):
            y = -40 + i * 82
            b = self.no("Botao", cx, 360 + y, 110, Sprite=self.sprite("botao", 62 * 5, 14 * 4.5))
            t = self.texto(rotulo, 0, y, 28, "#ffffff", 130, 5.0)
            itens += [b, t]
            self.botoes.append((b, t, y, acao))

    def rotulo_volume(self):
        return f"Volume: {round(self.game.volume('music') * 100)}%"

    def mudar_volume(self):
        v = {1.0: .5, .5: 0.0}.get(self.game.volume("music"), 1.0)
        for tipo in ("music", "effects"):
            self.game.set_volume(tipo, v)
        sel = self.sel
        (self.pausar if self.estado == "pausa" else self.menu)()
        self.sel = sel

    def menu(self):
        self.estado = "menu"
        rec = self.game.load("recorde", {"fase": 0, "pontos": 0})
        sub = f"Recorde: fase {rec['fase']}  •  {rec['pontos']} pontos" if rec["fase"] else "Uma jornada sem fim"
        self.painel("AVENTURA INFINITA", sub, [("Jogar", self.nova_partida), (self.rotulo_volume(), self.mudar_volume), ("Sair", self.fechar_jogo)], veu=False)
        ajuda = "A/D mover  •  Espaço pular (2x)  •  J/clique atacar  •  Shift dash  •  P/Esc pausar"
        self.overlay.append(self.texto(ajuda, 0, 205, 18, "#fff4d6", 130))
        cred = "Herói: Ozzbit Games  •  UI: Crusenho  •  Montanhas: Vicente Nitti (CC BY 4.0)"
        self.overlay.append(self.texto(cred, 0, 330, 14, "#ffffff", 130, 3.0))

    def pausar(self):
        self.estado = "pausa"
        self.game.pause()
        self.painel("PAUSA", f"Fase {self.partida['fase']}",
                    [("Continuar", self.continuar), ("Recomeçar", self.nova_partida), (self.rotulo_volume(), self.mudar_volume), ("Menu", self.sair_para_menu)])

    def continuar(self):
        self.limpar_tela()
        self.estado = "jogando"
        self.game.pause(False)

    def morrer(self):
        self.estado = "morrendo"
        p = self.partida
        rec = self.game.load("recorde", {"fase": 0, "pontos": 0})
        novo = p["pontos"] > rec["pontos"]
        if novo:
            self.game.save("recorde", {"fase": p["fase"], "pontos": p["pontos"]})

        def mostrar():
            self.estado = "fim"
            self.game.play_sound("sons/fim.wav")
            extra = "NOVO RECORDE!  " if novo else ""
            self.painel("FIM DE JOGO", f"{extra}Fase {p['fase']}  •  {p['pontos']} pontos",
                        [("Tentar de novo", self.nova_partida), ("Menu", self.sair_para_menu)])
        self.game.after(1.1, mostrar)

    def vencer(self):
        self.estado = "vitoria"
        g, (x, y) = self.game, self.mapa["saida"]
        self.pontuar(500, x, y - 120)
        g.play_sound("sons/portal.wav")
        g.flash("#fff1b8", .4)
        g.shake(7)
        for k in range(8):
            g.after(k * .1, lambda: g.burst(x + random.uniform(-150, 150), y - random.uniform(60, 260),
                                            random.choice(["#ffd166", "#ef476f", "#06d6a0", "#8ecbff"]), 30,
                                            speed=320, glow=True))
        self.partida["fase"] += 1
        g.after(1.0, self.escolher)

    def escolher(self):
        self.estado = "upgrade"
        tem = self.partida["upg"]
        livres = [m for m in MELHORIAS if tem.get(m[0], 0) < m[2]]
        opcoes = [(r, lambda k=k: self.melhorar(k)) for k, r, _ in random.sample(livres, min(3, len(livres)))]
        self.painel("FASE CONCLUÍDA", "Escolha uma melhoria", opcoes or [("Continuar", lambda: self.melhorar(""))])

    def melhorar(self, chave):
        p = self.partida
        p["upg"][chave] = p["upg"].get(chave, 0) + 1
        if chave == "vida":
            p["max"] += 1
            p["vida"] = p["max"]
        self.estado = "vitoria"
        self.limpar_tela()
        self.game.change_scene("AventuraInfinita.json", .6)

    def navegar(self, dt):
        """Teclado, controle e mouse nos botões. Anima à mão porque tweens param na pausa."""
        i, n = self.input, len(self.botoes)
        antes = self.sel
        self.relogio += dt
        if i.pressed("cima"):
            self.sel = (self.sel - 1) % n
        if i.pressed("baixo"):
            self.sel = (self.sel + 1) % n
        cx, cy = self.game.cam or (640, 360)
        mx, my = i.mouse[0] - cx, i.mouse[1] - cy
        sobre = next((k for k, b in enumerate(self.botoes) if abs(mx) < 155 and abs(my - b[2]) < 32), None)
        if sobre is not None and (mx, my) != self.mouse_antes:
            self.sel = sobre
        self.mouse_antes = mx, my
        if antes != self.sel:
            self.game.play_sound("sons/foco.wav")
        for k, (b, t, _, _) in enumerate(self.botoes):
            ativo = k == self.sel
            b.components["Sprite"]["image"] = f"imagens/botao{'_sel' if ativo else ''}.png"
            alvo = 1.1 + math.sin(self.relogio * 6) * .02 if ativo else 1.0
            b.scale_x = b.scale_y = b.scale_x + (alvo - b.scale_x) * min(1, dt * 16)
            t.components["Label"]["color"] = "#ffe08a" if ativo else "#ffffff"
        if self.relogio > (.7 if self.estado == "upgrade" else .25) and (i.pressed("ok") or (i.pressed("mouse_left") and sobre is not None)):
            self.game.play_sound("sons/clique.wav")
            self.botoes[self.sel][3]()

    # ---------- HUD ----------
    def montar_hud(self):
        tam = {"coracao": (13, 10), "energia": (12, 14), "moeda": (11, 12)}
        def ico(img, x, y, esc=3):
            w, h = tam[img]
            n = self.no("Hud", 0, 0, 100, Sprite=self.sprite(img, w * esc, h * esc))
            self.hud.setdefault("fixos", []).append((n, x, y))
            return n
        self.hud["vidas"] = [ico("coracao", -600 + i * 46, -320) for i in range(self.partida["max"])]
        self.hud["pulo"] = ico("energia", -600, -272)
        ico("moeda", -556, -272)
        self.hud["moedas"] = self.texto("0", -505, -272, 28)
        self.hud["pontos"] = self.texto("0", 500, -320, 34, "#ffe08a")
        self.hud["combo"] = self.texto("", 500, -276, 24, "#ff8fab")
        self.texto(f"Fase {self.partida['fase']}", 0, -330, 26)
        for nome, cor, z in (("trilho", "#2b1d28", 100), ("prog", "#ffd166", 101)):
            self.hud[nome] = self.no("Hud", 0, 0, z, Sprite=self.sprite("", 300, 8, cor))

    def atualizar_hud(self, cx):
        p, h = self.partida, self.hud
        for n, x, y in h["fixos"]:
            n.x, n.y = cx + x, 360 + y
        for i, n in enumerate(h["vidas"]):
            n.components["Sprite"]["image"] = f"imagens/coracao{'' if i < p['vida'] else '_vazio'}.png"
            pulsa = p["vida"] == 1 and i == 0
            n.scale_x = n.scale_y = 1 + (abs(math.sin(self.game.time * 8)) * .25 if pulsa else 0)
        h["pulo"].components["Sprite"]["image"] = f"imagens/energia{'' if self.pc.pulos else '_vazia'}.png"
        h["moedas"].components["Label"]["text"] = str(p["moedas"])
        h["pontos"].components["Label"]["text"] = f"{p['pontos']:06d}"
        h["combo"].components["Label"]["text"] = f"COMBO x{self.pc.combo}" if self.pc.combo > 1 else ""
        if "chefe_vida" in h:
            f = max(0, self.game.scripts[self.chefe].vida / self.vida_chefe) if self.chefe else 0
            h["chefe_trilho"].x, h["chefe_trilho"].y = cx, 660
            h["chefe_vida"].components["Sprite"]["width"] = 400 * f
            h["chefe_vida"].x, h["chefe_vida"].y = cx - 200 + 200 * f, 660
        frac = max(0, min(1, self.player.x / self.mapa["saida"][0]))
        h["trilho"].x, h["trilho"].y = cx, 62
        h["prog"].components["Sprite"]["width"] = 300 * frac
        h["prog"].x, h["prog"].y = cx - 150 + 150 * frac, 62

    def pontuar(self, pontos, x, y):
        self.partida["pontos"] += pontos
        self.game.popup(x, y, f"+{pontos}", "#ffe08a")

    # ---------- quadro ----------
    def update(self, dt):
        g, i = self.game, self.input
        if self.estado == "pausa":
            if i.pressed("pausa"):
                return self.continuar()
            return self.navegar(dt)
        if self.estado == "jogando" and i.pressed("pausa"):
            return self.pausar()

        if self.estado == "menu":
            self.olhar += dt * 60
            x = 640 + self.olhar % max(1, self.largura - TELA_W)
        else:
            olhar = 110 * self.pc.lado
            self.olhar += (olhar - self.olhar) * min(1, dt * 2.5)
            alvo = self.player.x + self.olhar
            x = self.camera.x + (alvo - self.camera.x) * min(1, dt * 7)
        x = max(640, min(self.largura - 640, x))
        self.camera.x = x
        for n, fator, vento in self.fundos:
            n.x = x - (x * fator + g.time * vento) % TELA_W

        if self.overlay:
            for n in self.overlay:
                if n.name in ("Veu", "Livro"):
                    n.x, n.y = x, 360
            for b, _, y, _ in self.botoes:
                b.x, b.y = x, 360 + y
        if self.botoes:
            self.navegar(dt)
        self.ceu.x = x
        if self.estado == "menu":
            return

        self.ceu.x = x
        if random.random() < dt * 8:
            g.burst(x + random.uniform(-640, 640), random.uniform(150, 600), self.tema[4], 1,
                    speed=30, life=1.5, size=3, gravity=-15, glow=True)
        px, py = self.player.x, self.player.y
        for m in list(self.moedas):
            dx, dy = px - m.x, py - m.y
            d = math.hypot(dx, dy)
            if d < 110 + 80 * self.partida["upg"].get("ima", 0):                                       # ímã
                m.x += dx * min(1, dt * 9)
                m.y += dy * min(1, dt * 9)
            if d < 36 and self.estado == "jogando":
                self.moedas.remove(m)
                self.partida["moedas"] += 1
                self.partida["pontos"] += 10
                g.burst(m.x, m.y, "#ffd166", 8, speed=160, life=.35, glow=True)
                g.play_sound("sons/moeda.wav")
                g.destroy(m)
            elif abs(dx) < 800:
                m.scale_x = math.cos(g.time * 5 + m.y * .05)       # moeda girando
        for b in list(self.baus):
            if abs(px - b.x) < 56 and abs(py - b.y) < 70:
                self.abrir(b)
        if self.estado == "jogando":
            for x_, y_ in self.mapa["espinhos"]:
                if abs(px - x_) < 40 and -10 < y_ - (py + 38) < 18:
                    self.pc.ferir(x_)
            if px >= self.mapa["saida"][0] - 30:              # linha de chegada: não dá para pular por cima
                if self.chefe:
                    self.player.x = self.mapa["saida"][0] - 31
                else:
                    self.vencer()
        self.atualizar_hud(x)

    def abrir(self, bau):
        g, p = self.game, self.partida
        self.baus.remove(bau)
        g.animate(bau, "abrir")
        g.play_sound("sons/bau.wav")
        g.burst(bau.x, bau.y - 20, "#ffd166", 34, speed=330, glow=True)
        g.ring(bau.x, bau.y, "#ffe08a", 110)
        g.shake(5)
        if p["vida"] < p["max"] and random.random() < .5:
            p["vida"] += 1
            g.popup(bau.x, bau.y - 50, "+1 VIDA", "#ff5d73")
        else:
            p["moedas"] += 10
            self.pontuar(150, bau.x, bau.y - 50)
