"""API académica: reutiliza el DTM, conserva diario en PostgreSQL."""
import os, secrets, time, uuid
from decimal import Decimal
from contextlib import contextmanager
from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, SecretStr
import psycopg
import dtm
app=FastAPI(title='SIBAD DTM API',docs_url=None,redoc_url=None,openapi_url=None)
PW={n:os.environ['DTM_PW_'+n.upper()] for n in dtm.NODES}
TOK={n:os.environ['DTM_TOKEN_'+n.upper()] for n in dtm.NODES}
if any(len(t)<32 for t in TOK.values()) or len(set(TOK.values()))!=3: raise RuntimeError('Tokens invalidos')
@app.exception_handler(RequestValidationError)
async def invalid(request:Request,exc:RequestValidationError):
    return JSONResponse(status_code=422,content={'detail':'Datos invalidos'})
def auth(authorization):
    if authorization and authorization.startswith('Bearer '):
        v=authorization[7:]
        for n,t in TOK.items():
            if secrets.compare_digest(v.encode(),t.encode()): return n
    raise HTTPException(401,'No autorizado')
@contextmanager
def locked():
    with dtm.connect('core',PW['core']) as j:
        deadline=time.monotonic()+90
        while not j.execute('SELECT pg_try_advisory_lock(%s) AS ok',(dtm.LOCK,)).fetchone()['ok']:
            if time.monotonic()>deadline: raise HTTPException(503,'Coordinador ocupado; conserve UUID y consulte estado')
            time.sleep(.25)
        yield j

def pin_ok(j,cuenta,pin):
    if not j.execute('SELECT dtm_control.pin_valido(%s,%s) AS ok',(cuenta,pin.get_secret_value())).fetchone()['ok']:
        raise HTTPException(403,'Cuenta o PIN no valido')
class Consulta(BaseModel):
    origen:str=Field(min_length=1,max_length=20)
    pin:SecretStr=Field(min_length=1,max_length=32)
class Operacion(Consulta):
    id:uuid.UUID
    monto:Decimal=Field(gt=0,le=100000,max_digits=8,decimal_places=2)
    cajero:str|None=Field(default=None,max_length=20)
    destino:str|None=Field(default=None,max_length=20)
class Estado(Consulta):
    id:uuid.UUID

def decision(j,i):
    r=j.execute('SELECT id,datos,decision,finalizada,fecha FROM dtm_control.decisiones WHERE id=%s',(i,)).fetchone()
    return r
@app.get('/health')
def health(authorization:str|None=Header(default=None)):
    auth(authorization)
    try:
        with dtm.connect('core',PW['core']) as j: j.execute('SELECT 1')
        return {'status':'ok'}
    except psycopg.Error: raise HTTPException(503,'CORE no disponible')
@app.post('/saldo')
def saldo(x:Consulta,authorization:str|None=Header(default=None)):
    auth(authorization)
    try:
        with dtm.connect('core',PW['core']) as j:
            pin_ok(j,x.origen,x.pin)
            r=j.execute('SELECT numero_cuenta,saldo_real FROM core.cuentas WHERE numero_cuenta=%s AND estado=%s',(x.origen,'ACTIVA')).fetchone()
            if not r: raise HTTPException(404,'Cuenta no disponible')
            return r
    except psycopg.Error: raise HTTPException(503,'Consulta no disponible')
@app.post('/operacion')
def operacion(x:Operacion,authorization:str|None=Header(default=None)):
    n=auth(authorization)
    if n not in ('atm','movil'): raise HTTPException(403,'Canal no autorizado')
    if n=='atm' and (not x.cajero or x.destino or x.monto%10): raise HTTPException(422,'Retiro requiere cajero y multiplo de 10')
    if n=='movil' and (not x.destino or x.destino==x.origen or x.cajero): raise HTTPException(422,'Destino distinto requerido')
    d={'tipo':'retiro' if n=='atm' else 'transferencia','origen':x.origen,'monto':str(x.monto.quantize(Decimal('.01')))}
    d.update({'cajero':x.cajero} if n=='atm' else {'destino':x.destino})
    try:
        with locked() as j:
            pin_ok(j,x.origen,x.pin)
            old=decision(j,x.id)
            if old and old['datos']!=d: raise HTTPException(409,'UUID reutilizado con datos distintos')
            dtm.recover(j,PW)
            try: dtm.run(j,x.id,d,x.pin.get_secret_value(),PW,None)
            except dtm.Rechazo as e:
                r=decision(j,x.id)
                if r and r['finalizada']: return {**r,'motivo':str(e)}
                raise HTTPException(409,str(e))
            return decision(j,x.id)
    except (psycopg.Error,RuntimeError): raise HTTPException(503,'Resultado incierto; conserve UUID y consulte estado o solicite recuperacion CORE')
@app.post('/estado-operacion')
def estado(x:Estado,authorization:str|None=Header(default=None)):
    n=auth(authorization)
    try:
        with dtm.connect('core',PW['core']) as j:
            pin_ok(j,x.origen,x.pin)
            r=decision(j,x.id)
            if not r: return {'id':x.id,'decision':None,'finalizada':False,'encontrada':False}
            if r['datos']['origen']!=x.origen or (n!='core' and r['datos']['tipo']!=('retiro' if n=='atm' else 'transferencia')): raise HTTPException(404,'Operacion no encontrada')
            return r
    except psycopg.Error: raise HTTPException(503,'Consulta no disponible')
@app.get('/monitor')
def monitor(authorization:str|None=Header(default=None)):
    if auth(authorization)!='core': raise HTTPException(403,'Solo CORE')
    result={}
    for n in dtm.NODES:
        try:
            with dtm.connect(n,PW[n]) as c:
                result[n]={'conexion':c.execute('SELECT current_database(),ssl,version FROM pg_stat_ssl WHERE pid=pg_backend_pid()').fetchone(),'preparadas':c.execute("SELECT gid,prepared FROM pg_prepared_xacts WHERE gid LIKE 'sibad-v2:%'").fetchall()}
                if n=='core': result['decisiones']=c.execute('SELECT * FROM dtm_control.decisiones ORDER BY fecha DESC LIMIT 100').fetchall(); result['pendientes']=c.execute('SELECT count(*) AS total FROM dtm_control.decisiones WHERE NOT finalizada').fetchone()['total']
        except psycopg.Error: result[n]={'error':'Nodo no disponible'}
    return result
@app.post('/recuperar')
def recuperar(authorization:str|None=Header(default=None)):
    if auth(authorization)!='core': raise HTTPException(403,'Solo CORE')
    try:
        with locked() as j: dtm.recover(j,PW)
        return {'estado':'recuperacion completada'}
    except (psycopg.Error,RuntimeError): raise HTTPException(503,'Recuperacion incompleta; revisar nodos y reintentar')
