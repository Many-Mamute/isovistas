"""sheet: deteta os tiques do reticulado de uma folha FEUP (alçado em cima, planta em baixo)
e retifica cada vista para 120 px/unidade com 0,5 unidades de margem. Sem coordenadas à mão."""
import numpy as np, cv2
from .core import PPU, MARG

def _inter(p1, p2, p3, p4):
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p1, p2, p3, p4
    d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    a, b = x1 * y2 - y1 * x2, x3 * y4 - y3 * x4
    return ((a * (x3 - x4) - (x1 - x2) * b) / d, (a * (y3 - y4) - (y1 - y2) * b) / d)

def _terms(x, y):
    return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y, x * x * y, x * y * y, x ** 3, y ** 3], -1)

def rectify_poly(im, top, bot, left, right, out=None, use=None):
    """papel curvo (folha dobrada, foto de perto): mapeamento cúbico em vez de homografia"""
    W, H = len(top) - 1, len(left) - 1
    sp, dp = [], []
    for i in range(W + 1):
        for j in range(H + 1):
            if use and not use(i, j): continue
            sp.append(_inter(top[i], bot[i], left[j], right[j])); dp.append(((i + MARG) * PPU, (j + MARG) * PPU))
    sp, dp = np.float64(sp), np.float64(dp); s0 = PPU * (W + H)
    A = _terms(dp[:, 0] / s0, dp[:, 1] / s0)
    cx = np.linalg.lstsq(A, sp[:, 0], rcond=None)[0]; cy = np.linalg.lstsq(A, sp[:, 1], rcond=None)[0]
    w, h = int((W + 2 * MARG) * PPU), int((H + 2 * MARG) * PPU)
    if out is None: return cx, cy, s0
    X, Y = np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64))
    T = _terms(X / s0, Y / s0)
    mx, my = (T @ cx).astype(np.float32), (T @ cy).astype(np.float32)
    r = cv2.remap(im, mx, my, cv2.INTER_CUBIC, borderValue=(255, 255, 255)); cv2.imwrite(out, r)
    res = np.hypot(A @ cx - sp[:, 0], A @ cy - sp[:, 1])
    return r, float(np.sqrt((res ** 2).mean())), (W, H)

def crossval_poly(im, top, bot, left, right):
    cx, cy, s0 = rectify_poly(im, top, bot, left, right, use=lambda i, j: (i + j) % 2 == 0)
    W, H = len(top) - 1, len(left) - 1; err = []
    for i in range(W + 1):
        for j in range(H + 1):
            if (i + j) % 2 == 0: continue
            p = np.array(_inter(top[i], bot[i], left[j], right[j])); d = np.array([(i + MARG) * PPU, (j + MARG) * PPU])
            t = _terms(np.array([d[0] / s0]), np.array([d[1] / s0]))[0]
            err.append(np.hypot(t @ cx - p[0], t @ cy - p[1]))     # erro em px da foto
    return float(np.max(err))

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

def crossval(im, top, bot, left, right):
    """verificação independente nº 1: ajusta com metade dos tiques (pares) e mede o erro com que
    prevê a outra metade (ímpares). Erro em px na imagem retificada."""
    ev = lambda L: [p for i, p in enumerate(L) if i % 2 == 0]
    W, H = len(top) - 1, len(left) - 1
    sp, dp = [], []
    for i in range(0, W + 1, 2):
        for j in range(0, H + 1, 2):
            sp.append(_inter(top[i], bot[i], left[j], right[j])); dp.append(((i + MARG) * PPU, (j + MARG) * PPU))
    Hm, _ = cv2.findHomography(np.float32(sp), np.float32(dp), 0)
    err = []
    for i in range(1, W + 1, 2):
        for j in range(1, H + 1, 2):
            p = np.float32([_inter(top[i], bot[i], left[j], right[j])])[:, None]
            q = cv2.perspectiveTransform(p, Hm)[0, 0]
            err.append(np.hypot(q[0] - (i + MARG) * PPU, q[1] - (j + MARG) * PPU))
    return float(np.max(err)) if err else 0.0

def grid_offset(img):
    """verificação independente nº 2 (não usa os tiques): as linhas horizontais e verticais do
    desenho têm de cair em múltiplos de meia unidade. Devolve o desvio mediano e máximo em px."""
    from .core import ink
    d, thr = ink(img); b = (d > thr).astype(np.uint8)
    offs = []
    for prof in (b.sum(0), b.sum(1)):
        prof = prof.astype(float); m = prof.max()
        for i in range(2, len(prof) - 2):
            if prof[i] > 0.25 * m and prof[i] == prof[i - 2:i + 3].max():
                c = (prof[i - 2:i + 3] * np.arange(i - 2, i + 3)).sum() / prof[i - 2:i + 3].sum()
                u = c / PPU - MARG; offs.append(abs(u * 2 - round(u * 2)) / 2 * PPU)
    return (float(np.median(offs)), float(np.max(offs))) if offs else (0.0, 0.0)

def sheet(src, up='up.png', lo='lo.png', quiet=False):
    im = cv2.imread(src)
    if im is None: raise SystemExit(f"imagem não encontrada: {src}")
    t = find_ticks(im)
    msgs = []
    for (a, b, l, r, out, nm) in ((t['T'], t['M'], t['L1'], t['R1'], up, 'alçado'), (t['M'], t['B'], t['L2'], t['R2'], lo, 'planta')):
        if len(l) != len(r): raise SystemExit(f"{nm}: tiques esquerda/direita diferentes ({len(l)} vs {len(r)})")
        _, rms, (W, H) = rectify(im, a, b, l, r, out)
        cv = crossval(im, a, b, l, r); med, mx = grid_offset(out); modo = 'homografia'
        if cv >= 6:                                   # papel não plano: tenta o mapeamento cúbico
            _, rms2, _ = rectify_poly(im, a, b, l, r, out + '.poly.png')
            med2, mx2 = grid_offset(out + '.poly.png')
            if med2 < med or mx2 < mx:
                import os; os.replace(out + '.poly.png', out); rms, med, mx, modo = rms2, med2, mx2, 'cúbico (papel curvo)'
                cv = crossval_poly(im, a, b, l, r) * PPU / max(1, np.hypot(*np.subtract(b[0], a[0])) / max(1, len(l) - 1))
            else:
                import os; os.remove(out + '.poly.png')
        ok = cv < 6 and med < 4
        msgs.append(f"{nm}: {W}x{H} unidades, {modo}, erro {rms:.2f} px; verificação independente: tiques ímpares previstos a ≤{cv:.1f} px, "
                    f"linhas do desenho a {med:.1f} px (máx {mx:.1f}) da grelha -> {'OK' if ok else 'DUVIDOSO: confirmar'} -> {out}")
    if not quiet: print("\n".join(msgs))
    return t
