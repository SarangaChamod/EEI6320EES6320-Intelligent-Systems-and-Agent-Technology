"""Independent QA harness. Never opens an existing application DB for writing."""
import os, sys, json, time, sqlite3, hashlib, statistics, importlib.metadata as meta
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'backend')]
OUT = Path(os.environ.get('QA_AUDIT_DIR', Path(__file__).resolve().parent))
OUT.mkdir(parents=True, exist_ok=True)
if (OUT / 'api-results.json').exists():
    raise RuntimeError('Preserve prior evidence: select a fresh QA_AUDIT_DIR for a new audit')
from fastapi.testclient import TestClient
from app.main import create_app
from app.core.config import Settings
from app.db.database import initialize_database, get_session
from database.config.database import create_sqlite_engine
from database.scripts.seed_db import seed_database
from sqlalchemy import text
DB = OUT / 'api-qa.db'
if DB.exists():
    raise RuntimeError('Refusing to overwrite QA DB; use a fresh run directory')
results=[]
def record(id, description, expected, actual, passed=True, status=None):
    results.append(dict(id=id,description=description,expected=expected,actual=actual,status=status or ('PASS' if passed else 'FAIL')))
    (OUT/'api-results.json').write_text(json.dumps(results,indent=2,default=str),encoding='utf8')
def check(id, description, method, path='/api/incidents', payload=None, expected=422, **kwargs):
    response=client.request(method,path,json=payload,**kwargs)
    try: body=response.json()
    except Exception: body=response.text
    record(id,description,f'HTTP {expected}',dict(method=method,path=path,request=payload,code=response.status_code,response=body),response.status_code==expected)
    return response
def inventory():
    found={}
    for rel in ['data/database/disaster_response.db','backend/data/database/disaster_response.db','backend/data/app.db']:
        p=ROOT/rel
        if not p.exists(): continue
        c=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)
        tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        found[rel]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'tables':tables,'counts':{t:c.execute('SELECT count(*) FROM "'+t+'"').fetchone()[0] for t in tables},'incident_columns':[r[1] for r in c.execute('PRAGMA table_info(incidents)')]}
        c.close()
    return found
(OUT/'database-baseline.json').write_text(json.dumps(inventory(),indent=2),encoding='utf8')
versions={}
for name in ['fastapi','starlette','pydantic','sqlalchemy','pytest','httpx','httpx2','uvicorn','alembic']:
    try: versions[name]=meta.version(name)
    except meta.PackageNotFoundError: versions[name]='NOT INSTALLED in backend venv'
