"""referencni pary: nase HDR scena + zarovnana hotova fotka dodavatele"""
import pipeline as p,json,os,re,glob,io,cv2,numpy as np,exifread,sys
D=p.H+"/ref";os.makedirs(D+"/pary",exist_ok=True);L=[l.strip() for l in open(D+"/want.txt")]
EX={"P1023173","P1023192","P1023206","P1023227","P2003775"}
J={}
for f in sorted(glob.glob(D+"/hdr/*.jpg")):
    m=re.search(r"P\d{7}",f)
    if m and m[0] not in J or m and "Kopie" in J[m[0]]:J[m[0]]=f
for i in range(0,len(L),7):
    F=[D+"/raw/"+x for x in L[i:i+7]];j=[k for k in J if k+".RW2" in L[i:i+7]][0]
    if os.path.exists(f"{D}/pary/{j}.npz"):continue
    E=[]
    for f in F:
        t=exifread.process_file(io.BytesIO(open(f,"rb").read(3_000_000)),details=False)
        if not any("ExposureTime" in k for k in t):
            b=open(f,"rb").read(3_000_000);q=b.find(b"\xff\xd8\xff",100);t.update(exifread.process_file(io.BytesIO(b[q:]),details=False))
        g=lambda n:next((str(v) for k,v in t.items() if k.endswith(n)),None);E.append((eval(g("ExposureTime"))/eval(g("FNumber"))**2,eval(g(" FocalLength")),g("Image Model"),g("ExposureBiasValue")))
    g=dict(id="ref-"+j,files=F,exp=[e[0] for e in E],fl=E[0][1],model=E[0][2],drone=False)
    h,m,info,_=p.process(g,True,dict(scene=1,ext=j in EX));s=1500/max(h.shape);h=np.maximum(cv2.resize(h,None,fx=s,fy=s,interpolation=3),0);m={k:cv2.resize(v,h.shape[1::-1]) for k,v in m.items()}
    v=cv2.imread(J[j]);v=cv2.resize(v,None,fx=1500/max(v.shape),fy=1500/max(v.shape),interpolation=3)
    a=(p.enc(h/(h+np.median(p.lum(h))*1.5)*1.3)*255).astype(np.uint8);cl=cv2.createCLAHE(3,(8,8));sf=cv2.SIFT_create(8000,contrastThreshold=.01)
    k1,d1=sf.detectAndCompute(cl.apply(cv2.cvtColor(v,6)),None);k2,d2=sf.detectAndCompute(cl.apply(cv2.cvtColor(a,7)),None);mt=[x for x,y in cv2.BFMatcher().knnMatch(d1,d2,k=2) if x.distance<.75*y.distance]
    T,ok=cv2.findHomography(np.float32([k1[x.queryIdx].pt for x in mt]),np.float32([k2[x.trainIdx].pt for x in mt]),cv2.USAC_MAGSAC,2.5);sz=h.shape[1::-1];V=cv2.warpPerspective(v,T,sz,flags=3);M=cv2.warpPerspective(np.full(v.shape[:2],255,np.uint8),T,sz,flags=0)
    np.savez_compressed(f"{D}/pary/{j}.npz",hdr=h.astype(np.float32),ven=V[...,::-1],ok=M>0,**{"m_"+k:(x*255).astype(np.uint8) for k,x in m.items()});json.dump(g,open(f"{D}/pary/{j}.json","w"))
    print(j,[e[3] for e in E],E[0][1:3],"shoda",int(ok.sum()),"/",len(mt),info["naklon"],info["posun_px"],flush=True)
