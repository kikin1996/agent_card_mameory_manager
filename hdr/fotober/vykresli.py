"""Vykresli vsechny fotky podle ulozeno.json do hotovo/<projekt>/{původní velikost,zmenšená velikost}. Originaly se nemeni."""
import json,os,shutil,numpy as np
from PIL import Image,ImageOps
from concurrent.futures import ProcessPoolExecutor
from uprava import KL,obraz
H=os.path.dirname(os.path.abspath(__file__));Z=H+'/../porovnani/fotober/'
def jedna(a):
    f,p=a;p={k:float(np.clip(float(p.get(k,0)),-2,2)) for k in KL};s=Z+f['src'];im=Image.open(s);icc=im.info.get('icc_profile');dpi=im.info.get('dpi',(300,300));rel=os.path.splitext(f['rel'])[0]+'.jpg'
    d,z=[os.path.join(H,'hotovo',f['job'],v,rel) for v in('původní velikost','zmenšená velikost')]
    for t in(d,z):os.makedirs(os.path.dirname(t),exist_ok=True)
    im=ImageOps.exif_transpose(im).convert('RGB');zm=any(p.values())
    if zm:im=Image.fromarray(obraz(np.asarray(im),p));im.save(d,quality=95,subsampling=0,icc_profile=icc,dpi=dpi)
    else:shutil.copyfile(s,d)
    im.thumbnail((3400,3400),Image.LANCZOS);im.save(z,quality=90,icc_profile=icc,dpi=dpi);return f['id'],zm
if __name__=='__main__':
    st=json.load(open(H+'/ulozeno.json'))['nastaveni'];F=json.load(open(H+'/fotky.json'))
    with ProcessPoolExecutor(4) as e:r=list(e.map(jedna,[(f,st.get(f['id'],{})) for f in F]))
    print('vykresleno',len(r),'upravenych',sum(z for _,z in r))
