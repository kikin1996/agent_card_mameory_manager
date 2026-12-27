"""HDR_STYLE_PROFILE: prevod HDR sceny do stylu dodavatele. Jen tonova krivka podle okoli + barvy, zadne generovani obsahu."""
import os,json,math,cv2,numpy as np,torch
H=os.path.dirname(os.path.abspath(__file__));W=np.array([.2126,.7152,.0722],np.float32)
lum=lambda a:a[...,0]*W[0]+a[...,1]*W[1]+a[...,2]*W[2]
K=[]   # zamerne bez trid predmetu: krivka smi zaviset jen na svetle, jinak by menila barvu ramu apod.
bl=lambda x,s:cv2.GaussianBlur(x,(0,0),s,borderType=cv2.BORDER_REFLECT)
CMX=np.array(json.load(open(H+"/color_v1.json")),np.float32)
def cam(h):
    """barvy podle fotaku; misto orezu zapornych hodnot mekke priblizeni k sede"""
    x=cv2.transform(h.astype(np.float32),CMX);y=np.maximum(lum(x),1e-7);mn=x.min(2);t=np.clip((y-.06*y)/np.maximum(y-mn,1e-7),0,1);return np.maximum(y[...,None]+(x-y[...,None])*t[...,None],1e-7)
def neutral(h,m,ext):
    """lokalni barva svetla podle bilych sten a stropu -> log(r/g), log(b/g) na malem obrazku"""
    s=300/max(h.shape[:2]);l=np.maximum(cv2.resize(h,None,fx=s,fy=s,interpolation=3),1e-6);Y=lum(l);c=np.stack([np.log(l[...,0]/l[...,1]),np.log(l[...,2]/l[...,1])],-1).astype(np.float32)
    g=lambda k:cv2.resize(m[k],l.shape[1::-1],interpolation=3)
    w=(g("ceil")+.5*g("wall"))*(1-g("win"))*(1-np.clip(g("lamp")*2,0,1)) if not ext else np.zeros(Y.shape,np.float32)
    w=w*(Y>np.percentile(Y,15));w=w.astype(np.float32)
    if w.sum()<.02*w.size:
        z=np.zeros(Y.shape+(2,),np.float32);return z,np.zeros(2)
    cw=g("ceil")*(w>0);ref=cw if cw.sum()>.03*w.size else w
    G=np.array([np.average(np.clip(c[...,i],-1.5,1.5),weights=ref) for i in(0,1)])
    for _ in range(4):
        d=np.linalg.norm(c-G,axis=-1);q=ref*np.exp(-(d/.18)**2);G=(c*q[...,None]).sum((0,1))/(q.sum()+1e-6)
    q=(w*np.exp(-(np.linalg.norm(c-G,axis=-1)/.16)**2)).astype(np.float32);e=.004
    # barva svetla smi jit jen po ose modra-oranzova; zeleny/tyrkysovy odstin je barva materialu
    day=((g('win')>.5)&(Y>2.5*np.median(Y))).mean()>.004;lo=-.3 if day else -.05
    def loc(v):
        t=np.clip((v[...,0]-v[...,1])/2,lo,.75);u=np.clip((v[...,0]+v[...,1])/2,-.06,.06);return np.stack([t+u,u-t],-1)
    G=loc(G);c=loc(c).astype(np.float32)
    f=bl(c*q[...,None],18);n=bl(q,18);F=bl(c*q[...,None],60);N=bl(q,60);F=(F+e*G)/(N[...,None]+e);return ((f+.04*F)/(n[...,None]+.04)).astype(np.float32),G
