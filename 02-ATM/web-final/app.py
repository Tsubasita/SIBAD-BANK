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
app=FastAPI(title="SIBAD V1.2 laboratorio")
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
        return {'cajeros':c.execute('SELECT * FROM atm.v_efectivo_disponible ORDER BY cajero_id').fetchall(),'inventario':c.execute('SELECT * FROM atm.inventario_efectivo ORDER BY cajero_id,denominacion').fetchall(),'transacciones':c.execute('SELECT * FROM atm.transacciones ORDER BY fecha DESC LIMIT 50').fetchall(),'eventos':c.execute('SELECT * FROM atm.eventos ORDER BY evento_id DESC LIMIT 30').fetchall()}
class Estado(BaseModel):
    cajero_id:str=Field(max_length=20)
    estado:Literal['OPERATIVO','MANTENIMIENTO','FUERA_SERVICIO']
@app.post('/api/estado')
def estado(x:Estado,user=Depends(auth)):
    with db() as c:
        r=c.execute('UPDATE atm.cajeros SET estado=%s WHERE cajero_id=%s RETURNING cajero_id',(x.estado,x.cajero_id)).fetchone()
        if not r: raise HTTPException(404,'Cajero inexistente')
        c.execute("INSERT INTO atm.eventos(cajero_id,tipo,descripcion) VALUES (%s,'CAMBIO_ESTADO',%s)",(x.cajero_id,x.estado))
    return {'estado':x.estado}

class Recarga(BaseModel):
    cajero_id:str=Field(max_length=20)
    denominacion:Literal[10,20,50,100]
    cantidad:int=Field(gt=0,le=10000)
@app.post('/api/recarga')
def recarga(x:Recarga,user=Depends(auth)):
    with db() as c:
        r=c.execute('UPDATE atm.inventario_efectivo SET cantidad=cantidad+%s WHERE cajero_id=%s AND denominacion=%s RETURNING cantidad',(x.cantidad,x.cajero_id,x.denominacion)).fetchone()
        if not r: raise HTTPException(404,'Inventario inexistente')
        c.execute("INSERT INTO atm.eventos(cajero_id,tipo,descripcion) VALUES (%s,'RECARGA',%s)",(x.cajero_id,f'{x.cantidad} billetes de {x.denominacion}; operador {user}'))
        return r
@app.get('/api/resumen')
def resumen(user=Depends(auth)):
    with db() as c:
        return {'efectivo':c.execute('SELECT SUM(efectivo_disponible) AS total FROM atm.v_efectivo_disponible').fetchone(),'retiros_registrados':c.execute("SELECT cajero_id,COUNT(*) AS cantidad,SUM(monto) AS total FROM atm.transacciones WHERE tipo='RETIRO' AND estado='APROBADA' GROUP BY cajero_id").fetchall(),'conciliacion':'PENDIENTE DE CORE'}


# Integracion V2: pagina local y proxy HTTPS del lado servidor.
from integrado_web import router
app.include_router(router(auth, db))
