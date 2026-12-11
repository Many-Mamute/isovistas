"""lines: inventário automático das linhas de uma vista retificada.
Varre famílias de retas que passam pelos nós de meia unidade (horizontais, verticais e inclinações
racionais) e classifica cada troço pelo ritmo da tinta: cheia, tracejada ou eixo. Depois procura arcos
na tinta que sobra. Resultado em unidades do reticulado, pronto para o modelo ou para o solver."""
import numpy as np, cv2
from .core import ink, PPU, MARG

DIRS = [(1, 0), (0, 1), (1, 1), (1, -1), (1, 2), (2, 1), (1, -2), (2, -1), (1, 4), (4, 1), (1, -4), (4, -1), (1, 3), (3, 1), (1, -3), (3, -1)]

def _binary(img):
    d, thr = ink(img)
    b = (d > thr).astype(np.uint8)
    H = round(b.shape[0] / PPU - 2 * MARG); W = round(b.shape[1] / PPU - 2 * MARG)
    return b, W, H

def _classify(runs, L):
    n = len(runs); lens = [e - s for s, e in runs]; fill = sum(lens) / L
    if n == 1 or fill > 0.93: return 'cheia'
    short = sum(l <= 0.15 and l < 0.35 * max(lens) for l in lens)
    return 'eixo' if short >= 2 and short >= n // 3 else 'tracejada'

def _snap(v, q=0.25): return round(v / q) * q

def _is_eixo(ch):
    L_ = [b_ - a_ for a_, b_ in ch]
    if len(ch) < 4 or max(L_) < 0.3: return False
    sh = [l <= 0.15 and l < 0.35 * max(L_) for l in L_]
    alt = sum(x != y for x, y in zip(sh, sh[1:]))           # traço-ponto alterna curto/longo
    return sum(sh) >= 2 and sum(sh) >= len(ch) // 3 and alt >= 0.6 * (len(ch) - 1)

def _split(runs, gap, long=0.6, cheia=2.0):
    """divide uma reta em troços homogéneos. Traço > 2 = cheia (corta a cadeia); traço-ponto
    alternado = eixo (decidido pela cadeia, aceita traços longos); traço ≥ long ou isolado ≥ 0,3 = cheia;
    ≥ 2 traços curtos seguidos (falhas ≤ gap) = tracejada ou eixo"""
    out, i, n = [], 0, len(runs)
    while i < n:
        j = i
        while j + 1 < n and runs[j + 1][0] - runs[j][1] <= gap: j += 1
        chain = runs[i:j + 1]; i = j + 1
        subs, cur = [], []
        for r in chain:
            if r[1] - r[0] > cheia:
                if cur: subs.append(cur)
                subs.append([r]); cur = []
            else: cur.append(r)
        if cur: subs.append(cur)
        for ch in subs:
            s, e = ch[0]
            if _is_eixo(ch): out.append(('eixo', ch[0][0], ch[-1][1])); continue
            if len(ch) == 1:
                if e - s >= 0.3: out.append(('cheia', s, e))
                continue
            k = 0
            while k < len(ch):
                if ch[k][1] - ch[k][0] >= long:
                    out.append(('cheia', ch[k][0], ch[k][1])); k += 1; continue
                m = k
                while m + 1 < len(ch) and ch[m + 1][1] - ch[m + 1][0] < long: m += 1
                grp = ch[k:m + 1]
                if len(grp) >= 2: out.append((_classify(grp, grp[-1][1] - grp[0][0]), grp[0][0], grp[-1][1]))
                elif grp[0][1] - grp[0][0] >= 0.3: out.append(('cheia', grp[0][0], grp[0][1]))
                k = m + 1
    return out

def _radial_ok(b, H, cx, cy, r, t0, t1, tol=0.03):
    """verificação de curvatura: em cada ângulo, o centro da tinta tem de estar no raio r
    (uma poligonal ou uma reta tangente afasta-se do raio de forma sistemática)"""
    offs = []
    for t in np.linspace(t0, t1, 24):
        best = []
        for dr in np.linspace(-0.12, 0.12, 25):
            R = r + dr; x = int((cx + R * np.cos(t) + MARG) * PPU); y = int((H - cy - R * np.sin(t) + MARG) * PPU)
            if 0 <= y < b.shape[0] and 0 <= x < b.shape[1] and b[y, x]: best.append(dr)
        if best: offs.append(np.mean(best))
    if len(offs) < 16: return False
    offs = np.array(offs)
    return abs(offs.mean()) < tol and offs.std() < tol

