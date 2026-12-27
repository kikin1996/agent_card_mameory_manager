"""HDR z RAW serii pro realitni fotky. Originaly se jen ctou."""
import os,sys,json,time,math,cv2,rawpy,numpy as np
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__))
R=os.path.expanduser("~/Desktop/2026-Plocha/12/Fornůsek Brno byty/")
W=np.array([.2126,.7152,.0722],np.float32)
lum=lambda a:(a[...,0]*W[0]+a[...,1]*W[1]+a[...,2]*W[2])
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def enc(x): x=np.clip(x,0,1);return np.where(x<=.0031308,12.92*x,1.055*np.power(np.maximum(x,1e-8),1/2.4)-.055).astype(np.float32)
def dec(x): return np.where(x<=.04045,x/12.92,np.power((x+.055)/1.055,2.4)).astype(np.float32)

def gainmaps(f):
    """korekce vinetace a barevneho stinu z DNG (OpcodeList2, GainMap)"""
    import struct
    b=open(os.path.join(R,f),"rb").read();E="<" if b[:2]==b"II" else ">";u=lambda o,t:struct.unpack_from(E+t,b,o)[0];st=[u(4,"I")];out=[];seen=set()
    while st:
        o=st.pop()
        if not o or o in seen:continue
        seen.add(o);n=u(o,"H")
        for i in range(n):
            e=o+2+12*i;tag,ty,c=u(e,"H"),u(e+2,"H"),u(e+4,"I")
            if tag==330:st+=[u(e+8,"I")] if c==1 else [u(u(e+8,"I")+4*j,"I") for j in range(c)]
            if tag in(51008,51009,51022):
                q=u(e+8,"I");k=struct.unpack_from(">I",b,q)[0];q+=4
                for _ in range(k):
                    i_,_,_,sz=struct.unpack_from(">4I",b,q);d=q+16
                    if i_==9:
                        top,left,bot,right,pl,pls,rp,cp,mv,mh=struct.unpack_from(">10I",b,d);sv,sh,ov,oh=struct.unpack_from(">4d",b,d+40);mp=struct.unpack_from(">I",b,d+72)[0]
                        out.append((tag,top,left,rp,cp,np.frombuffer(b,">f4",mv*mh*mp,d+76).reshape(mv,mh,mp).astype(np.float32)))
                    q=d+sz
        st.append(u(o+2+12*n,"I"))
    return out
def load(f,half,wb=None):
    with rawpy.imread(os.path.join(R,f)) as r:
        if f.lower().endswith(".dng"):
            v=r.raw_image_visible;bl=float(np.mean(r.black_level_per_channel))
            for tag,top,left,rp,cp,m in gainmaps(f):
                for cy,cx in ((0,0),(0,1),(1,0),(1,1)):
                    c=r.raw_pattern[cy,cx];c=1 if c==3 else c;t=v[cy::2,cx::2];G=cv2.resize(m[...,min(c,m.shape[2]-1)],t.shape[::-1],interpolation=cv2.INTER_LINEAR);v[cy::2,cx::2]=np.clip((t.astype(np.float32)-bl)*G+bl,0,r.white_level).astype(v.dtype)
        wb=wb or list(r.camera_whitebalance); flip=r.sizes.flip
        if wb[3]==0: wb[3]=wb[1]
        a=r.postprocess(gamma=(1,1),no_auto_bright=True,output_bps=16,user_wb=wb,half_size=half,user_flip=0,output_color=rawpy.ColorSpace.sRGB,highlight_mode=rawpy.HighlightMode.Clip)
    if f.lower().endswith('.rw2') and CM is not None:
        a=np.clip(cv2.transform(a.astype(np.float32),CM),0,65535).astype(np.uint16)
    return a,wb,flip
def preview(f):
    with rawpy.imread(os.path.join(R,f)) as r: t=r.extract_thumb()
    return cv2.imdecode(np.frombuffer(t.data,np.uint8),cv2.IMREAD_COLOR|cv2.IMREAD_IGNORE_ORIENTATION)

