import sys,cv2,numpy as np,glob
d,o,n,w=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]);F=sys.argv[5].split(",") if len(sys.argv)>5 else [f.split("/")[-1][:-4] for f in sorted(glob.glob(d+"/*.jpg"))]
T=[]
for f in F:
    a=cv2.imread(f"{d}/{f}.jpg");H=w*3//4
    if a is None:continue
    s=min(w/a.shape[1],H/a.shape[0]);a=cv2.resize(a,None,fx=s,fy=s,interpolation=3);c=np.full((H+4,w+4,3),30,np.uint8);c[:a.shape[0],:a.shape[1]]=a;cv2.putText(c,f,(6,H-4),0,.6,(0,255,255),1,16);T.append(c)
while len(T)%n:T.append(np.zeros_like(T[0]))
cv2.imwrite(o,np.vstack([np.hstack(T[i:i+n]) for i in range(0,len(T),n)]))
