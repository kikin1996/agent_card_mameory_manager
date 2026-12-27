"""Mereni LR exportu vs. moje uprava: jas, bila stena, prepal. Jen cte."""
import sys,json,cv2,numpy as np,os
MY=os.path.expanduser('~/Desktop/2026-Plocha/12/Fornůsek Brno byty - HDR/Byt 1 Brno/')
def m(p):
    a=cv2.imread(p);a=cv2.resize(a,(1200,int(1200*a.shape[0]/a.shape[1])))
    X=cv2.cvtColor(a.astype(np.float32)/255,cv2.COLOR_BGR2LAB);L,A,B=X[...,0],X[...,1],X[...,2];C=np.hypot(A,B)
    w=(L>55)&(L<97)&(C<14);thr=np.percentile(L[w],60) if w.sum()>500 else 0;w=w&(L>=thr)
    return dict(med=round(float(np.median(L)),1),p90=round(float(np.percentile(L,90)),1),p99=round(float(np.percentile(L,99)),1),prepal=round(float((L>98).mean()*100),2),
                bila_L=round(float(np.median(L[w])),1),bila_a=round(float(np.median(A[w])),2),bila_b=round(float(np.median(B[w])),2),syt=round(float(np.median(C)),1))
g={x['id']:os.path.basename(x['files'][0])[:-4] for x in json.load(open('groups.json'))}
for gid in sys.argv[2:]:
    n=g[gid]; lr=f'srovnani-lr/{sys.argv[1]}/{n}-HDR.jpg'
    print(gid,n,'LR',m(lr) if os.path.exists(lr) else None); print('   moje',m(MY+gid+'.jpg'))