CM=np.array(json.load(open(H+'/color.json')),np.float32) if os.path.exists(H+'/color.json') else None
# --- objektiv: zkresleni odectene z korigovaneho nahledu fotaku
def lens(g):
    key=f"{g['model']}-{g['fl']}";p=H+"/lens.json";L=json.load(open(p)) if os.path.exists(p) else {}
    if key in L:return L[key]
    S,Dd=[],[]
    for q in [q for q in json.load(open(H+"/groups.json"))+[g] if f"{q['model']}-{q['fl']}"==key][:8]:
        a,_,_=load(q["files"][0],True);v=preview(q["files"][0])
        if v is None:continue
        a=(enc(a/65535.*2.5)*255).astype(np.uint8)[...,::-1];a=cv2.resize(a,(1500,round(1500*a.shape[0]/a.shape[1])),interpolation=3);v=cv2.resize(v,(1500,round(1500*v.shape[0]/v.shape[1])),interpolation=3)
        cl=cv2.createCLAHE(3,(8,8));s=cv2.SIFT_create(6000,contrastThreshold=.015)
        k1,d1=s.detectAndCompute(cl.apply(cv2.cvtColor(a,6)),None);k2,d2=s.detectAndCompute(cl.apply(cv2.cvtColor(v,6)),None)
        if d1 is None or d2 is None:continue
        for m,n in cv2.BFMatcher().knnMatch(d2,d1,k=2):
            if m.distance<.7*n.distance:
                x=np.array(k2[m.queryIdx].pt)-[v.shape[1]/2,v.shape[0]/2];y=np.array(k1[m.trainIdx].pt)-[a.shape[1]/2,a.shape[0]/2]
                if np.hypot(*(x-y))<90:S.append(x/900);Dd.append(y/900)
    S,Dd=np.array(S),np.array(Dd)
    def f(c):
        r=(S**2).sum(1)[:,None];return ((S*(c[0]+c[1]*r+c[2]*r*r+c[3]*r**3)+c[4:6]*.01-Dd)*900).ravel()
    o=least_squares(f,[1,0,0,0,0,0],loss="cauchy",f_scale=.7);e=np.hypot(*f(o.x).reshape(-1,2).T)
    L[key]=dict(c=o.x[:4].tolist(),n=len(S),med=float(np.median(e)));print("objektiv",key,L[key],flush=True)
    json.dump(L,open(p,"w"),indent=1);return L[key]

def verticals(img8,f):
    """naklon (pitch, roll), ktery srovna svislice"""
    h,w=img8.shape[:2];g=cv2.createCLAHE(2,(8,8)).apply(cv2.cvtColor(img8,cv2.COLOR_RGB2GRAY))
    l=cv2.createLineSegmentDetector().detect(g)[0]
    if l is None:return 0,0,0
    l=l.reshape(-1,2,2)-[w/2,h/2];d=l[:,1]-l[:,0];n=np.hypot(*d.T)
    k=(n>h*.06)&(np.abs(np.degrees(np.arctan2(d[:,0],np.abs(d[:,1])*1.0)))<28);l,n=l[k],n[k]
    if len(l)<5:return 0,0,len(l)
    def ang(p):
        M=rot(*p);q=np.concatenate([l/f,np.ones((len(l),2,1))],2)@M.T;q=q[...,:2]/q[...,2:];e=q[:,1]-q[:,0];return np.arctan(e[:,0]/(e[:,1]+1e-9*(e[:,1]==0)))
    best=None;wt=np.minimum(n,h*.5)
    for a in np.radians(np.arange(-14,14.1,.5)):
        for b in np.radians(np.arange(-5,5.1,.5)):
            s=(wt*np.exp(-(ang((a,b))/math.radians(.5))**2)).sum()-wt.sum()*.05*(abs(a)+abs(b))
            if best is None or s>best[0]:best=(s,a,b)
    o=least_squares(lambda p:np.sqrt(wt/h)*ang(p),best[1:],loss="cauchy",f_scale=math.radians(.15))
    p=o.x if np.abs(o.x-best[1:]).max()<math.radians(1.5) else best[1:]
    return float(p[0]),float(p[1]),int((np.abs(ang(p))<math.radians(.4)).sum())
def rot(a,b):
    return np.array([[math.cos(b),-math.sin(b),0],[math.sin(b),math.cos(b),0],[0,0,1]])@np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])

