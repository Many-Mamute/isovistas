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
