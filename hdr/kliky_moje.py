# klicky do vlastnich uprav: svetla klicka z Lightroom exportu, maska podle jasu
import sys;sys.argv=['x','nic'];src=open('bendl_okna.py').read().split("for i in sys.argv[1:] or W:")[0];exec(src)
B=os.path.expanduser('~/Desktop/2026-Plocha/12/Bendl/Evžena Rošického – byt 2+kk/');import subprocess
for i,n in(('er-6412','P2016414'),('er-6419','P2016421')):
    assert os.path.exists(B+f'původní velikost/{n}.jpg'),n
    a=cv2.imread(D+f'full-{i}.jpg').astype(np.float32);l=cv2.imread(E+f'export/{i}.jpg').astype(np.float32);H=np.load(D+i+'.npy').astype(np.float32);h,w=a.shape[:2];K=klika(W[i],H,np.zeros((h,w),np.float32));K=bl(cv2.erode(K,np.ones((2,2))),.8)
    zone=poly([q for _,q in W[i]['ne']],h,w);K*=zone;o=(a*(1-K[...,None])+l*K[...,None]+.5).astype(np.uint8);t=B+f'původní velikost/{n}.jpg';cv2.imwrite(t,o,[1,95]);subprocess.run(['sips','-Z','3400','-s','formatOptions','90',t,'--out',B+f'zmenšená velikost/{n}.jpg'],capture_output=True,check=True)
    z='../zalohy/bendl/moje/'+i+'.jpg';cv2.imwrite(z,o,[1,95]);subprocess.run(['sips','-Z','2000','-s','formatOptions','90',z,'--out',f'ladeni/n/moje-{i}.jpg'],capture_output=True,check=True);subprocess.run(['sips','-Z','2400','-s','formatOptions','88',z,'--out',f'/private/tmp/claude-501/s/770148853083/scratchpad/cmp/m/{i}.jpg'],capture_output=True,check=True);print(i)
