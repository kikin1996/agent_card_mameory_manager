import json,os,sys,rawpy,cv2,numpy as np
H=os.path.dirname(os.path.abspath(__file__));R=os.path.expanduser("~/Desktop/2026-Plocha/12/Fornůsek Brno byty/")
S=sys.argv[1];G=json.load(open(H+"/groups.json"));os.makedirs(S,exist_ok=True)
from itertools import groupby
for k,it in groupby(G,lambda g:g["id"].split("-")[0]):
    T=[]
    for g in it:
        with rawpy.imread(R+g["files"][0]) as r:
            im=cv2.imdecode(np.frombuffer(r.extract_thumb().data,np.uint8),1) 
        if im is None: print("x",g["id"]);continue
        h,w=im.shape[:2];s=min(400/w,300/h);im=cv2.resize(im,None,fx=s,fy=s,interpolation=3)
        c=np.full((325,405,3),40,np.uint8);c[:im.shape[0],:im.shape[1]]=im;cv2.putText(c,g["id"],(5,318),0,.55,(255,255,255),1,16);T.append(c)
    n=5
    while len(T)%n:T.append(np.zeros_like(T[0]))
    rows=[np.hstack(T[i:i+n]) for i in range(0,len(T),n)]
    for p in range(0,len(rows),5):cv2.imwrite(f"{S}/{k}-{p//5}.jpg",np.vstack(rows[p:p+5]))
