import json,os,shutil,subprocess,glob
H=os.path.dirname(os.path.abspath(__file__));B=os.path.expanduser('~/Desktop/2026-Plocha/12/Bendl/');Z=os.path.join(H,'../../zalohy/bendl');S='/private/tmp/claude-501/s/770148853083/scratchpad/bd/'
G={g['id']:g for g in json.load(open(H+'/../bendl_groups.json'))};out=[]
for i in [os.path.basename(x).replace('full-','').replace('.jpg','') for x in open(S+'list.txt').read().split()]:
    g=G[i];job=g['files'][0].split('/')[0];name=os.path.splitext(os.path.basename(g['files'][0 if g['drone'] else 2]))[0]+'.jpg';rel=os.path.join('drone' if g['drone'] else '',name);z={}
    for k,src in(('moje',os.path.join(B,job,'původní velikost',rel)),('lightroom',os.path.join(B,job,'Lightroom/export-nebe',i+'.jpg'))):
        if not os.path.exists(src):continue
        d=os.path.join(Z,k);os.makedirs(d,exist_ok=True);t=os.path.join(d,i+'.jpg')
        if k=='lightroom' or not os.path.exists(t):shutil.copy2(src,t)
        subprocess.run(['sips','-Z','2000','-s','formatOptions','90',t,'--out',f'{H}/n/{k}-{i}.jpg'],capture_output=True,check=True);z[k]=1
    out.append(dict(id=i,job=job,rel=rel,zaklady=list(z)))
json.dump(out,open(H+'/fotky.json','w'),ensure_ascii=False);print(len(out),sum('lightroom' in o['zaklady'] for o in out))
