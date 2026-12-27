import cv2,numpy as np,sys
sys.path.insert(0,"hdr");import pipeline as p
T=[]
for c in sys.argv[2:]:
    i,x,y=c.split(":");a=cv2.imread(p.path(i));h,w=a.shape[:2];x,y=int(float(x)*w),int(float(y)*h);b=a[y:y+600,x:x+900];T.append(cv2.copyMakeBorder(b,0,600-b.shape[0],0,900-b.shape[1],0))
if len(T)%2:T.append(T[0]*0)
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(T[i:i+2]) for i in range(0,len(T),2)]))
