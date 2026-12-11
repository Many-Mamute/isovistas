import argparse, sys, os

def main(argv=None):
    p = argparse.ArgumentParser(prog='isovista2', description='isovista v2: comandos curtos, saídas em texto')
    s = p.add_subparsers(dest='cmd', required=True)
    a = s.add_parser('sheet', help='deteta tiques e retifica alçado e planta'); a.add_argument('foto'); a.add_argument('--up', default='up.png'); a.add_argument('--lo', default='lo.png')
    a = s.add_parser('explain', help='compara modelo com as vistas, linha a linha'); a.add_argument('peca'); a.add_argument('--up', default='up.png'); a.add_argument('--lo', default='lo.png')
    a = s.add_parser('iso', help='escolhe vistas isométricas pela cobertura e faz o PDF'); a.add_argument('peca'); a.add_argument('-o', '--out', default='isometricos.pdf'); a.add_argument('--titulo', default='Peça'); a.add_argument('--vistas', default=None, help='ex.: fr,bl (por omissão: automático)')
    a = s.add_parser('procura', help='procura no índice de exercícios resolvidos'); a.add_argument('foto'); a.add_argument('--iso', action='store_true', help='a foto é um isométrico (modo B)')
    a = s.add_parser('guarda', help='guarda exercício resolvido no índice'); a.add_argument('id'); a.add_argument('--up', default='up.png'); a.add_argument('--lo', default='lo.png'); a.add_argument('--peca'); a.add_argument('--pdf'); a.add_argument('--foto')
    a = s.add_parser('lines', help='inventário automático das linhas de uma vista retificada'); a.add_argument('imagem', nargs='+')
    a = s.add_parser('set', help='muda parâmetros: set peca.json id.chave=valor ...'); a.add_argument('peca'); a.add_argument('atrib', nargs='+')
    a = s.add_parser('view', help='página 3D interativa da peça (com histórico)'); a.add_argument('peca'); a.add_argument('-o', '--out', default='peca3d.html')
    a = s.add_parser('solve', help='vistas -> peça 3D pelo solver (com relatório de ambiguidade)'); a.add_argument('--up', default='up.png'); a.add_argument('--lo', default='lo.png'); a.add_argument('--leitura'); a.add_argument('--metodo', default='europeu'); a.add_argument('-o', '--out')
    a = s.add_parser('isoexplain', help='compara modelo com um desenho isométrico: arestas sem tinta, tinta sem aresta'); a.add_argument('peca'); a.add_argument('imagem'); a.add_argument('--vista')
    a = s.add_parser('leitura', help='foto -> isométricos num só comando (índice, retificação, solver, PDF)'); a.add_argument('foto'); a.add_argument('-o', '--out', default='isometricos.pdf'); a.add_argument('--titulo', default='Peça'); a.add_argument('--metodo', default='europeu'); a.add_argument('--guardar'); a.add_argument('--leitura-py', dest='leitura_py')
    o = p.parse_args(argv)
    if o.cmd == 'leitura':
        from .leitura import leitura; leitura(o.foto, o.out, o.titulo, o.metodo, o.guardar, o.leitura_py); return
    if o.cmd == 'isoexplain':
        from .isoindex import isoexplain; isoexplain(o.peca, o.imagem, o.vista); return
    if o.cmd == 'sheet':
        from .sheet import sheet; sheet(o.foto, o.up, o.lo)
    elif o.cmd == 'explain':
        from .explain import explain; explain(o.peca, o.up, o.lo)
    elif o.cmd == 'iso':
        from .isoviews import render, pdf
        prefix = os.path.splitext(o.out)[0]
        files = render(o.peca, prefix, o.vistas.split(',') if o.vistas else None)
        print('PDF:', pdf(files, o.out, o.titulo))
    elif o.cmd == 'lines':
        from .lines import lines
        for im in o.imagem: lines(im)
    elif o.cmd == 'set':
        from .edit import set_param; set_param(o.peca, *o.atrib)
    elif o.cmd == 'view':
        from .viewer import view; view(o.peca, o.out)
    elif o.cmd == 'solve':
        from .solve_cli import solve; solve(o.up, o.lo, leitura=o.leitura, out=o.out, metodo=o.metodo)
    elif o.cmd == 'procura':
        if o.iso:
            from .isoindex import find_iso; find_iso(o.foto)
        else:
            from .index import find; find(src=o.foto)
    elif o.cmd == 'guarda':
        from .index import add, DB; add(o.id, o.up, o.lo, o.peca, o.pdf, o.foto)
        if o.peca:
            from .isoindex import add_iso; add_iso(os.path.join(DB, o.id))

if __name__ == '__main__':
    main()
