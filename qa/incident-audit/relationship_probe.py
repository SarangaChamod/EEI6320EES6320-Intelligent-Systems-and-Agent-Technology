import os,sys,json,sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'backend')]
OUT=Path(os.environ.get('QA_AUDIT_DIR',Path(__file__).resolve().parent));DB=OUT/'extra-api.db'
from app.db.database import get_connection
from app.main import create_app
from app.core.config import Settings
from fastapi.testclient import TestClient
with get_connection(DB) as c:
    fk=c.execute('PRAGMA foreign_keys').fetchone()[0]
    old=c.execute('SELECT district_id FROM incidents WHERE id=1').fetchone()[0]
    try:
        c.execute('UPDATE incidents SET district_id=999999 WHERE id=1');accepted=True
    except Exception:accepted=False
    c.execute('UPDATE incidents SET district_id=? WHERE id=1',(old,))
data={'raw_connection_fk':fk,'invalid_fk_accepted_by_raw_helper':accepted}
with sqlite3.connect(DB) as c:
    c.execute('PRAGMA foreign_keys=ON')
    c.execute("INSERT INTO backup_resource_requests (incident_id,requesting_district_id,providing_district_id,resource_id,requested_quantity,approved_quantity,request_status,requested_at) VALUES (1,1,2,1,1,0,'Pending',CURRENT_TIMESTAMP)");c.commit()
with TestClient(create_app(Settings(database_path=DB)),raise_server_exceptions=False) as client:
    r=client.delete('/api/incidents/1');data['delete_with_backup']={'code':r.status_code,'body':r.json(),'incident_still_exists':client.get('/api/incidents/1').status_code==200}
(OUT/'relationship-results.json').write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
