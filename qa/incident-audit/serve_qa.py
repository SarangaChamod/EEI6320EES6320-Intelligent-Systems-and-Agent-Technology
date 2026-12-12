import os,sys,json,asyncio
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'backend')]
from app.main import create_app
from app.core.config import Settings
from app.db.database import initialize_database
from database.scripts.seed_db import seed_database
import uvicorn
DB=Path(os.environ.get('QA_AUDIT_DIR',Path(__file__).resolve().parent))/'browser-qa.db'
initialize_database(DB)
seed_database(DB)
app=create_app(Settings(database_path=DB,allowed_origins='http://localhost:3000,http://localhost:3100,http://localhost:3101'))
# QA-only fault injection around unchanged application source.
from starlette.responses import JSONResponse
@app.middleware('http')
async def qa_conditions(request,call_next):
    marker=DB.parent/'conditions.json'
    options=json.loads(marker.read_text()) if marker.exists() else {}
    if request.method!='OPTIONS' and request.url.path.startswith('/api/'):
        await asyncio.sleep(options.get('delay',0))
        if request.method in options.get('fail_methods',[]):
            return JSONResponse({'detail':'QA simulated API unavailable'},status_code=503,headers={'Access-Control-Allow-Origin':request.headers.get('origin','http://localhost:3100')})
        if request.method in options.get('validation_methods',[]):
            return JSONResponse({'detail':[{'loc':['body','location'],'msg':'QA server validation rejected this location'}]},status_code=422,headers={'Access-Control-Allow-Origin':request.headers.get('origin','http://localhost:3100')})
    return await call_next(request)
uvicorn.run(app,host='127.0.0.1',port=8100,log_level='info')