def geom(g,shape,M,f):
    """jedno premapovani: svislice + objektiv + orez na puvodni pomer stran"""
    h,w=shape[:2];c=np.array(lens(g)["c"]) if not g["drone"] else np.array([1,0,0,0.]);nr=math.hypot(*(1500,1500*min(h,w)/max(h,w)))/2;nr=900/1500*max(h,w)
    Mi=np.linalg.inv(M)
    def src(x,y):
        z=Mi[2,0]*x/f+Mi[2,1]*y/f+Mi[2,2];u=(Mi[0,0]*x/f+Mi[0,1]*y/f+Mi[0,2])/z*f;v=(Mi[1,0]*x/f+Mi[1,1]*y/f+Mi[1,2])/z*f
        r=(u*u+v*v)/nr**2;k=c[0]+c[1]*r+c[2]*r*r+c[3]*r**3;return u*k+w/2,v*k+h/2
    t=np.linspace(-1,1,60);ed=np.concatenate([np.c_[t,-1+0*t],np.c_[t,1+0*t],np.c_[-1+0*t,t],np.c_[1+0*t,t]])
    best=(0,0,0)
    for cy in np.linspace(-.3,.3,41)*h:
        for cx in np.linspace(-.12,.12,13)*w:
            lo,hi=.4,1.3
            for _ in range(11):
                s=(lo+hi)/2;X,Y=src(ed[:,0]*w/2*s+cx,ed[:,1]*h/2*s+cy);ok=(X>=1).all() and (Y>=1).all() and (X<=w-2).all() and (Y<=h-2).all();lo,hi=(s,hi) if ok else (lo,s)
            if lo-.0000003*(abs(cx)+abs(cy))>best[0]:best=(lo,cx,cy)
    s,cx,cy=best;INF['horizont']=round(.5-cy/s/h,3);y,x=np.mgrid[0:h,0:w].astype(np.float32);X,Y=src((x-w/2)*s+cx,(y-h/2)*s+cy)
    return X.astype(np.float32),Y.astype(np.float32),float(s)

