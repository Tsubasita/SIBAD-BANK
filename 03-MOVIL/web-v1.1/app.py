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
app=FastAPI(title="SIBAD MOVIL 1.1")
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
