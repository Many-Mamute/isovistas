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
print('TODOS OK' if ok else 'HÁ FALHAS'); sys.exit(0 if ok else 1)
