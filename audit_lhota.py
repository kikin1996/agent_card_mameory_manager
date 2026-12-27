import json
from pathlib import Path
from datetime import datetime
m=json.loads(Path('logs/lhota-manifest.json').read_text())
rows=[]
for phase in ['photo','video']:
 rows += [json.loads(s) for s in Path('logs/lhota-'+phase+'-results.jsonl').read_text().splitlines()]
missing=[]; changed_sources=[]
for row in rows:
 p=Path(row['target'])
 if not p.is_file() or p.stat().st_size!=row['size']: missing.append(str(p))
for item in m['files']:
 p=Path(item['source'])
 if not p.is_file() or p.stat().st_size!=item['size'] or p.stat().st_mtime_ns!=item['mtime']:changed_sources.append(str(p))
audit=Path('logs/lhota-audit.json')
r=json.loads(audit.read_text());r.update(cloud_upload='Google Drive UI: Aktuální — Synchronizováno před méně než minutou',final_metadata_check=datetime.now().isoformat(),missing_or_changed_targets=missing,changed_or_missing_sources=changed_sources,counts={'camera_photos':sum(x['kind']=='photo' and not x['drone'] for x in m['files']),'drone_photos':sum(x['kind']=='photo' and x['drone'] for x in m['files']),'videos':sum(Path(x['source']).suffix.lower()=='.mp4' for x in m['files']),'drone_companions':sum(Path(x['source']).suffix.lower()=='.lrf' for x in m['files'])})
audit.write_text(json.dumps(r,ensure_ascii=False,indent=2));print(json.dumps(r,ensure_ascii=False,indent=2))
if missing or changed_sources: raise SystemExit(1)
