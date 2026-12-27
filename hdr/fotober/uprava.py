"""Uprava fotky; stejna matematika jako shader v index.html."""
import numpy as np
KL=('ev','kontrast','svetla','stiny','bila','cerna','teplota','odstin','sytost','zivost')
W=np.array([.2126,.7152,.0722],np.float32)
def uprav(x,p):
    l=np.power(x,2.2)*np.array([np.exp(.25*p['teplota']),np.exp(-.18*p['odstin']),np.exp(-.25*p['teplota'])],np.float32)*np.float32(2**p['ev'])
    if p['ev']>0:s=np.where(l<.7,l,.7+.3*(1-np.exp(-(l-.7)/.3)));l=l+(s-l)*min(1,p['ev']*2)
    c=np.power(np.maximum(l,0),1/2.2);L=np.maximum((c*W).sum(-1,keepdims=True),1e-4);m=np.minimum(L,1);n=1-m
    T=m+p['stiny']*1.3*m*n**3+p['svetla']*1.3*m**3*n+p['bila']*.15*m**4+p['cerna']*.15*n**6*np.minimum(1,m*8)+p['kontrast']*1.6*(m-.5)*m*n
    c=c*(np.maximum(T,0)/m)
    if p['ev']>0:c=np.where(L>1,c/L*m,c)
    Y=(c*W).sum(-1,keepdims=True);ch=c.max(-1,keepdims=True)-c.min(-1,keepdims=True)
    return np.clip(Y+(c-Y)*(1+p['sytost']+p['zivost']*(1-np.clip(ch*2,0,1))),0,1)
def obraz(a,p):
    o=np.empty_like(a)
    for y in range(0,a.shape[0],512):o[y:y+512]=(uprav(a[y:y+512].astype(np.float32)/255,p)*255+.5).astype(np.uint8)
    return o
