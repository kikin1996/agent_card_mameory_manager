import json,os
from itertools import groupby
H=os.path.dirname(os.path.abspath(__file__));A=json.load(open(H+"/scan.json"))
G=[];bad=[]
for d,it in groupby(A,lambda o:os.path.dirname(o["f"])):
    it=list(it);i=0;dr=d.endswith("drone");n=5 if dr and "Byt" in d else 7
    while i<len(it):
        g=it[i:i+n];b=[x["bias"] for x in g]
        if len(g)<n or (not dr and b!=['0','-1','1','-2','2','-3','3']):bad.append((d,g[0]["f"],b));i+=1;continue
        G.append(dict(dir=d,t=g[0]["t"],files=[x["f"] for x in g],exp=[x["exp"]/x["fn"]**2*(int(x["iso"] or 100)/100) for x in g],model=g[0]["model"],fl=g[0]["fl"],ori=g[0]["ori"],drone=dr));i+=n
K={"Byt 1 Brno":"byt1","Byt 2 Brno":"byt2","Byt 3 - zelená kuchyň":"byt3","Dům a okolí":"dum","Garáž Brno":"garaz","Nezařazené - komora":"komora"}
c={}
for g in sorted(G,key=lambda g:(g["dir"].split("/")[0],g["drone"],g["model"]!="DC-S5",g["t"])):
    k=K[g["dir"].split("/")[0]]+("-dron" if g["drone"] else "");c[k]=c.get(k,0)+1;g["id"]=f"{k}-{c[k]:02d}"
G.sort(key=lambda g:g["id"]);json.dump(G,open(H+"/groups.json","w"),ensure_ascii=False,indent=1)
print(c,len(G),"bad",bad)
