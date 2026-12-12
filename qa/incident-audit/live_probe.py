import os,sys,json,sqlite3,time,statistics,httpx,hashlib
from pathlib import Path
OUT=Path(os.environ.get('QA_AUDIT_DIR',Path(__file__).resolve().parent))
url='http://localhost:8100/api/incidents'
phase=sys.argv[1]
if phase=='api-create':
    body=dict(title='QA API title',disaster_type='Landslide',district_id=1,location='QA API Gampaha',description='<img src=x onerror=alert(1)> '+('LONG '*300),affected_population=50,severity='Medium',medical_needs=2,vulnerable_people=3)
    r=httpx.post(url,json=body);data={'code':r.status_code,'record':r.json()}
    if r.status_code!=201:raise RuntimeError(r.text)
elif phase=='before':
    b=httpx.get(url+'/2').json();b['location']='QA API Updated';b['description']='Z'*400
    r=httpx.put(url+'/2',json=b)
    with sqlite3.connect(OUT/'browser-qa.db') as c:
        data={'api_update_code':r.status_code,'rows':c.execute('SELECT id,location,medical_needs,vulnerable_people,status FROM incidents').fetchall(),'global_report_rows':c.execute('SELECT count(*) FROM incidents WHERE location=?',('QA Global Lost Report',)).fetchone()[0]}
elif phase=='after':
    times=[]
    with httpx.Client() as client:
        for _ in range(15):
            start=time.perf_counter();r=client.get(url);times.append((time.perf_counter()-start)*1000)
    data={'rows':r.json(),'sequential_http_gets':15,'median_ms':statistics.median(times),'max_ms':max(times),'durations_ms':times}
elif phase=='check-delete':
    with sqlite3.connect(OUT/'browser-qa.db') as c: data={'rows':c.execute('SELECT id,location,affected_population,medical_needs,vulnerable_people FROM incidents').fetchall()}
elif phase=='cleanup':
    # Dedicated QA DB only: no IDs from existing application DBs are ever used.
    data={'deleted':[]}
    for row in httpx.get(url).json():
        r=httpx.delete(url+'/'+str(row['id']));data['deleted'].append({'id':row['id'],'code':r.status_code})
    data['remaining']=httpx.get(url).json()
else:raise RuntimeError(phase)
(OUT/('live-'+phase+'.json')).write_text(json.dumps(data,indent=2),encoding='utf8')
print(json.dumps(data,indent=2))
