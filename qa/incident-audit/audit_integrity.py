import os,sys,json,sqlite3,io,contextlib,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'backend')]
OUT=Path(os.environ.get('QA_AUDIT_DIR',Path(__file__).resolve().parent))
OUT.mkdir(parents=True,exist_ok=True)
if (OUT/'integrity-results.json').exists():raise RuntimeError('Preserve prior evidence: select a fresh QA_AUDIT_DIR')
from app.db.database import initialize_database
from app.main import create_app
from app.core.config import Settings
from database.scripts.init_db import initialize_database as standalone_init
from database.scripts.seed_db import seed_database
from alembic.config import Config
from alembic import command
from fastapi.testclient import TestClient
rows=[]
def rec(id,desc,expected,actual,ok):
    rows.append(dict(id=id,description=desc,expected=expected,actual=actual,status='PASS' if ok else 'FAIL'))
    (OUT/'integrity-results.json').write_text(json.dumps(rows,indent=2,default=str),encoding='utf8')
def legacy(name):
    p=OUT/name
    if p.exists(): raise RuntimeError('Refusing to overwrite '+str(p))
    # Build the actual historical revision; current guarded schemas intentionally
    # cannot be converted into a legacy fixture by dropping guarded columns.
    command.upgrade(config(p),'0001_initial_schema')
    c=sqlite3.connect(p)
    for n,name in enumerate(['Colombo','Gampaha','Kalutara','Kegalle','Ratnapura'],1):c.execute("INSERT INTO districts (id,name,province) VALUES (?,?,'QA')",(n,name))
    c.execute("INSERT INTO incidents (title,disaster_type,district_id,location,affected_population,severity,risk_score,priority_level,status,reported_at) VALUES ('QA legacy','Flood',1,'QA legacy',15,'High',43,'Medium','Open',CURRENT_TIMESTAMP)")
    c.commit();c.close();return p
def cols(p):
    with sqlite3.connect(p) as c: return [r[1] for r in c.execute('PRAGMA table_info(incidents)')]
def config(p):
    cfg=Config(str(ROOT/'database/alembic.ini'));cfg.set_main_option('script_location',str(ROOT/'database/migrations'));cfg.set_main_option('sqlalchemy.url','sqlite:///'+p.as_posix());return cfg
fresh=OUT/'migration-fresh.db'
if fresh.exists():raise RuntimeError('Refuse overwrite')
for n in [1,2]:
    try:
        command.upgrade(config(fresh),'head');actual='upgrade completed';ok=True
    except Exception as e:actual=type(e).__name__+': '+str(e);ok=False
    rec('MIG-FRESH-'+str(n),'Alembic upgrade head on fresh DB; run '+str(n),'Complete safely',actual,ok)
p=legacy('migration-legacy.db')
try:
    command.stamp(config(p),'0001_initial_schema');command.upgrade(config(p),'head');ok=True;actual='upgrade completed'
except Exception as e:ok=False;actual=str(e)
with sqlite3.connect(p) as c:
    actual={'migration':actual,'columns':cols(p),'rows':c.execute('SELECT id,title FROM incidents').fetchall(),'versions':c.execute('SELECT * FROM alembic_version').fetchall()}
rec('MIG-LEGACY','Upgrade legacy DB with a QA incident','Preserve row, add counters, record revision',actual,ok and 'medical_needs' in cols(p) and bool(actual['versions']))
p=legacy('startup-legacy.db');initialize_database(p);initialize_database(p)
with sqlite3.connect(p) as c:
    value=c.execute('SELECT title,medical_needs,vulnerable_people FROM incidents').fetchall()
rec('MIG-STARTUP','Backend auto-upgrade legacy DB twice','QA row preserved; counters default zero',value,value==[('QA legacy',0,0)])
p=legacy('standalone-legacy.db');standalone_init(p);standalone_init(p)
rec('MIG-STANDALONE','Standalone documented init on legacy DB','New model fields available without loss',cols(p),'medical_needs' in cols(p))
seed_database(p);seed_database(p)
with sqlite3.connect(p) as c:value=[c.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ['districts','resources','incidents']]
rec('SEED-REPEAT','Seed script called twice','5 districts, 4 resources, 1 preserved QA incident',value,value==[5,4,1])
DB=OUT/'extra-api.db'
with TestClient(create_app(Settings(database_path=DB)),raise_server_exceptions=False) as client:
    seed_database(DB)
    base=dict(disaster_type='Flood',district_id=1,location='QA integrity',description='Keep description',affected_population=100,severity='High',medical_needs=4,vulnerable_people=8,status='Responding',title='Keep title')
    r=client.post('/api/incidents',json=base);i=r.json()['id']
    minimum={k:base[k] for k in ['disaster_type','district_id','location','affected_population','severity']};minimum['location']='QA changed'
    r=client.put('/api/incidents/'+str(i),json=minimum)
    rec('UPDATE-OMITTED','Update required fields only; preserve optional fields','Medical=4, vulnerable=8, Responding, description/title preserved',r.json(),all(r.json().get(k)==base[k] for k in ['medical_needs','vulnerable_people','status','description','title']))
    # Use a supported type to isolate the derived-title length regression.
    payload=base|{'disaster_type':'Flood','location':'Y'*255};payload.pop('title')
    r=client.post('/api/incidents',json=payload)
    rec('TITLE-GENERATED','Valid maximum fields with omitted title','201 with valid generated title',{'code':r.status_code,'body':r.json()},r.status_code==201)
    for field in ['medical_needs','vulnerable_people']:
        rejected=False
        try:
            with sqlite3.connect(DB) as c:c.execute('UPDATE incidents SET '+field+'=-5 WHERE id=?',(i,));c.commit()
        except sqlite3.IntegrityError:rejected=True
        r=client.get('/api/incidents')
        rec('POISON-'+field,'Attempt invalid stored counter '+field,'DB prevents invalid write; list remains usable',{'invalid_write_rejected':rejected,'code':r.status_code,'body':r.json()},rejected and r.status_code==200)
        with sqlite3.connect(DB) as c:c.execute('UPDATE incidents SET '+field+'=0 WHERE id=?',(i,));c.commit()
    for method in ['GET','PUT','DELETE']:
        kw={'json':base} if method=='PUT' else {}
        r=client.request(method,'/api/incidents/'+str(10**30),**kw)
        rec('HUGE-ID-'+method,'Oversized identifier '+method,'4xx rejection, never 500',{'code':r.status_code,'body':r.json()},400<=r.status_code<500)
    for field in ['district_id','medical_needs','vulnerable_people']:
        r=client.post('/api/incidents',json=base|{field:10**30})
        rec('HUGE-'+field,'Oversized '+field,'4xx rejection, never 500',{'code':r.status_code,'body':r.json()},400<=r.status_code<500)
print(json.dumps(rows,indent=2,default=str))
