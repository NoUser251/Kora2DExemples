# Exemplo: Masmorra sem fim (roguelike)

Rodar: `python run.py exemplos/Roguelike`, ou abra a pasta no editor e aperte F5.

Controles: WASD/setas andam, Espaço atira (mira automática), Shift esquiva, 1-3 escolhem upgrade.
Limpe a sala, escolha um upgrade e desça. Morreu, perdeu tudo.

## O que cada arquivo ensina

| Arquivo | Conceito |
|---|---|
| `Roguelike.json`, `menu.py` | menu com `Button`, `Particles` e `change_scene` |
| `jogo.json`, `controle.py` | geração aleatória, `spawn`, `after`, HUD |
| `player.py` | entrada, `Rigidbody` sem gravidade, `Trail`, invencibilidade |
| `inimigo.py`, `prefabs/` | um script para 3 inimigos; efeitos como nós filhos |
| `bala.py` | gatilho (`trigger`) e `on_collision` |
| `upgrade.py` | estado em `self.game.partida`, que sobrevive à troca de cena |
| `fim.py` | fim da partida e volta ao menu |

## Como estender

- **Novo upgrade:** acrescente uma linha em `UPGRADES` (`upgrade.py`).
- **Novo inimigo:** copie um prefab, mude o `name` e a aparência, adicione o nome em `TIPOS`
  (`inimigo.py`) e na lista `tipos` (`controle.py`).