(OUT/'versions.json').write_text(json.dumps({'python':sys.version,'packages':versions},indent=2),encoding='utf8')
settings=Settings(database_path=DB,allowed_origins='http://localhost:3100,http://localhost:3000')
with TestClient(create_app(settings),raise_server_exceptions=False) as client:
    check('GET-01','Empty incident list','GET',expected=200)
    seed_database(DB)
    check('DIST-01','District list','GET','/api/districts',expected=200)
    base=dict(title='QA flood',disaster_type='Flood',district_id=1,location='QA Ragama',description='QA description',affected_population=350,severity='High',medical_needs=4,vulnerable_people=12,status='Open')
    created=check('POST-01','Create all fields','POST',payload=base,expected=201).json(); ident=created['id']
    minimal={k:base[k] for k in ['disaster_type','district_id','location','affected_population','severity']}
    check('POST-02','Minimum valid fields','POST',payload=minimal,expected=201)
    for k in minimal:
        p=base.copy();p.pop(k);check('REQ-'+k,'Omit required '+k,'POST',payload=p)
    for k in ['disaster_type','location','severity','district_id','affected_population','medical_needs','vulnerable_people']:
        for label,v in [('empty',''),('blank','   '),('null',None),('object',{}),('array',[])]:
            check(f'TYPE-{k}-{label}',f'{k} receives {label}','POST',payload=base|{k:v})
    for k,v in [('disaster_type','AlienAttack'),('disaster_type','flood'),('district_id',0),('district_id',-1),('district_id',999999),('affected_population',-1),('affected_population',0),('affected_population',10**30),('affected_population',2**63-1),('severity','Extreme'),('severity','high'),('medical_needs',-1),('vulnerable_people',-1),('status','Unknown')]:
        check(f'BOUND-{k}-{v}',f'{k} boundary {v}','POST',payload=base|{k:v},expected=201 if v in [0,2**63-1] and k=='affected_population' else 422)
    for k in ['district_id','affected_population','medical_needs','vulnerable_people']:
        for label,v in [('boolean',True),('numeric-string','2'),('fraction',1.5)]:
            check(f'COERCE-{k}-{label}',f'{k} strict type {label}','POST',payload=base|{k:v},expected=422)
    for k,limit in [('title',200),('disaster_type',50),('location',255)]:
        check('LEN-'+k,f'{k} over declared maximum','POST',payload=base|{k:'X'*(limit+1)})
    check('LEN-description','Bounded 10KB description (no specified maximum)','POST',payload=base|{'description':'Q'*10000},expected=201)
    for k in ['title','description']:
        for label,v in [('empty',''),('blank','   '),('null',None)]:
            check(f'OPTIONAL-{k}-{label}',f'Optional {k} {label}','POST',payload=base|{k:v},expected=201)
    p=base.copy();p.pop('medical_needs');check('OPTIONAL-medical','Missing medical defaults zero','POST',payload=p,expected=201)
    check('MASS-01','Extra fields and protected-field mass assignment','POST',payload=base|{'id':999,'risk_score':100,'priority_level':'Critical','created_at':'2000-01-01','unexpected':'QA'},expected=201)
    check('JSON-01','Malformed JSON','POST',expected=422,content='{',headers={'Content-Type':'application/json'})
    check('JSON-02','Wrong content type','POST',expected=422,content=json.dumps(base),headers={'Content-Type':'text/plain'})
    check('JSON-03','Whole null payload','POST',expected=422,content='null',headers={'Content-Type':'application/json'})
    a=check('DUP-01','First duplicate request','POST',payload=base,expected=201).json()
    b=check('DUP-02','Repeated identical request','POST',payload=base,expected=201).json()
    record('DUP-03','Duplicate behaviour observation','Document whether IDs differ',{'first_id':a['id'],'second_id':b['id'],'duplicates_created':a['id']!=b['id']})
    check('GET-02','List populated incidents','GET',expected=200)
    check('GET-03','Retrieve existing incident','GET',f'/api/incidents/{ident}',expected=200)
    for v in ['999999','-1','0','abc','1.5','1%20OR%201=1','999999999999999999999999999999']:
        check('GET-ID-'+v,'Invalid or absent ID '+v,'GET',f'/api/incidents/{v}',expected=404 if v in ['999999','-1','0'] else 422)
    check('PUT-01','Update every editable field','PUT',f'/api/incidents/{ident}',payload=base|{'title':'QA updated','location':'QA Kelaniya','description':'Changed','affected_population':500,'severity':'Critical','medical_needs':8,'vulnerable_people':20,'status':'Responding','district_id':2},expected=200)
    before=client.get(f'/api/incidents/{ident}').json()
    check('PUT-02','Single-field update preserves omitted fields','PUT',f'/api/incidents/{ident}',payload={'location':'QA partial'},expected=200)
    after=client.get(f'/api/incidents/{ident}').json()
    unchanged=all(before[k]==after[k] for k in before if k not in ['location','updated_at'])
    record('PUT-03','Partial update data integrity','Location changes; omitted fields preserved; updated timestamp changes',{'unchanged':unchanged,'location':after['location'],'timestamp_changed':after['updated_at']!=before['updated_at']},unchanged and after['location']=='QA partial' and after['updated_at']!=before['updated_at'])
    for k,v in [('district_id',999999),('severity','Extreme'),('affected_population',-1),('location',''),('location',None)]:
        check('PUT-BAD-'+k+str(v),'Reject invalid update '+k,'PUT',f'/api/incidents/{ident}',payload=base|{k:v})
    check('PUT-404','Update missing incident','PUT','/api/incidents/999999',payload=base,expected=404)
    updated=check('PUT-04','Valid update retains ID and timestamps','PUT',f'/api/incidents/{ident}',payload=base|{'location':'QA persistent update'},expected=200).json()
    record('TIME-01','ID and timestamps','ID retained; updated changes; created preserved',{'before':created,'after':updated},updated['id']==ident and updated['created_at']==created['created_at'] and updated['updated_at']!=created['updated_at'])
    record('TIME-02','Timestamp timezone consistency','All API timestamps explicitly identify UTC', {k:updated[k] for k in ['reported_at','created_at','updated_at']},all(updated[k].endswith(('Z','+00:00')) for k in ['reported_at','created_at','updated_at']))
    for label,value in [('sql',"QA'; DROP TABLE incidents; --"),('html','<b>QA bold</b>'),('xss','<img src=x onerror="window.__qa_xss=1">')]:
        r=check('SEC-'+label,'Store safe probe '+label,'POST',payload=base|{'location':value,'description':value},expected=201)
        read=client.get('/api/incidents/'+str(r.json()['id']))
        record('SEC-roundtrip-'+label,'Injection stored as literal text','Exact text roundtrips; table intact',{'location':read.json()['location'],'list_code':client.get('/api/incidents').status_code},read.json()['location']==value)
    for origin in ['http://localhost:3100','https://qa-untrusted.invalid','http://127.0.0.1:3100']:
        r=client.options('/api/incidents',headers={'Origin':origin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'})
        record('CORS-'+origin,'Origin preflight '+origin,'Allow configured origin only',{'code':r.status_code,'headers':dict(r.headers)},r.status_code==(200 if origin=='http://localhost:3100' else 400))
    check('DOCS-01','Swagger HTML','GET','/docs',expected=200)
    spec=check('DOCS-02','OpenAPI schemas','GET','/openapi.json',expected=200).json()
    (OUT/'openapi.json').write_text(json.dumps(spec,indent=2),encoding='utf8')
    for path in ['/api/incidents','/api/incidents/{incident_id}','/api/districts']:
        record('OPENAPI-'+path,'Endpoint documented '+path,'Path exists',list(spec['paths'].get(path,{})),path in spec['paths'])
    # Relationship deletion guard: all linked rows belong exclusively to this QA database.
    c=sqlite3.connect(DB);c.execute('PRAGMA foreign_keys=ON')
    c.execute("INSERT INTO resource_allocations (incident_id,resource_id,quantity,allocation_status,allocated_at) VALUES (?,1,1,'Allocated',CURRENT_TIMESTAMP)",(ident,));c.commit();c.close()
    check('DEL-REL','Delete incident with allocation','DELETE',f'/api/incidents/{ident}',expected=409)
    c=sqlite3.connect(DB);c.execute('DELETE FROM resource_allocations WHERE incident_id=?',(ident,));c.commit();c.close()
    deleted=a['id'];check('DEL-01','Delete QA incident','DELETE',f'/api/incidents/{deleted}',expected=204)
    check('DEL-02','Delete same ID twice','DELETE',f'/api/incidents/{deleted}',expected=404)
    check('DEL-03','Delete missing ID','DELETE','/api/incidents/999999',expected=404)
    check('DEL-04','Deleted record absent','GET',f'/api/incidents/{deleted}',expected=404)
    check('DEL-05','Unrelated QA record preserved','GET',f'/api/incidents/{ident}',expected=200)
    # Bounded reliability sample: sequential, no concurrent stress or denial of service.
    for n in range(60):
        r=client.post('/api/incidents',json=base|{'location':f'QA volume {n}'})
        if r.status_code!=201: raise RuntimeError(r.text)
    durations=[]
    for n in range(20):
        start=time.perf_counter();r=client.get('/api/incidents');durations.append((time.perf_counter()-start)*1000)
    record('PERF-01','60 added incidents; 20 sequential list calls','All requests return 200; observational timing',{'count':len(r.json()),'last_code':r.status_code,'milliseconds':durations,'median_ms':statistics.median(durations),'max_ms':max(durations),'formal_load_test':False},r.status_code==200)
with TestClient(create_app(settings),raise_server_exceptions=False) as client:
    r=client.get(f'/api/incidents/{ident}')
    record('PERSIST-01','Fresh app lifespan and connections preserve created/updated counters','Saved state survives app recreation',r.json(),r.json()['location']=='QA persistent update' and r.json()['medical_needs']==4)
    check('PERSIST-02','Deleted state survives app recreation','GET',f'/api/incidents/{deleted}',expected=404)
engine=create_sqlite_engine('sqlite:///'+DB.as_posix())
with engine.connect() as c:
    fk=c.execute(text('PRAGMA foreign_keys')).scalar()
    record('DB-01','SQLAlchemy connections enforce foreign keys','PRAGMA foreign_keys=1',fk,fk==1)
    try:
        c.execute(text('UPDATE incidents SET district_id=999999 WHERE id=:id'),{'id':ident});c.commit();ok=False
    except Exception as e:
        c.rollback();ok=True
    record('DB-02','Invalid district rejected at DB level','IntegrityError',{'rejected':ok},ok)
    for field in ['medical_needs','vulnerable_people']:
        try:
            c.execute(text(f'UPDATE incidents SET {field}=-5 WHERE id=:id'),{'id':ident});c.commit();accepted=True
        except Exception:
            c.rollback();accepted=False
        record('DB-NEG-'+field,'Counter check constraint '+field,'Reject negative counter',{'negative_accepted':accepted},not accepted)
        c.execute(text(f'UPDATE incidents SET {field}=:value WHERE id=:id'),{'value':base[field],'id':ident});c.commit()
engine.dispose()
before=hashlib.sha256(DB.read_bytes()).hexdigest()
initialize_database(DB);initialize_database(DB)
record('DB-INIT','Backend initialization twice','No data loss or duplicate records',{'hash_before':before,'hash_after':hashlib.sha256(DB.read_bytes()).hexdigest()},before==hashlib.sha256(DB.read_bytes()).hexdigest())
c=sqlite3.connect(DB)
record('DB-CHECK','SQLite integrity and FK check','ok; no violations',{'integrity':c.execute('PRAGMA integrity_check').fetchall(),'foreign_key_check':c.execute('PRAGMA foreign_key_check').fetchall()},c.execute('PRAGMA integrity_check').fetchone()[0]=='ok' and not c.execute('PRAGMA foreign_key_check').fetchall())
c.close()
(OUT/'database-after-api.json').write_text(json.dumps(inventory(),indent=2),encoding='utf8')
print(json.dumps({'tests':len(results),'counts':{s:sum(r['status']==s for r in results) for s in ['PASS','FAIL','BLOCKED']},'failures':[r['id'] for r in results if r['status']=='FAIL']},indent=2))
