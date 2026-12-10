# Estado do trabalho noturno (isovistas v2+)
Instruções do Campante (2026-12-10 23:21–23:28):
- Trabalhar durante a noite. Fases: 1 → testar (1–2 peças simples: p3, p5) → se passar, skill separada (v2) → fase 2 → skill v3 → fase 3 (solver) → skill v4.
- Push autorizado em Many-Mamute/isovistas (branch por versão). Skills separadas, v1 intacta.
- Nunca aceitar/rejeitar hipóteses por intuição: verificar por código ou raciocínio rigoroso.
- Isométricos: escolher por peça as vistas que mostram mais (normalmente 1 frente + 1 trás; só 1 se a de trás nada acrescentar).
- Todos os desenhos FEUP: método europeu (planta por baixo do alçado, frente da peça em baixo na planta).
- Peça 6 (p6, 2025-01-24 S) por resolver; só entregar com todas as linhas explicadas.
- Retoma agendada 2026-12-11 04:10 Lisboa (id trig_01NFHWdrXyYZsbVJ6EWaCJ5g; substituir no fim de cada fase).

## Progresso
## FASE 1 — FEITA (v2)
- código: /home/claude/iv2 (trabalho) e repo /home/claude/isovistas branch v2 (push feito). pip install "git+https://github.com/Many-Mamute/isovistas@v2"
- comandos: python -m isovista2 sheet|explain|iso|procura|guarda ; testes: python3 tests/v2/run.py (p3, p5 OK)
- índice com peças 1–5 em isovista2/exercicios
- skill v2 entregue como .skill (/home/claude/desenho-tecnico-isovista-v2.skill)
- ACHADO: explain aponta na peça 3 (teste_A) planta x=5 y1..2 e x=7 y0..1 tracejadas no enunciado mas visíveis no modelo → possível erro na peça 3 entregue; rever com o solver.
- skill past-the-limit proposta ao Campante (cartão).

## FASE 2 — em curso (v3): leitor de linhas (lines), set, macros FEUP, estado, visualizador 3D
## FASE 3 — (v4): solver de duas vistas (wireframe Wesley–Markowsky + seleção de células), relatório de ambiguidade, pipeline leitura; resolver peça 6 e rever peça 3
- ideia do Campante: arestas 3D = pares de arestas 2D que coincidem nas duas vistas (wireframe) → base do solver.
