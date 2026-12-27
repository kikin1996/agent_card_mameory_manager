# barevna matice: aby odstiny odpovidaly barvam z fotaku
import pipeline as p,json,numpy as np,cv2
from scipy.optimize import least_squares
p.CM=None;A=[];B=[]
for g in json.load(open(p.H+"/groups.json")):
    if g["drone"] or g["model"]!="DC-S5" or int(g["id"][-2:])%3:continue
    a,_,_=p.load(g["files"][0],True);v=p.preview(g["files"][0])[...,::-1];a=cv2.resize(a.astype(np.float32)/65535,(150,100),interpolation=3);v=p.dec(cv2.resize(v,(150,100),interpolation=3).astype(np.float32)/255)
    m=(a.max(2)<.8)&(a.min(2)>.004)&(v.max(2)<.75)&(v.min(2)>.01);A.append(a[m]);B.append(v[m])
A=np.concatenate(A);B=np.concatenate(B);A/=A.sum(1,keepdims=True);B/=B.sum(1,keepdims=True)
w=.05+np.abs(B-1/3).max(1);print(len(A))
def M(x):return np.array([[1-x[0]-x[1],x[0],x[1]],[x[2],1-x[2]-x[3],x[3]],[x[4],x[5],1-x[4]-x[5]]])
def f(x):
    q=A@M(x).T;q=q/q.sum(1,keepdims=True);return ((q-B)*w[:,None]).ravel()
o=least_squares(f,np.zeros(6),loss="soft_l1",f_scale=.005);m=M(o.x);print(m.round(3),"chyba",np.abs(f(0*o.x)).mean(),"->",np.abs(f(o.x)).mean())
json.dump((.68*m+.12*np.eye(3)+.2*np.tile([.2126,.7152,.0722],(3,1))).tolist(),open(p.H+"/color.json","w"))