INF={}
def merge(g,half):
    n=len(g["files"]);e=np.array(g["exp"]);order=np.argsort(e);mid=order[n//2];A=[None]*n
    A[mid],wb,flip=load(g["files"][mid],half)
    for i in range(n):
        if i!=mid:A[i]=load(g["files"][i],half,wb)[0]
    # skutecny pomer expozic merenim
    e=e/e[mid];sm=[a[::8,::8].astype(np.float32)/65535 for a in A];ee=e.copy()
    for s in (1,-1):
        seq=list(order[n//2:]) if s==1 else list(order[:n//2+1][::-1])
        for p,q in zip(seq,seq[1:]):
            m=(sm[p][...,1]>.02)&(sm[q][...,1]>.02)&(sm[p].max(2)<.85)&(sm[q].max(2)<.85);k=e[q]/e[p]
            if m.sum()>800:
                k2=np.median(sm[q][...,1][m]/sm[p][...,1][m]);k=k2 if .7<k2/k<1.4 else k
            ee[q]=ee[p]*k
    # zarovnani: kazda expozice na sousedni blizsi stredu, SIFT + homografie
    h,w=A[mid].shape[:2];z=min(1,3000/w);S=np.diag([z,z,1.]);sh=np.ones(n);mv=0.;bad=0
    def gr(a,x):
        y=cv2.resize(a[...,1],None,fx=z,fy=z,interpolation=3).astype(np.float32)/65535/x;return cv2.createCLAHE(4,(12,8)).apply((np.clip(y/(y+.12)*1.15,0,1)*255).astype(np.uint8))
    sf=cv2.SIFT_create(7000,contrastThreshold=.012);bf=cv2.BFMatcher();ft={i:sf.detectAndCompute(gr(A[i],ee[i]),None) for i in range(n)};T={mid:np.eye(3)}
    for seq in (list(order[n//2:]),list(order[:n//2+1][::-1])):
        for k_,q in enumerate(seq[1:],1):
            best=None
            for p in ([mid] if k_<2 else [mid,seq[k_-1]]):
                (k1,d1),(k0,d0)=ft[q],ft[p]
                if d1 is None or d0 is None or len(k0)<30 or len(k1)<30:continue
                m=[a for a,b in bf.knnMatch(d1,d0,k=2) if a.distance<.72*b.distance]
                if len(m)<25:continue
                M,ok=cv2.findHomography(np.float32([k1[a.queryIdx].pt for a in m]),np.float32([k0[a.trainIdx].pt for a in m]),cv2.USAC_MAGSAC,1.2,maxIters=5000,confidence=.999)
                c=0 if M is None else int(ok.sum())
                if c>=25 and (best is None or c>1.5*best[0]):best=(c,T[p]@np.linalg.inv(S)@M@S)
            cn=np.float32([[[0,0],[w,0],[w,h],[0,h],[w/2,h/2]]])
            if best is not None:
                d=np.abs(cv2.perspectiveTransform(cn,best[1])-cn).max()
                if d>w*.06:best=None
            if best is None:T[q]=T[seq[k_-1]];bad+=1;continue
            T[q]=best[1];mv=max(mv,float(d))
    for i in range(n):
        d=np.abs(cv2.perspectiveTransform(cn,T[i])-cn).max()
        if i!=mid and d>.35:
            a=np.sqrt(A[i].astype(np.float32));A[i]=np.clip(np.square(np.maximum(cv2.warpPerspective(a,T[i],(w,h),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE),0)),0,65535).astype(np.uint16)
    # ostrost proti stredni expozici; rozmazane snimky jen tam, kde jine nestaci
    def grad(a,x):
        y=np.log2(a[...,1].astype(np.float32)/65535/x+.01);y=cv2.GaussianBlur(y,(0,0),1.);return np.abs(y[2:,1:-1]-y[:-2,1:-1])+np.abs(y[1:-1,2:]-y[1:-1,:-2])
    g0=grad(A[mid],1);r0=A[mid][1:-1,1:-1].max(2)
    for i in range(n):
        if i==mid:continue
        r1=A[i][1:-1,1:-1].max(2);m=(r0>2500)&(r1>2500)&(r0<48000)&(r1<48000);m&=g0>max(.12,np.percentile(g0[m],97) if m.sum()>2000 else .12)
        if m.sum()>2000:sh[i]=np.median(grad(A[i],ee[i])[m]/g0[m])
    INF.update(strop=round(float(1/ee[order[0]]),3),posun_px=round(mv,1),nezarovnano=bad,ostrost=[round(float(x),2) for x in sh[order]]);del g0,r0
    ref=A[mid].astype(np.float32)/65535;rm=cv2.GaussianBlur(ref,(0,0),2);rok=ss(rm.min(2),.004,.015)*(1-ss(rm.max(2),.7,.85))
    N=np.zeros_like(ref);D=np.zeros(ref.shape[:2],np.float32);gh=0
    for i in order:
        a=A[i].astype(np.float32)/65535;A[i]=None;mx=cv2.dilate(a.max(2),np.ones((3,3)))
        w=float(ee[i])*(1-ss(mx,.75,.95))
        w=w*float(np.clip((sh[i]/.92)**8,.01,1))
        if i==order[0]:w=np.maximum(w,1e-4)
        if i!=mid:   # duchove: co se proti referenci pohnulo, se nepouzije
            b=cv2.GaussianBlur(a,(0,0),2);d=np.abs(np.log2((b[...,1]/ee[i]+2e-3)/(rm[...,1]+2e-3)));q=rok*ss(d,.35,.7);q*=(b.max(2)<.9);gh=max(gh,float((q>.5).mean()));w=w*(1-q)+1e-6
        N+=a/float(ee[i])*w[...,None];D+=w
    return N/D[...,None],flip,gh

_seg=None
def segment(img8):
    global _seg
    import torch
    from transformers import AutoImageProcessor,Mask2FormerForUniversalSegmentation as M
    if _seg is None:
        n="facebook/mask2former-swin-large-ade-semantic";dv="mps" if torch.backends.mps.is_available() else "cpu";_seg=(AutoImageProcessor.from_pretrained(n),M.from_pretrained(n).to(dv).eval(),dv)
    pr,m,dv=_seg;h,w=img8.shape[:2];s=1024/max(h,w);im=cv2.resize(img8,(round(w*s/32)*32,round(h*s/32)*32),interpolation=3)
    with torch.no_grad():
        o=m(**{k:v.to(dv) for k,v in pr(images=im,do_resize=False,return_tensors="pt").items()})
        p=torch.einsum("bqc,bqhw->bchw",o.class_queries_logits.softmax(-1)[...,:-1],o.masks_queries_logits.sigmoid())[0];p=(p/p.sum(0,keepdim=True).clamp(min=1e-6)).float().cpu().numpy()
    ids={v.split(",")[0].strip():k for k,v in m.config.id2label.items()}
    return lambda *names:cv2.resize(sum((p[ids[n]] for n in names if n in ids),np.zeros_like(p[0])).astype(np.float32),(w,h),interpolation=1)

def gf(guide,p,r,eps):
    b=lambda x:cv2.blur(x,(2*r+1,2*r+1));mi,mp=b(guide),b(p);a=(b(guide*p)-mi*mp)/(b(guide*guide)-mi*mi+eps);return b(a)*guide+b(mp-a*mi)
def up(low_g,full_g,p,r,eps):
    b=lambda x:cv2.blur(x,(2*r+1,2*r+1));mi,mp=b(low_g),b(p);a=(b(low_g*p)-mi*mp)/(b(low_g*low_g)-mi*mi+eps);c=mp-a*mi;sz=full_g.shape[::-1];return cv2.resize(b(a),sz)*full_g+cv2.resize(b(c),sz)

def film(x):   # mekke rameno misto tvrdeho prepalu
    k=.7;return enc(np.where(x<k,x,k+(1-k)*(1-np.exp(-(x-k)/(1-k)))))

CLS=dict(win=['windowpane'],ceil=['ceiling'],wall=['wall'],lamp=['lamp','light','chandelier','sconce'],sky=['sky'],green=['grass','tree','plant','palm'],floor=['floor','rug'],rug=['rug'],build=['building','house'],ground=['road','sidewalk','earth','path'],cur=['curtain','blind'],door=['door','screen door'])
def process(g,half=False,P=None):
    P={**PAR.get(g['id'],{}),**(P or {})}
    t0=time.time();hdr,flip,gh=merge(g,half);info=dict(id=g["id"],duchove=round(gh,3),**INF)
    h,w=hdr.shape[:2];f=(g["fl"]/35.6 if not g["drone"] else 24/36)*w
    hdr=np.rot90(hdr,{0:0,3:2,5:1,6:3}[flip]).copy();port=flip in(5,6);h,w=hdr.shape[:2]
    ext=P.get("ext",g["id"].startswith("dum") or g["drone"] or g["id"] in EXT)
    # svislice
    q=dict(g);X,Y,_=geom(q,hdr.shape,np.eye(3),f);sc=1500/max(h,w)
    a=cv2.remap(hdr,X,Y,1);l=cv2.resize(a,None,fx=sc,fy=sc,interpolation=3);l=np.maximum(l,0);e0=np.median(lum(l));v8=(enc(l/(l+e0*1.5)*1.3)*255).astype(np.uint8)
    pa,pb,nl=(0,0,0) if g["drone"] or P.get("novert") else verticals(v8,f*sc);info["naklon"]=[round(math.degrees(pa),2),round(math.degrees(pb),2),nl]
    X,Y,s=geom(q,hdr.shape,rot(pa,pb),f);info["orez"]=round(s,3);info['horizont']=INF['horizont'];hdr=np.maximum(np.exp2(cv2.remap(np.log2(hdr+2e-3).astype(np.float32),X,Y,cv2.INTER_CUBIC))-2e-3,0);del X,Y,a
    # masky na malem, presne hrany az podle plneho rozliseni
    l=np.maximum(cv2.resize(hdr,None,fx=sc,fy=sc,interpolation=3),1e-7);Yl=lum(l);v8=(enc(l/(l+np.median(Yl)*1.5)*1.3)*255).astype(np.uint8);seg=segment(v8)
    win=seg("windowpane");ceil=seg("ceiling");wall=seg("wall");lamp=seg("lamp","light","chandelier","sconce");sky=seg("sky");green=seg("grass","tree","plant","palm")
    M={k:seg(*v) for k,v in CLS.items()}
    if P.get('scene'):return hdr,M,info,ext
    if not P.get('v1'):
        import style,qc,nebe
        if not ext:M['wsky']=nebe.wsky(l,M,segment,style.glass)
        P={**P,"dron":g["drone"],"strop":info["strop"],"fw":f/max(w,h)/s,"hor":P.get("hor",info["horizont"])};z=1500/max(hdr.shape);hs=np.maximum(cv2.resize(hdr,None,fx=z,fy=z,interpolation=3),0);Ms={k:cv2.resize(v,hs.shape[1::-1]) for k,v in M.items()};best=None
        for kolo in range(5):   # zkusebni vykresleni -> kontrola -> korekce
            t=style.finish(style.render(hs,Ms,ext,P,{}),True);o=qc.measure(t,Ms,None,hs);S=qc.score(o,ext);v=min(S.values())+.2*np.mean(list(S.values()))
            if best is None or v>best[0]+.5:best=(v,dict(P),S,o,kolo)
            if min(S.values())>=90:break
            R_=json.load(open(qc.PR))["rozsahy"]["exterier" if ext else "interier"];P=dict(P)
            if "win_L" in o and not ext and o["win_L"]>R_["win_L"][1]:P["win"]=max(.56,P.get("win",.72)-.06)
        P=best[1];info["kolo"]=best[4]
        out=style.finish(style.render(hdr,M,ext,P,info),half);out=out+np.random.default_rng(0).uniform(-.5,.5,out.shape[:2]).astype(np.float32)[...,None]/255
        o=qc.measure(np.clip(cv2.resize(out,hs.shape[1::-1],interpolation=3),0,1),Ms,None,hs);info["qc"]=qc.score(o,ext);info["mereni"]={k:round(v,1) for k,v in o.items()};info["s"]=round(time.time()-t0,1)
        return (np.clip(out,0,1)*255+.5).astype(np.uint8),info
    # vyvazeni bile podle stropu a bilych sten
    ok=(Yl>np.percentile(Yl,25))&(Yl<np.percentile(Yl,92 if not ext else 99.5))
    ref=((ceil+wall*.6)*(win<.2)*(lamp<.2) if not ext else (seg("snow")*1.+sky*.6+seg("road","sidewalk")*.3))*ok
    if ref.sum()>.01*ref.size:
        rg,bg=np.log(l[...,0]/l[...,1]),np.log(l[...,2]/l[...,1]);m=ref>.3
        if m.sum()>500:
            # nejmene barevna polovina = opravdu bile plochy, ne barevne zdi
            cr,cb=np.median(rg[m]),np.median(bg[m]);k=P.get("wb",.9 if not ext else .6);lim=(.16 if ((win>.5)&(Yl>2.5*np.median(Yl))).mean()>.004 else .75) if not ext else .06
            gr,gb=np.clip(-cr*k,-lim,lim),np.clip(-cb*k,-lim*1.6,lim*1.6);G=np.exp(np.array([gr,0,gb],np.float32));G=G/(G@W);hdr*=G;l=l*G;Yl=lum(l);info["wb"]=[round(float(gr),3),round(float(gb),3)]
    lg=np.log2(Yl+1e-6);Lg=np.log2(lum(hdr)+1e-6).astype(np.float32);lgn=lg.astype(np.float32);rr=8
    # hlavni jas: median mistnosti bez oken a svetel
    room=(win<.3)&(lamp<.3)&(sky<.3);base=np.percentile(Yl[room],60) if room.sum()>2000 else np.median(Yl);ev=P.get("ev",0.)
    gain=(.44 if not ext else .30)*2**ev/base;hdr*=gain;l*=gain;Yl*=gain;o=math.log2(gain);Lg+=o;lgn+=o
    # okna: stahnout, ale nechat svetlejsi nez mistnost
    if not ext:
        m=np.clip(gf(lgn,np.clip(win*1.3,0,1)*ss(lgn,-.4,.6),12,.05),0,1)
        if (m>.5).mean()>.002:
            t=np.percentile(lgn[m>.5],65);k0=-.7;tg=math.log2(P.get("win",1.0));a=float(np.clip((tg-k0)/max(t-k0,.1),.14,1))
            m=np.clip(cv2.GaussianBlur(np.clip(win*1.4,0,1),(0,0),3),0,1);M=np.clip(up(lgn,Lg,m,4,.02),0,1);B=up(lgn,Lg,lgn,10,.25);hdr*=np.exp2(-(1-a)*np.maximum(B-k0,0)*M)[...,None];info["okna_EV"]=round(float(-(1-a)*max(t-k0,0)),2);del B,M
        m=np.clip(gf(lgn,lamp*ss(lgn,.3,1.5),6,.05),0,1)
        if m.max()>.3:M=np.clip(up(lgn,Lg,m,5,.02),0,1)[...,None];y=lum(hdr)[...,None];hdr=(y+(hdr-y)*(1-.45*M))*np.exp2(-.8*M)
    else:
        m=np.clip(gf(lgn,sky,10,.02),0,1)
        if (m>.5).mean()>.02:
            t=np.percentile(lgn[m>.5],60);d=np.clip(t-math.log2(1.0),0,.9);M=np.clip(up(lgn,Lg,m,6,.01),0,1);hdr*=np.exp2(-d*M)[...,None];mu=np.exp2(t-d);yy=lum(hdr);hdr*=(1+M*(np.clip((yy/mu),.3,3)**.12-1))[...,None];info["obloha_EV"]=round(float(-d),2)
    # tonemapping: fuze virtualnich expozic z HDR (bez halo, bez sedivych bilych)
    evs=[-2.6,-1.3,0,1.1,1.9] if not ext else [-1.8,-.8,0,.9]
    S=[film(hdr*2**e) for e in evs];mm=cv2.createMergeMertens(.25,.4,1.);F=mm.process([(x*255).astype(np.uint8) for x in S]) if False else fuse(S,ext);del S
    out=np.clip(F,0,1.05);base=film(hdr);mx=.8 if not ext else .62;out=out*mx+base*(1-mx);del F,base
    # uroven a jemna S-krivka
    y=lum(cv2.resize(out,None,fx=sc,fy=sc,interpolation=3));lo,hi=np.percentile(y,.3),np.percentile(y,99.3);lo=min(lo,.10)*.85;hi=np.clip(hi,.8,1);out=np.clip((out-lo)/(hi-lo),0,1)
    y=lum(cv2.resize(out,None,fx=sc,fy=sc,interpolation=3));md=np.median(y[room]) if room.sum()>2000 else np.median(y);tg=P.get("mid",.70 if not ext else (.6 if not g["drone"] else .55));gm=np.clip(math.log(tg)/math.log(max(md,.05)),.72,1.35);out=np.power(out,gm).astype(np.float32);info["gama"]=round(float(gm),2);b0=max(0,np.percentile(np.power(y,gm),.7)-.035);b0=float(min(b0,.16));out=np.where(out>.5,out,np.maximum(0,out-b0*np.square(1-out/.5)))
    c=P.get("contrast",.16 if not ext else .2)+1.2*max(0,.9-float(gm));out=out+c*(out-.5)*4*out*(1-out)*(.5) 
    # barvy v Lab: strop a bile steny bez nadechu, zelen prirozene, sytost dolu
    lab=cv2.cvtColor(np.clip(out,0,1).astype(np.float32),cv2.COLOR_RGB2LAB);C=np.hypot(lab[...,1],lab[...,2]);gl=cv2.resize(lab[...,0],(Yl.shape[1],Yl.shape[0]),interpolation=3)/100;gL=lab[...,0]/100;k=np.full(C.shape,P.get("sat",.95 if not ext else 1.0),np.float32)
    hu=np.degrees(np.arctan2(lab[...,2],lab[...,1]))%360;hu=cv2.GaussianBlur(hu.astype(np.float32),(0,0),3)
    if not ext:
        m=np.clip(gf(gl,np.clip(ceil+wall,0,1)*(1-np.clip(win+lamp,0,1)),8,.003),0,1);M=np.clip(up(gl,gL,m,5,.002),0,1);k*=1-P.get("desat",.6)*M*(1-ss(C,14,26))*(1-ss(hu,115,135)*(1-ss(hu,232,250)))
    gm_=np.clip(up(gl,gL,gf(gl,np.clip(green,0,1),6,.003),5,.002),0,1);hue=np.degrees(np.arctan2(lab[...,2],lab[...,1]));yel=gm_*ss(hue,75,95)*(1-ss(hue,125,150));k*=1-.2*yel
    if not ext:k*=1-.45*np.clip(up(gl,gL,gf(gl,win,6,.003),4,.002),0,1)
    lab[...,1]*=k;lab[...,2]*=k;L=lab[...,0]
    # sum v barvach, struktura, doostreni jen na hranach
    for i in (1,2):lab[...,i]=cv2.bilateralFilter(lab[...,i],5,5,2)
    if ext:L=L+(L-gf(L/100,L/100,24 if not half else 12,.004)*100)*.15
    u=1. if not half else .7;d=L-cv2.GaussianBlur(L,(0,0),u);ed=cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.GaussianBlur(L,(0,0),1.2),cv2.CV_32F)),(0,0),2);lab[...,0]=np.clip(L+.9*np.clip(d,-6,6)*ss(ed,.4,1.6),0,100)
    out=np.clip(cv2.cvtColor(lab,cv2.COLOR_LAB2RGB),0,1);info["s"]=round(time.time()-t0,1)
    out=out+np.random.default_rng(0).uniform(-.5,.5,out.shape[:2]).astype(np.float32)[...,None]/255
    return (np.clip(out,0,1)*255+.5).astype(np.uint8),info

def fuse(S,ext):
    """Mertens s vahou expozice; vahy z jasu, laplaceovy pyramidy"""
    h,w=S[0].shape[:2];n=int(math.log2(min(h,w)))-2;Ws=[]
    for x in S:
        y=lum(x);c=np.abs(cv2.Laplacian(cv2.GaussianBlur(y,(0,0),1.5),cv2.CV_32F));Ws.append(np.exp(-(y-(.6 if not ext else .52))**2/(2*.2**2))*(.02+c)**.12+1e-5)
    T=sum(Ws);P=None
    for x,wt in zip(S,Ws):
        wt=(wt/T).astype(np.float32);gx,gw=x,wt;L=[]
        for i in range(n):
            dx=cv2.pyrDown(gx);L.append((gx-cv2.pyrUp(dx,dstsize=gx.shape[1::-1]))*gw[...,None]);gx=dx;gw=cv2.pyrDown(gw)
        L.append(gx*gw[...,None]);P=L if P is None else [a+b for a,b in zip(P,L)]
    o=P[-1]
    for a in P[-2::-1]:o=cv2.pyrUp(o,dstsize=a.shape[1::-1])+a
    return o
PAR=json.load(open(H+'/masky.json'))   # rucni vyjimky k jednotlivym fotkam
EXT={"byt1-09","byt1-24","garaz-04","garaz-05","garaz-11","garaz-12","garaz-13","garaz-14"}
OUT=os.path.expanduser("~/Desktop/2026-Plocha/12/Fornůsek Brno byty - HDR")
DIR={"byt1":"Byt 1 Brno","byt2":"Byt 2 Brno","byt3":"Byt 3 Brno","garaz":"Garáž Brno","dum":"Dům a okolí","komora":"Komora"}
def path(i):return f"{OUT}/{DIR[i.split('-')[0]]}/{i}.jpg"
def save(g,P=None):
    from PIL import Image,ImageCms
    im,info=process(g,False,P);q=path(g["id"]);os.makedirs(os.path.dirname(q),exist_ok=True);t=q+".part"
    Image.fromarray(im).save(t,"JPEG",quality=94,subsampling=0,icc_profile=ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes());os.replace(t,q)
    c=H+"/cache";os.makedirs(c,exist_ok=True);s=1920/max(im.shape);cv2.imwrite(f"{c}/{g['id']}-po.jpg",cv2.resize(im,None,fx=s,fy=s,interpolation=3)[...,::-1],[1,90])
    with rawpy.imread(R+g["files"][0]) as r:b=r.extract_thumb().data
    v=cv2.imdecode(np.frombuffer(b,np.uint8),1);s=min(1,1920/max(v.shape));cv2.imwrite(f"{c}/{g['id']}-pred.jpg",cv2.resize(v,None,fx=s,fy=s,interpolation=3),[1,85])
    json.dump(info,open(f"{c}/{g['id']}.json","w"));return info
if __name__=="__main__":
    G={g["id"]:g for g in json.load(open(H+"/groups.json"))}
    if sys.argv[1]=="all":
        k,n=int(sys.argv[2]),int(sys.argv[3])
        K=json.load(open(H+"/kontrola.json")) if os.path.exists(H+"/kontrola.json") else {}
        for i in sorted(G,key=lambda i:(K.get(i,{}).get("stav")=="ne",i))[k::n]:
            c=f"{H}/cache/{i}.json"
            if os.path.exists(c) and "qc" in json.load(open(c)):continue
            try:print(save(G[i]),flush=True)
            except Exception as e:print("CHYBA",i,repr(e)[:300],flush=True)
    elif sys.argv[1]=="save":
        for i in sys.argv[2].split(","):print(save(G[i],json.loads(sys.argv[3]) if len(sys.argv)>3 else None),flush=True)
    else:
        out=sys.argv[1];os.makedirs(out,exist_ok=True)
        for i in sys.argv[2].split(","):
            im,info=process(G[i],half=True);cv2.imwrite(f"{out}/{i}.jpg",im[...,::-1],[1,92]);print(info,flush=True)
