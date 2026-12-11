"""explain: compara um modelo com as vistas do enunciado, linha a linha.
Relata (1) tinta do enunciado sem aresta do modelo e (2) arestas do modelo com tipo errado."""
import numpy as np, cv2
from .core import ink, grid_size, model_views, PPU, MARG

def _mask(shape, polys, off, H, th=2, mg=MARG):
    m = np.zeros(shape, np.uint8)
    for pl in polys:
        pts = np.array([[(x + off[0] + mg) * PPU, (H - v - off[1] + mg) * PPU] for x, v in pl], np.int32)
        cv2.polylines(m, [pts], False, 1, th)
    return m

def _best_off(d, thr, vis, rng=1.5):
    """procura margem (0,5 ou 0) e desvio inteiro/meio que melhor sobrepõe o modelo à tinta"""
    strong = (d > thr).astype(np.uint8)
    best = (-1, (0, 0), MARG, 0)
    steps = np.arange(-rng, rng + 1e-9, 0.5)
    for mg in (MARG, 0.0):
        H = round(d.shape[0] / PPU - 2 * mg)
        for ox in steps:
            for oy in steps:
                m = _mask(d.shape, vis, (ox, oy), H, 2, mg)
                s = int((m & strong).sum()) / max(1, int(m.sum())) - 0.02 * (abs(ox) + abs(oy))
                if s > best[0]: best = (s, (float(ox), float(oy)), mg, H)
    return best

def _profile(d, thr, a, b, w=3, shift=8):
    """fração com tinta ao longo do segmento e nº de falhas; procura o melhor desvio
    perpendicular até ±shift px (absorve pequenos erros de retificação)"""
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a); n = int(L / 3)
    if n < 10: return None
    u = (b - a) / L; nr = np.array([-u[1], u[0]])
    ts = np.linspace(0.07, 0.93, n); best = None
    for s0 in range(-shift, shift + 1, 2):
        on = []
        for t in ts:
            p = a + (b - a) * t + nr * s0; m = 0
            for o in range(-w, w + 1):
                x, y = int(round(p[0] + nr[0] * o)), int(round(p[1] + nr[1] * o))
                if 0 <= y < d.shape[0] and 0 <= x < d.shape[1]: m = max(m, d[y, x])
            on.append(m > thr)
        on = np.array(on)
        if best is None or on.mean() > best.mean(): best = on
    s = ''.join('#' if x else '.' for x in best)
    gaps = len([g for g in s.strip('.').split('#') if g])
    return float(best.mean()), gaps

def _seg_px(p, q, off, H, mg=MARG):
    f = lambda r: ((r[0] + off[0] + mg) * PPU, (H - r[1] - off[1] + mg) * PPU)
    return f(p), f(q)

def _fmt(p, q):
    return "(%.1f,%.1f)-(%.1f,%.1f)" % (p[0], p[1], q[0], q[1])

