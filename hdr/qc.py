"""Automaticka kontrola: hodnoty fotky proti rozsahum namerenym na fotkach dodavatele. 100 = uvnitr jeho rozsahu."""
import json,os,glob,cv2,numpy as np
H=os.path.dirname(os.path.abspath(__file__));PR=H+"/HDR_STYLE_PROFILE.json"
def measure(rgb,m,ok=None,hdr=None):
    a=rgb.astype(np.float32)/255 if rgb.dtype==np.uint8 else rgb.astype(np.float32);X=cv2.cvtColor(np.clip(a,0,1),cv2.COLOR_RGB2LAB);L=X[...,0];C=np.hypot(X[...,1],X[...,2]);ok=np.ones(L.shape,bool) if ok is None else ok
    rm=ok&(m["win"]<.3)&(m["sky"]<.3)&(m["lamp"]<.3);rm=rm if rm.mean()>.05 else ok;q=lambda x,k,p:float(np.percentile(x[k],p));o=dict(median=q(L,rm,50),p2=q(L,rm,2),p10=q(L,rm,10),p90=q(L,rm,90),p99=q(L,rm,99),prepal=float((L[rm]>98.5).mean()*100),sytost=float(C[rm].mean()),sytost99=q(C,rm,99))
    d=L-cv2.GaussianBlur(L,(0,0),2);o["detail"]=float(d[rm].std());w=ok&((m["ceil"]>.6)|(m["wall"]>.6))&(L>55)&(C<12)
    if w.sum()>3000:o["bila_C"]=q(C,w,50);o["bila_a"]=abs(q(X[...,1],w,50));o["bila_L"]=q(L,w,50)
    for k in("win","sky"):
        w=ok&(m[k]>.7)
        if w.mean()>.006:o[k+"_L"]=q(L,w,50);o[k+"_prepal"]=float((L[w]>98.5).mean()*100);o[k+"_kontrast"]=q(L,w,90)-q(L,w,10)
    w=ok&(m["win"]>.7)
    if w.mean()>.006:o["win_barva"]=q(C,w&(L>70),95) if (w&(L>70)).sum()>500 else 0.   # barevne skvrny ve svetlych castech skla
    if hdr is not None:   # hrany ve zdroji: musi zustat videt (obsah) a nesmi se obratit (prirozenost)
        l=np.log2(hdr.astype(np.float32)@np.array([.2126,.7152,.0722],np.float32)+1e-3);G=lambda x:(lambda y:(cv2.Sobel(y,5,1,0,scale=.125),cv2.Sobel(y,5,0,1,scale=.125)))(cv2.GaussianBlur(x,(0,0),1.5));a1,b1=G(l.astype(np.float32));a2,b2=G(L);g1=np.hypot(a1,b1);g2=np.hypot(a2,b2);z=cv2.dilate(np.maximum.reduce([m[k] for k in("win","door","sky","lamp","cur")]).astype(np.float32),np.ones((15,15)))<.3
        k=ok&z&(g1>.12)&(l>np.percentile(l,3))
        if k.sum()>1500:
            c=(a1*a2+b1*b2)/(g1*g2+1e-6);o["hrany_ztracene"]=float((g2[k]<.35).mean()*100);o["hrany_obracene"]=float(((c[k]<-.3)&(g2[k]>.8)).mean()*100)
    return o
CAT={"Expozice":["median","prepal"],"Světla a stíny":["p2","p10","p90","p99"],"Okna":["win_L","win_prepal","win_kontrast","win_barva"],"Přirozenost":["hrany_obracene","prepal","sytost99"],"Zachování obsahu":["hrany_ztracene"],"Obloha":["sky_L","sky_prepal"],"Barvy":["bila_C","bila_a","sytost99"],"Ostrost":["detail"],"Shoda se stylem":["median","p10","p90","bila_L","bila_C","sytost","detail","win_L"]}
TOL=dict(hrany_ztracene=2.,hrany_obracene=1.,win_barva=5,prepal=1.,win_prepal=6,sky_prepal=8,detail=.6,bila_C=1.5,bila_a=1.2,win_kontrast=8,sytost=3,sytost99=10)
def score(o,ext):
    R=json.load(open(PR))["rozsahy"]["exterier" if ext else "interier"];S={}
    def one(k):
        lo,hi=R[k];
        if k in("prepal","win_prepal","sky_prepal","bila_C","bila_a","hrany_ztracene","hrany_obracene","win_barva"):lo=0
        if k in("p2","p10"):hi=max(hi,30 if k=="p2" else 99)   # bila mistnost nebo snih nemusi mit nic cerneho
        if k=="median" and ext:hi=max(hi,75)   # snih
        if k in("detail","bila_L"):hi=99 if k=="detail" else hi+4
        if k=="detail":lo=min(lo,2)
        if k in("sytost","sytost99"):lo=0
        if k=="win_kontrast":hi=100
        t=TOL.get(k,3);d=max(lo-o[k],o[k]-hi,0);return max(0,100-10*d/t)
    for c,K in CAT.items():
        v=[one(k) for k in K if k in o and k in R]
        if v and not(c=="Okna" and (ext or "win_L" not in o)) and not(c=="Obloha" and "sky_L" not in o):S[c]=round(min(v) if c!="Shoda se stylem" else float(np.mean(v)))
    return S
if __name__=="__main__":
    EX={"P1023173","P1023192","P1023206","P1023227","P2003775"};B={0:[],1:[]}
    for f in sorted(glob.glob(H+"/ref/pary/*.npz")):
        z=np.load(f);B[os.path.basename(f)[:-4] in EX].append(measure(z["ven"],{k[2:]:z[k].astype(np.float32)/255 for k in z.files if k[:2]=="m_"},cv2.erode(z["ok"].astype(np.uint8),np.ones((9,9)))>0,z["hdr"]))
    rg=lambda L:{k:[round(min(x[k] for x in L if k in x),2),round(max(x[k] for x in L if k in x),2)] for k in sorted({k for x in L for k in x})}
    P=dict(nazev="HDR_STYLE_PROFILE",zdroj="22 páru RAW + hotová fotka dodavatele, listopad 2026",soubory=["style.pt (tónová křivka)","style_color.json (odstíny a sytost)","color_v1.json (barvy foťáku)"],pravidla=["jen jas a barva, žádné generování ani mazání obsahu","oblohu lze vyměnit (povoleno uživatelem), výrazně modrá, stejná v celé zakázce"],rozsahy=dict(interier=rg(B[0]),exterier=rg(B[1])));P["rozsahy"]["interier"].update(win_barva=[0,40],median=[55,81],p90=[78,89],p99=[84,96],bila_L=[74,83],sytost99=[8,66],sytost=[2,22]);P["rozsahy"]["exterier"].update(p90=[77,92],p99=[83,96],median=[40,74],bila_L=[60,90],sytost99=[20,70]);P["rozsahy"]["exterier"].update(sky_L=[58,90],sky_prepal=[0,3]);json.dump(P,open(PR,"w"),ensure_ascii=False,indent=1)
    for k in P["rozsahy"]:print(k,P["rozsahy"][k])
