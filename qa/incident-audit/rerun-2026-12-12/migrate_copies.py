"""Prove real database backups survive the upgrade before migrating live storage."""
import sys,sqlite3,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ROOT),str(ROOT/'backend')]
OUT=Path(__file__).resolve().parent
from database.scripts.init_db import initialize_database
snapshot=json.loads((OUT/'original-data-snapshot.json').read_text())
checks=[]
for relative,baseline in snapshot.items():
    backup=ROOT/baseline['backup'];target=OUT/('copy-'+backup.name)
    if target.exists():raise RuntimeError('Refuse overwrite '+str(target))
    shutil.copy2(backup,target)
    initialize_database(target);initialize_database(target)
    with sqlite3.connect(target) as c:
        preserved={table:c.execute('SELECT * FROM "'+table+'" ORDER BY 1').fetchall()==[tuple(r) for r in rows]
                   for table,rows in baseline['records'].items() if table!='alembic_version'}
        data={'source':relative,'original_rows_preserved':preserved,
              'revision':c.execute('SELECT version_num FROM alembic_version').fetchone()[0],
              'integrity':c.execute('PRAGMA integrity_check').fetchone()[0],
              'foreign_key_check':c.execute('PRAGMA foreign_key_check').fetchall()}
    data['status']='PASS' if all(preserved.values()) and data['revision']=='0003_incident_counter_guards' and data['integrity']=='ok' and not data['foreign_key_check'] else 'FAIL'
    checks.append(data)
(OUT/'copy-migration-results.json').write_text(json.dumps(checks,indent=2));print(json.dumps(checks,indent=2))
if any(r['status']!='PASS' for r in checks):raise SystemExit(1)
