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
def glass(m):
    """kde muze byt sklo: okna, prosklene dvere a to, co segmentace pozna rovnou jako venek"""
    return np.clip(sum(m[k] for k in("win","door","sky","build","ground"))*(1-m["cur"]),0,1).astype(np.float32)
def context(h,m,ext):
    """priznaky okoli na cca 1500 px"""
    l=np.log2(lum(h)+1e-5).astype(np.float32);room=(m["win"]<.3)&(m["sky"]<.3)&(m["lamp"]<.3);room=room if room.mean()>.05 else np.ones_like(room);p5,p50,p95=np.percentile(l[room][::7],[5,50,95]);l=np.clip(l-p50,-9,7)
    o=np.full(l.shape,1.,np.float32);lc=l if ext else (l-np.clip(bl(cv2.dilate(glass(m),np.ones((7,7))),2)*1.2,0,1)*np.maximum(l-.8,0)).astype(np.float32);F=[bl(lc,s) for s in(6,22,80,240)]+[o*(p5-p50),o*(p95-p50),o*float(ext)]+[m[k].astype(np.float32) for k in K]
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
def view(s,h,f,g,m,P,info,clip,G):
    """vyhled za sklem jako samostatna expozice: kazde okno zvlast, ramy zustavaji v expozici mistnosti"""
    w=glass(m);pl=lambda Q:cv2.fillPoly(np.zeros(g.shape,np.uint8),[np.round(np.array(q)*[g.shape[1],g.shape[0]]).astype(np.int32) for q in Q],1)>0
    ven=pl(P["ven"]) if P.get("ven") else None   # rucni masky: ven = otevreny pruchod ven, nesklo = sem vyhled nepatri
    if ven is not None:w=np.where(ven,1,w*(cv2.dilate(ven.astype(np.uint8),np.ones((31,31)))==0)).astype(np.float32)
    n,lb,st,_=cv2.connectedComponentsWithStats(cv2.dilate((w>.5).astype(np.uint8),np.ones((9,9))));Tm=np.full(g.shape,9.,np.float32);cm=np.zeros(g.shape,np.float32);O=[];c=np.arange(-6.95,7,.1);tt=lambda a:(np.log(a[...,0]+1e-5)-np.log(a[...,2]+1e-5))/2
    for i in range(1,n):
        R=lb==i;v=g[R&(w>.6)]
        if v.size<.0008*g.size:continue
        b_=v[v>.8];t=float(np.percentile(b_,80)) if b_.size>.0004*g.size else 0
        if t<1.3 or b_.size<.2*v.size:continue      # neni to pohled na denni svetlo (vnitrni dvere, odraz lampy)
        H_=np.histogram(v,np.arange(-7,7.1,.1))[0];H_=np.convolve(H_,np.exp(-np.linspace(-2,2,9)**2),"same")[:len(c)]/v.size;hi=min(t-.9,2.2)
        def val(lo):
            b=None
            for k in np.flatnonzero((c[:len(H_)]>lo)&(c[:len(H_)]<hi)):
                d=min(H_[:k].max(),H_[k:].max());q=H_[k]/(d+1e-6)
                if d>.01 and (b is None or q<b[0]):b=(q,float(c[k]))
            return b
        b=val(-2)
        if b and b[1]<.3 and (np.median(v[v>b[1]])<1. or ((v>-.8)&(v<.6)).mean()>.3):b=val(.3)   # tmavy prah jen u opravdu tmavych ramu
        ok=b is not None and b[0]<.7
        wc=np.clip(m['win']+m['sky']+m['build']+m['ground'],0,1)[R&(w>.6)].mean();oc=(m['sky']+m['build']+m['ground'])[R&(w>.6)].mean()
        if ven is not None and ven[R].mean()>.5:ok=True
        if not ok and wc<.5 and (G[0]-G[1])/2-float(np.median(tt(s[R&(w>.6)&(g>.8)])))<.4:continue   # plne dvere
        if not ok and t<2.5:   # bez rozdilu jasu i barvy je to osvetlene kridlo dveri, ne vyhled
            q=R&(w>.6)&(g>.8);
            if (G[0]-G[1])/2-float(np.median(tt(s[q])))<.2:continue
        T=b[1] if ok else max(.6,min(1.2,hi))
        if P.get('T') and t>P['T']+.5:T=P['T'];ok=True
        
        if oc>.6 or (ven is not None and ven[R].mean()>.5):T=-4.;ok=True      # otevrena vrata primo ven: cele je to venek, zadny ram uvnitr
        rg=(cv2.dilate(R.astype(np.uint8),np.ones((25,25)))>0)&(lb==0)&(m["wall"]>.5)
        if ok and T>.3 and rg.sum()>200:   # zed hned vedle okna nesmi spadnout do vyhledu
            T=max(T,float(np.percentile(g[rg],80))+.35)
            if T>t-.6:continue
        Tm[cv2.dilate(R.astype(np.uint8),np.ones((7,7)))>0]=T;cm[R]=0 if ok else 1;O.append((t,b_.size,round(T,1),ok,i))
    if not O:return None
    Tk=[o[2] for o in O if o[3] and o[2]>0 and o[0]>3]
    if Tk:   # nejasne okno prevezme hranici od jasneho okna na stejne fotce
        for o in O:
            if not o[3]:q=lb==o[4];cm[q]=0;Tm[cv2.dilate(q.astype(np.uint8),np.ones((7,7)))>0]=max(Tk)
    t=float(np.average([o[0] for o in O],weights=[o[1] for o in O]));info["sklo"]=[round(t,1)]+[(round(o[0],1),o[2],bool(o[3])) for o in O]
    R=np.isin(lb,[o[4] for o in O]);w=w*R;k=w>.6
    gl=((w>.4)&(g>Tm)).astype(np.uint8);n,l2,st,_=cv2.connectedComponentsWithStats(1-gl,connectivity=4);hole=np.zeros_like(gl);lim=.002*gl.size
    for i in range(1,n):
        if st[i,4]<lim:
            q=l2==i
            if w[q].min()>.5:hole[q]=1
    # bile ramy: plati jen cele tabule skla; tenke svetle kousky jsou osviceny ram, klicka nebo retizek
    n,l2,st,_=cv2.connectedComponentsWithStats(gl,connectivity=4);keep=np.ones(g.shape,np.uint8);hull=np.zeros(g.shape,np.uint8);white=(Tm>.3)&(Tm<8);keep[white]=0
    for i in range(1,n):
        if st[i,4]<40:continue
        x,y,a_,b_=st[i,:4];sl=(slice(max(0,y-4),y+b_+4),slice(max(0,x-4),x+a_+4));q=(l2[sl]==i).astype(np.uint8);th=float(cv2.distanceTransform(cv2.copyMakeBorder(q,1,1,1,1,0),cv2.DIST_L2,3).max())
        if not white[sl][q>0].any():continue
        if th<4.5 or np.percentile(g[sl][q>0],70)<np.median(Tm[sl][q>0])+.35:continue
        qo=cv2.morphologyEx(q,cv2.MORPH_OPEN,np.ones((9,9)));q=np.minimum(q,cv2.dilate(qo,np.ones((3,3)))) if qo.sum()>.8*q.sum() else q   # bez tenkych vybezku do ramu
        keep[sl][cv2.dilate(q,np.ones((3,3)))>0]=1;c_=cv2.findContours(q,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0];z_=np.zeros_like(q);cv2.fillConvexPoly(z_,cv2.convexHull(np.concatenate(c_)),1)
        if q.sum()>.7*z_.sum():hull[sl][cv2.erode(z_,np.ones((3,3)))>0]=1
    hole=((hole>0)&(keep>0)).astype(np.uint8);keep=np.maximum(keep,hull)
    # bila venku: z neprepalenych svetlych ploch; prepalena obloha barvu nema
    q=k&(g>Tm+.3)&(clip<.05);gw=np.zeros(2)
    if q.sum()>300:
        q&=g>np.percentile(g[q],50);gw=np.array([float(np.median(np.log((s[...,i][q]+1e-5)/(s[...,1][q]+1e-5)))) for i in(0,2)])
    T_=np.clip((gw[0]-gw[1])/2,-.35,.25)*.8;u=np.clip(gw.sum()/2,-.05,.05);info["sklo_wb"]=[round(float(x),2) for x in gw]
    sz=f.shape[::-1];U=lambda x:cv2.resize(x.astype(np.float32),sz,interpolation=1);W_=U(ss(bl(cv2.dilate(w,np.ones((5,5))),1.5),.3,.7));Tf=cv2.resize(Tm,sz,interpolation=0)
    Th=U(bl(hull.astype(np.float32),.8));e=np.maximum(ss(f,Tf-.3,Tf+.4)*U(bl(keep.astype(np.float32),.8)),Th*ss(f,Tf-1.3,Tf-.8))
    if cm.any():   # ram a vyhled stejne svetle: rozlisi je barva svetla (venku denni, uvnitr lampa)
        a,b=float(G[0]-G[1])/2,float(gw[0]-gw[1])/2;p=(bl(tt(s).astype(np.float32),2)-a)/(b-a-1e-3) if a-b>.2 else np.zeros(g.shape,np.float32);p=np.maximum(ss(p,.4,.75),ss(g,Tm+1,Tm+1.6)).astype(np.float32);p=np.clip(up(g,f,p,3,.01),0,1);cf_=U(cm);e=e*(1-cf_*(1-p))
    M=(W_*np.maximum(e,U(hole)*(1-U(cm)))).astype(np.float32)
    if P.get('nesklo'):M=M*(1-U(bl(pl(P['nesklo']).astype(np.float32),1.)))
    if ven is not None:M=np.maximum(M*(1-U(ven)),U(bl(ven.astype(np.float32),.8)))
    Y=P.get("win",.72)*np.exp2(P.get("wink",.8)*(f-t));Y=np.where(Y<.6,Y,.6+.36*(1-np.exp(-(Y-.6)/.36)));Lv=np.where(Y>.008856,116*np.cbrt(Y)-16,903.3*Y).astype(np.float32)
    info['den']=float(np.clip((gw[0]-gw[1])/2,-.6,.3));return M,Lv,np.array([T_+u,u-T_]),Tf
