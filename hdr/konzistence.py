"""Konzistence zakazky: bile steny a jas kazde fotky proti medianu stejne skupiny. Spustit po dokonceni davky."""
import json,os,numpy as np
H=os.path.dirname(os.path.abspath(__file__));B={}
for g in json.load(open(H+"/groups.json")):
    f=f"{H}/cache/{g['id']}.json"
    if os.path.exists(f):
        d=json.load(open(f))
        if "qc" in d:B.setdefault((g["id"].rsplit("-",1)[0],"bila_L" in d["mereni"] and "sky_L" not in d["mereni"]),[]).append((f,d))
for k,L in B.items():
    m=lambda q:[d["mereni"][q] for _,d in L if q in d["mereni"]]
    for f,d in L:
        e=[max(0,abs(d["mereni"][q]-np.median(m(q)))-t)*w for q,t,w in(("bila_L",5,3),("bila_C",2.5,5),("median",14,1.5)) if q in d["mereni"] and len(m(q))>2]
        if e:d["qc"]["Konzistence"]=round(max(0,100-max(e)))
        json.dump(d,open(f,"w"))
