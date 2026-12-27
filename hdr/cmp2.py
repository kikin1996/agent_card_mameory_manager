import style as s,sys,glob,os,cv2,numpy as np
D=s.H+"/ref/pary/";S="/private/tmp/claude-501/s/883289135960/scratchpad/";EX={"P1023173","P1023192","P1023206","P1023227","P2003775"};R=[]
for j in sys.argv[2].split(","):
    z=np.load(D+j+".npz");m={k[2:]:z[k].astype(np.float32)/255 for k in z.files if k[:2]=="m_"};a=s.render(z["hdr"],m,j in EX);a=(np.clip(cv2.cvtColor(a,cv2.COLOR_LAB2RGB),0,1)*255).astype(np.uint8);v=z["ven"]
    w=lambda x:cv2.copyMakeBorder(cv2.resize(x,None,fx=500/x.shape[0],fy=500/x.shape[0],interpolation=3)[:, :750],0,0,0,max(0,750-round(x.shape[1]*500/x.shape[0])),0);R.append(np.hstack([w(a),w(v)]))
cv2.imwrite(S+sys.argv[1],np.vstack(R)[...,::-1])