# jednotny vzhled zakazky (zpetna vazba 8. 12. 2026: ani presvetlene, ani vybledle)
GX=np.array([0,8,20,35,50,62,72,80,88,100.]);GY=np.array([0,3.5,12,27,44.5,59.5,72,81,88.5,95.5])
BILA=dict(inter=80.,ext=88.)
def grade(a,m,ext,Mw,P,info):
    h,w=a.shape[:2];l=cv2.resize(a,m["win"].shape[::-1],interpolation=3) if a.shape[:2]!=m["win"].shape else a;L,C=l[...,0],np.hypot(l[...,1],l[...,2])
    # 1) bila kotva: bile steny a strop (venku nejsvetlejsi plochy krome oblohy) maji na vsech fotkach stejny jas
    if ext:q=m["sky"]<.2;ref=float(np.percentile(L[q],95)) if q.mean()>.05 else 88.
    else:
        q=(np.clip(m["wall"]+m["ceil"],0,1)>.6)&(m["win"]<.2)&(C<9)&(L>52);q=q if q.mean()>.06 else (m["win"]<.3)&(m["lamp"]<.3);ref=float(np.percentile(L[q],60 if (q&(C<9)).mean()>.06 else 80))
    tg=P.get("bila",BILA["ext" if ext else "inter"]);inv=float(np.interp(tg,GY,GX));g=float(np.clip(math.log(inv/100)/math.log(np.clip(ref/100,.3,.97)),.62,1.45));x=np.linspace(0,100,1001);lut=np.interp(100*np.power(x/100,g),GX,GY);lut=cv2.GaussianBlur(np.pad(lut,60,mode="reflect",reflect_type="odd").astype(np.float32)[:,None],(1,81),18)[60:-60,0];lut=np.clip(lut,0,96)
    N=np.interp(a[...,0],x,lut).astype(np.float32);M=0 if Mw is None else Mw;N=N*(1-M)+a[...,0]*M;info["bila"]=[round(ref,1),round(g,2)]
    # 2) sytost: barvy predmetu vic, bila zustava bila
    c=np.hypot(a[...,1],a[...,2]);cs=bl(c,max(1.,w/1200));hu=np.degrees(np.arctan2(a[...,2],a[...,1]))%360;warm=ss(hu,15,40)*(1-ss(hu,95,115));k=1+(P.get("barva",.28)+.1*warm)*ss(cs,2.5,8)*(1-.75*ss(cs,32,58));wl=0 if ext else cv2.resize(np.clip(m['wall']+m['ceil'],0,1).astype(np.float32),(w,h))*(1-ss(cs,14,24))*(1-M);k=1+(k-1)*(1-wl);f_=P.get('stena',0)*wl;k=k*(1-f_);a[...,1]*=k;a[...,2]*=k;a[...,0]=N;return a
