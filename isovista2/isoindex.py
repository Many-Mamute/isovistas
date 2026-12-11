"""N7: impressão digital de isométricos. Reconhece uma peça já resolvida a partir de um desenho
isométrico (foto ou screenshot), comparando com as 4 vistas isométricas de cada peça do índice
por distância de chanfro (independente da escala e da posição)."""
import os, json, numpy as np, cv2
from .core import load_model, hlr_sem_tangentes

VIEWS = ('fr', 'fl', 'br', 'bl')
N = 256

def _norm(P):
    P = np.asarray(P, float); lo = P.min(0); s = max(np.ptp(P, 0).max(), 1e-9)
    Q = (P - lo) / s; Q[:, 0] += (1 - np.ptp(Q[:, 0])) / 2; Q[:, 1] += (1 - np.ptp(Q[:, 1])) / 2
    return Q

def model_points(model, view, k=2500):
    from isovista.iso import ISO_DIRS
    from isovista.geom import basis
    vd, r, u = basis(ISO_DIRS[view], (0, 0, 1))
    vis, _ = hlr_sem_tangentes(model)(model.solid, vd, u)
    pts = []
    for pl in vis:
        P = np.array(pl, float)
        for a, b in zip(P, P[1:]):
            n = max(1, int(np.linalg.norm(b - a) / 0.5)); pts += [a + (b - a) * t for t in np.linspace(0, 1, n + 1)]
    P = np.array(pts); P[:, 1] *= -1                       # y da imagem para baixo
    P = _norm(P)
    idx = np.linspace(0, len(P) - 1, min(k, len(P))).astype(int)
    return P[idx].round(4).tolist()

def image_points(img, k=600):
    im = cv2.imread(img, 0) if isinstance(img, str) else img
    s = 1200 / max(im.shape); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    bg = cv2.medianBlur(im, 31).astype(int)
    b = (((bg - im) > 60) & (im < 140)).astype(np.uint8) * 255   # tinta escura; o reticulado é claro
    # fica a maior componente ligada (o desenho); fora: moldura da folha, texto, restos do reticulado
    n, lab, st, _ = cv2.connectedComponentsWithStats(b, 8)
    if n < 2: return []
    H0, W0 = im.shape; area = st[:, cv2.CC_STAT_AREA].copy(); area[0] = 0
    frame = (st[:, 2] > 0.85 * W0) | (st[:, 3] > 0.85 * H0); area[frame] = 0
    big = int(np.argmax(area)); keep = np.zeros(n, bool); keep[big] = True
    x, y, w, h = st[big, :4]
    for i in range(1, n):          # componentes dentro da caixa do desenho e não minúsculas (furos, arcos)
        X, Y, W, H, A = st[i]
        if i != big and not frame[i] and A > 0.02 * st[big, 4] and X >= x - 5 and Y >= y - 5 and X + W <= x + w + 5 and Y + H <= y + h + 5: keep[i] = True
    m = keep[lab]
    m = cv2.ximgproc.thinning(m.astype(np.uint8) * 255) > 0 if hasattr(cv2, 'ximgproc') else m
    ys, xs = m.nonzero(); P = _norm(np.c_[xs, ys])
    idx = np.linspace(0, len(P) - 1, min(4 * k, len(P))).astype(int)
    return P[idx]

def _dt(P):
    c = np.full((N, N), 255, np.uint8)
    q = np.clip((np.asarray(P) * (N - 1)).round().astype(int), 0, N - 1); c[q[:, 1], q[:, 0]] = 0
    return cv2.distanceTransform(c, cv2.DIST_L2, 3), q

def chamfer(A, B, t=2.5):
    """(distância média, fração de A sem B perto, fração de B sem A perto)"""
    da, qa = _dt(A); db, qb = _dt(B)
    ab = db[qa[:, 1], qa[:, 0]]; ba = da[qb[:, 1], qb[:, 0]]
    return float((ab.mean() + ba.mean()) / 2 / N), float((ab > t).mean()), float((ba > t).mean())

def _rot(P, a):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); Q = (np.asarray(P) - 0.5) @ np.array([[c, -s], [s, c]])
    return _norm(Q)

def match(Q, P):
    """procura a rotação (±10°) da foto que melhor encaixa; devolve (dist, sem_par_modelo, sem_par_foto, ângulo)"""
    best = min((chamfer(_rot(Q, a), P)[0], a) for a in range(-10, 11, 2))
    a0 = best[1]; best = min((chamfer(_rot(Q, a), P)[0], a) for a in np.arange(a0 - 1.5, a0 + 1.6, 0.5))
    Q2 = _icp(_rot(Q, best[1]), np.asarray(P))           # afina com uma afim (foto inclinada)
    d, fq, fp = chamfer(Q2, P)
    return d, fp, fq, best[1]