def explain_view(img, vis, hid, name, tang=()):
    d, thr = ink(img)
    sc, off, mg, H = _best_off(d, thr, vis)
    if mg == 0:                      # imagem sem margem: acrescenta-a para medir o contorno
        p = int(PPU * MARG); d = cv2.copyMakeBorder(d, p, p, p, p, cv2.BORDER_CONSTANT, value=0); mg = MARG
    allm = _mask(d.shape, vis + hid, off, H, 2, mg)
    near = cv2.dilate(allm, np.ones((19, 19), np.uint8))
    strong = (d > int(thr * 1.3)).astype(np.uint8)
    box = np.zeros_like(strong); e = int(PPU * 0.35)
    box[e:-e, e:-e] = 1
    res = strong * (1 - near) * box
    # agrupar traços de uma mesma linha
    n0, lab0 = cv2.connectedComponents(res)
    k = int(PPU * 0.4)
    merged = cv2.morphologyEx(res, cv2.MORPH_CLOSE, np.ones((1, k), np.uint8)) | \
             cv2.morphologyEx(res, cv2.MORPH_CLOSE, np.ones((k, 1), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(merged)
    unexpl = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < 120: continue
        ids = set(np.unique(lab0[lab == i])) - {0}
        if len(ids) >= 3:
            ln = sorted(max(*np.ptp(np.argwhere(lab0 == j), 0)) for j in ids)
            med = ln[len(ln) // 2]
            kind = 'eixo' if sum(l < 0.45 * med for l in ln) >= 2 else 'tracejada'
        else:
            kind = 'cheia'
        x0, x1 = x / PPU - mg - off[0], (x + w) / PPU - mg - off[0]
        v1, v0 = H - (y / PPU - mg) - off[1], H - ((y + h) / PPU - mg) - off[1]
        unexpl.append((round(x0, 1), round(x1, 1), round(v0, 1), round(v1, 1), kind))
    vism = cv2.dilate(_mask(d.shape, vis, off, H, 2, mg), np.ones((7, 7), np.uint8))
    wrong = []
    for kind, L in (('VIS', vis), ('HID', hid)):
        for pl in L:
            for p, q in zip(pl, pl[1:]):
                if np.hypot(q[0] - p[0], q[1] - p[1]) < 0.35: continue
                a, b = _seg_px(p, q, off, H, mg)
                pr = _profile(d, thr, a, b)
                if pr is None: continue
                fill, gaps = pr
                if kind == 'VIS' and tang:
                    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                    if sum(min(abs(t[0] - mid[0]), 9) < 0.05 and abs(t[1] - mid[1]) < 0.05 for t in tang) or \
                       _on_tangent(p, q, tang): continue     # aresta tangente: a norma não a desenha
                if kind == 'VIS' and (fill < 0.85 or gaps >= 2):
                    wrong.append((kind, _fmt(p, q), 'ausente' if fill < 0.25 else 'tracejada no enunciado'))
                if kind == 'HID':
                    cov = _profile(vism * 255, 1, a, b, shift=0)
                    if cov and cov[0] > 0.5: continue        # coincide com linha visível
                    if fill < 0.2: wrong.append((kind, _fmt(p, q), 'ausente'))
                    elif fill > 0.96 and gaps == 0: wrong.append((kind, _fmt(p, q), 'cheia no enunciado'))
    return {'view': name, 'off': off, 'score': sc, 'unexplained': unexpl, 'wrong': wrong}

def _on_tangent(p, q, tang, tol=0.06):
    a, b = np.array(p), np.array(q); ab = b - a; L = np.linalg.norm(ab)
    if L < 1e-9 or not len(tang): return False
    T = np.array(tang); w = T - a; t = w @ ab / L ** 2
    d = np.abs(ab[0] * w[:, 1] - ab[1] * w[:, 0]) / L
    on = (t > -0.02) & (t < 1.02) & (d < tol)
    return on.sum() >= 3 and (t[on].max() - t[on].min()) > 0.8

def explain(model, front_img, top_img, quiet=False):
    from .core import load_model, tangent_edges
    mv = model_views(model)
    try:
        _, m = load_model(model); te = tangent_edges(m)
        tF = [(x, z) for x, y, z in te]; tT = [(x, y) for x, y, z in te]
    except Exception:
        tF = tT = ()
    out = [explain_view(front_img, *mv['F'], 'alçado', tF), explain_view(top_img, *mv['T'], 'planta', tT)]
    if not quiet:
        for r in out:
            print(f"[{r['view']}] desvio={r['off']}  tinta sem aresta: {len(r['unexplained'])}  aresta com tipo errado: {len(r['wrong'])}")
            for u in r['unexplained'][:15]:
                print(f"  tinta {u[4]}: x {u[0]}..{u[1]}  v {u[2]}..{u[3]}")
            for w in r['wrong'][:15]:
                print(f"  {w[0]} {w[1]}: {w[2]}")
    return out
