import json,time,shutil
from pathlib import Path
from importer import copy_verified
m=json.loads(Path('logs/lhota-second-card-manifest.json').read_text())
rows=[];total=sum(i['size'] for i in m['files']);done=0
log=Path('logs/lhota-second-card-results.jsonl')
if log.exists():raise SystemExit('Batch journal already exists. Inspect results before resuming.')
with log.open('x') as output:
 for n,item in enumerate(m['files'],1):
  try:
   target,result=copy_verified(item)
   row=dict(source=item['source'],target=target,result=result,size=item['size'],verified='SHA-256')
  except Exception as exc:
   row=dict(source=item['source'],result='error',error=str(exc))
   output.write(json.dumps(row,ensure_ascii=False)+'\n');output.flush()
   print(json.dumps(row,ensure_ascii=False),flush=True);raise SystemExit(1)
  output.write(json.dumps(row,ensure_ascii=False)+'\n');output.flush();rows.append(row);done+=item['size']
  if n==1 or n%10==0 or n==len(m['files']):print(json.dumps(dict(done=n,total=len(m['files']),GB=round(done/1e9,2),total_GB=round(total/1e9,2))),flush=True)
changed=[]
for item,row in zip(m['files'],rows):
 source=Path(item['source']);target=Path(row['target'])
 if not source.is_file() or source.stat().st_size!=item['size'] or source.stat().st_mtime_ns!=item['mtime']:changed.append(item['source'])
 if not target.is_file() or target.stat().st_size!=item['size']:changed.append(row['target'])
audit=dict(project=m['project'],source_date=m['source_date'],files=len(rows),bytes=done,errors=changed,status='complete' if not changed else 'error',free_bytes=shutil.disk_usage(Path(rows[0]['target']).parent).free)
Path('logs/lhota-second-card-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
print(json.dumps(audit,ensure_ascii=False),flush=True)
if changed:raise SystemExit(1)
