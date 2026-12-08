import json, os, ssl, urllib.request, urllib.error
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
NODE='MOVIL'
def remote(path,method='GET',payload=None):
    try: ctx=ssl.create_default_context(cafile='/sibad-ca/ca.crt')
    except OSError: raise HTTPException(503,'CA local no disponible')
    req=urllib.request.Request('https://192.0.2.10:8090/'+path,data=json.dumps(payload).encode() if payload is not None else None,method=method,headers={'Authorization':'Bearer '+os.environ['SIBAD_DTM_TOKEN'],'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,context=ctx,timeout=240) as r: return JSONResponse(content=json.loads(r.read()),status_code=r.status)
    except urllib.error.HTTPError as e:
        try: detail=json.loads(e.read()).get('detail','Error remoto')
        except Exception: detail='Error remoto'
        raise HTTPException(e.code,detail)
    except (OSError,ValueError): raise HTTPException(503,'DTM no disponible o respuesta incierta. Conserve UUID y consulte estado.')
def router(auth,db):
    r=APIRouter()
    @r.get('/distribuido',response_class=HTMLResponse)
    def page(user=Depends(auth)):
        return Path('distribuido.html').read_text(encoding='utf-8')
    @r.get('/api/distribuido/{path}')
    def read(path:str,user=Depends(auth)):
        if path=='conciliacion' and NODE=='CORE':
            try:
                from fastapi.encoders import jsonable_encoder
                with db() as c: return JSONResponse(content=jsonable_encoder({'resumen':c.execute('SELECT * FROM integrado.v_resumen_conciliacion').fetchall(),'discrepancias':c.execute('SELECT * FROM integrado.v_discrepancias_atm').fetchall()}))
            except Exception: raise HTTPException(503,'Conciliacion no disponible; revise permisos de las vistas CORE')
        if path not in (['health','monitor'] if NODE=='CORE' else ['health']): raise HTTPException(404,'Ruta no disponible')
        return remote(path)
    @r.post('/api/distribuido/{path}')
    async def write(path:str,request:Request,user=Depends(auth)):
        if request.headers.get('X-SIBAD-Request')!='web-v2' or not request.headers.get('content-type','').startswith('application/json'): raise HTTPException(403,'Solicitud no autorizada')
        if path not in (['saldo','estado-operacion','recuperar'] if NODE=='CORE' else ['saldo','estado-operacion','operacion']): raise HTTPException(404,'Ruta no disponible')
        raw=await request.body()
        if len(raw)>4096: raise HTTPException(413,'Solicitud demasiado grande')
        try: payload=json.loads(raw)
        except ValueError: raise HTTPException(422,'JSON invalido')
        from starlette.concurrency import run_in_threadpool
        return await run_in_threadpool(remote,path,'POST',payload)
    return r
