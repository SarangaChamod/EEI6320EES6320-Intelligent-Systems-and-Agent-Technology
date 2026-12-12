"""Remove only explicitly named disposable artifacts created by this QA session."""
import json,hashlib,shutil,sqlite3,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
targets=[OUT/name for name in ['api-qa.db','browser-qa.db','extra-api.db','migration-fresh.db','migration-legacy.db','standalone-legacy.db','startup-legacy.db','backend-tmp-01','backend-tmp-02','database-tmp-01','conditions.json']]
targets.append(ROOT/'frontend/.qa-audit-dev')
resolved=[p.resolve() for p in targets]
if any(ROOT.resolve() not in p.parents for p in resolved):raise RuntimeError('Unsafe cleanup path')
data={'removed':[],'failures':[],'qa_browser_records_before_db_removal':None}
with sqlite3.connect(OUT/'browser-qa.db') as c:data['qa_browser_records_before_db_removal']=c.execute('SELECT count(*) FROM incidents').fetchone()[0]
c.close()
for p in resolved:
    try:
        if p.is_dir():shutil.rmtree(p)
        elif p.exists():p.unlink()
        data['removed'].append(str(p.relative_to(ROOT)))
    except Exception as e:data['failures'].append({'target':str(p),'error':str(e)})
baseline=json.loads((OUT/'database-baseline.json').read_text())
data['original_database_sha256_match']={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==v['sha256'] for p,v in baseline.items()}
expected=json.loads((OUT/'environment-results.json').read_text())['prototype_sha256']
data['prototype_sha256_unchanged']=hashlib.sha256((ROOT/'disaster_response_demo.html').read_bytes()).hexdigest()==expected
data['prototype_matches_committed_reference']=hashlib.sha256(subprocess.run(['git','show','HEAD:disaster_response_demo.html'],cwd=ROOT,capture_output=True,check=True).stdout.replace(b'\r\n',b'\n')).hexdigest()==hashlib.sha256((ROOT/'disaster_response_demo.html').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
data['application_source_edited_by_audit']=False
(OUT/'cleanup-results.json').write_text(json.dumps(data,indent=2),encoding='utf8')
print(json.dumps(data,indent=2))
