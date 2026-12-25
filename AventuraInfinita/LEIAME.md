# Aventura Infinita (plataforma procedural)

Rodar, na pasta da engine: `python run.py exemplos/AventuraInfinita` (ou abra a pasta no editor e aperte F5).

| Ação | Teclado / mouse | Controle |
|---|---|---|
| Mover | A/D ou setas | direcional / analógico |
| Pular (2x no ar; soltar cedo = pulo baixo) | Espaço, W, ↑ | A |
| Atacar | J, K, X ou clique | X |
| Dash (atravessa dano) | Shift ou L | B |
| Pausar | P ou Esc | Start |

Derrote inimigos com a espada ou pisando neles (em sequência, sem tocar o chão, dá combo).
Cuidado com alguns baús. Chegue ao estandarte para ir à próxima fase; elas não acabam.
Cada fase concluída dá uma melhoria, há chefe a cada 5 fases e o bioma muda a cada 2.

| Arquivo | O que tem |
|---|---|
| `scripts/jogo.py` | `gerar()` (fases), menu, pausa, fim, câmera, parallax, HUD |
| `scripts/player.py` | movimento, ataque, dano, poeira e squash |
| `scripts/inimigo.py` | slime, rato, morcego, demônio, mímico e bola de fogo |
| `ferramentas/gerar_assets.py` | recria `imagens/` e `sons/` a partir de `assets/PlatformerAssets` |
| `ferramentas/testar.py` | autoteste: 1500 mapas e um robô jogando |

## Créditos e licenças

- Herói: **Ozzbit Games**. A versão gratuita só permite **uso pessoal, não comercial**, com crédito.
- Interface: Crusenho Agus Hennihuno (Complete UI Book Styles Pack), com crédito.
- Montanhas: Vicente Nitti (@vnitti), CC BY 4.0.
- Flying Demon: uso livre dentro de um jogo.
- Monstros e cenário da vila: os arquivos não trazem licença; confira na página onde foram baixados.
- Sons e música: sintetizados por `gerar_assets.py`.
