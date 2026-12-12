"""Apply the verified upgrade only to canonical storage; never merge/delete duplicates."""
import sys,json,sqlite3,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ROOT),str(ROOT/'backend')]
OUT=Path(__file__).resolve().parent
from database.scripts.init_db import initialize_database
from database.config.paths import DEFAULT_DATABASE_PATH
snapshot=json.loads((OUT/'original-data-snapshot.json').read_text())
copies=json.loads((OUT/'copy-migration-results.json').read_text())
if len(copies)!=3 or any(c['status']!='PASS' for c in copies):raise RuntimeError('Copy preservation tests must pass first')
relative='data/database/disaster_response.db'
baseline=snapshot[relative]
if not (ROOT/baseline['backup']).exists():raise RuntimeError('Original backup missing')
with sqlite3.connect(DEFAULT_DATABASE_PATH.as_uri()+'?mode=ro',uri=True) as c:
    before={table:c.execute('SELECT * FROM "'+table+'" ORDER BY 1').fetchall() for table in baseline['records'] if table!='alembic_version'}
c.close()
if any(rows!=[tuple(r) for r in baseline['records'][table]] for table,rows in before.items()):
    raise RuntimeError('Canonical data changed since backup; take/review a fresh snapshot before migration')
initialize_database(DEFAULT_DATABASE_PATH)
initialize_database(DEFAULT_DATABASE_PATH)
with sqlite3.connect(DEFAULT_DATABASE_PATH.as_uri()+'?mode=ro',uri=True) as c:
    preserved={table:c.execute('SELECT * FROM "'+table+'" ORDER BY 1').fetchall()==rows for table,rows in before.items()}
    data={'canonical_path':relative,'original_business_rows_preserved':preserved,'row_counts':{table:len(rows) for table,rows in before.items()},
          'revision':c.execute('SELECT version_num FROM alembic_version').fetchone()[0],
          'integrity':c.execute('PRAGMA integrity_check').fetchone()[0],
          'foreign_key_check':c.execute('PRAGMA foreign_key_check').fetchall(),
          'duplicate_files_unchanged':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==value['sha256'] for p,value in snapshot.items() if p!=relative}}
c.close()
data['status']='PASS' if all(preserved.values()) and all(data['duplicate_files_unchanged'].values()) and data['integrity']=='ok' and not data['foreign_key_check'] and data['revision']=='0003_incident_counter_guards' else 'FAIL'
(OUT/'live-migration-results.json').write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
if data['status']!='PASS':raise SystemExit(1)
