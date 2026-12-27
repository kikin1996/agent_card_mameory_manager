"""Srovnani + kresleni poznamek. Jen pro tento Mac (127.0.0.1:8792)."""
import json,os,re,threading,base64
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import unquote,urlparse
H=os.path.dirname(os.path.abspath(__file__));D=H+"/srovnani";PN=D+"/poznamky.json";PORT=8792;LOCK=threading.Lock()
os.makedirs(D+"/kresby",exist_ok=True)
class Q(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def out(s,b,t="application/json",c=200):
        if not isinstance(b,bytes):b=json.dumps(b,ensure_ascii=False).encode()
        s.send_response(c);s.send_header("Content-Type",t);s.send_header("Content-Length",str(len(b)));s.send_header("Cache-Control","no-cache");s.end_headers();s.wfile.write(b)
    def ok(s):return s.headers.get("Host","") in(f"127.0.0.1:{PORT}",f"localhost:{PORT}")
    def do_GET(s):
        if not s.ok():return s.out({},c=403)
        u=unquote(urlparse(s.path).path).lstrip("/") or "index.html"
        if u=="poznamky.json":return s.out(open(PN,"rb").read() if os.path.exists(PN) else b"{}")
        if not re.fullmatch(r"[\w.-]+\.(jpg|json|html)",u) or not os.path.exists(f"{D}/{u}"):return s.out({},c=404)
        s.out(open(f"{D}/{u}","rb").read(),{"jpg":"image/jpeg","json":"application/json","html":"text/html; charset=utf-8"}[u.rsplit(".",1)[1]])
    def do_POST(s):
        if not s.ok() or s.headers.get("Content-Type")!="application/json" or s.path!="/api/uloz":return s.out({},c=403)
        d=json.loads(s.rfile.read(int(s.headers.get("Content-Length",0))) or b"{}");i=d.get("id","")
        if not re.fullmatch(r"[\w-]+",i):return s.out({},c=400)
        with LOCK:
            P=json.load(open(PN)) if os.path.exists(PN) else {};P[i]=dict(tahy=d.get("tahy",[]),pozn=d.get("pozn",""))
            if not P[i]["tahy"] and not P[i]["pozn"]:P.pop(i)
            json.dump(P,open(PN+".t","w"),ensure_ascii=False,indent=1);os.replace(PN+".t",PN)
            png=d.get("png","");f=f"{D}/kresby/{i}.jpg"
            if png.startswith("data:image/jpeg;base64,") and i in P:open(f,"wb").write(base64.b64decode(png.split(",",1)[1]))
            elif i not in P and os.path.exists(f):os.remove(f)
        s.out({"ok":1})
if __name__=="__main__":ThreadingHTTPServer(("127.0.0.1",PORT),Q).serve_forever()
