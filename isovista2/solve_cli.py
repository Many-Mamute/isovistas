"""solve: vistas retificadas -> peça 3D, sem dedução mental.
Usa o inventário de linhas (ou um ficheiro de leitura verificada) e o solver de células.
Relata: discrepâncias restantes (0 = peça coerente com TODAS as linhas) e ambiguidade
(soluções diferentes que dão as mesmas duas vistas)."""
import json, time, numpy as np

def solve(up, lo, seeds=4, iters=4000, leitura=None, out=None, metodo='europeu'):
    from .lines import scan
    from .solver import View, Solver, solve_mc, build_solid
    t0 = time.time()
    if leitura:
        ns = {}; exec(open(leitura).read(), ns)
        F_SEGS, F_ARCS, T_SEGS, T_ARCS = ns['F_SEGS'], ns['F_ARCS'], ns['T_SEGS'], ns['T_ARCS']
        import cv2
        h, w = cv2.imread(up, 0).shape; W = round(w / 120 - 1); HF = round(h / 120 - 1); HT = round(cv2.imread(lo, 0).shape[0] / 120 - 1)
    else:
        F_SEGS, F_ARCS, (W, HF) = scan(up); T_SEGS, T_ARCS, (_, HT) = scan(lo)
    if metodo == 'americano': (F_SEGS, F_ARCS, HF), (T_SEGS, T_ARCS, HT) = (T_SEGS, T_ARCS, HT), (F_SEGS, F_ARCS, HF)
    S = Solver(View(F_SEGS, F_ARCS, W, HF), View(T_SEGS, T_ARCS, W, HT))
    sols = []
    for sd in range(seeds):
        b, o = solve_mc(S, iters=iters, seed=sd)
        sols.append((b, o))
    best = min(b for b, _ in sols)
    zero = [o for b, o in sols if b == 0]
    print(f"{S.ncell} células; melhor: {best} discrepâncias ({time.time() - t0:.0f} s)")
    if best > 0:
        r = S.report(min(sols, key=lambda t: t[0])[1])
        lines = {}
        for v, p, d, t in r: lines.setdefault((v, d, t), []).append(p)
        nome = {0: 'nada', 1: 'tracejada', 2: 'cheia'}
        for (v, d, t), ps in sorted(lines.items(), key=lambda kv: -len(kv[1]))[:10]:
            xs = np.array(ps)
            print(f"  {v}: desenho {nome[d]}, solução {nome[t]} em {len(ps)} pontos, perto de x {xs[:,0].min():.1f}..{xs[:,0].max():.1f}, v {xs[:,1].min():.1f}..{xs[:,1].max():.1f}")
        print("  -> ou a leitura tem um erro, ou a peça tem faces fora da classe do solver (oblíquas às duas vistas)")
        return None
    # ambiguidade: soluções distintas em volume
    solids = [build_solid(S, o) for o in zero]; distinct = [solids[0]]
    for s_ in solids[1:]:
        if all(((s_ - d).volume + (d - s_).volume) > 1.0 for d in distinct): distinct.append(s_)
    print(f"soluções com 0 discrepâncias: {len(zero)} -> peças distintas: {len(distinct)}" + ("  (AMBÍGUO: as duas vistas não definem a peça)" if len(distinct) > 1 else "  (única)"))
    if out:
        from build123d import export_step
        for i, s_ in enumerate(distinct): export_step(s_, f"{out}_{i + 1}.step")
    return distinct
