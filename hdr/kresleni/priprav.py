import json,os
from PIL import Image
from kresli import B,V
J={'Byt':'Evžena Rošického – byt 2+kk','Stavební pozemek':'Vřesina – stavební pozemek'};out=[]
for f in json.load(open('../fotober/fotky.json')):
    rel=os.path.splitext(f['rel'])[0]+'.jpg';g=dict(id=f['id'],job=f['job'],slozka=J[f['job']],rel=rel);im=Image.open(os.path.join(B,g['slozka'],'Fotober',V[0],rel)).convert('RGB')
    im.thumbnail((3000,3000),Image.LANCZOS);g['w'],g['h']=im.size;im.save(f"n/{f['id']}.jpg",quality=90);im.thumbnail((260,260));im.save(f"n/t-{f['id']}.jpg",quality=85);out.append(g)
out.sort(key=lambda g:not g['rel'].startswith('drone/'));json.dump(out,open('fotky.json','w'),ensure_ascii=False);print(len(out))
