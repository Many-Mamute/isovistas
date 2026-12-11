"""solver: reconstrói a peça a partir de duas vistas (alçado + planta, método europeu).

Ideia (Wesley–Markowsky em versão de células):
  * cada linha desenhada no alçado, estendida ao longo de y, e cada linha da planta, estendida ao longo
    de z, é uma superfície onde PODE haver uma face; estas superfícies cortam o espaço em células
    célula = (região do alçado) × (região da planta).
  * a peça é uma união de células. Procura-se a união cujas arestas, com a visibilidade correta
    (cheia/tracejada), reproduzem TODAS as linhas das duas vistas e nenhuma outra.
  * a verificação é feita ponto a ponto ao longo de cada linha: corte perpendicular à linha, deteção
    de cantos do sólido e teste de visibilidade ao longo do raio de vista. Nada é aceite por palpite:
    uma solução só é aceite com 0 discrepâncias, e todas as soluções encontradas são relatadas.
Limite: faces com normal oblíqua às DUAS direções de vista (rampas que sobem em y e em x ao mesmo
tempo) não são representáveis; nesse caso o solver diz quantas linhas ficaram por explicar."""
import numpy as np, random, math
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union, polygonize

R = 8                     # voxels por unidade

def _geoms(segs, arcs, ext=0.04):
    g = []
    for k, a, b in segs:
        if k == 'eixo': continue
        a, b = np.array(a, float), np.array(b, float); u = (b - a) / max(1e-9, np.linalg.norm(b - a))
        g.append(LineString([a - u * ext, b + u * ext]))
    for k, (cx, cy), r, a0, a1 in arcs:
        if k == 'eixo': continue
        t = np.radians(np.linspace(a0 - 3, a0 + ((a1 - a0) % 360) + 3, 60))
        g.append(LineString(np.c_[cx + r * np.cos(t), cy + r * np.sin(t)]))
    return g

def _full(segs, arcs, W, H):
    """cada linha desenhada estendida a toda a caixa (a face pode continuar onde não se vê de frente)"""
    g = [LineString([(0, 0), (W, 0), (W, H), (0, H), (0, 0)])]
    for k, a, b in segs:
        if k == 'eixo': continue
        a, b = np.array(a, float), np.array(b, float); u = (b - a) / max(1e-9, np.linalg.norm(b - a))
        L = 2 * (W + H); g.append(LineString([a - u * L, b + u * L]).intersection(Polygon([(0, 0), (W, 0), (W, H), (0, H)]).buffer(1e-6)))
    for k, (cx, cy), r, a0, a1 in arcs:
        if k == 'eixo': continue
        t = np.radians(np.linspace(0, 360, 145)); g.append(LineString(np.c_[cx + r * np.cos(t), cy + r * np.sin(t)]))
    return g

def regions(segs, arcs, W=None, H=None):
    """células 2D: arranjo das linhas estendidas, só dentro do contorno desenhado"""
    inside = unary_union([p for p in polygonize(unary_union(_geoms(segs, arcs))) if p.area > 0.02])
    if W is None: return list(getattr(inside, 'geoms', [inside]))
    out = []
    for p in polygonize(unary_union([x for x in _full(segs, arcs, W, H) if not x.is_empty])):
        if p.area < 0.005: continue
        if inside.contains(p.representative_point()): out.append(p)
    return out

def _label(polys, nx, ny):
    L = -np.ones((nx, ny), int)
    xs = (np.arange(nx) + 0.5) / R; ys = (np.arange(ny) + 0.5) / R
    from shapely import contains_xy
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    for i, p in enumerate(polys):
        L[contains_xy(p, X, Y)] = i
    return L

