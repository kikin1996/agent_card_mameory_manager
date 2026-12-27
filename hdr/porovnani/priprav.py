import json,os,re
from PIL import Image,ImageOps
from concurrent.futures import ProcessPoolExecutor
B=os.path.expanduser('~/Desktop/2026-Plocha/12/Bendl/')
F=json.load(open('../ladeni/fotky.json'))
def num(p): return int(re.search(r'_(\d{4})_D',p).group(1)) if 'DJI' in p else int(re.search(r'P\d{3}(\d{4})',p).group(1))
def work(a):
    s,d,size=a; i=ImageOps.exif_transpose(Image.open(s)); icc=i.info.get('icc_profile'); full=i.size
    i=i.convert('RGB'); i.thumbnail((size,size),Image.LANCZOS); i.save(d,quality=90,icc_profile=icc); return full
if __name__=='__main__':
    fb={}
    for j in('er','vr'):
        for r,_,fs in os.walk('fotober/'+j):
            for x in fs:
                if x.lower().endswith('.jpg'): fb.setdefault((j,'dron' in r or 'drone' in r),{})[num(x)]=os.path.join(r,x)
    out=[];jobs=[];used=set()
    for f in F:
        j=f['id'][:2];dr='dron' in f['id'];n=int(f['id'][-4:]);c=[(k,p) for k,p in fb[(j,dr)].items() if n<=k<n+(5 if dr else 7)]
        assert len(c)<2
        v={'moje':B+f['job']+'/původní velikost/'+f['rel']}
        if c: v={'fotober':c[0][1],**v}; used.add(c[0][1])
        l=B+f['job']+'/Lightroom/export-nebe/'+f['id']+'.jpg'
        if os.path.exists(l): v['lightroom']=l
        for k,p in v.items(): jobs.append((p,'n/%s-%s.jpg'%(k,f['id']),2800))
        jobs.append((v.get('fotober',v['moje']),'n/t-%s.jpg'%f['id'],260))
        out.append({'id':f['id'],'job':'Byt' if j=='er' else 'Pozemek','rel':f['rel'],'v':list(v)})
    allf={p for d in fb.values() for p in d.values()}
    print('nesparovane',allf-used,'sparovano',len(used))
    with ProcessPoolExecutor(6) as e: sz=list(e.map(work,jobs))
    for (p,d,_),s in zip(jobs,sz):
        if not d.startswith('n/t-'):
            k,i=d[2:-4].split('-',1); next(o for o in out if o['id']==i).setdefault('px',{})[k]=s
    out.sort(key=lambda o:('fotober' not in o['v'],))
    json.dump(out,open('fotky.json','w'),ensure_ascii=False)
    print([ (o['id'],o['px']) for o in out if len({round(a/b,2) for a,b in o['px'].values()})>1])
