# Movimento do Circuito de Commits

O monoposto do cabeçalho aparece de cima, com o bico verde-limão e a asa traseira magenta. O desenho é gerado em `scripts/monoposto.py` com resolução quatro vezes maior para preservar os detalhes nas curvas.

## Uma volta

O carro leva 24 segundos para completar a volta. O SVG posiciona e gira o carro com `animateMotion` no traçado definido por `SEGMENTS`. A reta é dividida na linha de largada para que a animação possa recomeçar sem salto. O GIF usa a mesma linha, amostrada por distância em 480 quadros a 20 fps.

## Rastro

Cada grupo de faíscas segue o percurso com um pequeno atraso. As partículas se afastam da asa traseira e perdem intensidade. Os blocos de luz ficam presos ao asfalto e se apagam em cerca de 1,7 segundo. O efeito é desenhado por cima do calendário. Cada dia conserva a data, a contagem e a cor de contribuição originais. O último trecho só acende os blocos que correspondem a dias reais.

O perfil e a pista independente compartilham a animação em SVG, sem JavaScript ou recursos externos. Com `prefers-reduced-motion`, a versão estática exibe o carro na largada sem o rastro. O PNG no README oferece a mesma leitura.