class View:
    """linhas desenhadas de uma vista e os pontos de teste"""
    def __init__(self, segs, arcs, W, H):
        self.segs, self.arcs, self.W, self.H = segs, arcs, W, H
        self.polys = regions(segs, arcs, W, H)
        self.lines = [(k, np.array(a, float), np.array(b, float)) for k, a, b in segs if k != 'eixo']
        self.arc_l = [a for a in arcs if a[0] != 'eixo']

    def drawn_type(self, p, u=None, tol=0.09):
        """tipo desenhado no ponto p, contando só linhas paralelas à direção de teste u"""
        best = 0
        for k, a, b in self.lines:
            ab = b - a; L2 = ab @ ab
            if u is not None and abs(ab @ u) / math.sqrt(L2) < 0.94: continue
            t = np.clip((p - a) @ ab / L2, 0, 1); d = np.linalg.norm(a + ab * t - p)
            if d < tol: best = max(best, 2 if k == 'cheia' else 1)
        for k, (cx, cy), r, a0, a1 in self.arc_l:
            v = p - np.array([cx, cy]); d = abs(np.linalg.norm(v) - r)
            ang = math.degrees(math.atan2(v[1], v[0])) % 360
            tang = np.array([-v[1], v[0]]) / max(1e-9, np.linalg.norm(v))
            if u is not None and abs(tang @ u) < 0.94: continue
            if d < tol and (ang - a0) % 360 <= (a1 - a0) % 360 + 2:
                best = max(best, 2 if k == 'cheia' else 1)
        return best

    def vertices(self):
        g = _geoms(self.segs, self.arcs, ext=0.0); pts = []
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                x = g[i].intersection(g[j])
                if x.is_empty: continue
                for q in getattr(x, 'geoms', [x]):
                    if q.geom_type == 'Point': pts.append((q.x, q.y))
        for gg in g: pts += [gg.coords[0], gg.coords[-1]]
        return np.array(pts)

    def tests(self, step=1 / R, skip=0.14):
        """pontos de teste: ao longo das linhas desenhadas e de verticais x = k/4 (onde nada pode
        aparecer que não esteja desenhado); afastados dos vértices"""
        V = self.vertices(); P, N, U = [], [], []
        def near_cross(p, u):
            for k, a, b in self.lines:
                ab = b - a; L2 = ab @ ab
                if abs(ab @ u) / math.sqrt(L2) > 0.94: continue
                t = np.clip((p - a) @ ab / L2, 0, 1)
                if np.linalg.norm(a + ab * t - p) < skip: return True
            return False
        def add(a, b, test=False):
            ab = b - a; L = np.linalg.norm(ab)
            if L < 0.2: return
            u = ab / L; n = np.array([-u[1], u[0]])
            for t in np.arange(step / 2, L, step):
                p = a + u * t
                if len(V) and np.min(np.hypot(*(V - p).T)) < skip: continue
                if test and near_cross(p, u): continue
                P.append(p); N.append(n); U.append(u)
        for k, a, b in self.lines: add(a, b)
        for k, (cx, cy), r, a0, a1 in self.arc_l:
            for t in np.radians(np.arange(a0, a0 + ((a1 - a0) % 360), 360 / (2 * math.pi * r * R))):
                p = np.array([cx + r * math.cos(t), cy + r * math.sin(t)])
                if len(V) and np.min(np.hypot(*(V - p).T)) < skip: continue
                P.append(p); N.append(np.array([math.cos(t), math.sin(t)])); U.append(np.array([-math.sin(t), math.cos(t)]))
        for x in np.arange(0, self.W + 1e-9, 0.25):
            add(np.array([x, 0.0]), np.array([x, float(self.H)]), test=True)
        # linhas desenhadas estendidas a toda a caixa: onde não estão desenhadas, não pode haver aresta
        box = Polygon([(0, 0), (self.W, 0), (self.W, self.H), (0, self.H)])
        for k, a, b in self.lines:
            u = (b - a) / np.linalg.norm(b - a); L = 2 * (self.W + self.H)
            g = LineString([a - u * L, b + u * L]).intersection(box)
            if g.is_empty or g.geom_type != 'LineString': continue
            c = np.array(g.coords); add(c[0], c[-1], test=True)
        P, N, U = np.array(P), np.array(N), np.array(U)
        # retira duplicados (linhas desenhadas sobre as verticais de teste)
        key = {}; keep = []
        for i, p in enumerate(P):
            k = (round(p[0] * 16), round(p[1] * 16), round(math.degrees(math.atan2(N[i][1], N[i][0])) % 180 / 5))
            if k in key: continue
            key[k] = 1; keep.append(i)
        P, N, U = P[keep], N[keep], U[keep]
        D = np.array([self.drawn_type(p, u) for p, u in zip(P, U)])
        return P, N, D