def arcs(b, W, H, gap=0.16):
    """procura arcos com centro nos nós de meia unidade e raio múltiplo de 0,5"""
    bd = cv2.dilate(b, np.ones((5, 5), np.uint8)); out = []
    ang = np.radians(np.arange(0, 360, 1.0))
    for r in np.arange(0.5, 4.01, 0.5):
        for i in range(-2 * 4, 2 * W + 9):
            for j in range(-2 * 4, 2 * H + 9):
                cx, cy = i * 0.5, j * 0.5
                X, Y = cx + r * np.cos(ang), cy + r * np.sin(ang)
                px = ((X + MARG) * PPU).astype(int); py = ((H - Y + MARG) * PPU).astype(int)
                ok = (px >= 0) & (py >= 0) & (px < b.shape[1]) & (py < b.shape[0])
                on = np.zeros(len(ang), bool); on[ok] = bd[py[ok], px[ok]] > 0
                if on.sum() < 40: continue
                # troços angulares (circular)
                k = np.argmin(on) if not on.all() else 0
                ro = np.roll(on, -k); edges = np.diff(np.r_[0, ro.astype(int), 0])
                st, en = np.where(edges == 1)[0], np.where(edges == -1)[0]
                runs = [((a + k) * r * np.pi / 180, (e - 1 + k) * r * np.pi / 180) for a, e in zip(st, en)]
                for kind, s0, s1 in _split(runs, gap):
                    span = (s1 - s0) / r
                    # curvatura mensurável: flecha ≥ 0,15 u (exclui retas tangentes a círculos pequenos)
                    if span < np.radians(45) or r * (1 - np.cos(min(span, np.pi) / 2)) < 0.15: continue
                    t0, t1 = s0 / r, s1 / r
                    while t1 - t0 > np.radians(45) and not _radial_ok(b, H, cx, cy, r, t0, t1):
                        t0 += np.radians(5); t1 -= np.radians(5)   # retira as pontas tangentes (retas)
                    if t1 - t0 <= np.radians(45) or r * (1 - np.cos(min(t1 - t0, np.pi) / 2)) < 0.15: continue
                    s0, s1 = t0 * r, t1 * r
                    out.append((kind, (cx, cy), float(r), round(np.degrees(s0 / r)) % 360, round(np.degrees(s1 / r)) % 360))
    # um arco só: fica o de maior abertura entre arcos concêntricos/coincidentes
    out.sort(key=lambda a: -a[2] * ((a[4] - a[3]) % 360)); keep = []
    cov = np.zeros(b.shape, np.uint8)
    for a in out:
        kind, (cx, cy), r, a0, a1 = a
        t = np.radians(np.arange(a0, a0 + ((a1 - a0) % 360) + 1, 1.0))
        pts = np.stack([(cx + r * np.cos(t) + MARG) * PPU, (H - cy - r * np.sin(t) + MARG) * PPU], 1).astype(np.int32)
        ok = (pts[:, 0] >= 0) & (pts[:, 1] >= 0) & (pts[:, 0] < b.shape[1]) & (pts[:, 1] < b.shape[0])
        if cov[pts[ok, 1], pts[ok, 0]].mean() > 0.4: continue
        keep.append(a); cv2.polylines(cov, [pts], False, 1, 13)
    return keep

