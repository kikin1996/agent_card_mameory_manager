"""Vymena oblohy na JPG z Lightroomu (LR to neumi). Maska: Mask2Former 'sky', zjemnena podle obrazu; obloha z nebe.py (jedna pro zakazku)."""
import sys,os,cv2,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pipeline as p,nebe
def lin(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def enc(x):x=np.clip(x,0,1);return np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)
def run(src,dst,fw=.39,hor=.5,az=.2):
    a=cv2.imread(src)[...,::-1].astype(np.float32)/255;h,w=a.shape[:2]
    s=1500/max(h,w);v8=(cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)*255).astype(np.uint8)
    sk=p.segment(v8)("sky")
    g=cv2.cvtColor(cv2.resize(a,(v8.shape[1],v8.shape[0])),cv2.COLOR_RGB2GRAY)
    al=np.clip(p.gf(g,sk,8,1e-3),0,1);al=cv2.resize(al,(w,h),interpolation=cv2.INTER_CUBIC)
    G=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY);al=np.clip(p.gf(G,al,4,1e-4),0,1)*(G>.35)   # jen svetla mista (obloha), ne vetve a strechy
    if al.mean()<.002:print(src,'bez oblohy');cv2.imwrite(dst,cv2.imread(src));return 0
    lab=cv2.cvtColor(lin(a).astype(np.float32),cv2.COLOR_RGB2LAB)
    out=nebe.put(lab,al.astype(np.float32),fw*max(h,w),hor,az)
    A=al;out[...,1:]*=(1+.55*A)[...,None];out[...,0]-=5*A   # sytejsi a hlubsi modra (pravidlo: obloha vyraznejsi)
    o=enc(cv2.cvtColor(out,cv2.COLOR_LAB2RGB));cv2.imwrite(dst,(o[...,::-1]*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,92])
    print(src,'obloha',round(float(al.mean()*100),1),'%');return 1
if __name__=='__main__':run(sys.argv[1],sys.argv[2])
