"""set: muda um parâmetro de um elemento do peca.json sem reescrever o ficheiro.
Ex.: set peca.json rampa.h=3.35   ou   set peca.json bloco.p=[0,4,0]   ou   set peca.json bloco.cut=true"""
import json, re

def set_param(path, *assigns):
    s = json.load(open(path)); ids = {f.get('id'): f for f in s.get('f', [])}
    for a in assigns:
        k, v = a.split('=', 1); fid, *keys = k.split('.')
        if fid not in ids: raise SystemExit(f"elemento '{fid}' não existe; há: {', '.join(i for i in ids if i)}")
        tgt = ids[fid]
        for kk in keys[:-1]: tgt = tgt.setdefault(kk, {})
        try: val = json.loads(v)
        except json.JSONDecodeError: val = v
        old = tgt.get(keys[-1]); tgt[keys[-1]] = val
        print(f"{fid}.{'.'.join(keys)}: {json.dumps(old)} -> {json.dumps(val)}")
    txt = json.dumps(s, ensure_ascii=False, indent=1)
    txt = re.sub(r'\n\s+(?=[\d\-\]])', ' ', txt)          # listas de números numa linha
    open(path, 'w').write(txt)
