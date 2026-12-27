"""Execute the explicitly selected latest-date manifest. Never modifies cards."""
import json
import sys
import time
from pathlib import Path
from importer import copy_verified

phase=sys.argv[1]
if phase not in ('photo','video'):raise SystemExit('phase must be photo or video')
manifest=json.loads(Path('logs/lhota-manifest.json').read_text())
items=[x for x in manifest['files'] if x['kind']==phase]
journal=Path('logs/lhota-'+phase+'-results.jsonl')
completed=set()
if journal.exists():
    for line in journal.read_text().splitlines():
        try:
            row=json.loads(line)
            if row.get('result') in ('copied','already_present'):completed.add(row['source'])
        except ValueError:pass
print(json.dumps(dict(phase=phase,total=len(items),previous=len(completed))),flush=True)
with journal.open('a') as log:
    for n,item in enumerate(items,1):
        if item['source'] in completed:continue
        try:
            branch=Path(item['folder'])
            if item['drone']:branch=branch.parent
            (branch/('fotky z dronu' if phase=='photo' else 'videa z dronu')).mkdir(parents=True,exist_ok=True)
            target,status=copy_verified(item)
            row=dict(source=item['source'],target=target,result=status,size=item['size'],verified='SHA-256',time=time.time())
        except Exception as exc:
            row=dict(source=item['source'],result='error',error=str(exc),time=time.time())
            log.write(json.dumps(row,ensure_ascii=False)+'\n');log.flush()
            print(json.dumps(row,ensure_ascii=False),flush=True)
            raise SystemExit(1)
        log.write(json.dumps(row,ensure_ascii=False)+'\n');log.flush()
        if n==1 or n%25==0 or n==len(items):print(json.dumps(dict(done=n,total=len(items),last=Path(item['source']).name)),flush=True)
print('PHASE_COMPLETE',flush=True)
