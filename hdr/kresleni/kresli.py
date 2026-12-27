"""Vyznaceni do fotky. Geometrie je stejna jako v index.html. Samostatne spusteni prekresli vsechny ulozene kopie."""
import cv2,glob,json,math,os,numpy as np
from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__));B=os.path.expanduser('~/Desktop/2026-Plocha/12/Bendl/');V=('původní velikost','zmenšená velikost');FT='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
F={f['id']:f for f in json.load(open(H+'/fotky.json'))} if os.path.exists(H+'/fotky.json') else {}
def cesta(f,v,rel):return os.path.join(B,f['slozka'],'Fotober',v,rel)
def pero(a,m,barva,k=1):
    ys,xs=np.where(m.any(1))[0],np.where(m.any(0))[0]
    if not len(ys):return
    s=np.s_[ys[0]:ys[-1]+1,xs[0]:xs[-1]+1];w=m[s][...,None].astype(np.float32)/255*k;a[s]=(a[s]*(1-w)+np.array(barva,np.float32)*w+.5).astype(np.uint8)
def plocha(sh,b,tl=0):
    m=np.zeros(sh,np.uint8);p=np.round(np.array(b)*16).astype(np.int32)
    if tl:cv2.polylines(m,[p],True,255,max(1,round(tl)),cv2.LINE_AA,4)
    else:cv2.fillPoly(m,[p],255,cv2.LINE_AA,4)
    return m
def oblouk(x,y,r,a,b,n=48):return [(x+r*math.cos(a+(b-a)*i/n),y+r*math.sin(a+(b-a)*i/n)) for i in range(n+1)]
def stred(b):
    s=x=y=0
    for (a,c),(d,e) in zip(b,b[1:]+b[:1]):k=a*e-d*c;s+=k;x+=(a+d)*k;y+=(c+e)*k
    return (x/3/s,y/3/s) if abs(s)>1 else tuple(np.mean(b,0))
def popis(a,x,y,fs,t):
    f=ImageFont.truetype(FT,max(4,round(fs)));w=f.getlength(t)/2+.55*fs;h=.85*fs;r=.35*fs;P=math.pi
    b=oblouk(x+w-r,y-h+r,r,-P/2,0,8)+oblouk(x+w-r,y+h-r,r,0,P/2,8)+oblouk(x-w+r,y+h-r,r,P/2,P,8)+oblouk(x-w+r,y-h+r,r,P,1.5*P,8)
    pero(a,plocha(a.shape[:2],b),(0,0,0),.68);m=Image.new('L',(a.shape[1],a.shape[0]));ImageDraw.Draw(m).text((x,y+.36*fs),t,255,f,'ms');pero(a,np.asarray(m),(255,255,255))
def nakresli(a,ob):
    h,w=a.shape[:2];U=max(w,h)/1000
    for o in ob:
        b=[(x*w,y*h) for x,y in o['b']];c=tuple(int(o['barva'][i:i+2],16) for i in(1,3,5));fs=o['pismo']*U
        if o['t']=='p':
            pero(a,plocha((h,w),b),c,o['vypln']);pero(a,plocha((h,w),b,o['sirka']*U),c)
            if o['text']:popis(a,*stred(b),fs,o['text'])
        else:
            x,y=b[0];r=o['vel']*U;d=2.3*r;k=math.acos(r/d);q=[(x,y)]+oblouk(x,y-d,r,math.pi/2+k,2.5*math.pi-k)
            pero(a,plocha((h,w),q,.44*r),(255,255,255));pero(a,plocha((h,w),q),c);pero(a,plocha((h,w),oblouk(x,y-d,.4*r,0,2*math.pi)),(255,255,255))
            if o['text']:popis(a,x,y-3.6*r-fs,fs,o['text'])
    return a
def vykresli(i,ob,rel):
    f=F[i];im=Image.open(cesta(f,V[0],f['rel']));icc=im.info.get('icc_profile');dpi=im.info.get('dpi',(300,300));im=Image.fromarray(nakresli(np.array(im.convert('RGB')),ob))
    for v,q in zip(V,(95,90)):
        if v==V[1]:im.thumbnail((3400,3400),Image.LANCZOS)
        d=cesta(f,v,rel);im.save(d+'.part','JPEG',quality=q,subsampling=0 if q==95 else -1,icc_profile=icc,dpi=dpi);os.replace(d+'.part',d)
if __name__=='__main__':
    for p in sorted(glob.glob(H+'/ulozene/*.json')):d=json.load(open(p));vykresli(d['id'],d['objekty'],d['soubor']);print(d['soubor'])
