import http.server,json,os,sys
PORT=int(sys.argv[1]) if len(sys.argv)>1 else 8774
VF='volby.json' if PORT==8774 else 'volby-lightroom.json'
os.chdir(os.path.dirname(os.path.abspath(__file__)))
IDS={f['id'] for f in json.load(open('fotky.json'))}
class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(s):
        p=s.path.split('?')[0]
        if p=='/volby.json':
            if not os.path.exists(VF): open(VF,'w').write('{}')
            s.path='/'+VF; return super().do_GET()
        if p in('/','/index.html','/fotky.json') or (p.startswith('/n/') and '..' not in p): return super().do_GET()
        s.send_error(404)
    def end_headers(s): s.send_header('Cache-Control','no-cache'); super().end_headers()
    def do_POST(s):
        if s.path!='/volba' or s.headers.get('Content-Type')!='application/json' or s.headers.get('Host')!='127.0.0.1:%d'%PORT : return s.send_error(403)
        d=json.loads(s.rfile.read(min(int(s.headers['Content-Length']),5000)))
        if d['id'] not in IDS or d['v'] not in('','fotober','moje','lightroom'): return s.send_error(400)
        try:v=json.load(open(VF))
        except OSError:v={}
        if d['v']:v[d['id']]=d['v']
        else:v.pop(d['id'],None)
        json.dump(v,open(VF+'.t','w'));os.replace(VF+'.t',VF);s.send_response(204);s.end_headers()
    def log_message(s,*a):pass
class S(http.server.ThreadingHTTPServer): request_queue_size=256
S(('127.0.0.1',PORT),H).serve_forever()
