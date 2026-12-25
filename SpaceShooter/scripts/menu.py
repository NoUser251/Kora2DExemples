"""Menu: estrelas, título animado, opções navegáveis e a sala do multiplayer."""
import ipaddress
import math
import random
import socket
import threading
import urllib.request


def ips_locais():
    """IPs deste computador: rede de casa e VPNs (Radmin, Tailscale)."""
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        with s:
            s.connect(("10.255.255.255", 1))  # não envia nada: só descobre a placa usada
            ips.append(s.getsockname()[0])
    except OSError:
        pass
    try:
        ips += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    return [ip for ip in dict.fromkeys(ips) if not ip.startswith("127.")][:3]


class Script:
    def start(self):
        g = self.game
        g.find("Recorde").components["Label"]["text"] = "Recorde: %d" % g.load("recorde", 0)
        g.play_music("sons/musica.wav")
        self.falha = ""
        self.locais = None  # IPs mostrados a quem hospeda
        self.ip = None  # texto sendo digitado; None = não está digitando
        self.escolha, self.tempo, self.estrelas, self.cometa = 0, 0.0, [], 0.0
        self.bases = {n: g.find(n).y for n in ("Titulo", "Nave", "I1", "I4")}
        g.after(0, self.criar_estrelas)

    def criar_estrelas(self):
        for _ in range(80):
            tam = random.choice((2, 2, 3, 4))
            no = self.game.root.add(type(self.node)("Estrela", random.uniform(-512, 512), random.uniform(-320, 320),
                                                    z_index=-10, opacity=tam / 4))
            no.add_component("Sprite")
            no.components["Sprite"].update(width=tam, height=tam, color="#cfe8ff")
            self.estrelas.append((no, tam * 25))

    def animar(self, dt):
        g = self.game
        self.tempo += dt
        for no, v in self.estrelas:
            no.y += v * dt
            if no.y > 330:
                no.x, no.y = random.uniform(-512, 512), -330
        for i, (nome, y) in enumerate(self.bases.items()):
            g.find(nome).y = y + math.sin(self.tempo * 2 + i) * 7
        g.find("Titulo").components["Label"]["color"] = "#4cc9f0" if int(self.tempo * 2) % 6 else "#ffffff"
        nave = g.find("Nave")
        g.burst(nave.x, nave.y + 52, "#ff9f1c", 1, speed=60, life=0.3, gravity=500, glow=True)
        self.cometa -= dt
        if self.cometa <= 0:
            self.cometa = random.uniform(1, 3)
            g.burst(random.uniform(-500, 500), random.uniform(-300, 100), "#bde0fe", 8,
                    speed=60, life=0.8, size=3, gravity=900, glow=True)

    def opcoes(self):
        rede = self.game.rede
        if self.ip is not None:
            return []
        if not rede.ativo:
            return [("JOGAR", self.comecar), ("HOSPEDAR ONLINE", self.hospedar), ("ENTRAR COM IP", self.entrar)]
        sair = ("SAIR DA SALA", rede.fechar)
        return [("COMEÇAR PARTIDA", self.comecar), sair] if rede.host else [sair]

    def comecar(self):
        self.game.rede.enviar({"cmd": "jogo"})
        self.game.change_scene("jogo.json")

    def hospedar(self):
        rede = self.game.rede
        self.escolha = 0
        self.falha = "" if rede.hospedar() else "Não deu para hospedar (porta %d em uso?)" % rede.porta

    def buscar_ips(self):
        self.locais, self.publico = ips_locais(), "procurando..."

        def consultar():  # em outra thread: a internet lenta não trava o menu
            try:
                with urllib.request.urlopen("https://api.ipify.org", timeout=5) as r:
                    self.publico = str(ipaddress.IPv4Address(r.read(64).decode().strip()))
            except (OSError, ValueError):
                self.publico = "não encontrado"

        threading.Thread(target=consultar, daemon=True).start()

    def entrar(self):
        self.ip, self.falha = self.game.load("ip", self.game.rede.ip), ""

    def digitar(self):
        for tecla in "0123456789.":
            if self.input.pressed(tecla) and len(self.ip) < 15:
                self.ip += tecla
                self.game.play_sound("sons/mover.wav")
        if self.input.pressed("\b"):  # Backspace
            self.ip = self.ip[:-1]
        if self.input.pressed("x"):
            self.ip, self.falha = None, ""
        elif self.input.pressed("enter"):
            try:
                ipaddress.IPv4Address(self.ip)
            except ValueError:
                self.falha = "IP inválido (ex.: 192.168.0.10)"
                return
            if self.game.rede.conectar(self.ip):
                self.game.save("ip", self.ip)  # lembra para a próxima vez
                self.game.play_sound("sons/ok.wav")
                self.ip, self.falha, self.escolha = None, "", 0
            else:
                self.falha = "Não achei o host em " + self.ip

    def navegar(self):
        g, opcoes = self.game, self.opcoes()
        if self.input.pressed("h") and not g.rede.ativo:
            return self.hospedar()
        if self.input.pressed("j") and not g.rede.ativo:
            return self.entrar()
        if self.input.pressed("x") and g.rede.ativo:
            return g.rede.fechar()
        passo = (self.input.pressed("down") or self.input.pressed("s")) - (self.input.pressed("up") or self.input.pressed("w"))
        if passo:
            self.escolha = (self.escolha + passo) % len(opcoes)
            g.play_sound("sons/mover.wav")
        if self.input.pressed("enter"):
            self.escolha = min(self.escolha, len(opcoes) - 1)
            g.play_sound("sons/ok.wav")
            g.flash("#4cc9f0", 0.1)
            opcoes[self.escolha][1]()

    def texto(self, nome, valor):
        self.game.find(nome).components["Label"]["text"] = valor

    def update(self, dt):
        self.animar(dt)
        rede = self.game.rede
        if self.ip is not None:
            self.digitar()
        else:
            self.navegar()
        opcoes = self.opcoes()
        self.escolha = max(0, min(self.escolha, len(opcoes) - 1))
        for i in range(3):
            rotulo = self.game.find("Op%d" % i).components["Label"]
            eleito = i == self.escolha and i < len(opcoes)
            nome = opcoes[i][0] if i < len(opcoes) else ""
            rotulo.update(text="> %s <" % nome if eleito else nome, color="#ffd166" if eleito else "#ffffff",
                          size=38 + math.sin(self.tempo * 6) * 2 if eleito else 30)
        aviso = self.falha
        if self.ip is not None:
            status = "IP do host: %s_   ENTER conecta, X volta" % self.ip
        elif not rede.ativo:
            status = ""
        elif rede.host:
            if self.locais is None:  # também ao voltar de uma partida
                self.buscar_ips()
            self.game.find("Op2").components["Label"].update(
                text="Jogadores na sala: %d" % len(rede.jogadores), color="#80ed99", size=24)
            status = "Mesma rede ou VPN, envie: " + ("  ou  ".join(self.locais) or "sem rede")
            aviso = "Pela internet, envie: %s  (porta %d liberada)" % (self.publico, rede.porta)
        else:
            status = "Conectado! Esperando o host começar"
        self.texto("Online", status)
        self.texto("Comecar", aviso)

    def on_rede(self, msg):
        # "foto": entrou com a partida já em andamento
        if not self.game.rede.host and (msg.get("cmd") == "jogo" or "foto" in msg):
            self.game.change_scene("jogo.json")
