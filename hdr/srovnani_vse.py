"""Srovnani vsech fotek Bytu 1: Lightroom (kolo 4) vs. externi firma (kde je) vs. moje; s cisly."""
import os,json,html,cv2,numpy as np
B='/Users/kristiankaras/Documents/AI projekty/AI agents/AI card memory manager/hdr/srovnani-lr/'
MY='/Users/kristiankaras/Desktop/2026-Plocha/12/Fornůsek Brno byty - HDR/Byt 1 Brno/'
EX='/Users/kristiankaras/Downloads/Fornůsek – fotky od firmy/Brno byt 1/původní velikost/'
R=json.load(open(B+'vse.json'));ext={d['id']:d['soubor'] for d in json.load(open('srovnani/data.json'))}
def st(p):
    a=cv2.imread(p);a=cv2.resize(a,(1600,int(1600*a.shape[0]/a.shape[1])),interpolation=cv2.INTER_AREA);X=cv2.cvtColor(a.astype(np.float32)/255,cv2.COLOR_BGR2LAB);L=X[...,0];C=np.hypot(X[...,1],X[...,2])
    w=(L>70)&(C<12)
    return dict(jas=np.median(L),cerne=np.percentile(L,5),svetla=np.percentile(L,99),kontrast=np.abs(L-cv2.GaussianBlur(L,(0,0),25)).mean(),detail=np.abs(L-cv2.GaussianBlur(L,(0,0),2)).mean(),sytost=np.percentile(C,90),bila_b=np.median(X[...,2][w]) if w.sum()>500 else np.nan)
f=lambda p,t:f'<figure><figcaption>{t}</figcaption><img loading=lazy src="file://{html.escape(p)}"></figure>' if p else f'<figure class=no><figcaption>{t}</figcaption><div>firma tuto fotku nemá</div></figure>'
rows=[];tab=[]
for r in sorted(R,key=lambda r:(r['id'].startswith('byt1-dron'),r['id'])):
    lr=B+'upr/'+r['n']+'-HDR.jpg';fx=EX+ext[r['id']] if r['id'] in ext and os.path.exists(EX+ext[r['id']]) else None;my=MY+r['id']+'.jpg' if os.path.exists(MY+r['id']+'.jpg') else None
    rows.append((r,lr,fx,my))
    if fx and os.path.exists(lr) and r['id'] not in ('byt1-33','byt1-34','byt1-35','byt1-36','byt1-37'):tab.append((r['id'],st(lr),st(fx)))
K=[('jas','jas (medián)'),('cerne','černé (5 %)'),('svetla','světla (99 %)'),('kontrast','lokální kontrast'),('detail','jemná kresba'),('sytost','sytost'),('bila_b','bílá do teplé (b)')]
t='<table><tr><th>fotka</th>'+''.join(f'<th>{n}<br><small>LR / firma</small></th>' for _,n in K)+'</tr>'
avg={k:[[],[]] for k,_ in K}
for i,a,b in tab:
    t+=f'<tr><td>{i}</td>'+''.join(f'<td>{a[k]:.1f} / {b[k]:.1f}</td>' for k,_ in K)+'</tr>'
    for k,_ in K:avg[k][0].append(a[k]);avg[k][1].append(b[k])
t+='<tr class=avg><td>průměr</td>'+''.join(f'<td>{np.nanmean(avg[k][0]):.1f} / {np.nanmean(avg[k][1]):.1f}</td>' for k,_ in K)+'</tr></table>'
json.dump({k:[float(np.nanmean(v[0])),float(np.nanmean(v[1]))] for k,v in avg.items()},open(B+'vse_cisla.json','w'))
h=['<!DOCTYPE html><html lang=cs><meta charset=utf-8><title>Byt 1 Brno – Lightroom vs. firma (vše)</title><style>body{font:15px -apple-system;background:#111;color:#ddd;margin:20px}h2{font-size:15px;color:#fff;margin:26px 0 6px}.g{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}figure{margin:0}figcaption{font-size:12px;color:#aaa;margin-bottom:3px}img{width:100%;cursor:zoom-in}img.z{position:fixed;inset:0;width:100vw;height:100vh;object-fit:contain;background:#000;z-index:9;cursor:zoom-out}.no div{aspect-ratio:3/2;display:grid;place-items:center;background:#222;color:#666}table{border-collapse:collapse;font-size:13px;margin:10px 0 20px}td,th{border:1px solid #333;padding:4px 8px;text-align:center}tr.avg{font-weight:bold;color:#fff}</style>',
   f'<h1 style="font-size:20px">Byt 1 Brno – Lightroom (kolo 4) vs. externí firma · {len(rows)} fotek</h1><h2>Čísla u {len(tab)} fotek, které má i firma</h2><p>Šatna (byt1-33 až 37) je vyřazená: firma ji na fotce vyklidila, což naše pravidla zakazují.</p>{t}<p>Kliknutím fotku zvětšíš. Nejdřív fotky, které má i firma.</p>']
rows.sort(key=lambda x:(x[2] is None,x[0]['id']))
for r,lr,fx,my in rows:h.append(f'<h2>{r["id"]} · {r["n"]}</h2><div class=g>{f(lr,"Lightroom kolo 4")}{f(fx,"Externí firma")}{f(my,"Moje úprava")}</div>')
h.append('<script>document.onclick=e=>{if(e.target.tagName=="IMG")e.target.classList.toggle("z")}</script>')
open(B+'vse.html','w').write('\n'.join(h));print(len(rows),len(tab))
for i,a,b in tab:print(i,' '.join(f'{k}:{a[k]:.1f}/{b[k]:.1f}' for k,_ in K))
print('PRUMER',' '.join(f'{k}:{np.nanmean(avg[k][0]):.1f}/{np.nanmean(avg[k][1]):.1f}' for k,_ in K))
