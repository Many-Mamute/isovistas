"""índice de exercícios resolvidos: impressão digital geométrica das vistas retificadas.
Encontra o exercício mesmo com outra fotografia (compara desenhos, não texto)."""
import os, json, shutil, tempfile, numpy as np, cv2
from .core import ink

DB = os.environ.get('ISOVISTA_DB', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'exercicios'))

def fingerprint(img):
    d, thr = ink(img)
    b = (d > thr).astype(np.float32)
    b = cv2.dilate(b, np.ones((9, 9), np.uint8))
    s = cv2.resize(b, (32, 32), interpolation=cv2.INTER_AREA)
    return ''.join('1' if v else '0' for v in (s > s.mean()).flatten()), list(d.shape)

def _dist(a, b):
    return sum(x != y for x, y in zip(a, b)) / len(a)

def add(eid, up, lo, peca=None, pdf=None, src=None, meta=None):
    dst = os.path.join(DB, eid); os.makedirs(dst, exist_ok=True)
    for f, nm in ((peca, 'peca.json'), (pdf, 'isometricos.pdf')):      # só o essencial (leve)
        if f: shutil.copy(f, os.path.join(dst, nm))
    if src:                                                              # miniatura do enunciado
        im = cv2.imread(src); s = 900 / max(im.shape[:2])
        cv2.imwrite(os.path.join(dst, 'enunciado.jpg'), cv2.resize(im, None, fx=s, fy=s), [cv2.IMWRITE_JPEG_QUALITY, 70])
    fu, su = fingerprint(up); fl, sl = fingerprint(lo)
    from .lines import scan
    inv = {k: sorted([s[0], list(s[1]), list(s[2])] for s in scan(f)[0]) for k, f in (('up', up), ('lo', lo))}
    json.dump({'id': eid, 'meta': meta or {}, 'up': fu, 'lo': fl, 'shape_up': su, 'shape_lo': sl, 'linhas': inv},
              open(os.path.join(dst, 'hash.json'), 'w'))
    print(f"guardado: {dst}")

def find(src=None, up=None, lo=None, top=3):
    if src:
        from .sheet import sheet
        t = tempfile.mkdtemp(); up, lo = os.path.join(t, 'up.png'), os.path.join(t, 'lo.png')
        sheet(src, up, lo, quiet=True)
    fu, su = fingerprint(up); fl, sl = fingerprint(lo); res = []
    if not os.path.isdir(DB): print("índice vazio"); return []
    for e in sorted(os.listdir(DB)):
        h = os.path.join(DB, e, 'hash.json')
        if not os.path.exists(h): continue
        r = json.load(open(h))
        same = r['shape_up'] == su and r['shape_lo'] == sl
        d = (_dist(fu, r['up']) + _dist(fl, r['lo'])) / 2 + (0 if same else 0.5)
        res.append((round(d, 3), e))
    res.sort()
    from .lines import scan
    def pts(segs):      # comprimento por amostras de 0,25: robusto à fragmentação; eixo e tracejada juntos
        out = set()
        for k, a, b in segs:
            c = 'c' if k == 'cheia' else 'f'; n = max(1, int(round(max(abs(b[0] - a[0]), abs(b[1] - a[1])) / 0.25)))
            out |= {(c, round(a[0] + (b[0] - a[0]) * i / n, 2), round(a[1] + (b[1] - a[1]) * i / n, 2)) for i in range(n + 1)}
        return out
    mine = {k: pts(scan(f)[0]) for k, f in (('up', up), ('lo', lo))}
    out = []
    for d, e in res[:top]:
        tag = 'PROVÁVEL' if d < 0.10 else ('talvez' if d < 0.18 else 'não')
        if tag == 'PROVÁVEL':          # 2.ª verificação, independente do hash: linha a linha
            r = json.load(open(os.path.join(DB, e, 'hash.json'))); diff = 0
            for k in ('up', 'lo'):
                theirs = pts(r.get('linhas', {}).get(k, []))
                if theirs: diff += len(mine[k] ^ theirs) * 0.25
            if diff > 1.0: tag = f'talvez ({diff:.1f} unidades de linha diferentes: pode ser uma variante)'
            else: tag += f' (linhas confirmadas, {diff:.1f} unidades diferentes)'
        print(f"{e}: distância {d} ({tag})"); out.append((d, e, tag))
    return out
