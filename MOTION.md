# Movimento do Circuito de Commits

A câmera ortográfica do monoposto fica a 23° acima do plano da pista. Em `scripts/monoposto.py`, o modelo tridimensional gira em torno do eixo vertical. As 48 vistas, separadas por 7,5°, mostram rodas, asas e capacete de diferentes ângulos. O teste de profundidade oculta as partes encobertas pela carroceria. O ponto de referência de cada vista fica no chão, entre os eixos.

O renderizador desenha cada vista em resolução quatro vezes maior. O GIF usa as imagens no tamanho final. O SVG contém uma única folha de sprites em resolução dupla e uma janela que exibe uma vista por vez.

## Traçado e perspectiva

A reta diagonal dos boxes, a chicane e as curvas fechadas formam um percurso contínuo de 14 segmentos de Bézier. O desenho da pista usa uma perspectiva mais alta que a do carro para manter os dias visíveis nas curvas. O gerador calcula a direção perpendicular ao trajeto no plano do chão e aplica um fator de 0,72 ao projetar os deslocamentos verticais na tela. A faixa quadriculada ocupa um espaço próprio entre o último e o primeiro trecho do calendário.

## Uma volta

O carro leva 24 segundos para completar a volta. O SVG usa `animateMotion` para mover a janela pelo traçado definido por `SEGMENTS`. A janela permanece na vertical. A direção entre dois pontos próximos aos eixos determina qual vista mostrar, com compensação para o encurtamento causado pela câmera inclinada. A reta é dividida na linha de largada para que a animação possa recomeçar sem salto. O GIF usa a mesma linha, amostrada por distância em 480 quadros a 20 fps.

## Rastro

Cada grupo de faíscas segue o percurso com um pequeno atraso. O início do rastro cobre também as vistas de frente e de trás, nas quais o carro parece mais curto. As partículas saem da altura do escapamento, se aproximam do asfalto e perdem intensidade. Os blocos de luz ficam presos ao asfalto e se apagam em cerca de 1,9 segundo. O efeito é desenhado por cima do calendário. Cada dia conserva a data, a contagem e a cor de contribuição originais. O último trecho só acende os blocos que correspondem a dias reais.

Três luzes acompanham o carro e simulam reflexos em rosa, laranja e verde-limão. Uma máscara limita o efeito às barreiras nos dois lados da pista. O GIF e o SVG usam os mesmos contornos para essa máscara.

O perfil e a pista independente compartilham a animação em SVG, sem JavaScript ou recursos externos. Com `prefers-reduced-motion`, a versão estática exibe o carro na largada sem o rastro. O PNG no README oferece a mesma leitura.
