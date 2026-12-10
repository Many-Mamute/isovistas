"""sheet: deteta os tiques do reticulado de uma folha FEUP (alçado em cima, planta em baixo)
e retifica cada vista para 120 px/unidade com 0,5 unidades de margem. Sem coordenadas à mão."""
import numpy as np, cv2
from .core import PPU, MARG

def _inter(p1, p2, p3, p4):
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p1, p2, p3, p4
    d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    a, b = x1 * y2 - y1 * x2, x3 * y4 - y3 * x4
    return ((a * (x3 - x4) - (x1 - x2) * b) / d, (a * (y3 - y4) - (y1 - y2) * b) / d)

def rectify(im, top, bot, left, right, out=None):
    W, H = len(top) - 1, len(left) - 1
    sp, dp = [], []
    for i in range(W + 1):
        for j in range(H + 1):
            sp.append(_inter(top[i], bot[i], left[j], right[j])); dp.append(((i + MARG) * PPU, (j + MARG) * PPU))
    sp, dp = np.float32(sp), np.float32(dp)
    Hm, _ = cv2.findHomography(sp, dp, 0)
    w, h = int((W + 2 * MARG) * PPU), int((H + 2 * MARG) * PPU)
    r = cv2.warpPerspective(im, Hm, (w, h), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))
    rms = float(np.sqrt(((cv2.perspectiveTransform(sp[:, None], Hm)[:, 0] - dp) ** 2).sum(1).mean()))
    if out: cv2.imwrite(out, r)
    return r, rms, (W, H)

def _regular(pts, key):
    """maior sequência de pontos com espaçamento regular (ao longo de key: 0=x, 1=y)"""
    pts = sorted(pts, key=lambda p: p[key])
    if len(pts) < 4: return []
    d = np.diff([p[key] for p in pts]); med = np.median(d)
    best, cur = [], [pts[0]]
    for i, di in enumerate(d):
        if abs(di - med) < 0.22 * med: cur.append(pts[i + 1])
        else:
            best = max(best, cur, key=len); cur = [pts[i + 1]]
    return max(best, cur, key=len)

def _groups(pts, key, tol):
    """agrupa pontos com a mesma coordenada (key) a menos de tol"""
    pts = sorted(pts, key=lambda p: p[key]); out = []
    for p in pts:
        if out and abs(p[key] - np.mean([q[key] for q in out[-1]])) < tol: out[-1].append(p)
        else: out.append([p])
    return out

def find_ticks(im):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY) if im.ndim == 3 else im
    S = max(g.shape)
    bg = cv2.medianBlur(g, 41)
    b = ((bg.astype(int) - g) > 45).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(b)
    lo, hi = 0.006 * S, 0.035 * S
    V, Hh = [], []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if lo <= h <= hi and w <= max(3, h / 3.5) and a >= 0.4 * h: V.append(tuple(cen[i]))
        if lo <= w <= hi and h <= max(3, w / 3.5) and a >= 0.4 * w: Hh.append(tuple(cen[i]))
    tol = 0.012 * S
    rows = [r for r in (_regular(gp, 0) for gp in _groups(V, 1, tol)) if len(r) >= 5]
    # as 3 filas com o mesmo número de tiques, ordenadas de cima para baixo
    from collections import Counter
    cnt = Counter(len(r) for r in rows)
    k = max((c for c in cnt if cnt[c] >= 3), default=None)
    if k is None: raise SystemExit(f"não encontrei 3 filas de tiques iguais: {sorted(len(r) for r in rows)}")
    rows = sorted([r for r in rows if len(r) == k], key=lambda r: np.mean([p[1] for p in r]))[:3]
    T, M, B = [sorted(r) for r in rows]
    ym = np.mean([p[1] for p in M]); xs = np.mean([p[0] for p in T + M + B])
    def cols(half):
        cs = [c for c in (_regular(gp, 1) for gp in _groups(half, 0, tol)) if len(c) >= 4]
        L = [c for c in cs if np.mean([p[0] for p in c]) < xs]; R = [c for c in cs if np.mean([p[0] for p in c]) > xs]
        pick = lambda cc, f: sorted(max(cc, key=lambda c: (len(c), f(np.mean([p[0] for p in c])))), key=lambda p: p[1]) if cc else []
        return pick(L, lambda x: -x), pick(R, lambda x: x)
    L1, R1 = cols([p for p in Hh if T[0][1] < p[1] < ym])
    L2, R2 = cols([p for p in Hh if ym < p[1] < B[0][1]])
    return dict(T=T, M=M, B=B, L1=L1, R1=R1, L2=L2, R2=R2)

def sheet(src, up='up.png', lo='lo.png', quiet=False):
    im = cv2.imread(src)
    if im is None: raise SystemExit(f"imagem não encontrada: {src}")
    t = find_ticks(im)
    msgs = []
    for (a, b, l, r, out, nm) in ((t['T'], t['M'], t['L1'], t['R1'], up, 'alçado'), (t['M'], t['B'], t['L2'], t['R2'], lo, 'planta')):
        if len(l) != len(r): raise SystemExit(f"{nm}: tiques esquerda/direita diferentes ({len(l)} vs {len(r)})")
        _, rms, (W, H) = rectify(im, a, b, l, r, out)
        msgs.append(f"{nm}: {W}x{H} unidades, erro {rms:.2f} px -> {out}")
    if not quiet: print("\n".join(msgs))
    return t
