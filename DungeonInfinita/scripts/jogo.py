"""RPG de dungeons procedurais infinitas. Um único controlador: mapa, herói, inimigos, itens e HUD."""
import math, random

T, W, H = 64, 44, 32                      # bloco em px e tamanho do mapa em blocos
# folha: (quadros andando, vida, dano, velocidade, xp)
INIMIGOS = {"cranio": (4, 14, 1, 190, 5), "esqueleto": (10, 30, 1, 110, 8), "vampiro": (8, 45, 1, 160, 14), "ceifador": (10, 80, 2, 95, 22)}
QUADROS = {"esqueleto": (6, 9, 17), "vampiro": (6, 16, 14), "ceifador": (6, 15, 15)}   # parado, ataque, morte
LOJA = [("Curar tudo", 30), ("10 flechas", 15), ("Afiar espada (+6 de dano)", 60)]
TEMAS = [("Cripta", "#ffffff"), ("Catacumbas Musgosas", "#9fe08f"), ("Cavernas Geladas", "#90c4ff"),
         ("Forja Infernal", "#ff9a80"), ("Abismo", "#c49aff")]          # muda a cada 2 andares
EVENTOS = {"": "", "horda": "HORDA: mais inimigos, ouro em dobro", "tesouro": "SALA DO TESOURO: baús por toda parte",
           "frenesi": "FRENESI: inimigos rápidos, XP em dobro", "armadilhas": "ARMADILHAS: olhe onde pisa",
           "enxame": "ENXAME de crânios"}
RELIQUIAS = {"vampirismo": "cura 1 a cada 4 abates", "leque": "atira 3 flechas", "critico": "25% de golpe triplo",
             "espinhos": "ferir você fere quem está perto", "botas": "esquiva recarrega 2x", "ganancia": "+50% de ouro",
             "giro": "a espada acerta em volta"}
CLASSES = [
    dict(nome="Cavaleiro", img="cavaleiro", hp=14, dano=22, vel=240, flechas=8,
         poder="Redemoinho", desc="golpe em toda a volta", resumo="Resistente e forte"),
    dict(nome="Arqueiro", img="arqueiro", hp=8, dano=17, vel=270, flechas=40,
         poder="Chuva de flechas", desc="14 flechas em círculo", resumo="Flechas mais fortes"),
    dict(nome="Ladino", img="ladino", hp=9, dano=18, vel=310, flechas=12,
         poder="Sombra", desc="3s intocável, dano triplo", resumo="Veloz, crítico e esquivo")]
MELHORIAS = [("Força: +8 de dano", "dano", 8), ("Vigor: +2 de vida máxima", "maxhp", 2),
             ("Agilidade: +30 de velocidade", "vel", 30), ("Aljava: +10 flechas", "flechas", 10),
             ("Fúria: ataca mais rápido", "recarga", -0.05)]