def scan(img, gap=0.16, minlen=0.3):
    b, W, H = _binary(img)
    bd = cv2.dilate(b, np.ones((7, 7), np.uint8))
    lo, hi = np.array([-0.3, -0.3]), np.array([W + 0.3, H + 0.3])
    step = 2.0 / PPU; segs = []
    for a, c_ in DIRS:
        u = np.array([a, c_], float); u /= np.linalg.norm(u); n = np.array([-u[1], u[0]])
        cs = sorted({round(float(n @ np.array([i * 0.5, j * 0.5])), 6) for i in range(2 * W + 1) for j in range(2 * H + 1)})
        for c in cs:
            p0 = n * c                              # ponto da reta mais perto da origem
            # interseção com a caixa
            ts = []
            for k in range(2):
                if abs(u[k]) > 1e-9:
                    ts += [(lo[k] - p0[k]) / u[k], (hi[k] - p0[k]) / u[k]]
            ts = sorted(ts); 
            tmin, tmax = None, None
            cand = [t for t in ts if np.all(p0 + u * t >= lo - 1e-6) and np.all(p0 + u * t <= hi + 1e-6)]
            if len(cand) < 2: continue
            tmin, tmax = min(cand), max(cand)
            t = np.arange(tmin, tmax, step); P = p0[None] + u[None] * t[:, None]
            on = np.zeros(len(t), bool)
            for o in range(-4, 5):                 # só na perpendicular: as falhas do tracejado mantêm-se
                Q = P + n[None] * (o / PPU)
                px = np.clip(((Q[:, 0] + MARG) * PPU).astype(int), 0, b.shape[1] - 1)
                py = np.clip(((H - Q[:, 1] + MARG) * PPU).astype(int), 0, b.shape[0] - 1)
                on |= b[py, px] > 0
            if on.sum() * step < minlen: continue
            # troços com tinta
            edges = np.diff(np.r_[0, on.astype(int), 0]); st = np.where(edges == 1)[0]; en = np.where(edges == -1)[0]
            runs = [(t[s], t[e - 1]) for s, e in zip(st, en)]
            axis = a * c_ == 0 or abs(a) == abs(c_)
            for kind, s0, s1 in _split(runs, gap):
                L = s1 - s0
                if L < (minlen if axis else 0.9): continue
                P0, P1 = p0 + u * s0, p0 + u * s1
                segs.append((kind, (_snap(P0[0]), _snap(P0[1])), (_snap(P1[0]), _snap(P1[1]))))
    segs = _dedupe(segs, b.shape, H)
    # arcos só na tinta que as retas não explicam; depois retiram-se as retas que eram pedaços de arco
    P = lambda p: (int((p[0] + MARG) * PPU), int((H - p[1] + MARG) * PPU))
    lm = np.zeros_like(b)
    for k, p, q in segs:
        dx, dy = abs(q[0] - p[0]), abs(q[1] - p[1])
        if np.hypot(dx, dy) >= 1.0 and (dx < 1e-6 or dy < 1e-6 or abs(dx - dy) < 1e-6):   # só famílias principais
            cv2.line(lm, P(p), P(q), 1, 11)
    A = arcs(b * (1 - lm), W, H)
    am = np.zeros_like(b)
    for kind, (cx, cy), r, a0, a1 in A:
        t = np.radians(np.arange(a0, a0 + ((a1 - a0) % 360) + 1, 1.0))
        pts = np.stack([(cx + r * np.cos(t) + MARG) * PPU, (H - cy - r * np.sin(t) + MARG) * PPU], 1).astype(np.int32)
        cv2.polylines(am, [pts], False, 1, 13)
    keep = []
    for k, p, q in segs:
        a, c = np.array(P(p), float), np.array(P(q), float); n = max(2, int(np.linalg.norm(c - a) / 3))
        pts = (a[None] + (c - a)[None] * np.linspace(0, 1, n)[:, None]).astype(int)
        pts[:, 0] = np.clip(pts[:, 0], 0, b.shape[1] - 1); pts[:, 1] = np.clip(pts[:, 1], 0, b.shape[0] - 1)
        if am[pts[:, 1], pts[:, 0]].mean() < 0.5: keep.append((k, p, q))
    return keep, A, (W, H)

def _dedupe(segs, shape, H):
    """a mesma tinta só explica uma linha: aceita os troços do mais comprido para o mais curto e
    rejeita os que estão sobretudo sobre tinta já explicada"""
    cov = np.zeros(shape, np.uint8); out = []
    P = lambda p: (int((p[0] + MARG) * PPU), int((H - p[1] + MARG) * PPU))
    for s in sorted(segs, key=lambda s: -np.hypot(s[2][0] - s[1][0], s[2][1] - s[1][1])):
        if s[1] == s[2]: continue
        a, b = np.array(P(s[1]), float), np.array(P(s[2]), float); n = max(2, int(np.linalg.norm(b - a) / 3))
        pts = (a[None] + (b - a)[None] * np.linspace(0, 1, n)[:, None]).astype(int)
        pts[:, 0] = np.clip(pts[:, 0], 0, shape[1] - 1); pts[:, 1] = np.clip(pts[:, 1], 0, shape[0] - 1)
        if cov[pts[:, 1], pts[:, 0]].mean() > 0.4: continue
        out.append(s); cv2.line(cov, P(s[1]), P(s[2]), 1, 13)
    return out

def _inside(s, o, tol=0.13):
    (_, a, b), (_, c, d) = s, o
    cd = np.array(d) - np.array(c); L = np.linalg.norm(cd)
    if L == 0: return False
    for p in (a, b):
        w = np.array(p) - np.array(c); t = w @ cd / L ** 2
        if t < -0.02 or t > 1.02 or abs(cd[0] * w[1] - cd[1] * w[0]) / L > tol: return False
    return True

def fmt(segs):
    o = []
    for k, a, b in segs:
        o.append(f"{k:9s} ({a[0]:g},{a[1]:g})-({b[0]:g},{b[1]:g})")
    return o

def lines(img, quiet=False):
    segs, A, (W, H) = scan(img)
    if not quiet:
        print(f"{img}: {W}x{H} unidades, {len(segs)} retas, {len(A)} arcos")
        print("\n".join(fmt(sorted(segs))))
        for k, c, r, a0, a1 in A: print(f"{k:9s} arco centro ({c[0]:g},{c[1]:g}) r={r:g} de {a0}° a {a1}°")
    return segs, A