def context(h,m,ext):
    """priznaky okoli na cca 1500 px"""
    l=np.log2(lum(h)+1e-5).astype(np.float32);room=(m["win"]<.3)&(m["sky"]<.3)&(m["lamp"]<.3);room=room if room.mean()>.05 else np.ones_like(room);p5,p50,p95=np.percentile(l[room][::7],[5,50,95]);l=np.clip(l-p50,-9,7)
    o=np.full(l.shape,1.,np.float32);F=[bl(l,s) for s in(6,22,80,240)]+[o*(p5-p50),o*(p95-p50),o*float(ext)]+[m[k].astype(np.float32) for k in K]
    return l.astype(np.float32),float(p50),np.stack(F,-1).astype(np.float32)
class Net(torch.nn.Module):
    def __init__(s,n=7+len(K),w=48):
        super().__init__();s.f=torch.nn.Sequential(torch.nn.Linear(n+1,w),torch.nn.SiLU(),torch.nn.Linear(w,w),torch.nn.SiLU(),torch.nn.Linear(w,1));s.a=torch.nn.Parameter(torch.tensor([.75,.55]))
        s.register_buffer("sc",torch.tensor([1/3.]*5+[1/4.,1/3.,1.]+[1.]*len(K)))
    def forward(s,l,c):
        x=torch.cat([l[:,None],c],1)*s.sc;return torch.sigmoid(s.a[0]+s.a[1]*l+s.f(x)[:,0])
def tone(net,l,ctx,dev="cpu"):
    h,w=l.shape;o=np.empty((h,w),np.float32);net=net.to(dev).eval();st=300
    with torch.no_grad():
        for y in range(0,h,st):
            e=min(h,y+st);L=torch.from_numpy(l[y:e].reshape(-1)).to(dev);C=torch.from_numpy(ctx(y,e).reshape(-1,ctx.n)).to(dev);o[y:e]=net(L,C).cpu().numpy().reshape(e-y,w)
    return o
COL=json.load(open(H+"/style_color.json")) if os.path.exists(H+"/style_color.json") else None
_n=None
def net():
    global _n
    if _n is None:_n=Net();_n.load_state_dict(torch.load(H+"/style.pt",map_location="cpu"))
    return _n
