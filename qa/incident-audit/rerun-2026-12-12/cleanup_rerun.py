"""Clean only this run's disposable test artifacts; retain original data backups."""
import json,sqlite3,shutil,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
names=['api-qa.db','browser-qa.db','extra-api.db','migration-fresh.db','migration-legacy.db','standalone-legacy.db','startup-legacy.db',
       'copy-data_database_disaster_response.db','copy-backend_data_database_disaster_response.db','copy-backend_data_app.db',
       'backend-smoke-tmp','backend-regression-tmp','backend-final-tmp','database-regression-tmp','conditions.json','edit_header.py']
targets=[OUT/name for name in names]+[ROOT/'frontend/.qa-audit-dev']
resolved=[p.resolve() for p in targets]
if any(ROOT.resolve() not in p.parents for p in resolved):raise RuntimeError('Cleanup target outside project')
data={'removed':[],'failures':[],'backups_retained':True}
if (OUT/'browser-qa.db').exists():
    c=sqlite3.connect((OUT/'browser-qa.db').as_uri()+'?mode=ro',uri=True)
    data['qa_browser_incidents_before_file_removal']=c.execute('SELECT count(*) FROM incidents').fetchone()[0];c.close()
    if data['qa_browser_incidents_before_file_removal']!=0:raise RuntimeError('Clean QA records through API before removing its evidence database')
for p in resolved:
    try:
        if p.is_dir():shutil.rmtree(p)
        elif p.exists():p.unlink()
        data['removed'].append(str(p.relative_to(ROOT)))
    except Exception as e:data['failures'].append({'target':str(p.relative_to(ROOT)),'error':str(e)})
data['prototype_unchanged']=hashlib.sha256((ROOT/'disaster_response_demo.html').read_bytes()).hexdigest()==(OUT/'prototype.sha256').read_text()
(OUT/'cleanup-results.json').write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
if data['failures'] or not data['prototype_unchanged']:raise SystemExit(1)