def render(h,m,ext,P={},info=None,dev="cpu"):
    """h: linearni HDR v plnem rozliseni, m: masky na libovolne velikosti -> sRGB float 0..1"""
    info={} if info is None else info;raw=h.max(2);sat_=ss(raw/P.get('strop',float(np.percentile(raw[::4,::4],99.95))),.6,.9).astype(np.float32);h=h if P.get('dron') else cam(h);Hh,Ww=h.shape[:2];z=min(1,1500/max(Hh,Ww));s=np.maximum(cv2.resize(h,None,fx=z,fy=z,interpolation=3),0) if z<1 else h;m={k:cv2.resize(np.asarray(v,np.float32),s.shape[1::-1]) for k,v in m.items()}
    exf=None
    if not ext and not P.get("neodlesk"):
        fl=np.clip(m["floor"]-m.get("rug",0)-glass(m),0,1).astype(np.float32);k_=fl>.7
        if k_.mean()>.03:
            y_=lum(s)+1e-5;lg_=np.log2(y_).astype(np.float32);q_=k_.astype(np.float32);b_=bl(lg_*q_,7)/(bl(q_,7)+1e-3);rf=float(np.percentile(b_[k_],40));ex=np.maximum(b_-rf-.5,0)
            if ex[k_].max()>.4:
                tg=np.exp2(b_-.42*ex);mn=bl(cv2.erode(y_.astype(np.float32),np.ones((7,7))),4);v_=np.minimum(np.exp2(b_)-tg,.5*mn)*ss(ex,0,.5)*ss(fl,.4,.8);v_=np.maximum(v_,0).astype(np.float32);q2=k_&(ex>np.percentile(ex[k_],90));c_=np.median(s[q2],0);c_=c_/lum(c_)
                V=np.clip(up(lg_,np.log2(lum(h)+1e-5).astype(np.float32),v_,6,.4),0,None);V=np.minimum(V,.65*lum(h))*P.get('vk',.7);exf=ss(ex,.25,1.3)*ss(fl,.4,.8);h=np.maximum(h-V[...,None]*c_.astype(np.float32),.04*h);s=np.maximum(cv2.resize(h,s.shape[1::-1],interpolation=3),0) if z<1 else h;info["odlesk"]=round(float(ex[k_].max()),1)
    l,p50,C=context(s,m,ext);n,G=neutral(s,m,ext)
    if P.get('bod'):   # bila podle konkretniho bileho predmetu (x,y 0..1)
        y_,x_=int(P['bod'][1]*s.shape[0]),int(P['bod'][0]*s.shape[1]);v=np.median(s[y_-12:y_+12,x_-12:x_+12].reshape(-1,3),0)+1e-6;G=np.array([np.log(v[0]/v[1]),np.log(v[2]/v[1])]);n=np.ones_like(n)*G.astype(np.float32)
    info["svetlo"]=[round(float(x),3) for x in G];Y=lum(h);f=np.clip(np.log2(np.maximum(Y,0)+1e-5)-p50,-9,7).astype(np.float32)
    if not ext and P.get("ev"):f=f+P["ev"]
    cf=C;Mw=None;gl0=np.clip(np.log2(lum(s)+1e-5)-p50,-9,7).astype(np.float32)
    if not ext:
        v=view(s,h,f,gl0,m,P,info,cv2.resize(sat_,s.shape[1::-1],interpolation=3),G)
        if v is not None:Mw,Lv,gw,Tw=v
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
    if ext and (m["sky"]>.6).mean()>.02:   # obloha: svetla a prirozena, bez dramatu
        M=np.clip(up(gl0,f,m["sky"],4,.01),0,1);M=ss(M,.25,.75);md=np.median(gl0[m["sky"]>.6]);L=L*(1-M)+M*(np.clip(88+7*(f-md),60,97))
    if not ext:L=np.where(L>88,88+9*(1-np.exp(-(L-88)/9)),L).astype(np.float32)   # zadne prepalene odrazy
    if Mw is not None:
        L0=L;L=L*(1-Mw)+Lv*Mw;kz=max(1,round(Ww/1500));e_=np.ones((2*kz+1,)*2,np.uint8);hi_=cv2.dilate(Mw,e_);lo_=cv2.erode(Mw,e_);band=np.clip(hi_-lo_,0,1)
        # hrana sklo/ram: prechodove pixely nesmi byt tmavsi nez obe strany (zadne obtazene linky)
        A_=(lo_>.95).astype(np.float32);B_=((hi_<.05)&(f>Tw-2.5)).astype(np.float32);q_=2.*kz;mA,mB=[bl(x*L,q_)/(bl(x,q_)+1e-4) for x in(A_,B_)];band*=ss(bl(A_,q_),.02,.1)*ss(bl(B_,q_),.02,.1);L=np.where(f>Tw-.8,np.maximum(L,band*(np.minimum(mA,mB)-2)),L).astype(np.float32)
    # barva: lokalni neutralizace svetla, pak odstin a sytost podle dodavatele
    nf=cv2.resize(n,(Ww,Hh))
    if Mw is not None:nf=nf*(1-Mw[...,None])+Mw[...,None]*np.array(gw,np.float32)/.92
    k=P.get("wb",.92);x=h*np.exp(-k*np.stack([nf[...,0],0*nf[...,0],nf[...,1]],-1)).astype(np.float32);
    if not ext:   # michane svetlo: modry nadech od okna na svetlych plochach = denni svetlo, ne barva materialu
        r_,b_=np.log((x[...,0]+1e-6)/(x[...,1]+1e-6)),np.log((x[...,2]+1e-6)/(x[...,1]+1e-6));t_=(r_-b_)/2;u_=(r_+b_)/2;dl=k*(nf[...,0]-nf[...,1])/2-(min((gw[0]-gw[1])/2,info['den']) if Mw is not None else -.3);dl=np.clip(dl+.05,0,.65);c_=-np.minimum(np.maximum(-t_,0),dl)*ss(L,24,46)*(1-ss(np.abs(u_),.12,.3))*((1-Mw) if Mw is not None else 1-cv2.resize(m['wall'],(Ww,Hh)))
        x*=np.exp(-np.stack([c_,0*c_,-c_],-1)).astype(np.float32);del r_,b_,t_,u_
    Yt=np.where(L>8,((L+16)/116)**3,L/903.3);x*=(Yt/np.maximum(lum(x),1e-7))[...,None];
    a=cv2.cvtColor(np.clip(x,0,1.6).astype(np.float32),cv2.COLOR_LRGB2LAB);A,B=a[...,1],a[...,2];c=np.hypot(A,B);t=np.degrees(np.arctan2(B,A))%360/30;i=t.astype(np.int32)%12;w=t-np.floor(t);S,D=np.array(COL["sat"],np.float32),np.array(COL["hue"],np.float32);D[6:]=0
    q=ss(bl(c,max(1.,Ww/900)),2,26);sc=1+(S[i]*(1-w)+S[(i+1)%12]*w-1)*q;dh=np.radians(D[i]*(1-w)+D[(i+1)%12]*w)*q
    hu=(np.degrees(np.arctan2(B,A)))%360;tl=ss(hu,125,150)*(1-ss(hu,225,245))*ss(c,2,4);sc=1+(sc-1)*(1-.7*ss(c,25,50)*(sc>1));sc=np.where(sc<1,1+(sc-1)*ss(L,40,60),sc)
    if not ext:   # bile steny a strop bez nadechu, barevne steny nechat byt
        gl=cv2.resize(L.astype(np.float32),s.shape[1::-1],interpolation=3)/100;M=np.clip(up(gl,(L/100).astype(np.float32),np.clip(m["ceil"]+m["wall"],0,1)*(1-np.clip(m["win"],0,1)),5,.002),0,1);cs=bl(c,max(2.,Ww/500));sc*=1-P.get("desat",.55)*M*(1-ss(cs,6,13))*(1-tl)
    blue=ss(hu,215,245)*(1-ss(hu,325,345));cb=bl(c,max(1.5,Ww/500))
    sc*=1-.85*blue*(1-ss(cb,20,43))*(.12+.88*ss(L,52,70));sc*=1-.25*(1-ss(cb,2,14))*(1-tl)
    if Mw is not None:sc=(sc*(1-Mw)+Mw*P.get('winsat',1.))*(1-.8*band);dh=dh*(1-Mw)   # vyhled: skutecne barvy, bez tabulky odstinu
    if not ext:fl=cv2.resize(m['floor'],(Ww,Hh));sc=sc*(1-.85*fl*ss(L,55,80)*ss(hu,140,165)*(1-ss(hu,300,320))*(1-ss(cb,30,50)))   # odlesk okna na podlaze
    sc=sc*(1-.95*bl(sat_,1.))   # kde je prepaleny uz RAW, barva neni skutecna
    cm=ss(L,0,12)*(1-.6*ss(L,92,100));c=c*sc*cm*P.get("sat",1.);ye=ss(hu,62,80)*(1-ss(hu,112,125));kn=64-22*ye;c=np.where(c>kn,kn+(c-kn)*(.5-.25*ye),c);t=np.arctan2(B,A)+dh
    a=np.stack([L,c*np.cos(t),c*np.sin(t)],-1).astype(np.float32)
    if exf is not None:   # ve zbytku odlesku vratit podlaze jeji barvu a stahnout jas k okoli
        la=cv2.resize(a,s.shape[1::-1],interpolation=3);k_=(m["floor"]>.7)&(exf<.1)&(la[...,0]>25)&(la[...,0]<85)
        if k_.sum()>800:
            fa,fb=[float(np.median(la[...,i][k_])) for i in(1,2)];lm=float(np.percentile(la[...,0][k_],60));E_=np.clip(cv2.resize(up(la[...,0]/100,(a[...,0]/100).astype(np.float32),exf.astype(np.float32),5,.01),(Ww,Hh)),0,1)
            bs=bl(la[...,0],5);q_=cv2.resize(bs,(Ww,Hh));d_=a[...,0]-q_;a[...,0]-=E_*(P.get('lk',.2)*np.maximum(q_-lm-4,0)+.0*d_);ld=np.log2(lum(h)+1e-4).astype(np.float32);ld=bl(ld,max(.6,Ww/5000));ld-=bl(ld,max(6.,Ww/90));a[...,0]+=E_*P.get('dk',1.5)*np.clip(ld,-.6,.4)*ss(q_,lm-4,lm+12);g_=E_*P.get('gk',.45);a[...,1]=a[...,1]*(1-g_)+g_*fa*.85;a[...,2]=a[...,2]*(1-g_)+g_*fb*.85
    a=grade(a,m,ext,Mw,P,info)
    if P.get("nebe",1):
        import nebe;al=None;U=lambda x:cv2.resize(x.astype(np.float32),(Ww,Hh))
        if ext and (m["sky"]>.6).mean()>.01:
            k_=m["sky"]>.8;q_=k_.astype(np.float32);yl=cv2.resize(a[...,0],s.shape[1::-1],interpolation=3);yl=((yl+16)/116)**3;O_=U((bl(yl*q_,40)+.0005*np.median(yl[k_]))/(bl(q_,40)+.0005));hz=P.get("hor",.5);yy=np.arange(gl0.shape[0])[:,None]/gl0.shape[0]
            tr=np.clip(m["green"],0,1)*(1-ss(yy,hz-.04,hz+.01))*ss(bl(m["sky"].astype(np.float32),110),.02,.08)*(0 if P.get('dron') or P.get('bezvetvi') else 1);hard=np.clip(m["build"]+m["ground"],0,1);R_=np.clip(ss(m["sky"],.35,.65)+ss(tr,.2,.5),0,1)*(1-ss(hard,.45,.7));core=ss(U(cv2.erode(m["sky"].astype(np.float32),np.ones((9,9)))),.8,.95)
            rt=((a[...,0]+16)/116)**3/np.maximum(O_,.05);ca=np.hypot(a[...,1],a[...,2]);al=U(R_)*np.maximum(np.clip((rt-.14)/.76,0,1),core*ss(rt,.45,.88))*(1-ss(ca,14,24)*(1-core*ss(rt,.5,.7)))
        elif Mw is not None and m.get("wsky") is not None and (m["wsky"]>.6).mean()>.0004:
            ms=cv2.resize(Mw,s.shape[1::-1],interpolation=3);vw=ms>.9;k_=(m["wsky"]>.6)&vw;sm=cv2.GaussianBlur(np.square(gl0-bl(gl0,2)),(0,0),2)<.0012
            if k_.sum()>.0007*k_.size:
                ts=float(np.percentile(gl0[k_],60))
                if ts>np.percentile(gl0[vw],88)-.45 and ts>2.4:   # nebe je vzdy nejsvetlejsi cast vyhledu
                    lc=np.stack([np.log((s[...,i]+1e-5)/(s[...,1]+1e-5)) for i in(0,2)],-1);c0=np.median(lc[k_],0);ex_=vw&sm&(np.abs(gl0-ts)<.5)&((np.linalg.norm(lc-c0,axis=-1)<.16)|(cv2.resize(sat_,s.shape[1::-1],interpolation=3)>.6));ex_=cv2.morphologyEx(ex_.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5)));n_,l_,st_,_=cv2.connectedComponentsWithStats(ex_);W2=m["wsky"].copy()
                    for i_ in range(1,n_):
                        if st_[i_,4]>.00035*k_.size:W2[cv2.dilate((l_==i_).astype(np.uint8),np.ones((9,9)))>0]=1
                    al=U(ss(bl(W2.astype(np.float32),1.),.35,.65))*Mw*ss(f,ts-1.6,ts-.6)
        if al is not None:a=nebe.put(a,al.astype(np.float32),P.get("fw",.5)*max(Hh,Ww),P.get("hor",.5),P.get("az",.2));info["nebe"]=round(float(al.mean()*100),1)
    return a

def finish(a,half=False):
    """mikrokontrast a doostreni jen na hranach, jemne cisteni barevneho sumu; vstup Lab"""
    L=a[...,0].copy();u=.7 if half else 1.
    for i in(1,2):a[...,i]=cv2.bilateralFilter(a[...,i],5,5,2)
    g=cv2.GaussianBlur(L,(0,0),1.2);e=cv2.GaussianBlur(np.abs(cv2.Laplacian(g,cv2.CV_32F)),(0,0),2);k=ss(e,.35,1.5);flat=1-k;sm=cv2.bilateralFilter(L,5,3.,2.);L=L*(1-.6*flat)+sm*.6*flat
    d=L-cv2.GaussianBlur(L,(0,0),u);d2=L-cv2.GaussianBlur(L,(0,0),u*5);a[...,0]=np.clip(L+k*(.75*np.clip(d,-6,6)+.12*np.clip(d2,-12,12)),0,100);return np.clip(cv2.cvtColor(a,cv2.COLOR_LAB2RGB),0,1)