class Solver:
    """avaliação exata por intervalos: para cada ponto de teste, os dois lados da linha
    (±eps) dão perfis de ocupação ao longo do raio, construídos com as regiões exatas da outra
    vista. Há aresta onde uma transição de um lado não tem par igual do outro lado."""
    def __init__(self, F, T, eps=0.02, tol=0.06, step=0.125):
        self.F, self.T, self.eps, self.tol = F, T, eps, tol
        self.pairs = {}; self.views = []
        self._edges = {'F': self._poly_edges(F.polys), 'T': self._poly_edges(T.polys)}
        self._cache = {}
        for v, axis in ((F, 'F'), (T, 'T')):
            P, N, D = v.tests(step=step)
            other = 'T' if axis == 'F' else 'F'
            own = v.polys
            from shapely import contains_xy
            samples = []
            for p, n in zip(P, N):
                sides = []
                for sg in (1, -1, 3, -3):
                    q = p + n * eps * sg
                    rid = -1
                    for i, poly in enumerate(own):
                        if contains_xy(poly, q[0], q[1]): rid = i; break
                    ivs = self._intervals(other, q[0]) if rid >= 0 else []
                    if axis == 'T': ivs = [(-b, -a, r) for a, b, r in ivs][::-1]   # de cima para baixo
                    cells = [(a, b, self._cell(rid, r, axis)) for a, b, r in ivs]
                    sides.append(cells)
                samples.append(sides)
            self.views.append((axis, P, D, samples))
        self.ncell = len(self.pairs)
        self.aff = {}
        for vi, (axis, P, D, smp) in enumerate(self.views):
            for s_, sides in enumerate(smp):
                for c in {c for side in sides for _, _, c in side}:
                    self.aff.setdefault(c, []).append((vi, s_))

    def _cell(self, rid, r, axis):
        key = (rid, r) if axis == 'F' else (r, rid)          # (região alçado, região planta)
        return self.pairs.setdefault(key, len(self.pairs))

    @staticmethod
    def _poly_edges(polys):
        E = []
        for i, p in enumerate(polys):
            for ring in [p.exterior] + list(p.interiors):
                c = np.array(ring.coords)
                for a, b in zip(c[:-1], c[1:]): E.append((a[0], a[1], b[0], b[1], i))
        return np.array(E)

    def _intervals(self, view, x):
        """intervalos ao longo do eixo vertical da vista 'view' na abcissa x: [(v0, v1, região)]"""
        k = (view, round(x, 4))
        if k in self._cache: return self._cache[k]
        E = self._edges[view]
        x0, y0, x1, y1, pid = E.T
        m = ((x0 <= x) & (x1 > x)) | ((x1 <= x) & (x0 > x))
        yc = y0[m] + (x - x0[m]) * (y1[m] - y0[m]) / (x1[m] - x0[m])
        out = []
        for i in np.unique(pid[m]):
            ys = np.sort(yc[pid[m] == i])
            for a, b in zip(ys[0::2], ys[1::2]): out.append((float(a), float(b), int(i)))
        out.sort(); self._cache[k] = out
        return out

    def _profile(self, side, o):
        """intervalos ocupados (fundidos) ao longo do raio"""
        occ = []
        for a, b, c in side:
            if o[c]:
                if occ and a - occ[-1][1] < 1e-6: occ[-1][1] = b
                else: occ.append([a, b])
        return occ

    @staticmethod
    def _trans(prof):
        return [(a, +1) for a, b in prof] + [(b, -1) for a, b in prof]

    def _slope(self, v, d, near, far, sign):
        """inclinação da face que passa na transição (v,d): compara com o perfil mais afastado"""
        c = [w for w, e in far if e == d and abs(w - v) < 0.2]
        if not c: return None
        w = min(c, key=lambda w: abs(w - v))
        return sign * (w - v) / (2 * self.eps)

    def _type(self, sides, o):
        A, B, A3, B3 = (self._profile(s_, o) for s_ in sides)
        tA, tB, tA3, tB3 = (self._trans(p) for p in (A, B, A3, B3))
        corners = []
        for lst, oth, f1, f2, sg in ((tA, tB, tA3, tB3, 1), (tB, tA, tB3, tA3, -1)):
            for v, d in lst:
                m = [w for w, e in oth if abs(v - w) < self.tol and d == e]
                if not m: corners.append(v); continue
                s1 = self._slope(v, d, lst, f1, sg); s2 = self._slope(m[0], d, oth, f2, -sg)
                if s1 is None or s2 is None or abs(s1 - s2) > 0.3: corners.append(v)
        if not corners: return 0
        first = min(corners)
        # interior antes do canto: os dois lados ocupados
        for a, b in A:
            for c, d in B:
                if max(a, c) < min(b, d) - 1e-6 and max(a, c) < first - self.tol: return 1
        return 2

    def evaluate(self, occ, idx=None):
        o = np.asarray(occ); res = []
        for vi, (axis, P, D, smp) in enumerate(self.views):
            rng = range(len(P)) if idx is None else [s for v, s in idx if v == vi]
            for s_ in rng: res.append((vi, s_, self._type(smp[s_], o)))
        return res

    def solve(self, iters=30000, seed=0, init=None, T0=1.0):
        rnd = random.Random(seed)
        occ = np.ones(self.ncell, bool) if init is None else init.copy()
        M = [np.zeros(len(v[1]), int) for v in self.views]
        for vi, s_, t in self.evaluate(occ): M[vi][s_] = t
        cur = sum(int((M[vi] != self.views[vi][2]).sum()) for vi in range(2))
        best, bocc = cur, occ.copy(); cells = list(self.aff)
        for it in range(iters):
            if cur == 0: break
            T = T0 * (1 - it / iters) + 0.02
            c = rnd.choice(cells); occ[c] = not occ[c]
            old = [(vi, s_, M[vi][s_]) for vi, s_ in self.aff[c]]; delta = 0
            for vi, s_, t in self.evaluate(occ, self.aff[c]):
                Dv = self.views[vi][2][s_]; delta += int(t != Dv) - int(M[vi][s_] != Dv); M[vi][s_] = t
            if delta <= 0 or rnd.random() < math.exp(-delta / T):
                cur += delta
                if cur < best: best, bocc = cur, occ.copy()
            else:
                occ[c] = not occ[c]
                for vi, s_, t in old: M[vi][s_] = t
        return best, bocc

    def report(self, occ):
        out = []
        for vi, s_, t in self.evaluate(occ):
            axis, P, D, _ = self.views[vi]
            if t != D[s_]: out.append(('alçado' if axis == 'F' else 'planta', tuple(np.round(P[s_], 2)), int(D[s_]), int(t)))
        return out

    def cell_point(self, c):
        """um ponto 3D dentro da célula c (para comparar com um sólido conhecido)"""
        f, p = [k for k, v in self.pairs.items() if v == c][0]
        Pf, Pp = self.F.polys[f], self.T.polys[p]
        for x in np.linspace(*Pf.bounds[0::2], 41)[1:-1]:
            zi = [(a, b) for a, b, r in self._intervals('F', x) if r == f]
            yi = [(a, b) for a, b, r in self._intervals('T', x) if r == p]
            if zi and yi: return (x, (yi[0][0] + yi[0][1]) / 2, (zi[0][0] + zi[0][1]) / 2)
        return None

