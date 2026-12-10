---
name: desenho-tecnico-isovista-v2
description: Versão 2 (mais barata) do isovistas. Vistas FEUP → isométrico (leitura) e isométrico → vistas cotadas, com verificação automática linha a linha. Usar para leituras, vistas, cortes, cotagem ou isométricos.
---

# isovistas v2

Faz o mesmo que a v1, gastando menos tokens. O código faz a medição e a verificação; o modelo só escreve e corrige o `peca.json`.

## Instalação (uma vez por sessão, ~1–2 min)
```bash
pip install -q "git+https://github.com/Many-Mamute/isovistas@v2"
```
Instala o `isovista` (v1) e o `isovista2`, que se usa com `python -m isovista2 <comando>`.

## Regras
1. **Nada se aceita ou rejeita por intuição.** Uma hipótese só passa depois de verificada pelo `explain` ou por um raciocínio explícito linha a linha. Se uma linha não tiver explicação, a peça não está resolvida.
2. Todos os enunciados FEUP usam o método europeu: o alçado fica em cima e a planta em baixo, e na planta a frente da peça fica em baixo.
3. A imagem enviada já está visível. Não abras recortes, a não ser que o `explain` aponte uma zona duvidosa (no máximo 3).
4. Edita o JSON por partes; nunca o reescrevas inteiro.

## Vistas → isométrico (leitura)
0. `python -m isovista2 procura foto.jpg`. Se der **PROVÁVEL**, confirma o cabeçalho e entrega o PDF que está em `isovista2/exercicios/<id>/`. Acaba aqui.
1. `python -m isovista2 sheet foto.jpg`: deteta os tiques sozinho e grava `up.png` (alçado) e `lo.png` (planta) a 120 px/unidade.
2. Lê as duas vistas e escreve cedo um `peca.json` grosseiro (`isovista dsl` mostra a linguagem). Não tentes acertar de cabeça.
3. `python -m isovista2 explain peca.json`: lista a tinta do enunciado sem aresta no modelo e as arestas do modelo com o tipo errado (cheia ou tracejada). Corrige e repete até sobrarem só eixos e marcas de centro.
4. `python -m isovista2 iso peca.json -o isometricos.pdf --titulo "Peça …"`: escolhe sozinho as vistas que mostram mais arestas (uma global de frente, mais as parciais que acrescentem ≥ 3 %) e monta o PDF.
5. `python -m isovista2 guarda <data_tipo_letra> --peca peca.json --pdf isometricos.pdf --foto foto.jpg`: guarda o exercício no índice.

## Isométrico → vistas cotadas
Igual à v1: `isovista rectify`/`grid` → `peca.json` → `isovista fit` (≥ 0,95) → `isovista draw` (lint vazio). A ida-e-volta às cegas (subagente + `isovista compare`) só corre se o `fit` ou o lint mostrarem dúvida, e num modelo mais pequeno.

## Saídas
Todos os comandos devolvem poucas linhas de texto. Só se olha para uma imagem quando um número falha.
