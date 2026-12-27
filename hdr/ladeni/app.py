"""Ladeni fotek Bendl: http://127.0.0.1:8773 . Zaklad je vzdy nedotcena zaloha v zalohy/bendl."""
import http.server,json,os,threading,cv2,numpy as np
H=os.path.dirname(os.path.abspath(__file__));B=os.path.expanduser('~/Desktop/2026-Plocha/12/Bendl/');Z=os.path.join(H,'../../zalohy/bendl');N=H+'/nastaveni.json';F={f['id']:f for f in json.load(open(H+'/fotky.json'))};LK=threading.Lock()
KL=('ev','kontrast','svetla','stiny','bila','cerna','teplota','odstin','sytost','zivost','ostrost')
def uprav(x,p):
    """stejna matematika jako shader v index.html; x = RGB 0..1"""
    W=np.array([.2126,.7152,.0722],np.float32);l=np.power(x,2.2)*np.array([np.exp(.25*p['teplota']),np.exp(-.18*p['odstin']),np.exp(-.25*p['teplota'])],np.float32)*2**p['ev']
    if p['ev']>0:s=np.where(l<.7,l,.7+.3*(1-np.exp(-(l-.7)/.3)));l=l+(s-l)*min(1,p['ev']*2)
    c=np.power(np.maximum(l,0),1/2.2);L=np.maximum((c*W).sum(-1,keepdims=True),1e-4);m=np.minimum(L,1)
    T=m+p['stiny']*1.3*m*(1-m)**3+p['svetla']*1.3*m**3*(1-m)+p['bila']*.15*m**4+p['cerna']*.15*(1-m)**6*np.minimum(1,m*8)+p['kontrast']*1.6*(m-.5)*m*(1-m)
    c=c*(np.maximum(T,0)/m*1.);c=np.where(L>1,c/L*m,c) if p['ev']>0 else c
    Y=(c*W).sum(-1,keepdims=True);ch=c.max(-1,keepdims=True)-c.min(-1,keepdims=True);c=Y+(c-Y)*(1+p['sytost']+p['zivost']*(1-np.clip(ch*2,0,1)));return np.clip(c,0,1)
def vykresli(i,zk,p):
    f=F[i];im=cv2.imread(os.path.join(Z,zk,i+'.jpg'));h,w=im.shape[:2];o=np.empty_like(im)
    for y in range(0,h,512):o[y:y+512]=(uprav(im[y:y+512,:,::-1].astype(np.float32)/255,p)[...,::-1]*255+.5).astype(np.uint8)
    if p['ostrost']:
        g=o.astype(np.float32);b=cv2.GaussianBlur(g,(0,0),max(h,w)/2000);o=np.clip(g+(g-b)*p['ostrost'],0,255).astype(np.uint8)
    k=3400/max(h,w);z=cv2.resize(o,(round(w*k),round(h*k)),interpolation=cv2.INTER_AREA)
    for d,q,a in(('původní velikost',95,o),('zmenšená velikost',90,z)):
        t=os.path.join(B,f['job'],d,f['rel']);ok,e=cv2.imencode('.jpg',a,[1,q]);assert ok and os.path.isdir(os.path.dirname(t))
        open(t+'.part','wb').write(e.tobytes());os.replace(t+'.part',t)
class S(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a):super().__init__(*a,directory=H)
    def log_message(s,*a):pass
    def end_headers(s):s.send_header('Cache-Control','no-store');super().end_headers()
    def do_POST(s):
        if s.headers.get('Content-Type')!='application/json':s.send_error(415);return
        d=json.loads(s.rfile.read(min(int(s.headers['Content-Length']),200000)))
        try:
            with LK:
                if s.path=='/nastaveni':json.dump(d,open(N+'.t','w'));os.replace(N+'.t',N)
                elif s.path=='/uloz':
                    i=d['id'];assert i in F and d['zaklad'] in F[i]['zaklady'];vykresli(i,d['zaklad'],{k:float(np.clip(float(d['p'].get(k,0)),-2,2)) for k in KL})
                else:raise ValueError
            s.send_response(204);s.end_headers()
        except Exception as e:s.send_error(500,type(e).__name__)
if __name__=='__main__':http.server.ThreadingHTTPServer(('127.0.0.1',8773),S).serve_forever()
