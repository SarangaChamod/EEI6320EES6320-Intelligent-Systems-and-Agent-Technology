import os,sys,json,hashlib,sqlite3,subprocess,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'backend')]
import httpx
data={}
for cwd in [ROOT,ROOT/'backend']:
    old=Path.cwd();os.chdir(cwd)
    from app.core.config import Settings
    cfg=Settings()
    data[str(cwd.relative_to(ROOT))]={'default_resolved_db':str(cfg.database_path.resolve()),'env_file_present':(cwd/'.env').exists(),'env_example_resolved_db':str((cwd/'data/app.db').resolve())}
    os.chdir(old)
for port in [8000,8100]:
    try:
        r=httpx.get(f'http://localhost:{port}/api/districts')
        data['api-'+str(port)]={'district_code':r.status_code,'district_count':len(r.json())}
    except Exception as e:data['api-'+str(port)]={'error':str(e)}
baseline=json.loads((OUT/'database-baseline.json').read_text())
data['existing_database_hashes_match']={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==v['sha256'] for p,v in baseline.items()}
data['prototype_sha256']=hashlib.sha256((ROOT/'disaster_response_demo.html').read_bytes()).hexdigest()
data['node_versions']=subprocess.run(['node','--version'],capture_output=True,text=True).stdout.strip()
data['installed_frontend_packages']={p:json.loads((ROOT/'frontend/node_modules'/p/'package.json').read_text())['version'] for p in ['next','react','typescript','vitest']}
(OUT/'environment-results.json').write_text(json.dumps(data,indent=2),encoding='utf8')
print(json.dumps(data,indent=2))
scratch=ROOT/'frontend/.qa-audit-dev'
if scratch.exists():raise RuntimeError('Refuse overwrite')
scratch.mkdir()
for name in ['app','components','lib','types']:
    shutil.copytree(ROOT/'frontend'/name,scratch/name)
for name in ['package.json','next.config.ts','tsconfig.json','next-env.d.ts','postcss.config.mjs','tailwind.config.ts','eslint.config.mjs']:
    shutil.copy2(ROOT/'frontend'/name,scratch/name)
(scratch/'.gitignore').write_text('*\n')
