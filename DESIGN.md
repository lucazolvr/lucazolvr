# Perfil GitHub — Lucas de Oliveira

A referência visual é o [Apexline](https://f1-web.obsidianui.dev/). O cabeçalho combina a assinatura LO, a identificação do perfil e um monoposto original em perspectiva. A malha do carro passa de verde-limão a magenta. A arquibancada, o asfalto e as linhas dos boxes usam cinzas próximos do fundo `#101012`.

## Composição

- `scripts/render_formula.py` projeta o carro, as rodas, a pista e as arquibancadas em SVG. A posição das partículas é reproduzível. A animação só é ativada para quem aceita movimento.
- `scripts/render_profile.py` monta os SVGs de apresentação, contatos, tecnologias e encerramento. Os quatro contatos têm links independentes. A grade de tecnologias reutiliza os ícones locais.
- O README usa `picture` para escolher a composição compacta em telas de até 720 px. As duas versões apontam para a mesma pista em `assets/commit-circuit.svg`. Os painéis de apresentação e encerramento são independentes dos dados do calendário. A apresentação se concentra na identidade, nos contatos e nas tecnologias. Os projetos ficam no portfólio.
- O bloco recolhível contém a apresentação, links e tecnologias em texto, a legenda da pista e o PNG estático.

## Circuito de Commits

O kart percorre o calendário real, com um bloco por dia em três faixas. O roxo mais escuro indica zero. Os tons clareiam até o dourado nos dias de maior atividade. A contagem, os dias ativos e a maior sequência vêm do mesmo calendário. A geração preserva as 16 vistas do mascote e a preferência por movimento reduzido.

Para gerar os arquivos com os dados salvos, rode `python scripts/render_circuit.py`. Ao editar os painéis estáticos, inclua os SVGs comuns e compactos no mesmo commit. Consulte [INSTALAR.md](INSTALAR.md) para atualizar o calendário e [MOTION.md](MOTION.md) para os detalhes do movimento.

## Referências anteriores

A versão de novembro de 2026 usava a retícula do portfólio em roxo e dourado. Seu cabeçalho independente continua disponível em `assets/header-pixel.svg`, com o gerador em `scripts/render_header.py`. As referências de organização do perfil foram mantidas.

- https://github.com/rzashakeri/beautify-github-profile — badges, ícones e widgets de atividade.
- https://github.com/luizacoelh/luizacoelh — banner, stack por ícones e contatos compactos.
- https://github.com/Adryanrr/Adryanrr — apresentação direta e badges de contato.
- https://github.com/screen-gd/screen-gd — poucos elementos e assets SVG próprios.
