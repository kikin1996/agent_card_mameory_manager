"""Sloucene HDR pro Lightroom jako 32bit float TIFF (bez rucniho slucovani). python bendl_tif.py ID..."""
import sys,os,json,cv2,numpy as np,pipeline as p,style
B=os.path.expanduser('~/Desktop/2026-Plocha/12/Bendl/');p.R=B
PAR=json.load(open(p.H+'/bendl_par.json'))
for g in json.load(open(p.H+'/bendl_groups.json')):
    if g['id'] not in sys.argv[1:]:continue
    pr=dict(PAR.get(g['id'].rsplit('-',1)[0],{}),**PAR.get(g['id'],{}));pr['scene']=1
    if g['id'].startswith('vr') or g['drone']:pr.setdefault('ext',True)
    h,m,info,ext=p.process(g,False,pr)
    if not g['drone']:h=style.cam(h)
    z=1500/max(h.shape);s=np.maximum(cv2.resize(h,None,fx=z,fy=z,interpolation=3),1e-6).astype(np.float32);ms={k:cv2.resize(np.asarray(v,np.float32),s.shape[1::-1]) for k,v in m.items()}
    n,G=style.neutral(s,ms,ext)
    h=h*np.exp(-.92*np.array([G[0],0,G[1]])).astype(np.float32) if ext else h*np.exp(-.92*cv2.resize(np.stack([n[...,0],0*n[...,0],n[...,1]],-1),h.shape[1::-1])).astype(np.float32);Y=style.lum(s);r=(ms['win']<.3)&(ms['sky']<.3)&(ms['lamp']<.3);r=r if r.mean()>.05 else np.ones_like(r)
    h=h*(.3 if not ext else .22)/np.percentile(Y[r],60)
    if not ext:   # plynule stlaceni svetel (bez masek): vyhled z okna se vejde do rozsahu Lightroomu
        y=np.maximum(style.lum(h),1e-6);k=.5;h=h*np.where(y>k,k*(y/k)**.4/y,1)[...,None].astype(np.float32)
    d=B+g['files'][0].split('/')[0]+'/Lightroom/';os.makedirs(d,exist_ok=True)
    cv2.imwrite(d+g['id']+'.tif',np.clip(h,0,None).astype(np.float32)[...,::-1],[cv2.IMWRITE_TIFF_COMPRESSION,1]);print(g['id'],h.shape,G,float(h.max()),flush=True)
