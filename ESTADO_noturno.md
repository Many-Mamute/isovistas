# Estado do trabalho noturno (isovistas v2+)
Instruções do Campante (2026-12-10 23:21–23:28):
- Trabalhar durante a noite. Fases: 1 → testar (1–2 peças simples: p3, p5) → se passar, skill separada (v2) → fase 2 → skill v3 → fase 3 (solver) → skill v4.
- Push autorizado em Many-Mamute/isovistas (branch por versão). Skills separadas, v1 intacta.
- Nunca aceitar/rejeitar hipóteses por intuição: verificar por código ou raciocínio rigoroso.
- Isométricos: escolher por peça as vistas que mostram mais (normalmente 1 frente + 1 trás; só 1 se a de trás nada acrescentar).
- Todos os desenhos FEUP: método europeu (planta por baixo do alçado, frente da peça em baixo na planta).
- Peça 6 (p6, 2025-01-24 S) por resolver; só entregar com todas as linhas explicadas.
- Retoma agendada 2026-12-11 04:10 Lisboa (id trig_01C1bJqZw49FjXrywX6pxxuc (09:10 Lisbon 2026-12-11).

## Progresso
## FASE 1 — FEITA (v2)
- código: /home/claude/iv2 (trabalho) e repo /home/claude/isovistas branch v2 (push feito). pip install "git+https://github.com/Many-Mamute/isovistas@v2"
- comandos: python -m isovista2 sheet|explain|iso|procura|guarda ; testes: python3 tests/v2/run.py (p3, p5 OK)
- índice com peças 1–5 em isovista2/exercicios
- skill v2 entregue como .skill (/home/claude/desenho-tecnico-isovista-v2.skill)
- ACHADO: explain aponta na peça 3 (teste_A) planta x=5 y1..2 e x=7 y0..1 tracejadas no enunciado mas visíveis no modelo → possível erro na peça 3 entregue; rever com o solver.
- skill past-the-limit proposta ao Campante (cartão).

## FASE 2 — FEITA (v3), branch v3 publicado, skill v3 entregue
- lines (retas por famílias de nós de 0,5 + arcos com verificação de curvatura), set, view (HTML three.js via CDN; testado com cópia local)
- testes: python3 tests/run.py (fase 1 + fase 2 OK)
- macros FEUP adiadas (baixo ganho face ao solver)
## FASE 3 — FEITA (v4), branch v4 publicado, skill v4 entregue
- solver (células alçado×planta, avaliação exata por intervalos, conflitos mínimos), solve CLI com relatório de ambiguidade
- verificação dupla: sheet (validação cruzada dos tiques + linhas na grelha; papel curvo -> mapeamento cúbico), procura (hash + confirmação linha a linha; deteta variantes)
- testes: tests/run.py fases 1–3 OK (9 s)
- LIMITE: o solver não encontrou solução para a peça 6 (nem europeu: ~284–448, nem americano: ~373). A procura local não chega para 564 células.
## Antes da fase 3 (notas):
- PROVA RIGOROSA (verificação de arestas): com método europeu, as tracejadas do alçado x=5 (z 6..7), x=5,5 (z 5..7) e x=7 (z 6..7) só podem vir de arestas verticais em pontos da planta com x=5/5,5/7; todos esses pontos ficam à frente do bloco de cima (y≤5) ou no seu topo/contorno → seriam visíveis, não tracejadas, ou exigem vértice no interior da face de topo. Ver se a leitura do topo (bloco x 6..8 a y 5..6?) pode mudar; senão, a folha só é coerente lida com a planta por cima (método americano).
- solver de duas vistas (wireframe Wesley–Markowsky + seleção de células), relatório de ambiguidade, pipeline leitura; resolver peça 6 e rever peça 3
- ideia do Campante: arestas 3D = pares de arestas 2D que coincidem nas duas vistas (wireframe) → base do solver.

## Pedidos novos (23:44)
- Depois da fase 3: fazer para mim próprio um mapa de todo o processo, passo a passo; gerar mais ideias de otimização e implementar as que compensarem.
- As otimizações aplicam-se a TODOS os módulos do isovistas (isométrico → vistas, tubagens, tolerâncias), não só a vistas → isométrico.
- Skill divide-and-conquer: proposta ao Campante (cartão). Skill past-the-limit: proposta.
- (23:45) Testar as skills noutros casos: procurar ficheiros partilhados com soluções (outras conversas/projetos: conversation_search, projetos "Studying for exams", "MSFEUP"…), resolver às cegas sem ver a solução, comparar depois.
- (23:48) No fim de tudo: relatório curto por EMAIL (Gmail) sobre tokens/poupança, qualidade e velocidade de cada módulo em cada versão (v1→v2→v3→v4), com o que mudou. Cronometrar os testes. Os testes finais de comparação podem ficar para depois do reset dos limites.
- Skills past-the-limit, divide-and-conquer, v2 e v3 já foram guardadas pelo Campante.
- (23:53) No fim: reler a conversa toda para confirmar que nenhuma ideia ficou por implementar.
- (00:13–00:14) Para CADA ideia (incluindo as já implementadas): pensar num caso extremo onde falharia, testá-lo e corrigir. Pode haver mais de 10 ideias.

## INSTRUÇÃO DO CAMPANTE 00:47: esquecer tubagens e tolerâncias (modos C/D) e testes às cegas dessas por agora; ele trata disso amanhã. Atualizar as instruções da retoma sempre.

## PARA A RETOMA (depois das 04:00) — por ordem (itens 2 e 4 ADIADOS pelo Campante)
1. Peça 6: a prova rigorosa (ver acima) mostra que, com o método europeu, a tracejada x=7 (z 6..7) do alçado não tem aresta possível; o solver também não encontrou solução (europeu nem americano). Tentar uma procura exata (SAT/ILP) para o americano; explicar ao Campante com a linha concreta e pedir-lhe que confirme a folha.
2. Modos C (tubagens) e D (tolerâncias): foram feitos na conversa https://claude.ai/chat/120b2909-acd3-4da5-a17b-3cd591e75331 (comandos isovista tubo/tubofit/tubocompare/tubos/ajuste/tolerancias), mas NÃO estão no repositório (main só tem até compare). Recuperar esse código ou reconstruí-lo, pôr no repo e aplicar as otimizações (índice, verificação dupla, saídas curtas).
3. Modo B (isométrico → vistas): deteção automática de arestas no reticulado isométrico (N6) e hash de isométricos no índice (N7).
4. Testes às cegas com soluções partilhadas noutras conversas/projetos (ex.: tubagem 2022-02-07 resolvida pelo Campante, na mesma conversa). Resolver sem ver a solução e comparar depois.
5. Casos extremos para cada ideia que falte: explain (modelo desviado 0,5), lines (tracejado de traços longos), iso (peça simétrica), solver (peça ambígua).
6. Rever a peça 3 (explain: planta x=5 y1..2 e x=7 y0..1).
7. Comparação cronometrada v1 vs v4 (pode ser depois do reset).
8. clean-sweep: reler a conversa toda (read_conversation current) e confirmar que nada ficou esquecido.
9. EMAIL ao Campante (Gmail): relatório curto por módulo e versão (tokens/poupança, qualidade, velocidade, o que mudou). Depois apagar as retomas pendentes.
- Peça 3 revista: as 2 linhas eram arestas tangentes (o isovista desenha-as, a norma FEUP não). explain passou a ignorá-las. Peça 3 OK. Ideia N11: omitir arestas tangentes também nos isométricos.

## clean-sweep noutras conversas (00:45)
- 120b2909 (2026-12-08): o pack v2 com tubagens (tubo, tubofit, tubocompare, tubos) e tolerâncias (ajuste, tolerancias, Quadro 7) foi entregue ao Campante como isovistas-skill.zip (com wheel), mas NUNCA foi para o repositório (main só tem até compare; sem releases). Ficou também por responder: "Crio a release v0.1.0 com o isovistas-skill.zip e a página de partilha?" -> BLOQUEADO: pedir ao Campante que anexe o isovistas-skill.zip; depois pô-lo no repo, juntar ao v4 e otimizar.
- 23a12aba (2026-11-16/20): página "isovistas — usar só no Claude" (https://claude.ai/artifact/BGjzgTuUX1xSM2AwChLLm3) e versão com Colab (https://claude.ai/artifact/RanGinJfRzHwrsfXSEhuEt) estão privadas (o Campante tem de as partilhar); nunca testadas numa conta gratuita; o README do main aponta para USAR_NO_CLAUDE.md da v1 (atualizar quando o v4 for para o main).
- Testes às cegas: os enunciados com solução das outras conversas (tubagem 2022-02-07 e 2025-01-24, cotagem 07acd0cd) eram uploads dessas sessões e não estão acessíveis aqui -> BLOQUEADO: pedir os ficheiros ao Campante.
- Preferência nova guardada: resumos de conversas/projetos incluem ideias não acabadas com contexto. Skill clean-sweep: proposta atualização para varrer outras conversas e projetos.
- 04:10 retoma começou; agente cego da peça 6 (abdb2f220ac140ec5) parou por limite às ~00:50 -> retomar com SendMessage.
- 04:30 N11 FEITO: isoviews omite arestas tangentes (core.edge_classes + hlr_sem_tangentes, amostragem densa; caso extremo: aresta viva colinear com tangente mantém-se; teste tangente.json 14->13). EncodeRegularity do OCC NÃO resolve (p5 fica igual).
- 05:00 N7 e N6 (isoexplain) FEITOS e testados (run.py tem N11, N7, isoexplain).
- 05:20 casos extremos: explain com uma peça interior desviada 0,5 -> deteta (tipo errado 0->3/9); lines: tracejado de traços longos OK; eixo traço-ponto era partido em tracejada+cheia -> CORRIGIDO (decide pela cadeia; eixos FEUP de traço longo também); iso com peça simétrica (cubo) OK; solver ambíguo: não encontrei peça ambígua dentro da classe (com encobertas, os casos clássicos deixam de ser ambíguos) -> relatório fica sem caso real. Tudo no v4 (0.4.2+).
- 05:35 PEÇA 6 CONFIRMADA ÀS CEGAS: o agente cego (sem ver nada meu) chegou à mesma conclusão: com o método europeu, as tracejadas do alçado x=5 z6..7, x=5,5 z5..7 e x=7 z6..7 não têm aresta possível (estão atrás da face frontal y=5 da barra superior; na planta, para y>5, não há vértice nessas colunas). Relatório: /home/claude/blind6/RELATORIO.md. Leituras das linhas coincidem. Conclusão: a folha (ou a cópia) tem um erro nessas 3 linhas, ou o desenho não é europeu. Pedir ao Campante a fonte/correção. Não entregar isométrico até lá.
- 05:55 N4 FEITO: `isovista2 leitura foto.jpg` (procura → sheet → solver → PDF; pára e diz porquê se o solver não fecha ou se é ambíguo). p5: JÁ RESOLVIDO em 1,3 s. Peça fora da classe do solver (faces oblíquas, ex. p5 sem índice): pára ao fim de ~6 min com as linhas em conflito.
- Regressão apanhada e corrigida: a regra nova dos eixos engolia cheias colineares (p5 deixou de ser reconhecido no índice). Agora traço > 2 corta a cadeia e o eixo exige alternância; confirmação do índice passou a comparar comprimento de linha (robusto a fragmentação). Teste novo eixo_cheia.png.
- 06:05 FIM DA NOITE: email com o relatório enviado (mabcec2019@gmail.com); retoma das 09:10 apagada; skill v4 atualizada proposta no chat.
## ABERTO (para a próxima sessão, com contexto)
- Peça 6: bloqueada à espera do Campante (fonte/correção da folha; 3 tracejadas do alçado impossíveis em europeu; provas em /home/claude/blind6/RELATORIO.md e acima).
- Modos C/D (tubagens, tolerâncias) e testes às cegas: adiados pelo Campante; código só no isovistas-skill.zip da conversa https://claude.ai/chat/120b2909-acd3-4da5-a17b-3cd591e75331 (pedir o zip). N5 (tolerâncias por fórmula) depende disto.
- Juntar v4 ao main e atualizar README/USAR_NO_CLAUDE.md (páginas de partilha da conversa 23a12aba continuam privadas e sem teste em conta gratuita).
- Solver: sem caso real de ambiguidade testado; peças com faces oblíquas às duas vistas ficam fora da classe (desiste ao fim de ~6 min).
- Contagem real de tokens v1 vs v4 não feita (só estimativa 70–85 %).
