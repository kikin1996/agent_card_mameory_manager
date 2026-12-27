"""Vyber fotek pro externi firmu: jedna fotka z kazde HDR serie (prostredni expozice), klikanim vyber, seznam nazvu ke zkopirovani.
Bez HDR upravy. Jen pro tento Mac: http://127.0.0.1:8793"""
import json,os,re,threading
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import unquote,urlparse
H=os.path.dirname(os.path.abspath(__file__));PORT=8793;ST=H+"/vyber.json";LOCK=threading.Lock()
GR=json.load(open(H+"/groups.json"))
ORD=["Byt 1 Brno","Byt 3 Brno","Byt 2 Brno","Garáž Brno"];KAM={"byt1":0,"komora":0,"byt3":1,"byt2":2,"dum":2,"garaz":3}   # poradi foceni
def foto():
    L=[]
    for g in GR:
        f=g["files"][0]   # prvni snimek serie = 0 EV (poradi 0,-1,+1,-2,+2,...)
        L.append(dict(id=g["id"],nazev=os.path.splitext(os.path.basename(f))[0],soubor=f,sk=ORD[KAM[g["id"].split("-")[0]]],cas=g["t"][11:16],t=g["t"],dron=g["drone"],n=len(g["files"])))
    return sorted(L,key=lambda x:(ORD.index(x["sk"]),x["t"],x["id"]))
def state():return json.load(open(ST)) if os.path.exists(ST) else {"vybrane":[]}
class Q(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def out(s,b,t="application/json",c=200):
        if not isinstance(b,bytes):b=json.dumps(b,ensure_ascii=False).encode()
        s.send_response(c);s.send_header("Content-Type",t);s.send_header("Content-Length",str(len(b)));s.send_header("Cache-Control","no-cache");s.end_headers();s.wfile.write(b)
    def ok(s):return s.headers.get("Host","") in(f"127.0.0.1:{PORT}",f"localhost:{PORT}")
    def do_GET(s):
        if not s.ok():return s.out({},c=403)
        u=unquote(urlparse(s.path).path)
        if u=="/":return s.out(open(H+"/vyber.html","rb").read(),"text/html; charset=utf-8")
        if u=="/api":return s.out(dict(fotky=foto(),**state()))
        m=re.fullmatch(r"/img/([\w-]+)\.jpg",u)
        if m and os.path.exists(f"{H}/cache/{m[1]}-pred.jpg"):return s.out(open(f"{H}/cache/{m[1]}-pred.jpg","rb").read(),"image/jpeg")
        s.out({},c=404)
    def do_POST(s):
        if not s.ok() or s.headers.get("Content-Type")!="application/json" or s.path!="/api/uloz":return s.out({},c=403)
        d=json.loads(s.rfile.read(int(s.headers.get("Content-Length",0))) or b"{}");ids={g["id"] for g in GR}
        with LOCK:json.dump({"vybrane":[i for i in d.get("vybrane",[]) if i in ids]},open(ST+".t","w"),ensure_ascii=False);os.replace(ST+".t",ST)
        s.out({"ok":1})
if __name__=="__main__":
    print(f"Výběr fotek: http://127.0.0.1:{PORT}",flush=True);ThreadingHTTPServer(("127.0.0.1",PORT),Q).serve_forever()
