"""Bendl (12/2026): Vresina pozemek + Evzena Rosickeho byt. python bendl.py scan | half|full ID..."""
import sys,os,io,json,glob,re,traceback
import exifread
H=os.path.dirname(os.path.abspath(__file__));B=os.path.expanduser('~/Desktop/2026-Plocha/12/Bendl/');T='/private/tmp/claude-501/s/770148853083/scratchpad/bd/';GJ=H+'/bendl_groups.json'
def scan():
    out=[]
    for f in sorted(glob.glob(B+'*/*/*')):
        if not f.lower().endswith(('.rw2','.dng')):continue
        d=open(f,'rb').read(3_000_000);t=exifread.process_file(io.BytesIO(d),details=False)
        if not any('ExposureTime' in k for k in t):
            i=d.find(b'\xff\xd8\xff',100);t.update(exifread.process_file(io.BytesIO(d[i:]),details=False))
        g=lambda n:next((str(v) for k,v in t.items() if k.endswith(n)),None);ev=lambda s:eval(s) if s else None
        out.append(dict(f=os.path.relpath(f,B),t=g('DateTimeOriginal'),exp=ev(g('ExposureTime')),fn=ev(g('FNumber')),iso=int(g('ISOSpeedRatings') or 100),fl=ev(g(' FocalLength')),model=(g('Image Model') or '').strip('\0 '),ori=g('Image Orientation'),bias=g('ExposureBiasValue')))
    G=[];d={}
    for o in out:d.setdefault(os.path.dirname(o['f']),[]).append(o)
    for k,L in d.items():
        dr=k.endswith('dron');job='vr' if k.startswith('V') else 'er'
        if dr:   # serie = stejny cas v nazvu (dron pojmenuje celou serii podle zacatku)
            S=[];tm=lambda o:(lambda x:int(x[8:10])*3600+int(x[10:12])*60+int(x[12:14]))(os.path.basename(o['f'])[4:18])
            for o in L:   # nova serie: prodleva, opakovana expozice nebo uz 5 snimku
                if S and len(S[-1])<5 and tm(o)-tm(S[-1][-1])<=3 and o['bias'] not in [x['bias'] for x in S[-1]]:S[-1].append(o)
                else:S.append([o])
        else:S=[L[i:i+7] for i in range(0,len(L),7)]
        for s in S:
            n=re.findall(r'\d+',os.path.basename(s[0]['f']));num=n[0][-4:] if not dr else n[1]
            G.append(dict(id=f"{job}{'-dron' if dr else ''}-{num}",files=[x['f'] for x in s],exp=[x['exp']/x['fn']**2*x['iso']/100 for x in s],bias=[x['bias'] for x in s],model=s[0]['model'],fl=s[0]['fl'],ori=s[0]['ori'],drone=dr))
    for g in G:print(g['id'],len(g['files']),g['model'],g['fl'],g['ori'],g['bias'],['%.4f'%x for x in g['exp']],os.path.basename(g['files'][0]))
    json.dump(G,open(GJ,'w'),ensure_ascii=False,indent=1);print(len(G))
PAR=json.load(open(H+'/bendl_par.json')) if os.path.exists(H+'/bendl_par.json') else {}
def run(mode,ids):
    import pipeline as p;from bendl_post import post;from PIL import Image;p.R=B
    for g in json.load(open(GJ)):
        if ids and g['id'] not in ids or len(g['files'])<5:continue
        if not ids and os.path.exists(T+f"{mode}-{g['id']}.jpg"):continue
        try:
            pr=dict(PAR.get(g['id'].rsplit('-',1)[0],{}),**PAR.get(g['id'],{}))
            if g['id'].startswith('vr') or g['drone']:pr.setdefault('ext',True)
            im,info=p.process(g,mode=='half',pr);im=post(g['id'],im);Image.fromarray(im).save(T+f"{mode}-{g['id']}.jpg",quality=95 if mode=='full' else 90,subsampling=0);print(g['id'],im.shape,info,flush=True)
        except Exception:print('CHYBA',g['id']);traceback.print_exc()
if __name__=='__main__':scan() if sys.argv[1]=='scan' else run(sys.argv[1],sys.argv[2:])
