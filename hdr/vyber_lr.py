"""Vyber fotek Bytu 1 (Lightroom / moje / firma) zaskrtnutim, tlacitko Hotovo ulozi vyber do srovnani-lr/vyber.json. Port 8795."""
import os,json,html,subprocess,urllib.parse
from http.server import HTTPServer,BaseHTTPRequestHandler
from concurrent.futures import ThreadPoolExecutor
B='/Users/kristiankaras/Documents/AI projekty/AI agents/AI card memory manager/hdr/srovnani-lr/'
MY='/Users/kristiankaras/Desktop/2026-Plocha/12/Fornůsek Brno byty - HDR/Byt 1 Brno/'
EX='/Users/kristiankaras/Downloads/Fornůsek – fotky od firmy/Brno byt 1/původní velikost/'
NA=B+'nahled/';os.makedirs(NA,exist_ok=True)
R=json.load(open(B+'vse.json'));ext={d['id']:d['soubor'] for d in json.load(open(B+'../srovnani/data.json'))}
P=[]
lr={r['id']:r for r in R}
for f in sorted(os.listdir(MY)):
    i=f[:-4]
    if not f.endswith('.jpg') or i.startswith('byt1-dron') or i in ext:continue   # jen fotky, ktere firma nedelala; drone se nemeni
    r=lr.get(i,{'id':i,'n':''})
    v=[]
    if i in lr and os.path.exists(B+'upr/'+r['n']+'-HDR.jpg'):v.append(('lr','Lightroom',B+'upr/'+r['n']+'-HDR.jpg'))
    v.append(('moje','Moje úprava',MY+f))
    P.append((r,v))
def th(a):
    k,src=a;o=NA+k+'.jpg'
    if not os.path.exists(o):subprocess.run(['sips','-Z','1200','-s','formatOptions','80',src,'--out',o],capture_output=True)
with ThreadPoolExecutor(8) as e:list(e.map(th,[(r['id']+'-'+k,s) for r,v in P for k,_,s in v]))
def page():
    h=['<!DOCTYPE html><html lang=cs><meta charset=utf-8><title>Výběr fotek – Byt 1 Brno</title><style>body{font:15px -apple-system;background:#111;color:#ddd;margin:20px 20px 120px}h2{font-size:15px;color:#fff;margin:26px 0 6px}.g{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}label{display:block;cursor:pointer;border:3px solid transparent;border-radius:6px;padding:4px;background:#1b1b1b}label.on{border-color:#3ddc84;background:#173322}label span{display:flex;gap:8px;align-items:center;font-size:13px;margin-bottom:4px}input{width:20px;height:20px}img{width:100%;display:block}.z{position:fixed;inset:0;width:100vw;height:100vh;object-fit:contain;background:#000;z-index:9}#bar{position:fixed;left:0;right:0;bottom:0;background:#000d;padding:14px 20px;display:flex;gap:16px;align-items:center;border-top:1px solid #333}button{font-size:18px;padding:10px 28px;border:0;border-radius:8px;background:#3ddc84;color:#000;font-weight:700;cursor:pointer}#msg{color:#3ddc84}</style>',
       '<h1 style="font-size:20px">Výběr fotek – Byt 1 Brno (jen ty, které firma nedělala)</h1><p>Zaškrtni verze, které se ti líbí (klidně víc u jedné fotky). Dvojklik na fotku ji zvětší. Na konci klikni <b>Hotovo</b>.</p>']
    for r,v in P:
        h.append(f'<h2>{r["id"]}</h2><div class=g>'+''.join(f'<label><span><input type=checkbox value="{r["id"]}|{k}">{t}</span><img loading=lazy src="/n/{r["id"]}-{k}.jpg"></label>' for k,t,_ in v)+'</div>')
    h.append('<div id=bar><button id=ok>Hotovo</button><span id=n>Vybráno: 0</span><span id=msg></span></div><script>const q=()=>[...document.querySelectorAll("input:checked")].map(i=>i.value);document.onchange=e=>{e.target.closest("label").classList.toggle("on",e.target.checked);n.textContent="Vybráno: "+q().length};document.ondblclick=e=>{if(e.target.tagName=="IMG"){e.preventDefault();e.target.classList.toggle("z")}};ok.onclick=async()=>{const r=await fetch("/hotovo",{method:"POST",body:JSON.stringify(q())});msg.textContent=r.ok?"Uloženo ("+q().length+" fotek). Napiš Claudovi „hotovo“.":"Chyba při ukládání"}</script>')
    return '\n'.join(h).encode()
class H(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def do_GET(s):
        u=urllib.parse.unquote(s.path)
        if u.startswith('/n/') and '/' not in u[3:] and os.path.exists(NA+u[3:]):b=open(NA+u[3:],'rb').read();t='image/jpeg'
        elif u=='/':b=page();t='text/html; charset=utf-8'
        else:s.send_response(404);s.end_headers();return
        s.send_response(200);s.send_header('Content-Type',t);s.end_headers();s.wfile.write(b)
    def do_POST(s):
        if s.path!='/hotovo':s.send_response(404);s.end_headers();return
        d=json.loads(s.rfile.read(int(s.headers['Content-Length'])))
        src={(r['id'],k):p for r,v in P for k,_,p in v}
        json.dump([dict(id=i,verze=k,soubor=src[(i,k)],n=next(r['n'] for r,_ in P if r['id']==i)) for i,k in (x.split('|') for x in d)],open(B+'vyber.json','w'),indent=1,ensure_ascii=False)
        s.send_response(200);s.end_headers();s.wfile.write(b'ok')
print(len(P),'fotek',sum(len(v) for _,v in P),'verzi',flush=True)
HTTPServer(('127.0.0.1',8795),H).serve_forever()
