"""Read-only end-state verification of preservation, configuration and live services."""
import sys,json,sqlite3,hashlib,socket,os,importlib.metadata as metadata
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'backend')]
from app.core.config import Settings
snapshot=json.loads((OUT/'original-data-snapshot.json').read_text())
data={'preserved':{},'default_paths':{},'ports':{},'services':{},'versions':{}}
for relative,baseline in snapshot.items():
    path=ROOT/relative
    if path.stat().st_size:
        c=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
        checks={table:c.execute('SELECT * FROM "'+table+'" ORDER BY 1').fetchall()==[tuple(r) for r in rows]
                for table,rows in baseline['records'].items() if table!='alembic_version'}
        c.close()
    else:checks={}
    data['preserved'][relative]={'business_rows_unchanged':all(checks.values()),'table_checks':checks,
                                'file_sha256_unchanged':hashlib.sha256(path.read_bytes()).hexdigest()==baseline['sha256']}
for cwd in [ROOT,ROOT/'backend']:
    os.chdir(cwd);data['default_paths'][str(cwd.relative_to(ROOT))]=str(Settings().database_path)
os.chdir(ROOT)
for port in [3000,8000,3100,3101,8100]:
    with socket.socket() as sock:
        sock.settimeout(0.5);data['ports'][str(port)]='LISTENING' if sock.connect_ex(('127.0.0.1',port))==0 else 'CLOSED'
with httpx.Client(timeout=45) as client:
    for path in ['/api/health','/api/incidents','/api/districts','/docs','/openapi.json']:
        r=client.get('http://localhost:8000'+path)
        data['services'][path]={'status':r.status_code}
        if path=='/api/districts':data['services'][path]['count']=len(r.json())
        if path=='/api/incidents':data['services'][path]['count']=len(r.json())
    r=client.get('http://localhost:3000/')
    data['services']['frontend']={'status':r.status_code,'has_approved_title':'ResQ Command' in r.text}
    for origin in ['http://localhost:3000','https://qa-untrusted.invalid']:
        r=client.options('http://localhost:8000/api/incidents',headers={'Origin':origin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'})
        data['services']['cors-'+origin]={'status':r.status_code,'allowed':r.headers.get('access-control-allow-origin')}
for package in ['fastapi','starlette','sqlalchemy','pydantic','pytest','alembic','httpx','httpx2']:data['versions'][package]=metadata.version(package)
data['prototype_unchanged']=hashlib.sha256((ROOT/'disaster_response_demo.html').read_bytes()).hexdigest()==(OUT/'prototype.sha256').read_text()
data['no_disposable_db_files']=not list(OUT.glob('*.db'))
data['disposable_frontend_removed']=not (ROOT/'frontend/.qa-audit-dev').exists()
chunks=list((ROOT/'frontend/.next/static').rglob('*.js'))
data['normal_client_has_default_api']=any('http://localhost:8000/api' in p.read_text(encoding='utf8',errors='ignore') for p in chunks)
data['normal_client_has_qa_api']=any('http://localhost:8100/api' in p.read_text(encoding='utf8',errors='ignore') for p in chunks)
# The normal backend intentionally changed schema/revision; business rows must be identical.
data['all_checks_ok']=all(v['business_rows_unchanged'] for v in data['preserved'].values()) and all(v['file_sha256_unchanged'] for p,v in data['preserved'].items() if p!='data/database/disaster_response.db') and len(set(data['default_paths'].values()))==1 and all(data['ports'][str(p)]=='LISTENING' for p in [3000,8000]) and all(data['ports'][str(p)]=='CLOSED' for p in [3100,3101,8100]) and data['prototype_unchanged'] and data['no_disposable_db_files'] and data['disposable_frontend_removed'] and data['normal_client_has_default_api'] and not data['normal_client_has_qa_api'] and all(v['status']==200 for k,v in data['services'].items() if not k.startswith('cors-')) and data['services']['/api/districts']['count']==5 and data['services']['cors-https://qa-untrusted.invalid']['status']==400
(OUT/'final-verification.json').write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
if not data['all_checks_ok']:raise SystemExit(1)
