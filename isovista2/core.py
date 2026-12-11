import json, numpy as np, cv2
PPU = 120          # px por unidade nas vistas retificadas
MARG = 0.5         # margem (unidades) à volta do reticulado

def ink(path, blur=61, thr=35):
    im = cv2.imread(path, 0)
    if im is None: raise SystemExit(f"imagem não encontrada: {path}")
    p = blur                                     # papel branco à volta: o fundo junto à borda fica certo
    big = cv2.copyMakeBorder(im, p, p, p, p, cv2.BORDER_CONSTANT, value=int(np.median(im)))
    bg = cv2.medianBlur(big, blur)[p:-p, p:-p]
    return np.clip(bg.astype(int) - im, 0, 255).astype(np.uint8), thr

def grid_size(path):
    h, w = cv2.imread(path, 0).shape
    return round(w / PPU - 2 * MARG), round(h / PPU - 2 * MARG)

def to_px(x, v, H, off=(0, 0)):
    return ((x + off[0] + MARG) * PPU, (H - v - off[1] + MARG) * PPU)

def to_u(px, py, H):
    return px / PPU - MARG, H - (py / PPU - MARG)

def load_model(spec_or_path):
    from isovista.spec import load
    s = json.load(open(spec_or_path)) if isinstance(spec_or_path, str) else spec_or_path
    s = dict(s); s['views'] = [{'id': 'F', 'dir': 'front', 'hid': True},
                               {'id': 'T', 'dir': 'top', 'hid': True}]
    return s, load(s)

def model_views(spec_or_path, unit=None):
    """devolve {'F': (vis, hid), 'T': (vis, hid)} em unidades do reticulado"""
    from isovista.views import build_views
    s, m = load_model(spec_or_path)
    u = unit or s.get('u', 10)
    _, V = build_views(m)
    out = {}
    for k in 'FT':
        v = V[k]
        f = lambda L: [[(p[0] / u, p[1] / u) for p in pl] for pl in L]
        out[k] = (f(v.vis), f(v.hid))
    return out

def tangent_edges(model, ang=2.0, step=0.25):
    """arestas tangentes (as duas faces vizinhas com a mesma normal): a norma FEUP não as desenha.
    Devolve amostras 3D em unidades do reticulado."""
    import numpy as np
    from build123d import Vector
    sol = model.solid; u = model.spec.get('u', 10) if isinstance(model.spec, dict) else 10
    out = []
    for e in sol.edges():
        fs = [f for f in sol.faces() if any(e.is_same(x) for x in f.edges())]
        if len(fs) != 2: continue
        p = e.position_at(0.5)
        try:
            n1 = fs[0].normal_at(p); n2 = fs[1].normal_at(p)
        except Exception:
            continue
        if abs(n1.dot(n2)) > np.cos(np.radians(ang)) and n1.dot(n2) > 0:
            n = max(2, int(e.length / u / step))
            out += [tuple(c / u for c in tuple(e.position_at(t))) for t in np.linspace(0, 1, n)]
    return out


def edge_classes(model, ang=2.0, step=0.5):
    """(tangentes, vivas): amostras 3D em mm, uma lista por aresta."""
    import numpy as np
    key = (ang, step)
    if getattr(model, '_ec', {}).get(key) is not None: return model._ec[key]
    sol = model.solid; tg, sh = [], []
    for e in sol.edges():
        if e.length < 1e-6: continue
        fs = [f for f in sol.faces() if any(e.is_same(x) for x in f.edges())]
        pts = [tuple(e.position_at(t)) for t in np.linspace(0, 1, max(2, int(e.length / step)))]
        smooth = False
        if len(fs) == 2:
            p = e.position_at(0.5)
            try:
                d = fs[0].normal_at(p).dot(fs[1].normal_at(p)); smooth = d > np.cos(np.radians(ang))
            except Exception:
                pass
        (tg if smooth else sh).append(pts)
    try:
        if not hasattr(model, '_ec'): model._ec = {}
        model._ec[key] = (tg, sh)
    except Exception:
        pass
    return tg, sh


def hlr_sem_tangentes(model, tol=0.25):
    """hlr igual ao do isovista, sem as arestas tangentes (norma FEUP)."""
    import numpy as np
    from isovista.geom import hlr, basis
    tg, sh = edge_classes(model)
    def proj_all(groups, right, up):
        if not groups: return np.zeros((0, 2))
        P = np.array([q for g in groups for q in g]); return np.c_[P @ np.array(tuple(right)), P @ np.array(tuple(up))]
    def f(shape, vd, up):
        vis, hid = hlr(shape, vd, up)
        if not tg: return vis, hid
        _, right, upv = basis(vd, up)
        T = proj_all(tg, right, upv); S = proj_all(sh, right, upv)
        from scipy.spatial import cKDTree
        KT = cKDTree(T) if len(T) else None; KS = cKDTree(S) if len(S) else None
        def near(pts, K):
            if K is None: return np.zeros(len(pts), bool)
            return K.query(pts)[0] < tol
        def dense(pl, st=0.5):
            P = np.array(pl, float); out = [P[0]]
            for a, b in zip(P, P[1:]):
                k = max(1, int(np.linalg.norm(b - a) / st)); out += [a + (b - a) * t for t in np.linspace(0, 1, k + 1)[1:]]
            return np.array(out)
        def keep(pl):
            P = dense(pl)
            if len(P) > 4: P = P[1:-1]                       # pontas tocam sempre arestas vivas
            return not (near(P, KT).all() and not near(P, KS).all())
        return [pl for pl in vis if keep(pl)], [pl for pl in hid if keep(pl)]
    return f
