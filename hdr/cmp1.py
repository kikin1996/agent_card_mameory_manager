import pipeline as p,json,glob,cv2,numpy as np,os
D=p.H+"/ref/pary/";S="/private/tmp/claude-501/s/883289135960/scratchpad/"
lab=lambda a:cv2.cvtColor(a.astype(np.float32)/255,cv2.COLOR_RGB2LAB)
rows=[];EX={"P1023173","P1023192","P1023206","P1023227","P2003775"}
print("id       | L p1 p10 p50 p90 p99 (my/dod) | zed L,C | strop L | okno L p50,p95 | C prumer | detail")
for f in sorted(glob.glob(D+"*.json")):
    j=os.path.basename(f)[:-5];g=json.load(open(f));z=np.load(D+j+".npz");q=S+"v1-"+j+".png"
    if not os.path.exists(q):
        im,_=p.process(g,True,dict(ext=j in EX));cv2.imwrite(q,cv2.resize(im,z["ven"].shape[1::-1],interpolation=3)[...,::-1])
    a=cv2.imread(q)[...,::-1];v=z["ven"];ok=z["ok"];A,V=lab(a),lab(v);o=[]
    def st(X):
        L=X[...,0];C=np.hypot(X[...,1],X[...,2]);m=lambda k,t=.6:(z["m_"+k]>t*255)&ok;md=lambda x,k,qq=50:round(float(np.percentile(x[m(k)],qq))) if m(k).sum()>1500 else None
        d=L-cv2.GaussianBlur(L,(0,0),3);d2=cv2.GaussianBlur(L,(0,0),3)-cv2.GaussianBlur(L,(0,0),25)
        return [np.percentile(L[ok],[1,10,50,90,99]).round().astype(int).tolist(),(md(L,"wall"),md(C,"wall")),md(L,"ceil"),(md(L,"win"),md(L,"win",95)),round(float(C[ok].mean()),1),round(float(d[ok].std()),1),round(float(d2[ok].std()),1)]
    print(j,"EX" if j in EX else "","\n   my ",*st(A),"\n   dod",*st(V))
    if j in("P1022898","P1023040","P1023117","P1023164","P1023180","P1023227","P1023278","P1023311"):
        w=lambda x:cv2.copyMakeBorder(cv2.resize(x,None,fx=420/x.shape[0],fy=420/x.shape[0],interpolation=3)[:, :630],0,0,0,max(0,630-round(x.shape[1]*420/x.shape[0])),0);rows.append(np.hstack([w(a),w(v)]))
R=[np.hstack(rows[i:i+2]) if 0 else rows[i] for i in range(len(rows))];cv2.imwrite(S+"cmp1.jpg",np.vstack(R[:8])[...,::-1])
