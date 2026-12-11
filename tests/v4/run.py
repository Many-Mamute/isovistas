"""testes de regressão: retificação automática + explain + escolha de vistas nas peças de referência"""
import sys, os, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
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
print('FASE 2 OK' if ok2 else 'FASE 2 COM FALHAS')
# fase 3: solver a partir das vistas exatas de peças sintéticas (sólido reconstruído = original)
from isovista2.core import model_views, load_model
from isovista2.solver import View, Solver, solve_mc, build_solid, from_polylines
ok3 = True
for nm, (W, HF, HT) in {'box.json': (4, 4, 3), 't2.json': (6, 4, 4)}.items():
    t0 = time.time(); spec = os.path.join(D, 'sint', nm); mv = model_views(spec)
    S = Solver(View(*from_polylines(*mv['F']), W, HF), View(*from_polylines(*mv['T']), W, HT))
    b, o = solve_mc(S, iters=4000, seed=1); m = load_model(spec)[1]
    sol = build_solid(S, o); dv = (sol - m.solid).volume + (m.solid - sol).volume
    good = b == 0 and dv < 1.0; ok3 &= good
    print(f"solver {nm}: {'OK' if good else 'FALHA'} discrepâncias={b} diferença de volume={dv:.2f} mm³ ({time.time()-t0:.1f}s)")
# verificação independente da retificação (tiques ímpares + linhas na grelha)
from isovista2.sheet import find_ticks, crossval, grid_offset
import cv2
im = cv2.imread(os.path.join(D, 'p6', 'src.jpg')); tk = find_ticks(im)
cv = crossval(im, tk['T'], tk['M'], tk['L1'], tk['R1']); ok3 &= cv < 6
print(f"verificação independente p6: tiques ímpares a {cv:.1f} px {'OK' if cv < 6 else 'FALHA'}")
print('FASE 3 OK' if ok3 else 'FASE 3 COM FALHAS')
# N11: arestas tangentes omitidas nos isométricos; aresta viva colinear mantém-se
from isovista2.core import load_model as _lm, hlr_sem_tangentes
from isovista.geom import hlr as _h, basis as _b
from isovista.iso import ISO_DIRS
_s, _m = _lm(os.path.join(D, 'sint', 'tangente.json')); _vd, _r, _u = _b(ISO_DIRS['fr'], (0, 0, 1))
n0, n1 = len(_h(_m.solid, _vd, _u)[0]), len(hlr_sem_tangentes(_m)(_m.solid, _vd, _u)[0]); ok4 = (n0, n1) == (14, 13)
print(f"N11 tangentes: {n0}->{n1} linhas {'OK' if ok4 else 'FALHA'}")
# N7: isométrico -> peça do índice (rodado 8°; variante só se vê na vista onde aparece)
from isovista2.isoindex import find_iso
from isovista2.isoviews import render as _rd
import tempfile, json as _js; T = tempfile.mkdtemp()
_rd(os.path.join(D, 'p5', 'peca5.json'), T + '/a', views=['fl'], quiet=True)
im = cv2.imread(T + '/a_fl.png', 0); M = cv2.getRotationMatrix2D((im.shape[1] / 2, im.shape[0] / 2), 8, 1)
cv2.imwrite(T + '/r.png', cv2.warpAffine(im, M, im.shape[::-1], borderValue=255))
r1 = find_iso(T + '/r.png', top=1)[0]
_s5 = _js.load(open(os.path.join(D, 'p5', 'peca5.json'))); _s5['f'] = [f for f in _s5['f'] if f['id'] != 'entalhe_veio']
_js.dump(_s5, open(T + '/v.json', 'w')); _rd(T + '/v.json', T + '/v', views=['fr'], quiet=True)
r2 = find_iso(T + '/v_fr.png', top=1)[0]
ok5 = r1[1].startswith('recurso_2026') and r1[3].startswith('PROVÁVEL') and r2[3].startswith('talvez')
print(f"N7 isométricos: {'OK' if ok5 else 'FALHA'}")
import io, contextlib
from isovista2.isoindex import isoexplain
b = io.StringIO()
with contextlib.redirect_stdout(b): isoexplain(os.path.join(D, 'p5', 'peca5.json'), T + '/v_fr.png', 'fr')
nm = b.getvalue().count('sem tinta'); ok6 = nm >= 3
print(f"isoexplain (entalhe em falta): {nm} arestas sem tinta {'OK' if ok6 else 'FALHA'}")
from isovista2.lines import scan as _sc
kinds = {(k, a[1]) for k, a, b in _sc(os.path.join(D, 'sint', 'tracos.png'))[0] if a[1] == b[1] and a[1] in (1.0, 2.0)}
ok7 = kinds == {('tracejada', 1.0), ('eixo', 2.0)}
k2 = sorted(k for k, a, b in _sc(os.path.join(D, 'sint', 'eixo_cheia.png'))[0] if a[1] == b[1] == 1.5)
ok7 &= k2 == ['cheia', 'eixo']; print(f"lines eixo colinear com cheia: {k2}")
print(f"lines traços longos/eixo: {sorted(kinds)} {'OK' if ok7 else 'FALHA'}")
sys.exit(0 if (ok and ok2 and ok3 and ok4 and ok5 and ok6 and ok7) else 1)
