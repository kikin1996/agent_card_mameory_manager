"""Co dela firma jinak nez Lightroom: zarovna firmu na LR export, porovna jas po tonech, sytost po odstinech, bilou."""
import json,cv2,numpy as np,os,sys
EX=os.path.expanduser('~/Downloads/Fornůsek – fotky od firmy/Brno byt 1/původní velikost/')
g={x['id']:os.path.basename(x['files'][0])[:-4] for x in json.load(open('groups.json'))}
pairs=[(d['id'],d['soubor']) for d in json.load(open('srovnani/data.json')) if not d['id'].startswith('byt1-dron')]
src=sys.argv[1] if len(sys.argv)>1 else 'lr'
def lab(a):return cv2.cvtColor(a.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
def align(a,b):
    o=cv2.SIFT_create(4000);ga=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY);gb=cv2.cvtColor(b,cv2.COLOR_BGR2GRAY)
    ka,da=o.detectAndCompute(ga,None);kb,db=o.detectAndCompute(gb,None)
    m=cv2.BFMatcher().knnMatch(db,da,k=2);m=[x for x,y in m if x.distance<0.7*y.distance]
    if len(m)<30:return None
    H,ok=cv2.findHomography(np.float32([kb[x.queryIdx].pt for x in m]),np.float32([ka[x.trainIdx].pt for x in m]),cv2.RANSAC,3)
    w=cv2.warpPerspective(b,H,(a.shape[1],a.shape[0]));msk=cv2.warpPerspective(np.ones(b.shape[:2],np.uint8),H,(a.shape[1],a.shape[0]))
    return w,msk>0,int(ok.sum())
bins=np.arange(0,101,5);ALL=[];res={}
for gid,ex in pairs:
    n=g.get(gid);p=f'srovnani-lr/{src}/{n}-HDR.jpg'
    if not n or not os.path.exists(p):continue
    a=cv2.imread(p);b=cv2.imread(EX+ex);s=1600/a.shape[1];a=cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA);b=cv2.resize(b,None,fx=1600/b.shape[1],fy=1600/b.shape[1],interpolation=cv2.INTER_AREA)
    r=align(a,b)
    if r is None:print(gid,'nezarovnano');continue
    w,ok,inl=r;ok=cv2.erode(ok.astype(np.uint8),np.ones((15,15)))>0
    A=lab(a);B=lab(w);La,Lb=A[...,0][ok],B[...,0][ok]
    curve=[float(np.median(Lb[(La>=bins[i])&(La<bins[i+1])])) if ((La>=bins[i])&(La<bins[i+1])).sum()>200 else None for i in range(len(bins)-1)]
    Ca=np.hypot(A[...,1],A[...,2])[ok];Cb=np.hypot(B[...,1],B[...,2])[ok];hue=np.degrees(np.arctan2(A[...,2],A[...,1]))[ok]%360
    sat={}
    for nm,lo,hi in [('cervena',345,25),('oranzova/drevo',25,75),('zluta',75,105),('zelena',105,170),('azurova',170,230),('modra',230,290)]:
        k=((hue>=lo)|(hue<hi)) if lo>hi else ((hue>=lo)&(hue<hi));k=k&(Ca>6)
        if k.sum()>500:sat[nm]=round(float(np.median(Cb[k])/np.median(Ca[k])),2)
    wb=ok&(B[...,0]>70)&(np.hypot(B[...,1],B[...,2])<12)
    print(gid,'inl',inl,'| LR->firma jas po tonech:',' '.join(f'{int(bins[i]+2.5)}>{c:.0f}' for i,c in enumerate(curve) if c is not None))
    print('    sytost firma/LR',sat,'| firma bila a,b',round(float(np.median(B[...,1][wb])),2),round(float(np.median(B[...,2][wb])),2),'| LR bila a,b',round(float(np.median(A[...,1][wb])),2),round(float(np.median(A[...,2][wb])),2),
          '| prepal firma',round(float((B[...,0][ok]>98).mean()*100),2),'LR',round(float((La>98).mean()*100),2),'| kontrast lok. firma/LR',round(float(cv2.Laplacian(B[...,0],cv2.CV_32F)[ok].std()/cv2.Laplacian(A[...,0],cv2.CV_32F)[ok].std()),2))
    ALL.append((La,Lb))
La=np.concatenate([x for x,_ in ALL]);Lb=np.concatenate([y for _,y in ALL])
print('CELKEM',' '.join(f'{int(bins[i]+2.5)}>{np.median(Lb[(La>=bins[i])&(La<bins[i+1])]):.0f}' for i in range(len(bins)-1) if ((La>=bins[i])&(La<bins[i+1])).sum()>500))