def gerar(andar, semente):
    """Salas ligadas por corredores. Determinístico: mesma semente e andar = mesmo mapa."""
    rng = random.Random(semente * 1009 + andar)
    chao, salas = set(), []
    for _ in range(200):
        w, h = rng.randint(5, 9), rng.randint(4, 7)
        x, y = rng.randint(2, W - w - 2), rng.randint(2, H - h - 2)
        if all(x > a + c + 1 or a > x + w + 1 or y > b + d + 1 or b > y + h + 1 for a, b, c, d in salas):
            salas.append((x, y, w, h))
            chao |= {(i, j) for i in range(x, x + w) for j in range(y, y + h)}
        if len(salas) >= min(6 + andar, 12):
            break
    centro = lambda s: (s[0] + s[2] // 2, s[1] + s[3] // 2)
    ligadas = [salas[0]]
    for s in salas[1:]:                    # cada sala se liga à já ligada mais próxima
        (x, y), (a, b) = centro(s), centro(min(ligadas, key=lambda o: math.dist(centro(o), centro(s))))
        for i in range(min(x, a), max(x, a) + 2):
            chao |= {(i, y), (i, y + 1)}
        for j in range(min(y, b), max(y, b) + 2):
            chao |= {(a, j), (a + 1, j)}
        ligadas.append(s)
    for x, y, w, h in salas[1:]:           # pilares isolados: nunca fecham o caminho
        if w >= 6 and h >= 5 and rng.random() < .6:
            chao -= {(x + 1, y + 1), (x + w - 2, y + 1), (x + 1, y + h - 2), (x + w - 2, y + h - 2)}
    return rng, chao, salas, centro


def paredes(chao, rng):
    """Escolhe o tile de cada parede vizinha do chão."""
    pintado = {}
    for i, j in {(i + a, j + b) for i, j in chao for a in (-1, 0, 1) for b in (-1, 0, 1)} - chao:
        if (i, j + 1) in chao:   t = (rng.randint(1, 4), 0)
        elif (i, j - 1) in chao: t = (rng.randint(1, 4), 4)
        elif (i + 1, j) in chao: t = (0, rng.randint(1, 3))
        elif (i - 1, j) in chao: t = (5, rng.randint(1, 3))
        else:                    t = (8, 7)
        pintado[i, j] = t
    return pintado


class Script:
    def start(self):
        self.nos, self.hud, self.tela = [], {}, []
        self.cam = self.criar(0, 0, 0, Camera={"zoom": 1.0, "smooth": 0.0, "look": 0.0,
                              "min_x": 0.0, "max_x": float(W * T), "min_y": 0.0, "max_y": float(H * T)})
        self.nos = []                      # a câmera não é apagada ao trocar de andar
        self.mudo, self.clicou, self.t_aviso = False, False, 0
        self.classe = CLASSES[0]
        self.montar_hud()
        self.game.play_music("sons/musica.wav")
        self.nova_partida()
        self.estado = "titulo"
        self.atualizar_hud()
        self.mostrar("titulo")

    # ---------- interface ----------
    def ui(self, x, y, img="", w=10, h=10, texto="", tam=18, cor="#2b1d14", z=100, contorno=0.0, fundo="#00000000"):
        """Elemento fixo na tela: o Label (mesmo vazio) faz o nó ignorar a câmera."""
        comp = {"Label": {"text": texto, "size": float(tam), "color": cor, "font": "", "screen": True,
                          "outline": contorno, "outline_color": "#1b0d12"}}
        if img or fundo != "#00000000":
            comp["Sprite"] = {"shape": "rect", "width": float(w), "height": float(h), "color": fundo,
                              "image": f"imagens/{img}.png" if img else "", "repeat": 0.0}
        n = self.game.spawn("prefabs/Vazio.json", x, y)
        n.z_index, n.components = z, comp
        return n

    def muda(self, nome, t):
        self.hud[nome].components["Label"]["text"] = t

    def barra(self, nome, x, y, larg, frac):
        n = self.hud[nome]
        w = larg * max(0, min(1, frac))
        n.components["Sprite"]["width"] = w
        n.x, n.visible = x - (larg - w) / 2, w > 0

    def montar_hud(self):
        u, d = self.ui, self.hud
        u(-465, -296, "ui_painel", 330, 108)
        u(-590, -296, "ui_slot", 66, 66, z=101)
        self.retrato = u(-590, -296, "cavaleiro", 48, 48, z=102)
        d["nivel"] = u(-590, -252, texto="", tam=15, cor="#ffffff", contorno=4.0, z=103)
        for nome, y, cor in (("vida", -316, "#e0454f"), ("xp", -278, "#3fbf5f")):
            u(-435, y, "ui_trilho", 216, 24, z=101)
            d[nome] = u(-435, y, w=204, h=12, fundo=cor, z=102)
            d["t_" + nome] = u(-435, y, tam=14, cor="#ffffff", contorno=4.0, z=103)
        u(420, -323, "ui_recursos", 420, 54)
        for nome, icone, x in (("ouro", "coin_1", 250), ("flechas", "Just_arrow", 370), ("andar", "escada", 490)):
            u(x, -323, icone, 36, 36, z=101)
            d[nome] = u(x + 46, -323, tam=20, z=101)
        d["chave"] = u(590, -323, "keys_2_1", 40, 40, z=101)
        for nome, icone, tecla, x in (("espada", "Just_arrow", "Espaço", -590), ("arco", "Just_arrow", "K", -515),
                                      ("esquiva", "heroi", "Shift", -440), ("poder", "flasks_1_1", "E", -365)):
            d[nome] = u(x, 300, "ui_slot", 66, 66)
            i = u(x, 297, icone, 40, 40, z=101)
            i.rotation = {"espada": -135, "arco": -90}.get(nome, 0)
            u(x, 343, texto=tecla, tam=13, cor="#ffffff", contorno=4.0, z=102)
        d["t_poder"] = u(-365, 297, tam=26, cor="#ffffff", contorno=6.0, z=104)
        d["reliquias"] = u(0, 343, tam=14, cor="#ffdd55", contorno=4.0)
        u(520, 270, "ui_mini", 228, 168, z=98)
        d["faixa"] = u(0, -225, "ui_faixa", 900, 54)
        d["aviso"] = u(0, -225, tam=21, z=101)
        u(0, -337, texto="P: pausa   M: som", tam=14, cor="#ffffff", contorno=4.0)
        d["chefe_nome"] = u(0, -298, tam=16, cor="#ffffff", contorno=4.0, z=103)
        d["chefe"] = u(0, -272, w=400, h=14, fundo="#c060ff", z=102)

    def limpar(self):
        for n in self.tela:
            self.game.destroy(n)
        self.tela, self.botoes = [], []

    def botao(self, x, y, img, w, h, linhas, acao, tecla):
        """Cartão clicável. linhas: (texto, deslocamento y, tamanho)."""
        fundo = self.ui(x, y, img, w, h, z=111)
        self.tela.append(fundo)
        for t, dy, tam in linhas:
            self.tela.append(self.ui(x, y + dy, texto=t, tam=tam, z=112))
        self.botoes.append((x, y, w, h, fundo, img, acao, tecla))

    def mostrar(self, qual):
        self.limpar()
        u, h = self.ui, self.h
        if not qual:
            return
        if qual != "loja":
            self.tela.append(u(0, 0, w=1600, h=900, fundo="#b0000000", z=108))
        def janela(titulo, *linhas):
            self.tela.append(u(0, 0, "ui_janela", 660, 420, z=109))
            self.tela.append(u(0, -150, texto=titulo, tam=44, cor="#ffffff", contorno=7.0, z=112))
            for k, t in enumerate(linhas):
                self.tela.append(u(0, -82 + k * 32, texto=t, tam=19, z=112))
        if qual == "titulo":
            self.tela.append(u(0, -210, texto="DUNGEON INFINITA", tam=54, cor="#ffdd55", contorno=8.0, z=112))
            self.tela.append(u(0, -145, texto=f"Escolha seu herói   •   recorde: andar {self.game.load('recorde', 1)}",
                               tam=20, cor="#ffffff", contorno=4.0, z=112))
            for k, c in enumerate(CLASSES):
                x = (k - 1) * 320
                self.botao(x, 20, "ui_janela", 300, 250,
                           [(f"[{k + 1}] {c['nome']}", -92, 24), (c["resumo"], 32, 16),
                            (f"Vida {c['hp']}   Dano {c['dano']}   Flechas {c['flechas']}", 56, 14),
                            (f"E: {c['poder']}", 84, 16), (c["desc"], 106, 13)],
                           lambda k=k: self.iniciar(k), str(k + 1))
                self.tela.append(u(x, -12, c["img"], 80, 80, z=113))
        elif qual == "pausa":
            janela("PAUSA", f"Andar {self.andar}   Nível {h['nivel']}   Abates {self.abates}",
                   f"Dano {int(h['dano'])}   Velocidade {int(h['vel'])}",
                   "Relíquias: " + (", ".join(sorted(self.reliquias)) or "nenhuma"))
            self.botao(0, 70, "ui_botao", 300, 60, [("Continuar (P)", 0, 22)], self.continuar, "p")
            self.botao(0, 145, "ui_botao", 300, 60, [("Nova partida (R)", 0, 22)], self.nova_partida, "r")
        elif qual == "morto":
            janela("VOCÊ MORREU", f"Andar alcançado: {self.andar}   Recorde: {self.game.load('recorde', 1)}",
                   f"Nível {h['nivel']}   Abates: {self.abates}   Ouro: {h['ouro']}",
                   f"Relíquias: {len(self.reliquias)}")
            self.botao(0, 110, "ui_botao", 300, 60, [("Trocar de herói (Enter)", 0, 20)], self.titulo, "enter")
            self.botao(0, 175, "ui_botao", 300, 60, [("Mesmo herói (R)", 0, 20)], self.nova_partida, "r")
        elif qual == "nivel":
            self.tela.append(u(0, -130, texto=f"NÍVEL {h['nivel']}! Escolha uma melhoria", tam=34, cor="#ffdd55",
                               contorno=7.0, z=112))
            for k, (nome, chave, valor) in enumerate(self.opcoes):
                titulo, efeito = nome.split(": ")
                self.botao((k - 1) * 320, 20, "ui_card", 300, 150,
                           [(f"[{k + 1}]", -48, 16), (titulo, -10, 26), (efeito, 32, 16)],
                           lambda k=k: self.escolher(k), str(k + 1))
        elif qual == "loja":
            for k, (nome, preco) in enumerate(LOJA):
                curto = ("Curar tudo", "+10 flechas", "Espada +6 dano")[k]
                self.botao((k - 1) * 250, 225, "ui_botao", 240, 60, [(f"[{k + 1}] {curto}", -10, 16),
                           (f"{preco} ouro", 14, 15)], lambda k=k: self.comprar(k), str(k + 1))

    def iniciar(self, k):
        self.classe = CLASSES[k]
        self.nova_partida()

    def titulo(self):
        self.estado = "titulo"
        self.mostrar("titulo")

    def faisca(self, x, y, cor, n=10, forca=220):
        self.game.fx.burst(x, y, cor, n, forca, .45, 7.0, 200.0, "spark", True)

    def usar_poder(self):
        h, nome = self.h, self.classe["nome"]
        self.cd_poder = 8.0
        self.tremor = 12
        self.game.play_sound("sons/portal.wav")
        self.faisca(self.x, self.y, "#ffdd55", 50, 420)
        if nome == "Cavaleiro":
            for e in list(self.inimigos):
                if math.dist((self.x, self.y), (e["x"], e["y"])) < 190:
                    self.acertar(e, h["dano"] * 2.5, 0, 0)
            for c in list(self.caixas):
                if math.dist((self.x, self.y), c[0]) < 190:
                    self.quebrar(c)
        elif nome == "Arqueiro":
            for k in range(14):
                a = k * math.tau / 14
                f = self.img("Just_arrow", self.x, self.y, 48, 6)
                f.rotation = math.degrees(a) - 90
                self.flechas.append([f, math.cos(a), math.sin(a)])
        else:
            self.sombra, self.invul = 3.0, 3.0

    def continuar(self):
        self.estado, self.na_loja = "jogo", False
        self.mostrar("")

    def escolher(self, k):
        h, (_, chave, valor) = self.h, self.opcoes[k]
        h[chave] = max(.12, h[chave] + valor) if chave == "recarga" else h[chave] + valor
        if chave == "maxhp":
            h["hp"] = h["maxhp"]
        self.invul = 1.0
        self.continuar()

    def comprar(self, k):
        h, (nome, preco) = self.h, LOJA[k]
        if h["ouro"] < preco:
            return self.aviso("Ouro insuficiente", 1)
        h["ouro"] -= preco
        if k == 0:
            h["hp"] = h["maxhp"]
        elif k == 1:
            h["flechas"] += 10
        else:
            h["dano"] += 6
        self.game.play_sound("sons/moeda.wav")
        self.aviso(f"Comprado: {nome}")

    def cliques(self, inp):
        mx, my = inp.mouse
        mx -= min(max(self.cam.x, 640), W * T - 640)
        my -= min(max(self.cam.y, 360), H * T - 360)
        self.clicou = False
        for x, y, w, h, fundo, img, acao, tecla in self.botoes:
            sobre = abs(mx - x) < w / 2 and abs(my - y) < h / 2
            fundo.components["Sprite"]["image"] = f"imagens/{img + '_sel' if sobre and img != 'ui_janela' else img}.png"
            if inp.pressed(tecla) or (sobre and inp.pressed("mouse_left")):
                self.clicou = True
                acao()
                return True
        return False

    def atualizar_hud(self):
        h = self.h
        self.barra("vida", -435, -316, 204, h["hp"] / h["maxhp"])
        self.barra("xp", -435, -278, 204, h["xp"] / (h["nivel"] * 40))
        self.muda("t_vida", f"{max(0, h['hp'])} / {h['maxhp']}")
        self.muda("t_xp", f"XP {h['xp']} / {h['nivel'] * 40}")
        self.muda("nivel", f"Nv {h['nivel']}")
        self.hud["poder"].components["Sprite"]["image"] = f"imagens/ui_slot{'' if self.cd_poder <= 0 else '_off'}.png"
        self.muda("t_poder", "" if self.cd_poder <= 0 else str(math.ceil(self.cd_poder)))
        for nome, v in (("ouro", h["ouro"]), ("flechas", h["flechas"]), ("andar", self.andar)):
            self.muda(nome, str(v))
        self.hud["chave"].opacity = 1.0 if self.chave else .2
        for nome, pronto in (("espada", self.cd <= 0), ("arco", self.cd_flecha <= 0 and h["flechas"] > 0),
                             ("esquiva", self.cd_dash <= 0)):
            self.hud[nome].components["Sprite"]["image"] = f"imagens/ui_slot{'' if pronto else '_off'}.png"
        self.muda("reliquias", "  •  ".join(r.upper() for r in sorted(self.reliquias)))
        self.hud["faixa"].visible = self.hud["aviso"].visible = self.t_aviso > 0 and self.estado == "jogo"
        chefe = next((e for e in self.inimigos if e["chefe"]), None)
        self.muda("chefe_nome", "O CEIFADOR" if chefe else "")
        self.barra("chefe", 0, -272, 400, chefe["hp"] / chefe["max"] if chefe else 0)
        atual = (int(self.x // T), int(self.y // T))          # minimapa: só as salas já visitadas
        for (x, y, w, alt), n in self.mapa_salas:
            if x <= atual[0] < x + w and y <= atual[1] < y + alt:
                n.visible = True
        no_mapa = lambda px, py: (520 + (px / T - W / 2) * 4.8, 270 + (py / T - H / 2) * 4.8)
        for n, (px, py) in ((self.pino, (self.x, self.y)), (self.pino_fim, self.escada)):
            n.x, n.y = no_mapa(px, py)

    def criar_mapa(self, salas):
        self.mapa_salas = []
        for x, y, w, h in salas:
            n = self.ui(520 + (x + w / 2 - W / 2) * 4.8, 270 + (y + h / 2 - H / 2) * 4.8, w=w * 4.8, h=h * 4.8,
                        fundo="#4a3048", z=99)
            n.visible = False
            self.nos.append(n)
            self.mapa_salas.append(((x, y, w, h), n))
        self.pino_fim = self.ui(0, 0, w=8, h=8, fundo="#ffb000", z=100)
        self.pino = self.ui(0, 0, w=8, h=8, fundo="#ffffff", z=101)
        self.nos += [self.pino, self.pino_fim]

    def nova_partida(self):
        self.reliquias, self.abates = set(), 0
        c = self.classe
        self.h = dict(hp=c["hp"], maxhp=c["hp"], dano=c["dano"], vel=c["vel"], flechas=c["flechas"], recarga=.35,
                      nivel=1, xp=0, ouro=0)
        self.cd_poder = self.sombra = 0
        self.retrato.components["Sprite"]["image"] = f"imagens/{c['img']}.png"
        self.semente, self.andar, self.estado = random.randrange(10**6), 1, "jogo"
        self.montar()
        self.mostrar("")

    # ---------- nós ----------
    def criar(self, _, x, y, z=0, **comp):
        n = self.game.spawn("prefabs/Vazio.json", x, y)
        n.z_index, n.components = z, comp
        self.nos.append(n)
        return n

    def img(self, nome, x, y, tam=T, z=2, quadros=0, fps=8, folha=0):
        c = {"Sprite": {"shape": "rect", "width": float(tam), "height": float(tam), "color": "#ffffff",
                        "image": f"imagens/{nome}{'_1' if quadros else ''}.png", "repeat": 0.0}}
        if quadros or folha:
            c["Animation"] = {"frames": ",".join(f"imagens/{nome}_{k}.png" for k in range(1, quadros + 1)),
                              "fps": fps, "columns": folha or 1, "rows": 1, "loop": True}
        return self.criar(0, x, y, z, **c)

    def aviso(self, t, seg=2.0):
        self.muda("aviso", t)
        self.t_aviso = seg

    # ---------- andar ----------
    def montar(self):
        for n in self.nos:
            self.game.destroy(n)
        self.nos, self.inimigos, self.itens, self.flechas, self.golpes, self.espinhos = [], [], [], [], [], []
        self.mortos, self.numeros, self.tiros, self.caixas, self.chamas = [], [], [], [], []
        ev = self.evento = "" if self.andar == 1 or self.andar % 5 == 0 else random.choice(list(EVENTOS))
        self.dash = self.cd_dash = self.tremor = 0
        self.na_loja = False
        self.limpar()
        rng, self.chao, salas, centro = gerar(self.andar, self.semente)
        meio = lambda c: ((c[0] + .5) * T, (c[1] + .5) * T)
        for z, celulas in ((-10, {c: (rng.choice((6, 7, 8, 9)), rng.choice((0, 0, 0, 1, 2))) for c in self.chao}),
                           (-9, paredes(self.chao, rng))):
            self.criar(0, 0, 0, z, Tilemap={"tile": float(T), "color": "#3f2631", "image": "imagens/tiles.png",
                       "source": 16.0, "column": 0.0, "row": 0.0, "tiles": [list(c) for c in celulas],
                       "painted": {f"{i},{j}": list(v) for (i, j), v in celulas.items()}, "passable": [], "brush": []})
            self.nos[-1].modulate = TEMAS[(self.andar - 1) // 2 % len(TEMAS)][1]
        inicio = salas[0]
        fim = max(salas, key=lambda s: math.dist(centro(s), centro(inicio)))
        self.x, self.y = meio(centro(inicio))
        self.heroi = self.img(self.classe["img"], self.x, self.y, z=5)
        self.cam.x, self.cam.y = self.x, self.y
        self.escada = meio(centro(fim))
        self.criar_mapa(salas)
        self.img("escada", *self.escada, z=0)
        self.chave = False
        outras = [s for s in salas[1:] if s != fim]
        self.item("chave", *meio(centro(rng.choice(outras or [fim]))))
        for sala in salas:                                       # tochas na parede de cima
            x, y, w, h = sala
            if (x + 1, y - 1) not in self.chao:
                self.img("torch", (x + 1.5) * T, (y - .5) * T, z=-5, quadros=4)
            if sala == inicio:
                continue
            livres = [(i, j) for i in range(x, x + w) for j in range(y, y + h) if (i, j) != centro(sala) and (i, j) in self.chao]
            rng.shuffle(livres)
            extra = {"horda": 3, "enxame": 4, "tesouro": -1}.get(ev, 0)
            for _ in range(max(1, rng.randint(1, min(2 + self.andar // 2, 5)) + extra)):
                tipos = ["esqueleto"] * 4 + ["vampiro"] * min(self.andar, 3) + ["ceifador"] * max(0, self.andar - 2)
                tipo = "cranio" if ev == "enxame" or rng.random() < .1 else rng.choice(tipos)
                self.inimigo(tipo, *meio(livres.pop()), elite=self.andar > 1 and rng.random() < .08)
            for _ in range(rng.randint(0, 2)):
                if livres:
                    p = meio(livres.pop())
                    self.caixas.append((p, self.img("box_1_1", *p, z=1)))
            if (ev == "armadilhas" or rng.random() < .15) and livres:
                p = meio(livres.pop())
                self.chamas.append((p, self.img("flamethrower_1", p[0], p[1] - T / 2, z=3, quadros=4, fps=10)))
                self.chamas[-1][1].components["Sprite"]["height"] = T * 2.0
            if rng.random() < (1 if ev == "tesouro" else .3) and livres:
                self.item("chest", *meio(livres.pop()))
            if rng.random() < .3 and livres:
                self.item("flasks_1", *meio(livres.pop()))
            for _ in range(min(len(livres), rng.randint(0, 3))):
                self.item("coin", *meio(livres.pop()))
            if rng.random() < (1 if ev == "armadilhas" else .35):
                for _ in range(min(3, len(livres))):
                    p = meio(livres.pop())
                    self.espinhos.append((p, self.img("peaks", *p, z=-1)))
        self.mercador = (self.x - T * 1.5, self.y - T)
        self.img("mercador", *self.mercador, z=3)
        self.criar(0, self.mercador[0], self.mercador[1] - 46, 20, Label={"text": "LOJA", "size": 18.0, "color": "#ffdd55",
                   "font": "", "screen": False, "outline": 4.0, "outline_color": "#1b0d12"})
        self.guia = self.img("Just_arrow", self.x, self.y, 32, 7)
        self.guia.modulate = "#ffdd55"
        if self.andar % 5 == 0:
            self.inimigo("ceifador", self.escada[0], self.escada[1], chefe=True)
        self.invul, self.cd, self.cd_flecha, self.olhar = 1.0, 0, 0, (1, 0)
        recorde = max(self.andar, self.game.load("recorde", 1))
        self.game.save("recorde", recorde)
        self.aviso(f"Andar {self.andar} - {TEMAS[(self.andar - 1) // 2 % len(TEMAS)][0]}: " +
                   ("CHEFE!" if self.andar % 5 == 0 else EVENTOS[ev] or "Ache a chave"), 3.5)

    def inimigo(self, tipo, x, y, chefe=False, elite=False):
        quadros, hp, dano, vel, xp = INIMIGOS[tipo]
        f = 1 + .15 * (self.andar - 1)
        mult = 6 if chefe else 3 if elite else 1
        if self.evento == "frenesi":
            vel, xp = vel * 1.35, xp * 2
        tam = T * (4 if chefe else 2.6 if elite else 2)
        if tipo == "cranio":
            n = self.img(tipo, x, y, T * (1.3 if elite else .9), 4, quadros=4)
        else:
            n = self.img(tipo, x, y, tam, 4, folha=quadros)
        barra = self.img("heroi", x, y, 8, 8)
        barra.components["Sprite"].update(image="", color="#e0454f", height=6.0)
        barra.visible = False
        self.inimigos.append(dict(n=n, x=x, y=y, hp=hp * f * mult, dano=dano + self.andar // 6, vel=vel,
                                  xp=xp * mult, raio=44 if chefe else 24, atordoado=0, chefe=chefe, tipo=tipo, barra=barra,
                                  max=hp * f * mult, estado="", t=0, recarga=.5, feriu=False, elite=elite,
                                  cor="#ffd24a" if elite else "#ffffff", especial=3.0))

    def animar(self, e, estado):
        if e["estado"] == estado or e["tipo"] == "cranio":
            return
        e["estado"] = estado
        parado, ataque, morte = QUADROS[e["tipo"]]
        nome, q, fps = {"anda": ("", INIMIGOS[e["tipo"]][0], 12), "parado": ("_idle", parado, 8),
                        "ataca": ("_attack", ataque, ataque / .8), "morre": ("_death", morte, 18)}[estado]
        e["n"].components["Sprite"]["image"] = f"imagens/{e['tipo']}{nome}.png"
        e["n"].components["Animation"] = {"frames": "", "fps": fps, "columns": q, "rows": 1,
                                          "loop": estado in ("anda", "parado"), "since": self.game.time}

    def tiro(self, x, y, dx, dy, dano):
        n = self.img("Just_arrow", x, y, 40, 6)
        n.modulate = "#c060ff"
        n.rotation = math.degrees(math.atan2(dy, dx)) - 90
        self.tiros.append([n, dx, dy, dano])

    def reliquia(self):
        novas = [r for r in RELIQUIAS if r not in self.reliquias]
        if not novas:
            self.h["ouro"] += 50
            return
        r = random.choice(novas)
        self.reliquias.add(r)
        self.aviso(f"RELÍQUIA {r.upper()}: {RELIQUIAS[r]}", 4)
        self.game.play_sound("sons/bau.wav")

    def quebrar(self, caixa):
        p, n = caixa
        self.caixas.remove(caixa)
        self.faisca(*p, "#c08050", 14)
        n.components["Sprite"]["image"] = "imagens/box_1_3.png"
        self.mortos.append([n, .25])
        sorte = random.random()
        if sorte < .4:
            self.item("coin", *p)
        elif sorte < .5:
            self.item("flasks_1", *p)
        elif sorte < .56:
            self.inimigo("cranio", *p)

    def numero(self, x, y, t, cor):
        n = self.criar(0, x, y - 40, 20, Label={"text": t, "size": 22.0, "color": cor, "font": "",
                       "screen": False, "outline": 4.0, "outline_color": "#1b0d12"})
        self.numeros.append([n, .6])

    def item(self, tipo, x, y):
        nome = "keys_2" if tipo == "chave" else tipo
        self.itens.append((tipo, x, y, self.img(nome, x, y, quadros=4, fps=0 if tipo == "chest" else 8)))

    # ---------- regras ----------
    def livre(self, x, y, r=18):
        return all((int((x + a) // T), int((y + b) // T)) in self.chao for a in (-r, r) for b in (-r, r))

    def mover(self, x, y, dx, dy):
        if self.livre(x + dx, y):
            x += dx
        if self.livre(x, y + dy):
            y += dy
        return x, y

    def ferir(self, dano):
        if self.invul > 0 or self.estado != "jogo":
            return
        self.h["hp"] -= dano
        self.tremor = 10
        self.numero(self.x, self.y, f"-{dano}", "#ff6666")
        self.invul = .9
        if "espinhos" in self.reliquias:
            for e in list(self.inimigos):
                if math.dist((self.x, self.y), (e["x"], e["y"])) < 130:
                    self.acertar(e, self.h["dano"], 0, 0)
        self.game.play_sound("sons/dano.wav")
        if self.h["hp"] <= 0:
            self.estado = "morto"
            self.heroi.rotation = 90
            self.game.play_sound("sons/fim.wav")
            self.mostrar("morto")

    def acertar(self, e, dano, dx, dy):
        e["hp"] -= dano
        self.numero(e["x"], e["y"], str(int(dano)), "#ffe08a")
        self.faisca(e["x"], e["y"], "#ffe08a", 7)
        self.tremor = max(self.tremor, 4)
        if not e["chefe"]:              # o chefe não é interrompido
            e["atordoado"] = .2
            e["estado"], e["recarga"] = "", .4
            e["x"], e["y"] = self.mover(e["x"], e["y"], dx * 30, dy * 30)
        self.game.play_sound("sons/acerto.wav")
        if e["hp"] > 0:
            return
        self.inimigos.remove(e)
        self.game.destroy(e["barra"])
        self.animar(e, "morre")
        self.faisca(e["x"], e["y"], "#e8e0c8", 22, 300)
        e["n"].modulate = "#ffffff"
        self.mortos.append([e["n"], .9])
        if random.random() < .35:
            self.item("coin", e["x"], e["y"])
        self.abates += 1
        if "vampirismo" in self.reliquias and self.abates % 4 == 0:
            self.h["hp"] = min(self.h["maxhp"], self.h["hp"] + 1)
        if e["chefe"] or e["elite"]:
            self.reliquia()
        h = self.h
        h["xp"] += e["xp"]
        if h["xp"] >= h["nivel"] * 40:
            h["xp"] -= h["nivel"] * 40
            h["nivel"] += 1
            h["hp"] = h["maxhp"]
            self.estado, self.opcoes = "nivel", random.sample(MELHORIAS, 3)
            self.na_loja = False
            self.mostrar("nivel")

    def ganhar(self, v):
        v = int(v * (1.5 if "ganancia" in self.reliquias else 1) * (2 if self.evento == "horda" else 1))
        self.h["ouro"] += v
        return v

    def pegar(self, item):
        tipo, x, y, n = item
        h = self.h
        self.itens.remove(item)
        if tipo == "chest":
            for k in range(1, 5):
                self.game.after(k * .08, lambda k=k: n.components["Sprite"].update(image=f"imagens/chest_open_{k}.png"), owner=n)
            n.components.pop("Animation")
            ouro = random.randint(10, 25) + self.andar * 2
            ouro = self.ganhar(ouro)
            h["flechas"] += 5
            self.aviso(f"Baú: +{ouro} ouro, +5 flechas")
            return self.game.play_sound("sons/bau.wav")
        self.game.destroy(n)
        if tipo == "coin":
            self.ganhar(5)
        elif tipo == "flasks_1":
            h["hp"] = min(h["maxhp"], h["hp"] + 4)
            self.aviso("Poção: +4 de vida")
        else:
            self.chave = True
            self.aviso("Chave! Vá até a escada")
        self.game.play_sound("sons/moeda.wav")

    # ---------- quadro ----------
    def update(self, dt):
        inp, h = self.input, self.h
        if inp.pressed("m"):
            self.mudo = not self.mudo
            self.game.set_volume("music", 0 if self.mudo else 1)
            self.game.set_volume("effects", 0 if self.mudo else 1)
        if inp.pressed("r") and self.estado != "titulo":
            return self.nova_partida()
        if self.cliques(inp) and self.estado != "jogo":
            return
        if self.estado == "jogo":
            if inp.pressed("p") and not self.clicou:
                self.estado = "pausa"
                self.mostrar("pausa")
            else:
                self.jogar(dt, inp, h)
        self.atualizar_hud()

    def jogar(self, dt, inp, h):
        self.t_aviso -= dt
        self.invul -= dt
        self.cd -= dt
        self.cd_flecha -= dt
        dx = max(-1, min(1, inp.axis("left", "right") + inp.axis("a", "d")))
        dy = max(-1, min(1, inp.axis("up", "down") + inp.axis("w", "s")))
        if dx or dy:
            d = math.hypot(dx, dy)
            self.olhar = dx / d, dy / d
            self.x, self.y = self.mover(self.x, self.y, dx / d * h["vel"] * dt, dy / d * h["vel"] * dt)
        self.dash -= dt
        self.cd_dash -= dt
        self.tremor = max(0, self.tremor - 40 * dt)
        if inp.pressed("shift") and self.cd_dash <= 0:
            self.dash, self.cd_dash, self.invul = .16, (.45 if "botas" in self.reliquias else .9) * (.6 if self.classe["nome"] == "Ladino" else 1), max(self.invul, .25)
            self.game.play_sound("sons/fogo.wav")
        if self.dash > 0:
            self.x, self.y = self.mover(self.x, self.y, self.olhar[0] * 900 * dt, self.olhar[1] * 900 * dt)
        direcao = self.olhar
        if (inp.pressed("mouse_left") and not self.clicou) or inp.pressed("mouse_right"):
            mx, my = inp.mouse
            d = math.hypot(mx - self.x, my - self.y) or 1
            direcao = self.olhar = (mx - self.x) / d, (my - self.y) / d
        ax, ay = direcao
        self.cd_poder -= dt
        self.sombra -= dt
        if inp.pressed("e") and self.cd_poder <= 0:
            self.usar_poder()
            if self.estado != "jogo":          # o poder pode ter feito subir de nível
                return
        if (inp.pressed("space") or (inp.pressed("mouse_left") and not self.clicou)) and self.cd <= 0:
            self.cd = h["recarga"]
            self.game.play_sound("sons/espada.wav")
            g = self.img("Just_arrow", self.x + ax * 52, self.y + ay * 52, 56, 6)   # estocada
            g.rotation = math.degrees(math.atan2(ay, ax)) - 90
            self.golpes.append([g, .12])
            for e in list(self.inimigos):
                ex, ey = e["x"] - self.x, e["y"] - self.y
                d = math.hypot(ex, ey)
                if d < 70 + e["raio"] and ("giro" in self.reliquias or (ex * ax + ey * ay) > d * .3):
                    chance = .25 * (("critico" in self.reliquias) + (self.classe["nome"] == "Ladino"))
                    crit = 3 if self.sombra > 0 or random.random() < chance else 1
                    self.acertar(e, h["dano"] * crit, ax, ay)
            for c in list(self.caixas):
                if math.dist((self.x, self.y), c[0]) < 100:
                    self.quebrar(c)
        if (inp.pressed("k") or inp.pressed("mouse_right")) and self.cd_flecha <= 0 and h["flechas"] > 0:
            h["flechas"] -= 1
            self.cd_flecha = .22 if self.classe["nome"] == "Arqueiro" else .4
            self.game.play_sound("sons/fogo.wav")
            for desvio in (-.25, 0, .25) if "leque" in self.reliquias else (0,):
                ang = math.atan2(ay, ax) + desvio
                f = self.img("Just_arrow", self.x, self.y, 48, 6)
                f.rotation = math.degrees(ang) - 90
                self.flechas.append([f, math.cos(ang), math.sin(ang)])
        for g in list(self.golpes):
            g[1] -= dt
            if g[1] <= 0:
                self.golpes.remove(g)
                self.game.destroy(g[0])
        for f in list(self.flechas):
            n, fx, fy = f
            n.x, n.y = n.x + fx * 620 * dt, n.y + fy * 620 * dt
            alvo = next((e for e in self.inimigos if math.dist((n.x, n.y), (e["x"], e["y"])) < e["raio"] + 8), None)
            caixa = next((c for c in self.caixas if math.dist((n.x, n.y), c[0]) < 34), None)
            if caixa:
                self.quebrar(caixa)
            if alvo or caixa or not self.livre(n.x, n.y, 4):
                self.flechas.remove(f)
                self.game.destroy(n)
                if alvo:
                    self.acertar(alvo, h["dano"] * (1.2 if self.classe["nome"] == "Arqueiro" else .8), fx, fy)
        for e in list(self.inimigos):
            ex, ey = self.x - e["x"], self.y - e["y"]
            d = math.hypot(ex, ey) or 1
            e["atordoado"] -= dt
            e["recarga"] -= dt
            atira = e["tipo"] == "vampiro"
            if e["tipo"] == "cranio" and d < e["raio"] + 22:
                self.ferir(e["dano"])
            alcance = 300 if atira else 10 if e["tipo"] == "cranio" else e["raio"] + 34
            n = e["n"]
            if e["atordoado"] <= 0:
                if e["estado"] == "ataca":
                    e["t"] += dt
                    if e["t"] >= .5 and not e["feriu"]:      # o golpe só sai aqui: dá para desviar
                        e["feriu"] = True
                        if atira:
                            self.tiro(e["x"], e["y"], ex / d, ey / d, e["dano"])
                        elif d < alcance + 20:
                            self.ferir(e["dano"])
                    if e["t"] >= .8:
                        e["estado"], e["recarga"] = "", 1.0
                        self.animar(e, "parado")
                elif d < alcance and e["recarga"] <= 0:
                    e["t"], e["feriu"] = 0, False
                    self.animar(e, "ataca")
                elif d < 420 and d > alcance - 10:
                    self.animar(e, "anda")
                    e["x"], e["y"] = self.mover(e["x"], e["y"], ex / d * e["vel"] * dt, ey / d * e["vel"] * dt)
                else:
                    self.animar(e, "parado")
            n.x, n.y, n.scale_x = e["x"], e["y"] - 8, 1 if ex >= 0 else -1
            n.modulate = "#ff7777" if e["atordoado"] > 0 else e["cor"]
            if e["chefe"] and d < 600:               # alterna anel de projéteis e invocação
                e["especial"] -= dt
                if e["especial"] <= 0:
                    e["especial"] = 3.5
                    if random.random() < .6:
                        for k in range(12):
                            a = k * math.tau / 12
                            self.tiro(e["x"], e["y"], math.cos(a), math.sin(a), 1)
                    else:
                        for k in (-70, 70):
                            if self.livre(e["x"] + k, e["y"]):
                                self.inimigo("cranio", e["x"] + k, e["y"])
            b = e["barra"]
            b.visible = e["hp"] < e["max"]
            b.x, b.y = e["x"], e["y"] - (100 if e["chefe"] else 52)
            b.components["Sprite"]["width"] = (120 if e["chefe"] else 48) * max(0, e["hp"] / e["max"])
        for t in list(self.tiros):
            n, fx, fy, dano = t
            n.x, n.y = n.x + fx * 330 * dt, n.y + fy * 330 * dt
            acertou = math.dist((n.x, n.y), (self.x, self.y)) < 30
            if acertou or not self.livre(n.x, n.y, 4):
                self.tiros.remove(t)
                self.game.destroy(n)
                if acertou:
                    self.ferir(dano)
        for lista, sobe in ((self.mortos, 0), (self.numeros, 60)):
            for m in list(lista):
                m[1] -= dt
                m[0].y -= sobe * dt
                if m[1] <= 0:
                    lista.remove(m)
                    self.game.destroy(m[0])
        perto = math.dist((self.x, self.y), self.mercador) < 90
        if perto != self.na_loja:
            self.na_loja = perto
            self.mostrar("loja" if perto else "")
        gx, gy = self.escada
        if not self.chave:
            gx, gy = next(((x, y) for t, x, y, _ in self.itens if t == "chave"), self.escada)
        ang = math.atan2(gy - self.y, gx - self.x)
        self.guia.visible = math.dist((gx, gy), (self.x, self.y)) > 200
        self.guia.x, self.guia.y = self.x + math.cos(ang) * 90, self.y + math.sin(ang) * 90
        self.guia.rotation = math.degrees(ang) - 90
        for item in list(self.itens):
            if math.dist((self.x, self.y), item[1:3]) < 44:
                self.pegar(item)
        fase = self.game.time % 2.4
        quadro = 1 if fase < 1.2 else 2 if fase < 1.4 else 4 if fase < 2.2 else 2
        for (px, py), n in self.espinhos:
            n.components["Sprite"]["image"] = f"imagens/peaks_{quadro}.png"
            if quadro == 4 and abs(px - self.x) < 36 and abs(py - self.y) < 36:
                self.ferir(1)
        for i, ((px, py), n) in enumerate(self.chamas):          # 1,4 s ligada, 1,6 s desligada
            n.visible = (self.game.time + i * .7) % 3 < 1.4
            if n.visible and abs(px - self.x) < 30 and -T * 1.3 < self.y - py < 30:
                self.ferir(1)
        if math.dist((self.x, self.y), self.escada) < 36:
            if self.chave:
                self.andar += 1
                h["flechas"] += 3
                self.game.play_sound("sons/portal.wav")
                return self.montar()
            self.aviso("Trancada: falta a chave", .5)
        hr = self.heroi
        hr.x, hr.y = self.x, self.y - 6 - (abs(math.sin(self.game.time * 12)) * 6 if dx or dy else 0)
        if self.olhar[0]:
            hr.scale_x = 1 if self.olhar[0] > 0 else -1
        hr.opacity = .4 if self.invul > 0 and int(self.invul * 12) % 2 else 1.0
        k = min(1, 10 * dt)
        self.cam.x += (self.x - self.cam.x) * k + random.uniform(-1, 1) * self.tremor
        self.cam.y += (self.y - self.cam.y) * k + random.uniform(-1, 1) * self.tremor
