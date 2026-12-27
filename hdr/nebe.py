"""Vymena oblohy (povoleno uzivatelem 8. 12. 2026). Skutecna fotka oblohy, Poly Haven, licence CC0. Jedna obloha pro celou zakazku."""
import os,cv2,numpy as np
H=os.path.dirname(os.path.abspath(__file__));bl=lambda x,s:cv2.GaussianBlur(x,(0,0),s,borderType=cv2.BORDER_REFLECT);ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
_p=None
def pano():
    global _p
    if _p is None:
        a=cv2.cvtColor(cv2.imread(H+"/obloha/kloofendal_48d_partly_cloudy_puresky.jpg")[:2048,:,::-1].astype(np.float32)/255,cv2.COLOR_RGB2LAB)
        a[...,0]=100*np.power(np.clip(a[...,0]/100,0,1),.5);C=np.hypot(a[...,1],a[...,2]);w=ss(C,6,20);a[...,1]=a[...,1]*.1-4.5*w;a[...,2]*=.98;_p=cv2.cvtColor(a,cv2.COLOR_LAB2LRGB)
    return _p
def sky(h,w,f,hor,az):
    """vyrez oblohy perspektivou dane fotky; f = ohnisko v pixelech, hor = vyska horizontu 0..1, az = smer 0..1"""
    s=4;x,y=np.meshgrid((np.arange(0,w+s,s)-w/2)/f,(hor*h-np.arange(0,h+s,s))/f);e=np.arctan2(y,np.hypot(x,1));e=np.maximum(e,np.radians(5)) ;u=(az+np.arctan(x)/(2*np.pi))*8192;v=(.5-e/np.pi)*4096
    u,v=[cv2.resize(q.astype(np.float32),(q.shape[1]*s,q.shape[0]*s),interpolation=1)[:h,:w] for q in(u,v)]
    P=pano();o=np.empty((h,w,3),np.float32);u=np.mod(u,8191)
    for k in range(0,h,2000):o[k:k+2000]=cv2.remap(P,u[k:k+2000],np.minimum(v[k:k+2000],2046),cv2.INTER_LINEAR)
    e=cv2.resize(np.arctan2(y,np.hypot(x,1)).astype(np.float32),(x.shape[1]*s,x.shape[0]*s),interpolation=1)[:h,:w];t=.97*(1-ss(np.degrees(e),4,13))[...,None];return np.clip(o*(1-t)+t*np.array([.58,.72,.87],np.float32),0,1)
def wsky(l,m,segment,glass):
    """obloha videt skrz okno: segmentace vyrezu okna exponovaneho na vyhled; l = linearni HDR (cca 1500 px)"""
    Y=l[...,0]*.2126+l[...,1]*.7152+l[...,2]*.0722;w=glass(m);o=np.zeros(Y.shape,np.float32);md=float(np.median(Y));b=((w>.4)&(Y>4.5*md)).astype(np.uint8);b=cv2.morphologyEx(b,cv2.MORPH_OPEN,np.ones((5,5)));n,lb,st,_=cv2.connectedComponentsWithStats(b,connectivity=4)
    for i in range(1,n):   # kazda tabule skla zvlast, bez ramu
        x,y,a,c,N=st[i]
        if N<.0003*Y.size or min(a,c)<14:continue
        p=2;sl=(slice(y+p,y+c-p),slice(x+p,x+a-p));q=lb[sl]==i;r=l[sl]/np.percentile(Y[sl][q],85)*.75;k=512/max(r.shape[:2]);r=cv2.resize((np.clip(r,0,1)**.45*255).astype(np.uint8),None,fx=k,fy=k,interpolation=2)
        if min(r.shape[:2])<96:r=cv2.copyMakeBorder(r,0,max(0,96-r.shape[0]),0,max(0,96-r.shape[1]),cv2.BORDER_REPLICATE);
        g=segment(r);e=g("sky");hh,ww=round((c-2*p)*k),round((a-2*p)*k);o[sl]=np.maximum(o[sl],cv2.resize(e[:hh,:ww],(a-2*p,c-2*p)))
    return cv2.dilate(o,np.ones((5,5)))
def put(lab,al,f,hor,az):
    """out = I - alfa*stara + alfa*nova, takze vetve a hrany zustanou ciste"""
    h,w=al.shape;I=cv2.cvtColor(lab,cv2.COLOR_LAB2LRGB);z=min(1,1500/max(h,w));s=cv2.resize(I,None,fx=z,fy=z,interpolation=3);a=cv2.resize(al,s.shape[1::-1],interpolation=3);k=(a>.97).astype(np.float32)
    if k.sum()<30:k=(a>.8).astype(np.float32)
    if k.sum()<30:return lab
    g=(s*k[...,None]).sum((0,1))/k.sum();O=(bl(s*k[...,None],12)+.002*g)/(bl(k,12)+.002)[...,None];O=cv2.resize(O.astype(np.float32),(w,h));N=sky(h,w,f,hor,az);A=al[...,None];t=ss(A,.9,.99);F=np.maximum(I-A*O,0);q=.85*ss(A,.12,.45);y=(F[...,:1]*.2126+F[...,1:2]*.7152+F[...,2:]*.0722);F=F*(1-q)+q*y;R=(F+A*N)*(1-t)+(N+(I-O)*.0)*t
    return cv2.cvtColor(np.clip(R,0,1).astype(np.float32),cv2.COLOR_LRGB2LAB)
