"""Validate report/evidence consistency and scan only releasable audit/source files."""
import sys,json,re,subprocess,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
report=(ROOT/'INCIDENT_MANAGEMENT_QA_AUDIT.md').read_text(encoding='utf8')
links=re.findall(r'\]\((?!https?://|#)([^)]+)\)',report)
data={'missing_report_links':sorted({p for p in links if not (ROOT/p).is_file()}),'invalid_statuses':[],'unresolved_failures':[],'secret_pattern_files':[]}
for file in ['api-results.json','integrity-results.json','browser-observations.json','automated-results.json','integration-results.json','command-observations.json']:
    rows=json.loads((OUT/file).read_text());lookup={r['id']:r for r in rows}
    for row in rows:
        if row['status'] not in ['PASS','FAIL','BLOCKED','NOT TESTED']:data['invalid_statuses'].append(file+':'+row['id'])
        if row['status']=='FAIL' and lookup.get(row.get('resolved_by'),{}).get('status')!='PASS':data['unresolved_failures'].append(file+':'+row['id'])
original=subprocess.run(['git','show','d1e84b6:INCIDENT_MANAGEMENT_QA_AUDIT.md'],cwd=ROOT,capture_output=True,check=True).stdout
archive=(ROOT/'INCIDENT_MANAGEMENT_QA_AUDIT_INITIAL.md').read_bytes()
data['original_report_preserved']=original.replace(b'\r\n',b'\n')==archive.replace(b'\r\n',b'\n')
for relative in ['original-data-snapshot.json','backups/data_database_disaster_response.db']:
    result=subprocess.run(['git','check-ignore',str((OUT/relative).relative_to(ROOT))],cwd=ROOT,capture_output=True)
    data['ignored-'+relative]=result.returncode==0
files=set(subprocess.run(['git','diff','--name-only'],cwd=ROOT,capture_output=True,text=True).stdout.splitlines())
files.update(subprocess.run(['git','ls-files','--others','--exclude-standard'],cwd=ROOT,capture_output=True,text=True).stdout.splitlines())
staged=subprocess.run(['git','diff','--cached','--name-only'],cwd=ROOT,capture_output=True,text=True).stdout.splitlines()
files.update(staged)
data['forbidden_staged_files']=[p for p in staged if '/backups/' in p or p.endswith(('.db','.db-wal','.db-shm','.key','.pem')) or p.endswith('/original-data-snapshot.json') or (Path(p).name.startswith('.env') and Path(p).name!='.env.example')]
patterns=[r'ghp_[A-Za-z0-9]{30,}',r'github_pat_[A-Za-z0-9_]{30,}',r'sk-[A-Za-z0-9]{20,}',r'AKIA[A-Z0-9]{16}',r'xox[bp]-[A-Za-z0-9-]{20,}',r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----']
for relative in files:
    p=ROOT/relative
    content=subprocess.run(['git','show',':'+relative],cwd=ROOT,capture_output=True).stdout.decode('utf8',errors='ignore') if relative in staged else p.read_text(encoding='utf8',errors='ignore') if p.is_file() else ''
    if any(re.search(pattern,content) for pattern in patterns):data['secret_pattern_files'].append(relative)
data['all_checks_ok']=not data['missing_report_links'] and not data['invalid_statuses'] and not data['unresolved_failures'] and not data['secret_pattern_files'] and not data['forbidden_staged_files'] and data['original_report_preserved'] and all(value for key,value in data.items() if key.startswith('ignored-'))
(OUT/'report-validation.json').write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
if not data['all_checks_ok']:raise SystemExit(1)
