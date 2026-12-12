from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[3]
target=ROOT/'frontend/.qa-audit-dev'
if target.exists():raise RuntimeError('Refuse to overwrite disposable source copy')
target.mkdir()
for name in ['app','components','lib','types']:shutil.copytree(ROOT/'frontend'/name,target/name)
for name in ['package.json','next.config.ts','tsconfig.json','next-env.d.ts','postcss.config.mjs','tailwind.config.ts','eslint.config.mjs']:shutil.copy2(ROOT/'frontend'/name,target/name)
(target/'.gitignore').write_text('*\n')
print('Disposable development frontend copied from repaired source.')
