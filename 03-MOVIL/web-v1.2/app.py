import os, secrets, uuid
from decimal import Decimal
from typing import Literal
import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from pathlib import Path
app=FastAPI(title="SIBAD MOVIL 1.2")
security=HTTPBasic()
def auth(c: HTTPBasicCredentials=Depends(security)):
    if not (secrets.compare_digest(c.username.encode(), b"operador") and secrets.compare_digest(c.password.encode(), os.environ["WEB_PASSWORD"].encode())):
        raise HTTPException(401,"Credenciales incorrectas",headers={"WWW-Authenticate":"Basic"})
    return c.username
def db():
    return psycopg.connect(host=os.environ['DB_HOST'],dbname=os.environ['DB_NAME'],user=os.environ['DB_USER'],password=os.environ['DB_PASSWORD'],connect_timeout=5,row_factory=dict_row)
@app.get('/health')
def health():
    try:
        with db() as c: c.execute('SELECT 1')
        return {'status':'ok'}
    except psycopg.Error: raise HTTPException(503,'Base no disponible')
@app.get('/',response_class=HTMLResponse)
def index(user=Depends(auth)):
    return Path('index.html').read_text(encoding='utf-8')

@app.get('/api/panel')
def panel(user=Depends(auth)):
    with db() as c:
        return {'cuentas':c.execute('SELECT * FROM movil.cuentas_fragmento ORDER BY numero_cuenta').fetchall(),'solicitudes':c.execute('SELECT * FROM movil.solicitudes ORDER BY fecha DESC LIMIT 100').fetchall(),'conexion_core':False}
class Solicitud(BaseModel):
    origen:str=Field(min_length=1,max_length=20)
    destino:str=Field(min_length=1,max_length=20)
    monto:Decimal=Field(gt=0,max_digits=16,decimal_places=2)
@app.post('/api/solicitudes')
def solicitar(x:Solicitud,user=Depends(auth)):
    if x.origen==x.destino: raise HTTPException(400,'Las cuentas deben ser distintas')
    with db() as c:
        if not c.execute('SELECT 1 FROM movil.cuentas_fragmento WHERE numero_cuenta=%s',(x.origen,)).fetchone(): raise HTTPException(404,'Origen inexistente')
        r=c.execute('INSERT INTO movil.solicitudes(operacion_id,origen,destino,monto) VALUES (%s,%s,%s,%s) RETURNING *',(uuid.uuid4(),x.origen,x.destino,x.monto)).fetchone()
    return r
@app.post('/api/solicitudes/{operacion_id}/cancelar')
def cancelar(operacion_id:uuid.UUID,user=Depends(auth)):
    with db() as c:
        r=c.execute("UPDATE movil.solicitudes SET estado='CANCELADA' WHERE operacion_id=%s AND estado='PENDIENTE_INTEGRACION' RETURNING *",(operacion_id,)).fetchone()
        if not r: raise HTTPException(404,'Solicitud pendiente inexistente')
    return r
