import exifread,glob,os,json,sys
from datetime import datetime
R=os.path.expanduser("~/Desktop/2026-Plocha/12/Fornůsek Brno byty")
out=[]
for f in sorted(glob.glob(R+"/**/*",recursive=True)):
    if not f.lower().endswith((".rw2",".dng")):continue
    d=open(f,"rb").read(3_000_000); import io
    t=exifread.process_file(io.BytesIO(d),details=False)
    if not any("ExposureTime" in k for k in t):
        i=d.find(b"\xff\xd8\xff",100); t.update(exifread.process_file(io.BytesIO(d[i:]),details=False))
    g=lambda n:next((str(v) for k,v in t.items() if k.endswith(n)),None)
    ev=lambda s:eval(s) if s else None
    out.append(dict(f=os.path.relpath(f,R),t=g("DateTimeOriginal"),exp=ev(g("ExposureTime")),fn=ev(g("FNumber")),iso=g("ISOSpeedRatings"),fl=ev(g(" FocalLength")),model=g("Image Model"),lens=g("LensModel"),ori=g("Image Orientation"),bias=g("ExposureBiasValue")))
json.dump(out,open(os.path.dirname(os.path.abspath(__file__))+"/scan.json","w"),ensure_ascii=False,indent=0)
p=None
for o in out:
    dd=os.path.dirname(o["f"])
    if dd!=p:print("\n##",dd,o["model"],o["lens"]);p=dd
    print(os.path.basename(o["f"])[-13:],(o["t"] or "")[11:],"%.5f"%(o["exp"] or 0),o["fn"],o["iso"],o["fl"],o["bias"],o["ori"],sep=" ")