def _icp(Q, P, it=12):
    from scipy.spatial import cKDTree
    T = cKDTree(P); Qh = np.c_[Q, np.ones(len(Q))]; X = Q.copy()
    for _ in range(it):
        dd, j = T.query(X); ok = dd < np.percentile(dd, 90)        # ignora os 10% mais longe (variantes)
        A, *_ = np.linalg.lstsq(Qh[ok], P[j[ok]], rcond=None); X = Qh @ A
    return np.clip(X, 0, 1)

def add_iso(entry_dir):
    h = os.path.join(entry_dir, 'hash.json'); r = json.load(open(h))
    _, m = load_model(os.path.join(entry_dir, 'peca.json'))
    r['iso'] = {v: model_points(m, v) for v in VIEWS}; json.dump(r, open(h, 'w'))

def find_iso(img, db=None, top=3):
    from .index import DB
    db = db or DB; Q = image_points(img); res = []
    for e in sorted(os.listdir(db)):
        h = os.path.join(db, e, 'hash.json')
        if not os.path.exists(h): continue
        r = json.load(open(h))
        if 'iso' not in r: add_iso(os.path.join(db, e)); r = json.load(open(h))
        d, v = min((chamfer(Q, P)[0], v) for v, P in r['iso'].items())     # triagem rápida
        res.append((d, e, v, r['iso']))
    res.sort(key=lambda x: x[0]); out = []
    for d0, e, v0, iso in res[:top]:
        d, fm, ff, a, v = min(match(Q, P) + (v,) for v, P in iso.items())
        tag = 'PROVÁVEL' if d < 0.006 else ('talvez' if d < 0.012 else 'não')
        if tag == 'PROVÁVEL':      # 2.ª verificação: há linhas de um lado sem par do outro?
            if max(fm, ff) > 0.03: tag = f'talvez (variante? {fm:.0%} do modelo e {ff:.0%} da foto sem par)'
            else: tag += f' (confirmado: {fm:.0%}/{ff:.0%} sem par; só o que esta vista mostra)'
        print(f"{e}: distância {d:.4f} vista {v} rodada {a:+.1f}° ({tag})"); out.append((round(d, 4), e, v, tag))
    return out


def isoexplain(model_or_path, img, view=None, t=3.0):
    """modo isométrico: compara o modelo com o desenho isométrico dado. Lista arestas 3D visíveis
    sem tinta e manchas de tinta sem aresta (em % da largura/altura do desenho)."""
    from isovista.iso import ISO_DIRS
    from isovista.geom import basis
    from .core import edge_classes
    m = load_model(model_or_path)[1] if isinstance(model_or_path, str) else model_or_path
    Q = image_points(img)
    views = [view] if view else list(VIEWS)
    best = min((match(Q, model_points(m, v)) + (v,)) for v in views)
    d, fm, ff, a, v = best
    P = np.array(model_points(m, v)); Q2 = _icp(_rot(Q, a), P)
    # normalização usada em model_points, para projetar arestas 3D no mesmo referencial
    vd, r, u = basis(ISO_DIRS[v], (0, 0, 1)); R, U = np.array(tuple(r)), np.array(tuple(u))
    vis, _ = hlr_sem_tangentes(m)(m.solid, vd, u)
    V = np.array([q for pl in vis for q in pl]); V[:, 1] *= -1; lo = V.min(0); s = np.ptp(V, 0).max()
    off = np.array([(1 - np.ptp(V[:, 0]) / s) / 2, (1 - np.ptp(V[:, 1]) / s) / 2])
    def nrm(X): X = np.asarray(X, float).copy(); X[:, 1] *= -1; return (X - lo) / s + off
    dq, _ = _dt(Q2); dp, _ = _dt(P); uu = m.spec.get('u', 10)
    print(f"vista {v}: distância {d:.4f}; {fm:.0%} do modelo e {ff:.0%} do desenho sem par")
    for pts in edge_classes(m)[1]:
        X = np.array(pts); Y = nrm(np.c_[X @ R, X @ U]); q = np.clip((Y * (N - 1)).round().astype(int), 0, N - 1)
        onvis = dp[q[:, 1], q[:, 0]] < 1.5; miss = (dq[q[:, 1], q[:, 0]] > t) & onvis
        if onvis.mean() > 0.5 and miss.mean() > 0.5:
            a_, b_ = (tuple(float(round(c / uu, 2)) for c in X[i]) for i in (0, -1))
            print(f"  aresta do modelo sem tinta: {a_} -> {b_}")
    _, qq = _dt(Q2); far = dp[qq[:, 1], qq[:, 0]] > t
    if far.any():
        mk = np.zeros((N, N), np.uint8); mk[qq[far, 1], qq[far, 0]] = 255
        mk = cv2.dilate(mk, np.ones((5, 5), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(mk)
        for i in range(1, n):
            if st[i, 4] > 40:
                x, y, w, h = st[i, :4]
                print(f"  tinta sem aresta do modelo: zona x {x/N:.0%}-{(x+w)/N:.0%}, y {y/N:.0%}-{(y+h)/N:.0%} do desenho")
    return best
