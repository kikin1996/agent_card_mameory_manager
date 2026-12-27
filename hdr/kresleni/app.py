"""Kresleni do fotek: http://127.0.0.1:8777 . Kazde ulozeni = nova kopie, zaklad se nemeni."""
import glob,http.server,json,math,os,re,threading,time
import kresli
PORT=8777;H=kresli.H;os.chdir(H);F=kresli.F;LK=threading.Lock()
def zapis(n,d):
    with open(n+'.t','w') as f:json.dump(d,f,ensure_ascii=False,indent=1)
    os.replace(n+'.t',n)
def cislo(v,a,b):v=float(v);assert math.isfinite(v);return min(b,max(a,v))
def cisti(l):
    assert len(l)<=50;r=[]
    for o in l:
        assert o['t'] in('p','b') and re.fullmatch('#[0-9a-fA-F]{6}',o['barva']) and (3 if o['t']=='p' else 1)<=len(o['b'])<=(300 if o['t']=='p' else 1)
        r.append(dict(t=o['t'],b=[[cislo(x,-.5,1.5),cislo(y,-.5,1.5)] for x,y in o['b']],barva=o['barva'],sirka=cislo(o['sirka'],.5,20),vypln=cislo(o['vypln'],0,1),vel=cislo(o['vel'],3,80),pismo=cislo(o['pismo'],5,80),text=str(o['text'])[:80].strip()))
    return r
class S(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
    def end_headers(s):s.send_header('Cache-Control','no-cache');super().end_headers()
    def js(s,d):b=json.dumps(d,ensure_ascii=False).encode();s.send_response(200);s.send_header('Content-Type','application/json');s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def do_GET(s):
        p=s.path.split('?')[0]
        if p=='/ulozene.json':return s.js([json.load(open(x)) for x in sorted(glob.glob('ulozene/*.json'),key=os.path.getmtime)])
        if p=='/rozdelane.json' and not os.path.exists('rozdelane.json'):return s.js({})
        if p in('/','/fotky.json','/rozdelane.json') or(p.startswith('/n/') and '..' not in p):return super().do_GET()
        s.send_error(404)
    def do_POST(s):
        if s.headers.get('Content-Type')!='application/json' or s.headers.get('Host')!='127.0.0.1:%d'%PORT:return s.send_error(403)
        try:
            d=json.loads(s.rfile.read(min(int(s.headers['Content-Length']),2000000)))
            with LK:
                if s.path=='/rozdelane':zapis('rozdelane.json',{i:cisti(l) for i,l in d.items() if i in F and l});return s.js({})
                assert s.path=='/uloz';i=d['id'];f=F[i];o=cisti(d['objekty']);assert o;z=os.path.splitext(f['rel'])[0];n=1
                while True:
                    rel=f"{z}_vyznaceni{'' if n==1 else '-%d'%n}.jpg";j=f'ulozene/{i}__{n}.json'
                    if not os.path.exists(j) and not any(os.path.exists(kresli.cesta(f,v,rel)) for v in kresli.V):break
                    n+=1
                kresli.vykresli(i,o,rel);k=dict(id=i,soubor=rel,cas=time.strftime('%d.%m. %H:%M'),objekty=o);zapis(j,k);s.js(k)
        except Exception as e:s.send_error(400,type(e).__name__)
class W(http.server.ThreadingHTTPServer):request_queue_size=256
if __name__=='__main__':W(('127.0.0.1',PORT),S).serve_forever()
