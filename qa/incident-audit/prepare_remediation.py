"""Snapshot original data and audit history before authorized remediation."""
import hashlib,json,sqlite3,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent/'rerun-2026-12-12'
OUT.mkdir(exist_ok=True)
backup=OUT/'backups';backup.mkdir(exist_ok=True)
history=ROOT/'INCIDENT_MANAGEMENT_QA_AUDIT_INITIAL.md'
if not history.exists():shutil.copy2(ROOT/'INCIDENT_MANAGEMENT_QA_AUDIT.md',history)
snapshot={}
for relative in ['data/database/disaster_response.db','backend/data/database/disaster_response.db','backend/data/app.db']:
    p=ROOT/relative;dest=backup/(relative.replace('/','_'))
    if dest.exists():raise RuntimeError('Refuse to overwrite existing backup: '+str(dest))
    if p.stat().st_size:
        with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as source:
            with sqlite3.connect(dest) as target:source.backup(target)
            tables=[r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
            records={t:source.execute('SELECT * FROM "'+t+'" ORDER BY 1').fetchall() for t in tables}
    else:
        shutil.copy2(p,dest);records={}
    snapshot[relative]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'backup':str(dest.relative_to(ROOT)),'records':records}
(OUT/'original-data-snapshot.json').write_text(json.dumps(snapshot,indent=2),encoding='utf8')
(OUT/'prototype.sha256').write_text(hashlib.sha256((ROOT/'disaster_response_demo.html').read_bytes()).hexdigest())
# Capture the existing implementation, including uncommitted work, for diff review.
(OUT/'pre-remediation-status.txt').write_text(subprocess.run(['git','status','--short'],cwd=ROOT,capture_output=True,text=True).stdout)
print('Original database snapshots and read-only backups saved; initial report preserved.')
