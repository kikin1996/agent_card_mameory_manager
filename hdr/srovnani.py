"""Srovnani: moje HDR vs. externi firma. Pripravi nahledy (moje zarovnane na jejich vyrez) a cisla. Originaly se jen ctou."""
import os,sys,json,cv2,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pipeline as p
H=p.H;V=os.path.expanduser("~/Downloads/Fornůsek – fotky od firmy/Brno byt 1");O=H+"/srovnani";os.makedirs(O,exist_ok=True);W=2400
def lab(a):return cv2.cvtColor(a.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
def stats(a,ok):
    X=lab(a);L,A,B=X[...,0],X[...,1],X[...,2];C=np.hypot(A,B);q=lambda x,k,pc:float(np.percentile(x[k],pc))
    w=ok&(L>62)&(C<10);o=dict(median=q(L,ok,50),p10=q(L,ok,10),p90=q(L,ok,90),p99=q(L,ok,99),sytost=float(C[ok].mean()),sytost95=q(C,ok,95),prepal=float((L[ok]>98).mean()*100))
    if w.sum()>2000:o.update(bila_L=q(L,w,50),bila_a=q(A,w,50),bila_b=q(B,w,50))
    s=ok&(B<-12)&(L>40)&(np.arange(L.shape[0])[:,None]<L.shape[0]*.6)
    if s.mean()>.01:o.update(nebe_L=q(L,s,50),nebe_b=q(B,s,50))
    return {k:round(v,1) for k,v in o.items()}
def align(m,v):
    g=lambda x:cv2.createCLAHE(3,(8,8)).apply(cv2.cvtColor(cv2.resize(x,None,fx=.5,fy=.5,interpolation=3),cv2.COLOR_BGR2GRAY))
    s=cv2.SIFT_create(6000);k1,d1=s.detectAndCompute(g(m),None);k2,d2=s.detectAndCompute(g(v),None)
    mt=[a for a,b in cv2.BFMatcher().knnMatch(d1,d2,k=2) if a.distance<.72*b.distance]
    if len(mt)<40:return None,0
    S=np.diag([2,2,1.]);M,ok=cv2.findHomography(np.float32([k1[a.queryIdx].pt for a in mt]),np.float32([k2[a.trainIdx].pt for a in mt]),cv2.USAC_MAGSAC,2.,maxIters=5000)
    if M is None:return None,0
    return S@M@np.linalg.inv(S),int(ok.sum())
def text(m,v):
    T=[];d=lambda k:m.get(k,np.nan)-v.get(k,np.nan)
    if abs(d("median"))>=3:T.append(f"střední jas {'vyšší' if d('median')>0 else 'nižší'} o {abs(d('median')):.0f}")
    if abs(d("p90"))>=3:T.append(f"světlé plochy {'světlejší' if d('p90')>0 else 'tmavší'} o {abs(d('p90')):.0f}")
    if abs(d("p10"))>=4:T.append(f"stíny {'světlejší' if d('p10')>0 else 'tmavší'} o {abs(d('p10')):.0f}")
    if "bila_b" in m and "bila_b" in v and abs(d("bila_b"))>=1.2:T.append(f"bílá {'teplejší' if d('bila_b')>0 else 'studenější'} ({m['bila_b']:+.1f} vs {v['bila_b']:+.1f})")
    if "bila_L" in m and "bila_L" in v and abs(d("bila_L"))>=3:T.append(f"bílé stěny {'světlejší' if d('bila_L')>0 else 'tmavší'} o {abs(d('bila_L')):.0f}")
    r=m["sytost"]/max(v["sytost"],.1)
    if abs(r-1)>=.15:T.append(f"sytost {'vyšší' if r>1 else 'nižší'} o {abs(r-1)*100:.0f} %")
    if "nebe_b" in m and "nebe_b" in v and abs(d("nebe_b"))>=4:T.append(f"obloha {'modřejší' if d('nebe_b')<0 else 'méně modrá'}")
    return T or ["skoro stejné"]
if __name__=="__main__":
    G=json.load(open(H+"/groups.json"));m2i={os.path.basename(f)[:-4]:g["id"] for g in G for f in g["files"]};R=[]
    F=sorted(f for f in os.listdir(V) if f.lower().endswith(".jpg"))+["drone/"+f for f in sorted(os.listdir(V+"/drone")) if f.lower().endswith(".jpg")]
    for f in F:
        i=m2i.get(os.path.basename(f)[:-4]);mp=p.path(i) if i else None
        if not i or not os.path.exists(mp):print("bez paru",f);continue
        v=cv2.imread(os.path.join(V,f));m=cv2.imread(mp);v=cv2.resize(v,(W,round(W*v.shape[0]/v.shape[1])),interpolation=cv2.INTER_AREA);m=cv2.resize(m,(W,round(W*m.shape[0]/m.shape[1])),interpolation=cv2.INTER_AREA)
        M,n=align(m,v);ok=np.ones(v.shape[:2],bool)
        if M is not None:
            ma=cv2.warpPerspective(m,M,v.shape[1::-1],flags=cv2.INTER_LANCZOS4);ok=cv2.erode(cv2.warpPerspective(np.full(m.shape[:2],255,np.uint8),M,v.shape[1::-1]),np.ones((15,15)))>200
        else:ma=cv2.resize(m,v.shape[1::-1])
        sm,sv=stats(ma,ok),stats(v,ok)
        for k,x in(("v",v),("m",ma)):cv2.imwrite(f"{O}/{i}-{k}.jpg",x,[cv2.IMWRITE_JPEG_QUALITY,90])
        R.append(dict(id=i,soubor=f,body=n,zarovnano=M is not None,moje=sm,firma=sv,rozdil=text(sm,sv)));print(i,n,R[-1]["rozdil"],flush=True)
    json.dump(R,open(O+"/data.json","w"),ensure_ascii=False,indent=1)
