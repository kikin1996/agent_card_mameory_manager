import cv2,numpy as np,sys
def st(p):
    a=cv2.imread(p);a=cv2.resize(a,(1600,int(1600*a.shape[0]/a.shape[1])),interpolation=cv2.INTER_AREA);L=cv2.cvtColor(a.astype(np.float32)/255,cv2.COLOR_BGR2LAB)[...,0]
    q=np.percentile(L,[1,5,10,25,50,75,90,99]);g=cv2.GaussianBlur(L,(0,0),25);loc=np.abs(L-g).mean();fine=np.abs(L-cv2.GaussianBlur(L,(0,0),2)).mean()
    return ' '.join(f'{x:5.1f}' for x in q)+f' | stredni lok {loc:4.2f} jemny {fine:4.2f}'
print('                p1    p5   p10   p25   p50   p75   p90   p99')
EX='/Users/kristiankaras/Downloads/Fornůsek – fotky od firmy/Brno byt 1/původní velikost/'
for n,lab in [('srovnani-lr/upr4/P2005061-HDR.jpg','koupelna kolo4'),(EX+'P2005065.jpg','koupelna firma'),('srovnani-lr/upr4/P2004914-HDR.jpg','balkon kolo4'),(EX+'P2004914.jpg','balkon firma')]:print(f'{lab:15s}',st(n))
import glob
for f in sorted(glob.glob(EX+'*.jpg'))[:14]:print(f'{"firma "+f[-12:-4]:15s}',st(f))
for f in sorted(glob.glob('srovnani-lr/upr4/P200[48]*-HDR.jpg'))+sorted(glob.glob('srovnani-lr/upr4/P2004991-HDR.jpg')):print(f'{"k3 "+f[-17:-8]:15s}',st(f))
