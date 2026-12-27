"""Lightroom export + maska oken podle skutecneho jasu v HDR + obloha (stejna jako u vlastnich uprav)."""
import sys,os,cv2,numpy as np,nebe,pipeline as p
D='/private/tmp/claude-501/s/770148853083/scratchpad/bd/';E=os.path.expanduser('~/Desktop/2026-Plocha/12/Bendl/Evžena Rošického – byt 2+kk/Lightroom/')
W=dict(
 # okno = hruby obrys cele okenni sestavy (i s zaluziemi), sklo = tabule pod zaluzii, ne = klicky, hor = pod tim uz neni nebe
 **{'er-6412':dict(okno=[[[0,0],[.0425,0],[.0425,.4],[0,.4]],[[.1025,.05],[.16,.1],[.16,.42],[.1025,.42]]],sklo=[[[0,.1265],[.041,.164],[.041,.508],[0,.508]],[[.104,.226],[.122,.2455],[.1535,.272],[.1535,.508],[.104,.508]]],ne=[(1.45,[[.1,.275],[.12,.285],[.1265,.32],[.1245,.356],[.115,.356],[.111,.315],[.1,.315]])]),
 'er-6419':dict(okno=[[[.062,0],[.2,0],[.2,.45],[.062,.45]],[[.236,.17],[.275,.17],[.275,.44],[.236,.44]]],sklo=[[[.0636,.1475],[.1985,.2665],[.1985,.522],[.0636,.522]],[[.238,.302],[.272,.33],[.272,.522],[.238,.522]]],ne=[(3.2,[[.06,.23],[.08,.23],[.08,.315],[.064,.315],[.06,.26]]),(1.45,[[.236,.348],[.249,.352],[.2535,.385],[.252,.405],[.244,.405],[.236,.38]])]),
 'er-6440':dict(okno=[[[.4595,.27],[.498,.26],[.498,.5],[.4595,.5]],[[.511,.25],[.569,.22],[.569,.5],[.511,.5]],[[.59,.2],[.6745,.17],[.6745,.5],[.59,.5]]],sklo=[[[.4616,.379],[.4955,.3675],[.4955,.4972],[.4616,.4972]],[[.5131,.362],[.5667,.346],[.5667,.4972],[.5131,.4972]],[[.5922,.336],[.6722,.3115],[.6722,.4962],[.5922,.4962]]],ne=[]),
 'er-6447':dict(okno=[[[.766,0],[1,0],[1,.515],[.766,.515]],[[.654,.1],[.715,.1],[.715,.515],[.654,.515]],[[.618,.2],[.635,.2],[.635,.515],[.618,.515]]],sklo=[[[.7676,.2035],[.9382,0],[1.01,0],[1.01,.6075],[.9552,.5926],[.7679,.5617]],[[.6558,.324],[.7123,.2614],[.7124,.5560],[.6558,.5439]]],ne=[]),
 'er-6496':dict(okno=[[[.54,.3],[.595,.3],[.595,.513],[.54,.513]],[[.606,.3],[.669,.3],[.669,.513],[.606,.513]],[[.685,.3],[.756,.3],[.756,.513],[.685,.513]]],sklo=[[[.5428,.4125],[.5928,.4065],[.5928,.511],[.5428,.511]],[[.6087,.4045],[.6665,.3985],[.6665,.511],[.6087,.511]],[[.688,.399],[.753,.392],[.753,.511],[.688,.511]]],ne=[])})
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1));bl=lambda x,s:cv2.GaussianBlur(x.astype(np.float32),(0,0),s)
def poly(Q,h,w):
    m=np.zeros((h,w),np.uint8)
    for q in Q:cv2.fillPoly(m,[np.round(np.array(q)*[w,h]*16).astype(np.int32)],255,cv2.LINE_AA,4)
    return m.astype(np.float32)/255
def klika(c,H,A):
    """klicka podle jasu: je tmavsi nez obloha i nez fasada; hrana proti obloze se prida k ni (dosadi ji az maska oblohy)"""
    h,w=A.shape;K=np.zeros((h,w),np.float32);L=bl(np.log2(H.max(2)+1e-3),1.)
    for T,q in c['ne']:
        z=poly([q],h,w)>.5;b=(z&(L<T)).astype(np.uint8);b=cv2.morphologyEx(b,cv2.MORPH_OPEN,np.ones((5,5)));n,l,st,_=cv2.connectedComponentsWithStats(b)
        if n<2:continue
        m=(l==1+int(np.argmax(st[1:,4]))).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9)))
        sky=cv2.dilate((A>.9).astype(np.uint8),np.ones((13,13)));k=np.maximum(bl(m,.8),bl(cv2.dilate(m,np.ones((9,9)))*sky*(cv2.blur((A>.9).astype(np.float32),(15,15))>.12),.7));K=np.maximum(K,k)
    return np.clip(K,0,1)
for i in sys.argv[1:] or W:
    c=W[i];im=p.dec(cv2.imread(E+f'export/{i}.jpg')[...,::-1].astype(np.float32)/255);h,w=im.shape[:2];H=np.load(D+i+'.npy').astype(np.float32);Y=p.lum(H);ok=poly(c['okno'],h,w)
    S=float(np.percentile(Y[(ok>.5)&(Y>5)],70));r=Y/S
    # obloha: jas proti lokalni obloze
    k=((r>.6)&(ok>.5)).astype(np.float32);z=.25;ks=cv2.resize(k,None,fx=z,fy=z,interpolation=3);O=cv2.resize((bl(cv2.resize(Y*k,None,fx=z,fy=z,interpolation=3),40)+.01*S)/(bl(ks,40)+.01),(w,h));q=Y/O
    A=bl(ss(q,.3,.72),.7)*ok
    # vyhled (domy, stromy) v samostatne expozici
    if c['sklo']:
        wb=np.median(H[(A>.97)],0);wb=(p.lum(wb[None])[0]/wb)**.85;v=H/S*wb;v=v*1.7;v=np.where(v<.6,v,.6+.4*(1-np.exp(-(v-.6)/.4))).astype(np.float32)
        V=bl(poly(c['sklo'],h,w),.8)*(1-klika(c,H,A));im=im*(1-V[...,None])+v*V[...,None]
    kk=(A>.97).astype(np.float32);f=lambda x:cv2.resize(x,None,fx=z,fy=z,interpolation=3);old=cv2.resize((bl(f(im*kk[...,None]),8)+.0005)/((bl(f(kk),8)+.0005)[...,None]),(w,h))
    N=nebe.sky(h,w,.5*w,.5,.2);a=A[...,None];F=np.maximum(im-a*old,0);F=F*(1-ss(a,.85,.97));R=F+a*N
    R=np.where(a>.004,R,im);out=p.enc(np.clip(R,0,1));os.makedirs(E+'export-nebe',exist_ok=True)
    cv2.imwrite(E+f'export-nebe/{i}.jpg',(np.clip(out,0,1)*255+.5).astype(np.uint8)[...,::-1],[1,95]);print(i,round(S,1),round(float((A>.5).mean()*100),2),flush=True)
