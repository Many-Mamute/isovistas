"""isoviews: escolhe, por peça, as vistas isométricas que mostram mais arestas (cobertura medida,
não adivinhada) e monta o PDF com legendas."""
import io, json, numpy as np, cv2
from .core import load_model

LAB = {'fr': 'frente-direita', 'fl': 'frente-esquerda', 'br': 'trás-direita', 'bl': 'trás-esquerda',
       'fr-low': 'inferior frente-direita', 'fl-low': 'inferior frente-esquerda'}

def coverage(model, views=('fr', 'fl', 'br', 'bl', 'fr-low', 'fl-low'), step=1.0, tol=0.6):
    """para cada vista: quais amostras das arestas 3D ficam visíveis (comprimento em mm)"""
    from isovista.iso import ISO_DIRS
    from isovista.geom import basis, proj
    from .core import hlr_sem_tangentes; hlr = hlr_sem_tangentes(model)
    sol = model.solid
    samples, w = [], []
    from .core import edge_classes
    for pts in edge_classes(model, step=step)[1]:            # só arestas vivas contam
        L = sum(np.linalg.norm(np.subtract(b, a)) for a, b in zip(pts, pts[1:]))
        for p in pts: samples.append(p); w.append(L / len(pts))
    w = np.array(w); out = {}
    for v in views:
        vd, right, upv = basis(ISO_DIRS[v], (0, 0, 1))
        vis, _ = hlr(sol, vd, upv)
        pts = np.array([q for pl in vis for q in pl])
        if not len(pts): out[v] = np.zeros(len(w), bool); continue
        lo = pts.min(0) - 5; S = 8.0                      # 8 px por mm
        size = ((pts.max(0) - lo + 5) * S).astype(int) + 1
        m = np.zeros((size[1], size[0]), np.uint8)
        for pl in vis:
            cv2.polylines(m, [((np.array(pl) - lo) * S).astype(np.int32)], False, 1, 1)
        m = cv2.dilate(m, np.ones((2 * int(tol * S) + 1,) * 2, np.uint8))
        ok = []
        for p in samples:
            x, y = proj(p, right, upv); i, j = int((x - lo[0]) * S), int((y - lo[1]) * S)
            ok.append(0 <= j < m.shape[0] and 0 <= i < m.shape[1] and m[j, i] > 0)
        out[v] = np.array(ok)
    return out, w

def choose(model, min_gain=0.03, max_views=3):
    cov, w = coverage(model)
    tot = w.sum(); seen = np.zeros(len(w), bool); pick = []
    first = max(('fr', 'fl'), key=lambda v: (w * cov[v]).sum())   # a global é sempre de frente
    pick.append(first); seen |= cov[first]
    while len(pick) < max_views:
        gains = {v: (w * (cov[v] & ~seen)).sum() / tot for v in cov if v not in pick}
        v = max(gains, key=gains.get)
        if gains[v] < min_gain: break
        pick.append(v); seen |= cov[v]
    rest = 1 - (w * seen).sum() / tot
    return pick, {v: round(float((w * cov[v]).sum() / tot), 3) for v in cov}, round(float(rest), 3)

def render(spec_path, prefix, views=None, title='Peça', unit=10.0, quiet=False):
    from isovista.iso import iso_drawing
    s, m = load_model(spec_path) if isinstance(spec_path, str) else (spec_path.spec, spec_path)
    if views is None:
        views, cov, rest = choose(m)
        if not quiet: print(f"vistas escolhidas: {views}  cobertura por vista: {cov}  arestas por mostrar: {rest:.1%}")
    import isovista.iso as _iso
    from .core import hlr_sem_tangentes
    _orig = _iso.hlr; _iso.hlr = hlr_sem_tangentes(m)      # N11: sem arestas tangentes
    files = []
    try:
      for v in views:
        iso_drawing(m, f"{prefix}_{v}", view=v, unit=unit, sheet='A4L')
        files.append((v, f"{prefix}_{v}.pdf"))
    finally:
        _iso.hlr = _orig
    return files

def pdf(files, out, title):
    from pypdf import PdfReader, PdfWriter
    from reportlab.pdfgen import canvas
    from reportlab.lib.colors import white
    wr = PdfWriter()
    for i, (v, f) in enumerate(files):
        pg = PdfReader(f).pages[0]; W, H = float(pg.mediabox.width), float(pg.mediabox.height)
        b = io.BytesIO(); c = canvas.Canvas(b, pagesize=(W, H))
        c.setFillColor(white); c.rect(0, H - 62, W, 62, fill=1, stroke=0); c.setFillColorRGB(0, 0, 0)
        c.setFont('Helvetica-Bold', 13)
        c.drawString(28, H - 26, f"{title} — DESENHO ISOMÉTRICO {'GLOBAL' if i == 0 else 'PARCIAL'} — vista {LAB[v]}")
        c.setFont('Helvetica', 9); c.drawRightString(W - 28, H - 26, '1 quadrícula = 10 mm · arestas encobertas omitidas')
        c.save(); b.seek(0); pg.merge_page(PdfReader(b).pages[0]); wr.add_page(pg)
    wr.write(out)
    return out
