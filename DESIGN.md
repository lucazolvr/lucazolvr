# Perfil GitHub — Lucas de Oliveira

A referência visual é o [Apexline](https://f1-web.obsidianui.dev/). O cabeçalho combina a assinatura LO, a identificação do perfil e um monoposto original em perspectiva. A malha do carro passa de verde-limão a magenta. A arquibancada, o asfalto e as linhas dos boxes usam cinzas próximos do fundo `#101012`.

## Composição

- `scripts/render_formula.py` projeta o carro, as rodas, a pista e as arquibancadas em SVG. A posição das partículas é reproduzível. A animação só é ativada para quem aceita movimento.
- `scripts/render_profile.py` monta os SVGs de apresentação, contatos, tecnologias e circuito. Os quatro contatos têm links independentes. A grade de tecnologias reutiliza os ícones locais.
- O README usa `picture` para escolher a composição compacta em telas de até 720 px. As duas versões compartilham a pista em `profile-content.svg`, o único painel do perfil que contém datas e contagens. A apresentação se concentra na identidade, nos contatos e nas tecnologias. Os projetos ficam no portfólio.
- O bloco recolhível contém a apresentação, links e tecnologias em texto, a legenda da pista e o PNG estático.

## Circuito de Commits

O traçado de `scripts/render_circuit.py` distribui os dias em placas com relevo. A linha de largada divide a reta sem encobrir as placas. O cenário de `scripts/paddock.py` inclui a via dos boxes, as garagens, a torre de controle, a iluminação e as arquibancadas em tons de grafite. A via dos boxes é cenográfica e o carro permanece no circuito principal. O visor de voltas e as cinco luzes ficam embutidos na face inclinada do pórtico. A estrutura se apoia no muro dos boxes e deixa as placas do calendário visíveis. Os painéis laterais combinam a marca LO com React, TypeScript e Node.js.

Uma câmera fixa e inclinada mostra o monoposto de lado nas retas e em três quartos nas curvas. A pista tem três faixas, com um bloco para cada dia do calendário real. Cinza indica zero. Turquesa, violeta, rosa e verde-limão representam níveis crescentes de atividade. A contagem, os dias ativos e a maior sequência vêm do mesmo calendário. O pórtico usa cinco luzes de largada e um visor de voltas. A faixa de estatísticas abaixo da pista mostra o dia recorde, a média diária e a maior sequência. A temporada indica o ano do último dia exibido, mesmo quando o calendário começa no ano anterior. O rastro se alonga na reta e encurta nas curvas. Para quem prefere movimento reduzido, a pista aparece com o carro parado na largada.

Para gerar os arquivos com os dados salvos, rode `python scripts/render_circuit.py`. Ao editar os painéis estáticos, inclua os SVGs comuns e compactos no mesmo commit. Consulte [INSTALAR.md](INSTALAR.md) para atualizar o calendário e [MOTION.md](MOTION.md) para os detalhes do movimento.

## Referências anteriores

A versão de novembro de 2026 usava a retícula do portfólio em roxo e dourado. Seu cabeçalho independente continua disponível em `assets/header-pixel.svg`, com o gerador em `scripts/render_header.py`. As referências de organização do perfil foram mantidas.

- https://github.com/rzashakeri/beautify-github-profile — badges, ícones e widgets de atividade.
- https://github.com/luizacoelh/luizacoelh — banner, stack por ícones e contatos compactos.
- https://github.com/Adryanrr/Adryanrr — apresentação direta e badges de contato.
- https://github.com/screen-gd/screen-gd — poucos elementos e assets SVG próprios.
