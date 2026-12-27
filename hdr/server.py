"""Kontrola HDR fotek. Jen pro tento Mac (127.0.0.1)."""
import json,os,sys,threading,subprocess
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse,unquote
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pipeline as p
from PIL import Image
H=p.H;PORT=8791;ST=H+"/kontrola.json";LOCK=threading.Lock();EXP=dict(run=False,done=0,total=0,msg="")
GR=json.load(open(H+"/groups.json"));IDS=[g["id"] for g in GR];CAS={g["id"]:g["t"][11:16] for g in GR};RAD={g["id"]:g["t"][11:] for g in GR}
# zarazeni podle casu: komora 10:39 = jeste byt 1, dum ze zeme 13:20 = u bytu 2; dron domu podle prani k bytu 1
ORD=["Byt 1 Brno","Byt 3 Brno","Byt 2 Brno","Garáž Brno"];KAM={"byt1":0,"komora":0,"byt3":1,"byt2":2,"dum":2,"garaz":3}
SK={i:ORD[KAM[i.split("-")[0]]] for i in IDS}
def state():return json.load(open(ST)) if os.path.exists(ST) else {}
def qc(i):
    try:return json.load(open(f"{H}/cache/{i}.json")).get('qc')
    except Exception:return None
def adjust(a,s):
    """stejna matematika jako nahled v prohlizeci (index.html: shader)"""
    x=a.astype(np.float32)/255;v=lambda k:s.get(k,0)/100
    x=x*np.array([1+.25*v("teplo"),1+.12*v("odstin")*-1,1-.25*v("teplo")],np.float32);x=np.clip(x,0,1)**(2**(-v("jas")*1.2))
    y=(x@p.W)[...,None];x=x+v("stiny")*.5*(1-y)**3*y*2.5;x=x+v("svetla")*.5*y**3*(1-y)*2.5
    x=x+v("kontrast")*2*(x-.5)*x*(1-x);x=np.clip(x,0,1);y=(x@p.W)[...,None];return (np.clip(y+(x-y)*(1+v("sytost")),0,1)*255+.5).astype(np.uint8)
def export():
    S=state();L=[i for i in IDS if S.get(i,{}).get("stav")=="ok"];EXP.update(run=True,done=0,total=len(L),msg="")
    try:
        keep=set()
        for i in L:
            d=f"{p.OUT}/Schválené/{SK[i]}";os.makedirs(d,exist_ok=True);q=f"{d}/{i}.jpg";keep.add(q);im=Image.open(p.path(i));icc=im.info.get("icc_profile");s=S[i].get("u",{})
            if any(s.values()):Image.fromarray(adjust(np.asarray(im),s)).save(q,"JPEG",quality=94,subsampling=0,icc_profile=icc)
            else:open(q,"wb").write(open(p.path(i),"rb").read())
            EXP["done"]+=1
        # drive exportovane, uz neschvalene: jen soubory s nasimi nazvy
        for i in IDS:
            q=f"{p.OUT}/Schválené/{SK[i]}/{i}.jpg"
            if q not in keep and os.path.exists(q):os.remove(q)
        subprocess.run(["open",f"{p.OUT}/Schválené"])
    except Exception as e:EXP["msg"]=str(e)
    EXP["run"]=False
class Q(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def out(s,b,t="application/json",c=200):
        if not isinstance(b,bytes):b=json.dumps(b,ensure_ascii=False).encode()
        s.send_response(c);s.send_header("Content-Type",t);s.send_header("Content-Length",str(len(b)));s.send_header("Cache-Control","no-cache");s.end_headers();s.wfile.write(b)
    def ok(s):return s.headers.get("Host","") in(f"127.0.0.1:{PORT}",f"localhost:{PORT}")
    def do_GET(s):
        if not s.ok():return s.out({},c=403)
        u=unquote(urlparse(s.path).path)
        if u=="/":return s.out(open(H+"/index.html","rb").read(),"text/html; charset=utf-8")
        if u=="/api":
            S=state();return s.out(dict(exp=EXP,fotky=[dict(id=i,sk=SK[i],cas=CAS[i],hotovo=bool(qc(i)),qc=qc(i),v=int(os.path.getmtime(f"{H}/cache/{i}.json")) if os.path.exists(f"{H}/cache/{i}.json") else 0,**S.get(i,{})) for i in sorted(IDS,key=lambda i:(ORD.index(SK[i]),RAD[i],i))]))
        n=u.split("/")[-1];i=n.rsplit("-",1)[0]
        if u.startswith("/img/") and i in IDS and n.endswith(("-po.jpg","-pred.jpg")) and os.path.exists(f"{H}/cache/{n}"):return s.out(open(f"{H}/cache/{n}","rb").read(),"image/jpeg")
        if u.startswith("/full/") and n in IDS and os.path.exists(p.path(n)):return s.out(open(p.path(n),"rb").read(),"image/jpeg")
        s.out({},c=404)
    def do_POST(s):
        if not s.ok() or s.headers.get("Content-Type")!="application/json":return s.out({},c=403)
        d=json.loads(s.rfile.read(int(s.headers.get("Content-Length",0))) or b"{}")
        if s.path=="/api/uloz" and d.get("id") in IDS:
            with LOCK:
                S=state();S.setdefault(d["id"],{}).update({k:d[k] for k in("stav","u","pozn") if k in d});json.dump(S,open(ST+".t","w"),ensure_ascii=False,indent=1);os.replace(ST+".t",ST)
            return s.out({"ok":1})
        if s.path=="/api/export":
            if not EXP["run"]:EXP["run"]=True;threading.Thread(target=export,daemon=True).start()
            return s.out({"ok":1})
        s.out({},c=404)
if __name__=="__main__":ThreadingHTTPServer(("127.0.0.1",PORT),Q).serve_forever()
