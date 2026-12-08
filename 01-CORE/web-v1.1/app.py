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
app=FastAPI(title="SIBAD laboratorio")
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
        return {'cuentas':c.execute('SELECT * FROM core.v_cuentas ORDER BY numero_cuenta').fetchall(),'clientes':c.execute('SELECT cliente_id,cedula,nombres,apellidos,estado FROM core.clientes ORDER BY cliente_id').fetchall(),'tipos':c.execute('SELECT tipo_id,nombre FROM core.tipos_cuenta ORDER BY tipo_id').fetchall(),'movimientos':c.execute('SELECT * FROM core.movimientos ORDER BY movimiento_id DESC LIMIT 50').fetchall(),'auditoria':c.execute('SELECT usuario,accion,entidad,fecha FROM core.auditoria ORDER BY auditoria_id DESC LIMIT 30').fetchall()}
class Cliente(BaseModel):
    cedula:str=Field(min_length=1,max_length=20)
    nombres:str=Field(min_length=1,max_length=100)
    apellidos:str=Field(min_length=1,max_length=100)
@app.post('/api/clientes')
def cliente(x:Cliente,user=Depends(auth)):
    try:
        with db() as c:
            r=c.execute('INSERT INTO core.clientes(cedula,nombres,apellidos) VALUES (%s,%s,%s) RETURNING cliente_id',(x.cedula,x.nombres,x.apellidos)).fetchone()
            c.execute("INSERT INTO core.auditoria(usuario,accion,entidad) VALUES (%s,'ALTA_CLIENTE','CLIENTES')",(user,))
            return r
    except psycopg.errors.UniqueViolation: raise HTTPException(409,'Cedula existente')
class Cuenta(BaseModel):
    numero_cuenta:str=Field(pattern=r'^[0-9]{6,20}$')
    cliente_id:int=Field(gt=0)
    tipo_id:int=Field(gt=0)
    pin:str=Field(pattern=r'^[0-9]{4}$')
@app.post('/api/cuentas')
def cuenta(x:Cuenta,user=Depends(auth)):
    try:
        with db() as c:
            c.execute('INSERT INTO core.cuentas(numero_cuenta,cliente_id,tipo_id) VALUES (%s,%s,%s)',(x.numero_cuenta,x.cliente_id,x.tipo_id))
            c.execute("INSERT INTO core.credenciales_bancarias(numero_cuenta,pin_hash) VALUES (%s,crypt(%s,gen_salt('bf',10)))",(x.numero_cuenta,x.pin))
            c.execute("INSERT INTO core.auditoria(usuario,accion,entidad) VALUES (%s,'ALTA_CUENTA','CUENTAS')",(user,))
        return {'estado':'creada'}
    except (psycopg.errors.UniqueViolation,psycopg.errors.ForeignKeyViolation): raise HTTPException(409,'Cuenta existente o cliente/tipo invalido')
class Movimiento(BaseModel):
    operacion_id:uuid.UUID
    numero_cuenta:str=Field(max_length=20)
    tipo:Literal['DEPOSITO','RETIRO']
    monto:Decimal=Field(gt=0,max_digits=14,decimal_places=2)
@app.post('/api/movimientos')
def movimiento(x:Movimiento,user=Depends(auth)):
    with db() as c:
        c.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(str(x.operacion_id),))
        old=c.execute('SELECT * FROM core.movimientos WHERE operacion_id=%s',(x.operacion_id,)).fetchone()
        if old:
            if (old['numero_cuenta'],old['tipo'],old['monto'],old['canal'])!=(x.numero_cuenta,x.tipo,x.monto,'CORE'): raise HTTPException(409,'Identificador reutilizado con otros datos')
            return old
        r=c.execute('SELECT saldo_real,estado FROM core.cuentas WHERE numero_cuenta=%s FOR UPDATE',(x.numero_cuenta,)).fetchone()
        if not r or r['estado']!='ACTIVA': raise HTTPException(409,'Cuenta no disponible')
        before=r['saldo_real']; after=before+x.monto if x.tipo=='DEPOSITO' else before-x.monto
        if after<0: raise HTTPException(409,'Fondos insuficientes')
        if after>=Decimal('100000000000000'): raise HTTPException(409,'Limite de saldo')
        c.execute('UPDATE core.cuentas SET saldo_real=%s WHERE numero_cuenta=%s',(after,x.numero_cuenta))
        row=c.execute("INSERT INTO core.movimientos(operacion_id,numero_cuenta,canal,tipo,monto,saldo_anterior,saldo_posterior) VALUES (%s,%s,'CORE',%s,%s,%s,%s) RETURNING *",(x.operacion_id,x.numero_cuenta,x.tipo,x.monto,before,after)).fetchone()
        c.execute("INSERT INTO core.auditoria(usuario,accion,entidad) VALUES (%s,%s,'MOVIMIENTOS')",(user,x.tipo))
        return row
