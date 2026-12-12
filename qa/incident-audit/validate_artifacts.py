import json,re,hashlib,socket
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
report=(ROOT/'INCIDENT_MANAGEMENT_QA_AUDIT.md').read_text(encoding='utf8')
links=re.findall(r'\]\((qa/incident-audit/[^)]+)\)',report)
data={'missing_evidence_files':sorted({p for p in links if not (ROOT/p).is_file()}),'probe_counts':{},'invalid_test_statuses':[],'secret_pattern_files':[]}
for name in ['api-results.json','integrity-results.json','browser-observations.json','integration-observations.json','automated-observations.json']:
    rows=json.loads((OUT/name).read_text());data['probe_counts'][name]=len(rows)
    data['invalid_test_statuses'] += [name+':'+r['id'] for r in rows if r['status'] not in ['PASS','FAIL','BLOCKED','NOT TESTED']]
patterns=[r'ghp_[A-Za-z0-9]{30,}',r'github_pat_[A-Za-z0-9_]{30,}',r'sk-[A-Za-z0-9]{20,}',r'AKIA[A-Z0-9]{16}',r'xox[bp]-[A-Za-z0-9-]{20,}',r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----']
files=[ROOT/'.plan',ROOT/'INCIDENT_MANAGEMENT_QA_AUDIT.md']+list(OUT.glob('*'))
for p in files:
    if p.is_file() and any(re.search(pattern,p.read_text(encoding='utf8',errors='ignore')) for pattern in patterns):data['secret_pattern_files'].append(str(p.relative_to(ROOT)))
chunks=list((ROOT/'frontend/.next/static').rglob('*.js'))
data['normal_build_has_default_api']=any('http://localhost:8000/api' in p.read_text(encoding='utf8',errors='ignore') for p in chunks)
data['normal_build_has_qa_api']=any('http://localhost:8100/api' in p.read_text(encoding='utf8',errors='ignore') for p in chunks)
data['ports']={}
for port in [3000,8000,3100,3101,8100]:
    with socket.socket() as s:
        s.settimeout(0.5);data['ports'][str(port)]='LISTENING' if s.connect_ex(('127.0.0.1',port))==0 else 'CLOSED'
baseline=json.loads((OUT/'database-baseline.json').read_text())
data['original_db_hashes_match']={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==v['sha256'] for p,v in baseline.items()}
data['all_checks_ok']=not data['missing_evidence_files'] and not data['invalid_test_statuses'] and not data['secret_pattern_files'] and data['normal_build_has_default_api'] and not data['normal_build_has_qa_api'] and all(data['ports'][str(p)]=='CLOSED' for p in [3100,3101,8100]) and all(data['original_db_hashes_match'].values())
(OUT/'artifact-validation.json').write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
if not data['all_checks_ok']:raise SystemExit(1)