def _delta(S, occ, M, c):
    occ[c] = not occ[c]; d = 0; new = []
    for vi, s_, t in S.evaluate(occ, S.aff[c]):
        Dv = S.views[vi][2][s_]; d += int(t != Dv) - int(M[vi][s_] != Dv); new.append((vi, s_, t))
    occ[c] = not occ[c]
    return d, new

def solve_mc(S, iters=3000, seed=0, init=None, walk=0.15, quiet=True):
    """procura por conflitos mínimos (estilo WalkSAT): pega numa discrepância ao acaso e muda a
    célula, das que a influenciam, que mais baixa o total de discrepâncias"""
    rnd = random.Random(seed)
    occ = np.ones(S.ncell, bool) if init is None else init.copy()
    M = [np.zeros(len(v[1]), int) for v in S.views]
    for vi, s_, t in S.evaluate(occ): M[vi][s_] = t
    bad = lambda: [(vi, s_) for vi in range(2) for s_ in np.nonzero(M[vi] != S.views[vi][2])[0]]
    cur = len(bad()); best, bocc = cur, occ.copy(); tabu = {}; dead = set()
    for it in range(iters):
        if cur == 0: break
        B = [b for b in bad() if b not in dead]
        if not B: break
        vi, s_ = B[rnd.randrange(len(B))]
        cand = sorted({c for side in S.views[vi][3][s_] for _, _, c in side})
        if not cand: dead.add((vi, s_)); continue
        if rnd.random() < walk:
            c = rnd.choice(cand); d, new = _delta(S, occ, M, c)
        else:
            opts = []
            for c in cand:
                if tabu.get(c, -1) > it: continue
                d, new = _delta(S, occ, M, c); opts.append((d, rnd.random(), c, new))
            if not opts: continue
            d, _, c, new = min(opts)
        occ[c] = not occ[c]; tabu[c] = it + 5
        for a, b, t in new: M[a][b] = t
        cur += d
        if cur < best: best, bocc = cur, occ.copy()
        if not quiet and it % 200 == 0: print(it, cur, best)
    return best, bocc

