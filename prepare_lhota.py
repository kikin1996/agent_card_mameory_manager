import json
from pathlib import Path
from datetime import datetime
from collections import Counter
from importer import PHOTOS, VIDEOS, SIDECARS, VIDEO_ROOT

name='Dolní Lhota -Na predmesti 394'
drive=Path(json.loads(Path('settings.json').read_text())['drive'])
items=[]; summaries=[]
for card,drone in [('SD_Card',True),('LUMIX',False)]:
    root=Path('/Volumes')/card
    candidates=[]
    for source in root.rglob('*'):
        if not source.is_file() or source.is_symlink() or any(p.startswith('.') for p in source.relative_to(root).parts):continue
        ext=source.suffix.lower()
        kind='photo' if ext in PHOTOS else 'video' if ext in VIDEOS else {**SIDECARS,'.lrf':'video'}.get(ext)
        if not kind:continue
        st=source.stat()
        day=datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d')
        candidates.append((source,kind,st,day))
    latest=max(x[3] for x in candidates if x[0].suffix.lower() in PHOTOS|VIDEOS)
    selected=[x for x in candidates if x[3]==latest]
    summary=dict(card=card,latest=latest,counts=dict(Counter(x[0].suffix.lower() for x in selected)),bytes=sum(x[2].st_size for x in selected),skipped=len(candidates)-len(selected))
    summaries.append(summary)
    for source,kind,st,day in selected:
        folder=(drive if kind=='photo' else VIDEO_ROOT)/'11'/name/('fotky' if kind=='photo' else 'videa')
        if drone:folder/='fotky z dronu' if kind=='photo' else 'videa z dronu'
        items.append(dict(source=str(source),kind=kind,drone=drone,size=st.st_size,mtime=st.st_mtime_ns,folder=str(folder),source_date=day))
manifest=dict(name=name,date='2026-11-18',cards=summaries,files=items)
Path('logs/lhota-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print(json.dumps(dict(cards=summaries,total_bytes=sum(x['size'] for x in items),photos_bytes=sum(x['size'] for x in items if x['kind']=='photo'),videos_bytes=sum(x['size'] for x in items if x['kind']=='video'),max_file=max(x['size'] for x in items)),ensure_ascii=False,indent=2))
