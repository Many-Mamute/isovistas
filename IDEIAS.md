# isovistas — mapa do processo e ideias de otimização (v4+)

## Mapa por módulo (componentes básicas → quem faz → custo)

### A. Vistas → isométrico (leitura FEUP)
1. Já resolvido? `procura` (hash geométrico) → código → ~0 tokens
2. Folha → vistas retificadas: `sheet` (tiques automáticos) → código → ~0
3. Linhas → inventário: `lines` → código → ~1–2 k tokens de texto
4. Inventário → sólido: `solver` (células + conflitos mínimos) → código → ~0; o modelo só intervém se sobrarem discrepâncias ou houver várias soluções
5. Sólido → verificação: `explain` (CAD exato contra a foto) → código
6. Sólido → isométricos: `iso` (vistas escolhidas pela cobertura) → código
7. Guardar: `guarda` → código
Antes (v1): os passos 2–5 eram feitos pelo modelo, com 10–30 chamadas e dedução 3D mental.

### B. Isométrico → vistas cotadas
1. Já resolvido? (mesmo índice, com hash do isométrico) — por fazer
2. Foto → retificação / reticulado: `isovista rectify|grid` → código
3. Leitura de coordenadas nos nós → modelo (caro) → candidato: deteção automática de arestas no reticulado isométrico (mesma ideia do `lines`, com as 3 famílias a 30°/90°/150°)
4. `peca.json` → `isovista fit` → código
5. `draw` → código
6. Ida-e-volta às cegas → subagente (caro) → só quando o `fit` < 0,98 ou o lint não está vazio

### C. Tubagens
1. Vistas → percurso 3D: hoje é o modelo a ler. O mesmo `sheet` + `lines` serve para as linhas dos tubos. Os troços 3D saem por correspondência de pontos entre vistas: um troço vertical numa vista é um ponto na outra (é a mesma regra das arestas do solver).
2. Acessórios: símbolos → modelo (pouco frequente)
3. Isométrico de tubagem → código

### D. Tolerâncias (ISO 286)
1. Ler a designação (ex.: Ø40 H7/g6) → modelo (barato)
2. Desvios → tabela em texto → código (`tolerancias` com IT e desvios fundamentais calculados por fórmula, sem tabelas grandes no contexto)
3. Folgas/apertos e tipo de ajustamento → código

## Ideias novas (avaliadas)
| # | Ideia | Ganho | Custo | Decisão |
|---|---|---|---|---|
| N1 | Solver com conflitos mínimos em vez de recozimento simulado | resolve em ~2 s, onde o SA não convergia | feito | FEITO |
| N2 | Testar também as linhas desenhadas estendidas: onde não há tinta não pode haver aresta | elimina soluções ocas falsas | feito | FEITO |
| N3 | Várias sementes no solver → relatório de ambiguidade (soluções distintas com 0 discrepâncias) | qualidade ↑↑ | baixo | FAZER |
| N4 | `leitura foto.jpg`: comando único (procura→sheet→lines→solver→explain→iso→guarda) | −70–85 % tokens | baixo | FEITO (05:55) |
| N5 | Tolerâncias por fórmula (IT e desvios fundamentais da ISO 286-1), não por tabela no contexto | −2–5 k tokens por pergunta | médio | FAZER se der tempo |
| N6 | `lines` para o reticulado isométrico (modo B) | −30–50 % no modo B | médio | próxima versão |
| N7 | Hash do isométrico no índice (modo B) | −95 % nas repetidas | baixo | FAZER com N4 |
| N8 | O solver gera diretamente o `peca.json` por células (prisma xz ∩ prisma xy), sem reescrita pelo modelo | −tokens de JSON | feito (build_solid) | usar no iso via sólido |
| N9 | Retomas agendadas com ESTADO.md (past-the-limit) | conversas longas mais baratas | feito | FEITO |
| N10 | Saídas com limite de linhas em todos os comandos | −5–15 % | baixo | já em quase todos |

## Feito na retoma (04:10–)
- N11 FEITO: isométricos sem arestas tangentes (core.hlr_sem_tangentes). Caso extremo: aresta viva colinear com tangente mantém-se.
- N7 FEITO: isoindex.find_iso (`isovista2 procura foto --iso`): chanfro + rotação ±10° + afim (ICP). Casos extremos: rodado 8°, perspetiva, ruído -> PROVÁVEL; variante -> 'talvez (variante?)' quando a diferença é visível nessa vista (se não é visível, nenhum método a vê: aviso "só o que esta vista mostra").
- N6 FEITO de outra forma: isoexplain (`isovista2 isoexplain peca.json iso.png`) substitui o fit de pontos manuais: lista arestas 3D sem tinta e zonas de tinta sem aresta. Não precisa do reticulado.