def build_solid(S, occ, u=10.0):
    """sólido exato (build123d) da união das células ocupadas: extrusão da região do alçado ao longo
    de y ∩ extrusão da região da planta ao longo de z"""
    from build123d import Polygon as BPoly, extrude, Plane, Vector, Location
    W = max(S.F.W, S.T.W); Y, Z = S.T.H, S.F.H
    def prism_xz(poly):          # região (x,z) extrudida em y∈[0,Y]
        pts = [(x * u, z * u) for x, z in list(poly.exterior.coords)[:-1]]
        f = Plane.XZ * BPoly(*pts, align=None)
        return extrude(f, amount=Y * u, dir=(0, 1, 0))
    def prism_xy(poly):
        pts = [(x * u, y * u) for x, y in list(poly.exterior.coords)[:-1]]
        return extrude(Plane.XY * BPoly(*pts, align=None), amount=Z * u, dir=(0, 0, 1))
    sol = None
    for (f, p), c in S.pairs.items():
        if not occ[c]: continue
        cell = prism_xz(S.F.polys[f]) & prism_xy(S.T.polys[p])
        if cell is None or cell.volume < 1e-6: continue
        sol = cell if sol is None else sol + cell
    return sol

def views_of(solid):
    from isovista.spec import load
    from isovista.views import build_views
    s = {'name': 'x', 'u': 10, 'f': [{'id': 'a', 't': 'box', 'p': [0, 0, 0], 's': [1, 1, 1]}],
         'views': [{'id': 'F', 'dir': 'front', 'hid': True}, {'id': 'T', 'dir': 'top', 'hid': True}]}
    m = load(s); m.solid = solid
    _, V = build_views(m)
    return {k: ([[(p[0] / 10, p[1] / 10) for p in pl] for pl in V[k].vis], [[(p[0] / 10, p[1] / 10) for p in pl] for pl in V[k].hid]) for k in 'FT'}

def from_polylines(vis, hid):
    """converte as polilinhas de vistas (CAD ou leitura) em retas e arcos para o solver"""
    segs, arcs = [], []
    for k, L in (('cheia', vis), ('tracejada', hid)):
        for pl in L:
            P = np.array(pl, float)
            if len(P) <= 3:
                for a, b in zip(P[:-1], P[1:]):
                    if np.hypot(*(b - a)) > 1e-3: segs.append((k, tuple(np.round(a, 3)), tuple(np.round(b, 3))))
                continue
            # reta com muitos pontos?
            a, b = P[0], P[-1]; ab = b - a; L2 = ab @ ab
            if L2 > 1e-9 and np.max(np.abs((P - a) @ np.array([-ab[1], ab[0]]))) / math.sqrt(L2) < 1e-3:
                segs.append((k, tuple(np.round(a, 3)), tuple(np.round(b, 3)))); continue
            # arco: círculo pelos pontos (mínimos quadrados)
            A = np.c_[2 * P, np.ones(len(P))]; bb = (P ** 2).sum(1)
            cx, cy, c0 = np.linalg.lstsq(A, bb, rcond=None)[0]; r = math.sqrt(c0 + cx * cx + cy * cy)
            ang = np.degrees(np.arctan2(P[:, 1] - cy, P[:, 0] - cx))
            # sentido e extensão
            d = np.diff(np.unwrap(np.radians(ang)))
            a0, a1 = (ang[0], ang[-1]) if d.sum() > 0 else (ang[-1], ang[0])
            arcs.append((k, (round(cx, 3), round(cy, 3)), round(r, 3), round(a0 % 360, 1), round(a1 % 360, 1)))
    return segs, arcs

def solve_greedy(S, init=None, max_steps=400, quiet=True):
    """descida pela melhor troca: em cada passo experimenta mudar TODAS as células e aplica a
    que mais baixa o número de discrepâncias (determinístico; bom ponto de partida para solve_mc)"""
    occ = np.ones(S.ncell, bool) if init is None else init.copy()
    M = [np.zeros(len(v[1]), int) for v in S.views]
    for vi, s_, t in S.evaluate(occ): M[vi][s_] = t
    cur = sum(int((M[vi] != S.views[vi][2]).sum()) for vi in range(2))
    for step in range(max_steps):
        best = (0, None, None)
        for c in S.aff:
            d, new = _delta(S, occ, M, c)
            if d < best[0]: best = (d, c, new)
        if best[1] is None: break
        d, c, new = best; occ[c] = not occ[c]; cur += d
        for a, b, t in new: M[a][b] = t
        if not quiet: print(step, cur)
    return cur, occ