def up(lg,fg,p,r,eps):
    b=lambda x:cv2.blur(x,(2*r+1,2*r+1));mi,mp=b(lg),b(p);a=(b(lg*p)-mi*mp)/(b(lg*lg)-mi*mi+eps);c=mp-a*mi;sz=fg.shape[::-1];return cv2.resize(b(a),sz)*fg+cv2.resize(b(c),sz)
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def render(h,m,ext,P={},info=None,dev="cpu"):
    """h: linearni HDR v plnem rozliseni, m: masky na libovolne velikosti -> sRGB float 0..1"""
    info={} if info is None else info;h=h if P.get('dron') else cam(h);Hh,Ww=h.shape[:2];z=min(1,1500/max(Hh,Ww));s=np.maximum(cv2.resize(h,None,fx=z,fy=z,interpolation=3),0) if z<1 else h;m={k:cv2.resize(np.asarray(v,np.float32),s.shape[1::-1]) for k,v in m.items()}
    if P.get("ev"):pass
    l,p50,C=context(s,m,ext);n,G=neutral(s,m,ext)
    if P.get('bod'):   # bila podle konkretniho bileho predmetu (x,y 0..1)
        y_,x_=int(P['bod'][1]*s.shape[0]),int(P['bod'][0]*s.shape[1]);v=np.median(s[y_-12:y_+12,x_-12:x_+12].reshape(-1,3),0)+1e-6;G=np.array([np.log(v[0]/v[1]),np.log(v[2]/v[1])]);n=np.ones_like(n)*G.astype(np.float32)
    info["svetlo"]=[round(float(x),3) for x in G];Y=lum(h);f=np.clip(np.log2(np.maximum(Y,0)+1e-5)-p50,-9,7).astype(np.float32)
    if not ext and P.get("ev"):f=f+P["ev"]
    cf=C
    class X:
        n=C.shape[-1]
        def __call__(s_,y,e):
            if z>=1:return np.ascontiguousarray(cf[y:e])
            ys=((np.arange(y,e)+.5)*cf.shape[0]/Hh-.5).astype(np.float32);xs=((np.arange(Ww)+.5)*cf.shape[1]/Ww-.5).astype(np.float32);mx,my=np.meshgrid(xs,ys);return np.concatenate([cv2.remap(cf[...,i:i+4],mx,my,1,borderMode=cv2.BORDER_REPLICATE).reshape(e-y,Ww,-1) for i in range(0,cf.shape[-1],4)],-1)
    L=tone(net(),f,X(),dev)*100;L=L+P.get("jas",0)
    ls=cv2.resize(L.astype(np.float32),s.shape[1::-1],interpolation=3);rm=(m["win"]<.3)&(m["sky"]<.3)&(m["lamp"]<.3);rm=rm if rm.mean()>.05 else np.ones_like(rm)
    if ext:   # snih a svetle fasady maji byt svetle
        hi=np.percentile(ls[rm],97);g_=float(np.clip(math.log(.91)/math.log(np.clip(hi/100,.3,.985)),.7,1.05))
    else:md=np.median(ls[rm]);g_=float(np.clip(math.log(P.get("mid",.72))/math.log(np.clip(md/100,.1,.95)),.72,1.12))
    L=100*np.power(np.clip(L/100,1e-4,1),g_);info["gama"]=round(g_,2)
    lg=100*np.power(np.clip(ls/100,1e-4,1),g_);b0=float(np.clip(np.percentile(lg[rm],1.5)-(7 if ext else 8),0,16 if ext else 10));L=L-b0*np.square(np.clip(1-L/68,0,1))/max((1-min(b0+7,60)/68)**2,.3);L=np.maximum(L,0)   # cerna zustava cerna
    gl0=np.clip(np.log2(lum(s)+1e-5)-p50,-9,7).astype(np.float32)
    if ext and (m["sky"]>.6).mean()>.02:   # obloha: svetla a prirozena, bez dramatu
        M=np.clip(up(gl0,f,m["sky"],4,.01),0,1);M=ss(M,.25,.75);md=np.median(gl0[m["sky"]>.6]);L=L*(1-M)+M*(np.clip(88+7*(f-md),60,97))
    if (m["win"]>.6).mean()>.002:   # denni svetlo za oknem ma vlastni vyvazeni bile
        k=m["win"]>.6;k&=gl0>np.percentile(gl0[k],70);c_=np.array([np.median(np.log((s[...,i][k]+1e-5)/(s[...,1][k]+1e-5))) for i in(0,2)]);base=cv2.resize(n,s.shape[1::-1]);t7=np.percentile(gl0[m['win']>.6],70);M=bl((ss(m["win"],.35,.75)*ss(gl0,t7-3.5,t7-1)).astype(np.float32),1.5)[...,None];d=np.clip(c_-G,-.6,.6)
        n=(base*(1-M)+M*(G+.8*d)).astype(np.float32);n=np.stack([up(gl0,cv2.resize(f,s.shape[1::-1],interpolation=3),n[...,i],3,.05) for i in(0,1)],-1).astype(np.float32)
    if not ext and (m["win"]>.6).mean()>.002:   # window pull: vyhled ztmavit a zvyraznit kresbu, ramy a zdi zustavaji
        w0=(ss(m["win"],.4,.8)*ss(gl0,.7,1.8)).astype(np.float32);M=(np.clip(up(gl0,f,ss(m["win"],.4,.8).astype(np.float32),3,.02),0,1)*ss(f,.7,1.8)).astype(np.float32)
        if (w0>.5).mean()>.001:
            ls=cv2.resize(L.astype(np.float32),s.shape[1::-1],interpolation=3);nb=lambda q:bl(ls*w0,q)/(bl(w0,q)+1e-3);b=cv2.resize(nb(14),(Ww,Hh));md=float(np.median(ls[w0>.5]));sh=float(np.clip(md-P.get("win",76),0,12));info["okna"]=[round(md),round(-sh,1)]
            L=L+M*np.where(b>20,np.clip(.8*(L-b),-22,10)-sh*(1-ss(L,90,99)*.6),0)
    # barva: lokalni neutralizace svetla, pak odstin a sytost podle dodavatele
    nf=cv2.resize(n,(Ww,Hh));k=P.get("wb",.92);x=h*np.exp(-k*np.stack([nf[...,0],0*nf[...,0],nf[...,1]],-1)).astype(np.float32);Yt=np.where(L>8,((L+16)/116)**3,L/903.3);x*=(Yt/np.maximum(lum(x),1e-7))[...,None];
    a=cv2.cvtColor(np.clip(x,0,1.6).astype(np.float32),cv2.COLOR_LRGB2LAB);A,B=a[...,1],a[...,2];c=np.hypot(A,B);t=np.degrees(np.arctan2(B,A))%360/30;i=t.astype(np.int32)%12;w=t-np.floor(t);S,D=np.array(COL["sat"],np.float32),np.array(COL["hue"],np.float32);D[6:]=0
    q=ss(c,3,14);sc=1+(S[i]*(1-w)+S[(i+1)%12]*w-1)*q;dh=np.radians(D[i]*(1-w)+D[(i+1)%12]*w)*q
    hu=(np.degrees(np.arctan2(B,A)))%360;tl=ss(hu,125,150)*(1-ss(hu,225,245))*ss(c,2,4);sc=1+(sc-1)*(1-.7*ss(c,25,50)*(sc>1));sc=np.where(sc<1,1+(sc-1)*ss(L,40,60),sc)
    if not ext:   # bile steny a strop bez nadechu, barevne steny nechat byt
        gl=cv2.resize(L.astype(np.float32),s.shape[1::-1],interpolation=3)/100;M=np.clip(up(gl,(L/100).astype(np.float32),np.clip(m["ceil"]+m["wall"],0,1)*(1-np.clip(m["win"],0,1)),5,.002),0,1);cs=bl(c,4);sc*=1-P.get("desat",.55)*M*(1-ss(cs,6,13))*(1-tl)
    blue=ss(hu,215,245)*(1-ss(hu,325,345));cb=bl(c,2.5)
    sc*=1-.85*blue*(1-ss(cb,20,43))*(.12+.88*ss(L,52,70));sc*=1-.45*(1-ss(cb,3,8))*(1-tl)
    cm=ss(L,0,12)*(1-.6*ss(L,92,100));c=c*sc*cm*P.get("sat",1.);ye=ss(hu,62,80)*(1-ss(hu,112,125));kn=64-22*ye;c=np.where(c>kn,kn+(c-kn)*(.5-.25*ye),c);t=np.arctan2(B,A)+dh
    a=np.stack([L,c*np.cos(t),c*np.sin(t)],-1).astype(np.float32);return a

def finish(a,half=False):
    """mikrokontrast a doostreni jen na hranach, jemne cisteni barevneho sumu; vstup Lab"""
    L=a[...,0].copy();u=.7 if half else 1.
    for i in(1,2):a[...,i]=cv2.bilateralFilter(a[...,i],5,5,2)
    g=cv2.GaussianBlur(L,(0,0),1.2);e=cv2.GaussianBlur(np.abs(cv2.Laplacian(g,cv2.CV_32F)),(0,0),2);k=ss(e,.35,1.5);flat=1-k;sm=cv2.bilateralFilter(L,5,3.,2.);L=L*(1-.6*flat)+sm*.6*flat
    d=L-cv2.GaussianBlur(L,(0,0),u);d2=L-cv2.GaussianBlur(L,(0,0),u*5);a[...,0]=np.clip(L+k*(.75*np.clip(d,-6,6)+.12*np.clip(d2,-12,12)),0,100);return np.clip(cv2.cvtColor(a,cv2.COLOR_LAB2RGB),0,1)
