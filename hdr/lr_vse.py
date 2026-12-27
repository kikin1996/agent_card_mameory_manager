"""Nastaveni.lua pro vsechny HDR Bytu 1: spolecne z kola 4, WB na fotku z mereni zakladniho exportu, exterier podle podilu oblohy."""
import os,re,json,sqlite3,cv2,numpy as np,sys
sys.path.insert(0,'.');from lr_mer import m
import pipeline as p
C=sqlite3.connect('file:'+os.path.expanduser('~/Pictures/Lightroom/Lightroom Catalog.lrcat')+'?mode=ro',uri=True)
TEST={'P2004858':(3900,17),'P2004879':(4100,19),'P2004914':(4850,23),'P2004991':(3800,16),'P2005061':(4550,23)}
g={os.path.basename(x['files'][0])[:-4]:x['id'] for x in json.load(open('groups.json'))}
rows=[];ID=re.compile(r'(Temperature|Tint) = (-?\d+)')
for f in sorted(os.listdir('srovnani-lr/lr')):
    n=f[:-8]
    if n in TEST:T,Ti=TEST[n]
    else:
        t=C.execute("select d.text from Adobe_images i join AgLibraryFile fi on i.rootFile=fi.id_local join Adobe_imageDevelopSettings d on d.image=i.id_local where fi.baseName=?",(n+'-HDR',)).fetchone()[0]
        d=dict(ID.findall(t));T,Ti=int(d['Temperature']),int(d['Tint'])
    a=cv2.imread('srovnani-lr/lr/'+f);s=1500/max(a.shape[:2]);v=cv2.resize(a,None,fx=s,fy=s)[...,::-1].copy()
    sky=float(p.segment(v)("sky").mean())
    x=m('srovnani-lr/lr/'+f)
    rows.append(dict(n=n,id=g.get(n,n),T=T,Ti=Ti,a=x['bila_a'],b=x['bila_b'],L=x['bila_L'],sky=round(sky*100,1)))
json.dump(rows,open('srovnani-lr/vse.json','w'),indent=1)
for r in rows:print(r)
