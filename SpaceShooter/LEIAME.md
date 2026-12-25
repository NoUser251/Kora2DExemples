# Space Shooter

    python run.py exemplos/SpaceShooter

**Menu:** setas ou W/S escolhem, Enter confirma.

**Controles:** setas ou WASD movem, Espaço atira (segure), P pausa, Enter começa.

- 4 inimigos (um novo por onda) e um chefão a cada 5 ondas.
- Power-ups: **P** arma mais forte, **S** azul escudo, **U** rosa vida extra, **S** vermelho bomba, **U** verde tiro rápido (8 s). Chegando perto, o item é puxado.
- **Shift** esquiva (invencível por um instante); **B** solta uma bomba que limpa os tiros e fere a tela toda.
- Abates em sequência formam um combo (até x5). O chefão fica furioso com metade da vida.
- O recorde fica salvo.

## Online (cooperativo, até 8 jogadores)

1. Quem hospeda aperta **H** no menu. A sala mostra o IP para enviar: o da rede local/VPN e o da internet (consultado em api.ipify.org).
2. Os outros apertam **J**, digitam o IP do host (Backspace apaga) e apertam **Enter**. O último IP fica salvo.
3. O host aperta **Enter**. Quem chegar depois entra na partida em andamento.

Placar, ondas e combo são do time; vidas e bombas são de cada um. O jogo acaba quando todos caem, e não há pausa online. **Pela internet**, o host libera a porta 5005 (TCP) no roteador ou todos usam uma rede virtual (Radmin VPN, Tailscale). Teste no mesmo PC abrindo o jogo duas vezes.

**Ajustar:** vida, velocidade e pontos dos inimigos em `scripts/inimigo.py` (`TIPOS`); nave em `scripts/player.py`; tamanhos e imagens nos `prefabs/`, pelo editor.

Sprites de `assets/SpaceShoterAssets`; sons do exemplo Roguelike.
