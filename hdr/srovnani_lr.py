"""Srovnani: Lightroom HDR (jen slouceni + Auto) vs. moje uprava vs. externi firma. Nahledy LR bere z cache nahledu katalogu, nic nemeni."""
import os,json,sqlite3,glob,subprocess,html
H=os.path.dirname(os.path.abspath(__file__)); O=H+'/srovnani-lr'; os.makedirs(O,exist_ok=True)
L=os.path.expanduser('~/Pictures/Lightroom/'); P=L+'Lightroom Catalog Previews.lrdata/'
MY=os.path.expanduser('~/Desktop/2026-Plocha/12/Fornůsek Brno byty - HDR/Byt 1 Brno/')
EX=os.path.expanduser('~/Downloads/Fornůsek – fotky od firmy/Brno byt 1/původní velikost/')
c=sqlite3.connect('file:'+L+'Lightroom Catalog.lrcat?mode=ro',uri=True)
rows=c.execute("select i.id_local,fi.baseName from Adobe_images i join AgLibraryFile fi on i.rootFile=fi.id_local where fi.baseName like '%-HDR' order by 2").fetchall()
grp={os.path.basename(g['files'][0]).rsplit('.',1)[0]:g['id'] for g in json.load(open(H+'/groups.json'))}
ext={d['id']:d['soubor'] for d in json.load(open(H+'/srovnani/data.json'))}
out=[]
for iid,name in rows:
    base=name[:-4]; gid=grp.get(base)
    lr=f'{O}/lr/{name}.jpg'
    if not os.path.exists(lr): continue
    w=''
    my=MY+gid+'.jpg' if gid and os.path.exists(MY+gid+'.jpg') else None
    ex=EX+ext[gid] if gid in ext and os.path.exists(EX+ext[gid]) else None
    out.append((gid or base,name,lr,my,ex,w))
out.sort()
def im(p,t):return f'<figure><figcaption>{t}</figcaption><img loading=lazy src="file://{html.escape(p)}"></figure>' if p else f'<figure class=none><figcaption>{t}</figcaption><div>není</div></figure>'
h=['<!DOCTYPE html><html lang=cs><meta charset=utf-8><title>Byt 1 Brno – Lightroom vs. moje vs. firma</title><style>body{font:15px -apple-system;background:#111;color:#ddd;margin:20px}h1{font-size:20px}.r{margin:0 0 34px}.r h2{font-size:15px;margin:0 0 6px;color:#fff}.g{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}figure{margin:0}figcaption{font-size:12px;color:#aaa;margin-bottom:3px}img{width:100%;display:block;cursor:zoom-in}img.z{position:fixed;inset:0;width:100vw;height:100vh;object-fit:contain;background:#000;z-index:9;cursor:zoom-out}.none div{aspect-ratio:3/2;display:grid;place-items:center;background:#222;color:#666}</style>',
   f'<h1>Byt 1 Brno – {len(out)} HDR z Lightroomu (jen sloučení + Auto, bez úprav) · moje úprava · externí firma</h1><p>Kliknutím fotku zvětšíš.</p>']
for gid,name,lr,my,ex,w in out:
    h.append(f'<div class=r><h2>{gid} · {name}</h2><div class=g>{im(lr,"Lightroom HDR")}{im(my,"Moje úprava")}{im(ex,"Externí firma")}</div></div>')
h.append('<script>document.onclick=e=>{if(e.target.tagName=="IMG")e.target.classList.toggle("z")}</script>')
open(O+'/index.html','w').write('\n'.join(h))
print(len(out),'my',sum(1 for x in out if x[3]),'ext',sum(1 for x in out if x[4]),'lr widths',sorted(set(x[5] for x in out)))
