"""testes de regressão: retificação automática + explain + escolha de vistas nas peças de referência"""
import sys, os, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from isovista2.sheet import sheet
from isovista2.explain import explain
from isovista2.core import load_model
from isovista2.isoviews import choose
D = os.path.join(os.path.dirname(__file__), 'data')
# limites: nº máximo de arestas com tipo errado e de tinta 'cheia' sem explicação (eixos ignorados)
CASES = {'p3': ('peca3.json', 2, 4), 'p5': ('peca5.json', 1, 4)}
ok = True
for k, (peca, max_wrong, max_solid) in CASES.items():
    t0 = time.time(); d = os.path.join(D, k); t = tempfile.mkdtemp()
    sheet(os.path.join(d, 'src.jpg'), os.path.join(t, 'up.png'), os.path.join(t, 'lo.png'), quiet=True)
    r = explain(os.path.join(d, peca), os.path.join(t, 'up.png'), os.path.join(t, 'lo.png'), quiet=True)
    wrong = sum(len(x['wrong']) for x in r); solid = sum(1 for x in r for u in x['unexplained'] if u[4] == 'cheia')
    views, cov, rest = choose(load_model(os.path.join(d, peca))[1])
    good = wrong <= max_wrong and solid <= max_solid and rest < 0.10
    ok &= good
    print(f"{k}: {'OK ' if good else 'FALHA'} tipo errado={wrong} tinta cheia sem aresta={solid} vistas={views} por mostrar={rest:.1%} ({time.time()-t0:.1f}s)")
print('FASE 1 OK' if ok else 'FASE 1 COM FALHAS')
# fase 2: inventário de linhas na peça 6 (leitura manual verificada linha a linha)
from isovista2.lines import scan
t = tempfile.mkdtemp(); sheet(os.path.join(D, 'p6', 'src.jpg'), os.path.join(t, 'up.png'), os.path.join(t, 'lo.png'), quiet=True)
EXP = {'up.png': [('tracejada', (5, 6), (5, 7)), ('tracejada', (5.5, 5), (5.5, 7)), ('tracejada', (7, 6), (7, 7)), ('tracejada', (5, 2), (7, 0)),
                  ('cheia', (6, 4), (8, 2)), ('cheia', (3, 7), (8, 7))],
       'lo.png': [('tracejada', (3, 6), (6, 6)), ('tracejada', (5, 0), (5, 2)), ('tracejada', (5.5, 2), (6, 0)), ('cheia', (7, 4), (8, 0)), ('cheia', (3, 5), (8, 5))]}
ok2 = True
for im, exp in EXP.items():
    segs, A, _ = scan(os.path.join(t, im)); S = {(k, tuple(sorted([a, b]))) for k, a, b in segs}
    miss = [e for e in exp if (e[0], tuple(sorted([e[1], e[2]]))) not in S]
    ok2 &= not miss; print(f"lines p6 {im}: {'OK' if not miss else 'FALTA ' + str(miss)}")
print('FASE 2 OK' if ok2 else 'FASE 2 COM FALHAS'); sys.exit(0 if (ok and ok2) else 1)
