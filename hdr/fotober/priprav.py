"""Nahledy pro editor z fotek od Fotoberu v ../porovnani/fotober/{er,vr}."""
import json,os
from PIL import Image,ImageOps
Z='../porovnani/fotober';out=[]
for j,job in(('er','Byt'),('vr','Stavební pozemek')):
    l=[os.path.relpath(os.path.join(r,x),Z) for r,_,f in os.walk(f'{Z}/{j}') for x in f if x.lower().endswith('.jpg') and not x.startswith('.')]
    for p in sorted(l,key=lambda p:('drone/' in p,p)):
        i=j+'-'+os.path.splitext(os.path.basename(p))[0];im=ImageOps.exif_transpose(Image.open(f'{Z}/{p}')).convert('RGB')
        a=im.copy();a.thumbnail((2400,2400),Image.LANCZOS);a.save(f'n/{i}.jpg',quality=92);a.thumbnail((260,260));a.save(f'n/t-{i}.jpg',quality=85)
        out.append(dict(id=i,job=job,src=p,rel=os.path.relpath(p,j)))
json.dump(out,open('fotky.json','w'),ensure_ascii=False);print(len(out))
