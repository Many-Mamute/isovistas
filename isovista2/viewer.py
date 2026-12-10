"""view: página HTML autónoma com a peça 3D (rodar, ampliar) e o histórico de elementos.
Uma só página; para atualizar ao vivo basta voltar a gerar e republicar."""
import json, base64
from .core import load_model

HTML = """<!DOCTYPE html><html lang="pt"><head><meta charset="utf-8"><title>%TITLE%</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{margin:0;font-family:system-ui,sans-serif;background:#f6f6f4}#bar{position:fixed;top:0;left:0;right:0;padding:8px 12px;background:#fff;border-bottom:1px solid #ddd;display:flex;gap:12px;align-items:center;font-size:14px}#c{position:fixed;top:44px;bottom:0;left:0;right:0}</style>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script></head>
<body><div id="bar"><b>%TITLE%</b><label>elementos até: <input id="k" type="range" min="1" max="%N%" value="%N%"></label><span id="lab"></span></div><div id="c"></div>
<script type="module">
import * as THREE from 'three';import {OrbitControls} from 'three/addons/controls/OrbitControls.js';import {STLLoader} from 'three/addons/loaders/STLLoader.js';
const steps=%STEPS%;const el=document.getElementById('c');const r=new THREE.WebGLRenderer({antialias:true});r.setPixelRatio(devicePixelRatio);el.appendChild(r.domElement);
const sc=new THREE.Scene();sc.background=new THREE.Color(0xf6f6f4);const cam=new THREE.PerspectiveCamera(35,1,1,5000);
sc.add(new THREE.HemisphereLight(0xffffff,0x888888,1.2));const dl=new THREE.DirectionalLight(0xffffff,1.4);dl.position.set(-1,-2,3);sc.add(dl);
const ctl=new OrbitControls(cam,r.domElement);const ld=new STLLoader();const g=new THREE.Group();g.rotation.x=-Math.PI/2;sc.add(g);let cur=null;
function show(k){if(cur){g.remove(cur)};const geo=ld.parse(Uint8Array.from(atob(steps[k-1].stl),c=>c.charCodeAt(0)).buffer);
const m=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({color:0xb8c4d6,metalness:.1,roughness:.7}));
const e=new THREE.LineSegments(new THREE.EdgesGeometry(geo,25),new THREE.LineBasicMaterial({color:0x222222}));cur=new THREE.Group();cur.add(m,e);g.add(cur);
document.getElementById('lab').textContent=steps[k-1].id;}
function fit(){const b=new THREE.Box3().setFromObject(g),c=b.getCenter(new THREE.Vector3()),s=b.getSize(new THREE.Vector3()).length();ctl.target.copy(c);cam.position.set(c.x-s,c.y+s*.8,c.z+s);ctl.update();}
function rs(){r.setSize(el.clientWidth,el.clientHeight);cam.aspect=el.clientWidth/el.clientHeight;cam.updateProjectionMatrix();}
addEventListener('resize',rs);document.getElementById('k').oninput=e=>show(+e.target.value);rs();show(steps.length);fit();
(function a(){requestAnimationFrame(a);r.render(sc,cam)})();
</script></body></html>"""

def view(spec_path, out='peca3d.html', title=None):
    import tempfile, os
    from isovista.spec import load
    s = json.load(open(spec_path)); feats = s.get('f', []); steps = []
    for i in range(1, len(feats) + 1):
        si = dict(s); si['f'] = feats[:i]
        try: m = load(si)
        except Exception: continue
        f = os.path.join(tempfile.mkdtemp(), 'p.stl')
        from build123d import export_stl
        export_stl(m.solid, f, tolerance=0.05)
        steps.append({'id': feats[i - 1].get('id', f'#{i}'), 'stl': base64.b64encode(open(f, 'rb').read()).decode()})
    html = HTML.replace('%TITLE%', title or s.get('name', 'Peça')).replace('%N%', str(len(steps))).replace('%STEPS%', json.dumps(steps))
    open(out, 'w').write(html); print(f"{out}: {len(steps)} passos, {len(html)//1024} kB"); return out
