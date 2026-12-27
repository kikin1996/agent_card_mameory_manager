import style as s,numpy as np,glob,os,cv2,torch,json,sys
torch.manual_seed(0);torch.set_num_threads(8);rng=np.random.default_rng(0)
D=s.H+"/ref/pary/";EX={"P1023173","P1023192","P1023206","P1023227","P2003775"};X=[]
for f in sorted(glob.glob(D+"*.npz")):
    j=os.path.basename(f)[:-4];z=np.load(f);m={k[2:]:z[k].astype(np.float32)/255 for k in z.files if k[:2]=="m_"};h=s.cam(z["hdr"]);ext=j in EX
    l,p50,C=s.context(h,m,ext);n,G=s.neutral(h,m,ext);n=cv2.resize(n,h.shape[1::-1]);V=cv2.cvtColor(z["ven"].astype(np.float32)/255,cv2.COLOR_RGB2LAB);ok=cv2.erode(z["ok"].astype(np.uint8),np.ones((9,9)))>0
    ok&=m["sky"]<.2;g=np.abs(V[...,0]-s.bl(V[...,0],2));ok&=g<6
    i=rng.choice(np.flatnonzero(ok),60000);c=np.stack([np.log((h[...,0]+1e-5)/(h[...,1]+1e-5)),np.log((h[...,2]+1e-5)/(h[...,1]+1e-5))],-1)
    X.append(dict(j=j,ext=ext,l=l.ravel()[i],C=C.reshape(-1,C.shape[-1])[i],L=V[...,0].ravel()[i]/100,ab=V[...,1:].reshape(-1,2)[i],c=c.reshape(-1,2)[i],n=n.reshape(-1,2)[i],win=m["win"].ravel()[i]))
T=lambda k,S:torch.from_numpy(np.concatenate([x[k] for x in S]).astype(np.float32))
def fit(S,n=2500):
    net=s.Net();o=torch.optim.AdamW(net.parameters(),3e-3,weight_decay=.05);sc=torch.optim.lr_scheduler.OneCycleLR(o,6e-3,total_steps=n);l,C,L,w=T("l",S),T("C",S),T("L",S),T("win",S)
    for k in range(n):
        i=torch.randint(len(l),(8192,));cc=C[i].clone();sh=torch.randn(len(i),1)*.25;cc[:,:4]+=torch.randn(len(i),4)*.2;cc[:,4:6]+=torch.randn(len(i),2)*.4;ll=l[i].clone().requires_grad_(True)
        y=net(ll,cc);g=torch.autograd.grad(y.sum(),ll,create_graph=True)[0]
        loss=((1-.6*w[i])*torch.nn.functional.smooth_l1_loss(y,L[i],beta=.04,reduction="none")).mean()+.05*torch.relu(.012-g).mean();o.zero_grad();loss.backward();o.step();sc.step()
    return net
if "cv" in sys.argv:
    E=[]
    for k in range(6):
        te=X[k::6];net=fit([x for i,x in enumerate(X) if i%6!=k],1500)
        for x in te:
            y=net(torch.from_numpy(x["l"]),torch.from_numpy(x["C"])).detach().numpy();w=x["win"]>.6;e=y-x["L"];E.append((x["j"],round(100*np.abs(e).mean(),1),round(100*e.mean(),1),round(100*e[w].mean(),1) if w.sum()>500 else None))
    for e in sorted(E):print("neviděno",*e)
    print("prumerna odchylka jasu",np.mean([e[1] for e in E]))
net=fit(X,5000);torch.save(net.state_dict(),s.H+"/style.pt");y=net(T("l",X),T("C",X)).detach();print("po uceni",float(100*(y-T("L",X)).abs().mean()))
# barvy: matice 3x3 po lokalnim vyvazeni, sila vyvazeni a sytost
from scipy.optimize import least_squares
c,n,ab,L=[np.concatenate([x[k] for x in X if 1]) for k in("c","n","ab","L")];ii=rng.choice(len(L),150000);c,n,ab,L=c[ii],n[ii],ab[ii],L[ii];k=(L>.12)&(L<.95);c,n,ab,L=c[k],n[k],ab[k],L[k]
def col(q,c,n,L):
    r=c-q[6]*n;x=np.stack([np.exp(r[:,0]),np.ones(len(r)),np.exp(r[:,1])],1);M=np.array([[1-q[0]-q[1],q[0],q[1]],[q[2],1-q[2]-q[3],q[3]],[q[4],q[5],1-q[4]-q[5]]]);x=np.maximum(x@M.T,1e-3);Y=np.where(L>.08,((L*100+16)/116)**3,L*100/903.3);x=x/(x@s.W)[:,None]*Y[:,None]
    return cv2.cvtColor(np.maximum(x,0).astype(np.float32)[None],cv2.COLOR_LRGB2LAB)[0,:,1:]
f=lambda q:(col(q,c,n,L)-ab).ravel()
A=1.0;I=np.r_[np.zeros(6),A];a=col(I,c,n,L);hu=lambda x:np.degrees(np.arctan2(x[:,1],x[:,0]))%360;C0,C1=np.hypot(*a.T),np.hypot(*ab.T);sat,hs=[],[]
for t in range(0,360,30):
    m=(C0>8)&(C1>6)&(np.abs((hu(a)-t+180)%360-180)<22);q=m.sum()/(m.sum()+1500);sr=np.median(C1[m]/C0[m]) if m.sum()>50 else 1.15;h_=np.median((hu(ab[m])-t-(hu(a[m])-t)+180)%360-180) if m.sum()>50 else 0
    sat.append(float(np.clip(q*sr+(1-q)*1.15,.75,1.45)));hs.append(float(np.clip(q*h_,-10,10)));print("odstin",t,int(m.sum()),round(sat[-1],2),round(hs[-1],1))
json.dump(dict(wb=A,sat=sat,hue=hs),open(s.H+"/style_color.json","w"))
