---
name: desenho-tecnico-isovista-v4
description: Versão 4 do isovistas (solver de duas vistas, verificação dupla independente, leitura automática). Vistas FEUP → isométrico (leitura) e isométrico → vistas cotadas, com verificação automática linha a linha. Usar para leituras, vistas, cortes, cotagem ou isométricos.
---

# isovistas v4

Faz o mesmo que a v1, gastando menos tokens. O código faz a medição e a verificação; o modelo só escreve e corrige o `peca.json`.

## Instalação (uma vez por sessão, ~1–2 min)
```bash
pip install -q "git+https://github.com/Many-Mamute/isovistas@v4"
```
Instala o `isovista` (v1) e o `isovista2`, que se usa com `python -m isovista2 <comando>`.

## Regras
1. **Nada se aceita ou rejeita por intuição.** Uma hipótese só passa depois de verificada pelo `explain` ou por um raciocínio explícito linha a linha. Se uma linha não tiver explicação, a peça não está resolvida.
2. Todos os enunciados FEUP usam o método europeu: o alçado fica em cima e a planta em baixo, e na planta a frente da peça fica em baixo.
3. A imagem enviada já está visível. Não abras recortes, a não ser que o `explain` aponte uma zona duvidosa (no máximo 3).
4. Edita o JSON por partes; nunca o reescrevas inteiro.

## Vistas → isométrico (leitura)
Atalho: `python -m isovista2 leitura foto.jpg -o isometricos.pdf --titulo "..."` faz tudo (índice, retificação, solver, PDF). Se disser PARAR, segue os passos abaixo a partir da linha que ele aponta.
0. `python -m isovista2 procura foto.jpg`. Se der **PROVÁVEL**, confirma o cabeçalho e entrega o PDF que está em `isovista2/exercicios/<id>/`. Acaba aqui. Se não der, procura também nas conversas anteriores (`conversation_search` com a prova, a data e o número da peça do cabeçalho); se encontrares a peça resolvida, confirma-a com `explain` antes de a usar.
1. `python -m isovista2 sheet foto.jpg`: deteta os tiques sozinho e grava `up.png` (alçado) e `lo.png` (planta) a 120 px/unidade.
2. `python -m isovista2 lines up.png lo.png`: inventário de todas as retas e arcos com o tipo (cheia, tracejada ou eixo) e coordenadas em unidades. Lê este texto em vez de recortes de imagem. Depois escreve cedo um `peca.json` grosseiro (`isovista dsl` mostra a linguagem). Não tentes acertar de cabeça.
2b. `python -m isovista2 solve`: o solver tenta reconstruir a peça sozinho a partir das linhas. Se der **0 discrepâncias e solução única**, esse é o sólido; segue para o 4. Se der várias peças, relata a ambiguidade. Se sobrarem discrepâncias, o relatório diz em que linhas: ou a leitura tem um erro (corrige-a num ficheiro de leitura e corre `solve --leitura leitura.py`), ou a peça tem faces oblíquas às duas vistas e é preciso modelá-la à mão.
3. `python -m isovista2 explain peca.json`: lista a tinta do enunciado sem aresta no modelo e as arestas do modelo com o tipo errado (cheia ou tracejada). Corrige com `python -m isovista2 set peca.json <id>.<chave>=<valor>` (sem reescrever o ficheiro) e repete até sobrarem só eixos e marcas de centro.
   - Para uma linha difícil, prova primeiro que existe uma aresta 3D possível: a linha da vista A só pode vir de uma aresta cuja projeção na vista B seja um ponto ou uma linha desenhada nessa vista. Se não existir nenhuma, é a leitura que está errada, não a peça.
4. `python -m isovista2 iso peca.json -o isometricos.pdf --titulo "Peça …"`: escolhe sozinho as vistas que mostram mais arestas (uma global de frente, mais as parciais que acrescentem ≥ 3 %) e monta o PDF.
5. Opcional: `python -m isovista2 view peca.json -o peca3d.html` cria uma página 3D (rodar, ampliar, ver os elementos um a um). Publica-a como artefacto para o utilizador acompanhar.
6. `python -m isovista2 guarda <data_tipo_letra> --peca peca.json --pdf isometricos.pdf --foto foto.jpg`: guarda o exercício no índice.

## Isométrico → vistas cotadas
0. `python -m isovista2 procura foto.png --iso`. Se der **PROVÁVEL (confirmado)**, usa o `peca.json` de `isovista2/exercicios/<id>/` e passa ao desenho.
1. Escreve `peca.json` a partir do isométrico (como na v1).
2. `python -m isovista2 isoexplain peca.json foto.png`: tem de dar 0 arestas sem tinta e nenhuma zona de tinta sem aresta (cotas e texto à parte). Corrige o JSON pelo que a lista apontar. Substitui o `isovista fit` com pontos à mão.
3. `isovista draw peca.json -o desenho` (lint vazio). A ida-e-volta às cegas (subagente + `isovista compare`) só corre se o passo 2 ou o lint mostrarem dúvida, e num modelo mais pequeno.

## Verificação dupla (obrigatória)
Cada passo tem uma segunda verificação independente da primeira:
- **sheet:** os tiques ímpares têm de ser previstos pelos pares (≤ 6 px), e as linhas do desenho têm de cair na grelha. Se der "DUVIDOSO", não continues: o papel curvo é corrigido automaticamente com um mapeamento cúbico.
- **procura:** o hash só sugere; um "PROVÁVEL" é confirmado linha a linha, e as variantes aparecem como "talvez". No isométrico (`--iso`) a confirmação só vale para o que essa vista mostra.
- **isométricos:** as arestas tangentes não são desenhadas (norma FEUP).
- **lines → solve:** a solução é aceite só com 0 discrepâncias em todas as linhas, incluindo as linhas estendidas onde nada está desenhado.
- **solve → explain:** o sólido final é comparado com a fotografia pelo CAD exato, com um método diferente do solver.

## Saídas
Todos os comandos devolvem poucas linhas de texto. Só se olha para uma imagem quando um número falha.
