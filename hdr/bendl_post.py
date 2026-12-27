"""Dodelavky k Bendlovi: cista svetla, barva kuchyne, balkon, snih."""
import cv2,numpy as np
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
KU={'er-6454':(.5,1),'er-6461':(.5,1),'er-6468':(.2,.6),'er-6475':(.3,.95),'er-6482':(.3,.95),'er-6489':(0,.37),'er-6496':(0,.36)}
KOUP={'er-6503','er-6510','er-6517','er-6524','er-6531','er-6538'};BAL={'er-6552','er-6559'}
def gf(g,p,r,e):
    b=lambda x:cv2.blur(x,(2*r+1,2*r+1));mi,mp=b(g),b(p);a=(b(g*p)-mi*mp)/(b(g*g)-mi*mi+e);return b(a)*g+b(mp-a*mi)
def post(i,im):
    x=cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_RGB2LAB);L,A,B=x[...,0],x[...,1],x[...,2];h,w=L.shape
    C=np.hypot(A,B);H=np.degrees(np.arctan2(B,A))%360;bl=lambda q,s:cv2.GaussianBlur(q.astype(np.float32),(0,0),s)
    if i.startswith('er-') and 'dron' not in i and i not in BAL and i not in('er-6630','er-6637'):
        # zluta a zelena zare svetel a LED zpatky na bilou
        lo,hi=((58,76) if i in('er-6524','er-6531','er-6538') else (72,86) if i in KOUP else (62,76));k=ss(L,lo,hi)*ss(H,82,98)*(1-ss(H,205,225));k=bl(k,w/1500);f=1-(.8 if i in KOUP else .92)*k
        x[...,1]*=f;x[...,2]*=f
        # kamerove svetlo: L prepalene zare dorovnat do bila
        if i in KU:   # kuchynska linka: petrolejova, bez prechodu zelena/modra
            x0,x1=KU[i];xx=np.arange(w)[None,:]/w;m=ss(xx,x0-.02,x0+.01)*(1-ss(xx,x1-.01,x1+.02))*ss(H,110,140)*(1-ss(H,270,290))*ss(C,2,4)*(1-ss(L,62,72));m=bl(m*np.ones_like(L),w/2500)
            c=np.hypot(x[...,1],x[...,2]);c2=np.clip(c*1.1,0,13.);c2=np.maximum(c2,8.5*ss(L,22,40));t=np.radians(208)
            x[...,1]=x[...,1]*(1-m)+m*c2*np.cos(t);x[...,2]=x[...,2]*(1-m)+m*c2*np.sin(t)
    if i=='er-6559':x=x[:int(h*.962),int(w*.019):int(w*.981)];L,h,w=x[...,0],*x.shape[:2]   # er-6559 rez: predmet u spodni hrany
    if i in BAL:
        g=cv2.resize(L,(w//4,h//4),interpolation=3)/100;r=max(8,w//100);b=np.clip(cv2.resize(gf(g,g,r//2,.01),(w,h)),.02,1)
        t=np.where(b<.75,np.power(b/.75,.42)*.75,b);nL=L*np.minimum(t/b,3.2);nL=L+(nL-L)*(1-ss(b,.55,.75))
        x[...,0]=np.clip(nL+6*ss(b,.6,.85),0,97);q=1-.15*(1-ss(b,.5,.7));x[...,1]*=q;x[...,2]*=q
    if i.startswith('vr'):   # snih neutralni
        s=(L>72)&(C<9);s[:h//3]&=False
        if s.sum()>5000:
            a,b=np.median(A[s]),np.median(B[s]);k=.85*ss(L,30,70)*(1-ss(C,14,26));x[...,1]-=a*k;x[...,2]-=(b-.5)*k
    return (np.clip(cv2.cvtColor(x,cv2.COLOR_LAB2RGB),0,1)*255+.5).astype(np.uint8)
