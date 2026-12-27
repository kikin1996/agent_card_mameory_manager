"""Editor fotek od Fotoberu: http://127.0.0.1:8776"""
import http.server,json,os,math,threading,time
from uprava import KL
PORT=8776;H=os.path.dirname(os.path.abspath(__file__));os.chdir(H);F={f['id'] for f in json.load(open('fotky.json'))};LK=threading.Lock()
def zapis(n,d):
    with open(n+'.t','w') as f:json.dump(d,f,ensure_ascii=False,indent=1)
    os.replace(n+'.t',n)
class S(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
    def end_headers(s):s.send_header('Cache-Control','no-cache');super().end_headers()
    def do_GET(s):
        p=s.path.split('?')[0]
        if p in('/rozdelane.json','/ulozeno.json') and not os.path.exists(H+p):
            s.send_response(200);s.send_header('Content-Type','application/json');s.end_headers();s.wfile.write(b'{}');return
        if p in('/','/fotky.json','/rozdelane.json','/ulozeno.json') or(p.startswith('/n/') and '..' not in p):return super().do_GET()
        s.send_error(404)
    def do_POST(s):
        if s.headers.get('Content-Type')!='application/json' or s.headers.get('Host')!='127.0.0.1:%d'%PORT:return s.send_error(403)
        try:
            d=json.loads(s.rfile.read(min(int(s.headers['Content-Length']),300000)));c={}
            for i,p in d.items():
                assert i in F;c[i]={k:float(v) for k,v in p.items() if k in KL and v}
                assert all(math.isfinite(v) and abs(v)<=2 for v in c[i].values())
            with LK:
                if s.path=='/rozdelane':zapis('rozdelane.json',c)
                elif s.path=='/uloz':zapis('rozdelane.json',c);zapis('ulozeno.json',{'cas':time.strftime('%d.%m.%Y %H:%M:%S'),'nastaveni':c})
                else:return s.send_error(404)
            s.send_response(204);s.end_headers()
        except Exception as e:s.send_error(400,type(e).__name__)
class V(http.server.ThreadingHTTPServer):request_queue_size=256
if __name__=='__main__':V(('127.0.0.1',PORT),S).serve_forever()
