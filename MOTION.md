# Movimento do Circuito de Commits

A câmera ortográfica do monoposto fica a 23° acima do plano da pista. Em `scripts/monoposto.py`, o modelo tridimensional gira em torno do eixo vertical. As 48 vistas, separadas por 7,5°, mostram rodas, asas e capacete de diferentes ângulos. O teste de profundidade oculta as partes encobertas pela carroceria. O ponto de referência de cada vista fica no chão, entre os eixos.

O renderizador desenha cada vista em resolução quatro vezes maior. O GIF usa as imagens no tamanho final. O SVG contém uma única folha de sprites em resolução dupla e uma janela que exibe uma vista por vez.

## Traçado e perspectiva

A reta diagonal dos boxes, a chicane e as curvas fechadas formam um percurso contínuo de 14 segmentos de Bézier. O desenho da pista usa uma perspectiva mais alta que a do carro para manter os dias visíveis nas curvas. O gerador calcula a direção perpendicular ao trajeto no plano do chão e aplica um fator de 0,72 ao projetar os deslocamentos verticais na tela. A faixa quadriculada ocupa um espaço próprio entre o último e o primeiro trecho do calendário.

## Largada e ritmo

O pórtico acende cinco luzes em sequência. Aos 2,4 segundos, elas se apagam juntas. O carro parte de uma posição no grid, 94 unidades antes da faixa, e acelera até atingir a velocidade da reta na primeira passagem pela linha. A volta lançada dura 24 segundos. O painel começa em LAP 01 e avança a cada volta completa. Depois da volta 99 ele volta a 01. A sequência de luzes roda uma vez por carregamento do SVG.

O módulo `scripts/race_timing.py` divide a volta em 200 intervalos. O ângulo de entrada e o de saída de cada trecho dão uma estimativa da curvatura. Ela determina a velocidade máxima local. O cálculo percorre a pista no sentido inverso para antecipar frenagens e depois no sentido da corrida para limitar a aceleração nas saídas. Uma segunda passagem mantém a velocidade contínua na linha de chegada. Os valores usam as unidades do desenho e servem à animação.

O tempo acumulado em cada intervalo alimenta `keyTimes` e `keyPoints` no SVG. A mesma tabela posiciona o carro, os reflexos e o rastro no GIF. A direção entre os eixos determina qual das 48 vistas exibir. A posição da câmera é fixa.

## Luzes e rastro

Cada grupo de faíscas repete o percurso com um atraso próprio. No mesmo tempo, o carro percorre mais distância na reta e menos na curva. Assim, o rastro muda de comprimento. A iluminação das placas começa na passagem do eixo traseiro e se apaga em cerca de 1,5 segundo. Uma máscara mantém os reflexos nas barreiras. Os efeitos preservam os dados e as cores originais do calendário.

A desaceleração aquece os discos de freio visíveis. O brilho alaranjado diminui gradualmente quando o piloto solta o freio. Na reta há dois breves jatos de faíscas sob o assoalho. Pequenos pontos de luz aparecem nas arquibancadas quando o carro se aproxima. Os tempos das luzes, o visor de sete segmentos e os efeitos de pista ficam em `scripts/race_fx.py`.

## Versões do circuito

- O perfil e a pista independente usam SVGs autônomos, sem JavaScript ou recursos externos. Com `prefers-reduced-motion`, o carro fica parado sobre a faixa e as luzes permanecem apagadas.
- O PNG no README mostra a mesma vista estática.
- A prévia em GIF tem 20 quadros por segundo. Depois da largada e de uma volta lançada de 480 quadros, o carro faz uma volta de desaceleração até a posição inicial. A prévia pode repetir sem um salto de posição. O gerador salva apenas as diferenças entre quadros com uma paleta compartilhada.
