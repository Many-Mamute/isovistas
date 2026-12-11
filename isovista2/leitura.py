"""N4: leitura num só comando. foto -> (índice) -> retificação -> solver -> isométricos em PDF.
Para quando algo não bate certo e diz exatamente o quê; o modelo só intervém nesse caso."""
import os, types, tempfile, shutil

def leitura(foto, out='isometricos.pdf', titulo='Peça', metodo='europeu', guardar=None, leitura_py=None):
    from .index import find, DB
    r = find(src=foto, top=1)
    if r and r[0][2].startswith('PROVÁVEL (linhas confirmadas'):
        pdf = os.path.join(DB, r[0][1], 'isometricos.pdf')
        if os.path.exists(pdf):
            shutil.copy(pdf, out); print(f"JÁ RESOLVIDO ({r[0][1]}): {out}"); return out
    from .sheet import sheet
    t = tempfile.mkdtemp(); up, lo = os.path.join(t, 'up.png'), os.path.join(t, 'lo.png')
    sheet(foto, up, lo)
    from .solve_cli import solve
    sols = solve(up, lo, leitura=leitura_py, metodo=metodo, out=os.path.splitext(out)[0])
    if not sols:
        print("PARAR: as linhas acima não têm peça coerente. Verifica a leitura dessas linhas (lines/explain) antes de continuar.")
        return None
    if len(sols) > 1:
        print(f"PARAR: {len(sols)} peças diferentes dão estas vistas (ficheiros STEP gravados). Escolhe pela 3.ª informação do enunciado.")
        return None
    m = types.SimpleNamespace(solid=sols[0], spec={'u': 10, 'name': titulo, 'meta': {'title': titulo}})
    from .isoviews import render, pdf
    files = render(m, os.path.splitext(out)[0], title=titulo)
    pdf(files, out, titulo); print(f"PDF: {out}")
    if guardar:
        from .index import add
        add(guardar, up, lo, None, out, foto)
    return out
