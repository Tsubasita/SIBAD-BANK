import os, sys, uuid, sqlite3, fcntl, json, time, secrets
from contextlib import contextmanager
from decimal import Decimal
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
NODES=('core','atm','movil')

def conn(node, role='dtm_operador', sslmode='verify-full'):
    key={'lab_admin':'LAB_PASSWORD','dtm_operador':'DTM_PASSWORD','replica':'REPL_PASSWORD','fdw_lector':'FDW_PASSWORD'}[role]
    return psycopg.connect(host=node,dbname='lab',user=role,password=os.environ[key],sslmode=sslmode,sslrootcert='/ca/ca.crt',connect_timeout=5,autocommit=True,options='-c statement_timeout=12000 -c lock_timeout=4000')
def setup():
    for n in NODES:
        with conn(n,'lab_admin') as c:
            for role,key in [('dtm_operador','DTM_PASSWORD')]+([('fdw_lector','FDW_PASSWORD')] if n!='core' else [('replica','REPL_PASSWORD')]):
                if not c.execute('SELECT 1 FROM pg_roles WHERE rolname=%s',(role,)).fetchone():
                    c.execute(sql.SQL('CREATE ROLE {} LOGIN').format(sql.Identifier(role)))
                c.execute(sql.SQL('ALTER ROLE {} PASSWORD {}').format(sql.Identifier(role),sql.Literal(os.environ[key])))
            c.execute('GRANT SELECT, UPDATE ON cartera_lab TO dtm_operador')
            c.execute('GRANT SELECT, INSERT ON diario_lab TO dtm_operador')
            if n=='core':
                c.execute('ALTER ROLE replica REPLICATION')
                c.execute('GRANT SELECT ON catalogo_replicado TO replica')
            if n in ('core','movil'): c.execute('GRANT SELECT ON catalogo_replicado TO dtm_operador')
    with conn('movil','lab_admin') as c:
        if not c.execute("SELECT 1 FROM pg_subscription WHERE subname='catalogo_sub'").fetchone():
            ci=make_conninfo(host='core',dbname='lab',user='replica',password=os.environ['REPL_PASSWORD'],sslmode='verify-full',sslrootcert='/ca/ca.crt',connect_timeout=5)
            c.execute(sql.SQL('CREATE SUBSCRIPTION catalogo_sub CONNECTION {} PUBLICATION catalogo_pub').format(sql.Literal(ci)))
    print('Roles y suscripcion configurados')
@contextmanager
def journal():
    with open('/state/lock','a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        db=sqlite3.connect('/state/journal.sqlite'); db.execute('PRAGMA synchronous=FULL')
        db.execute('CREATE TABLE IF NOT EXISTS tx(op TEXT PRIMARY KEY, source TEXT, target TEXT, decision TEXT, done INTEGER DEFAULT 0)'); db.commit()
        try: yield db
        finally: db.close()
def gid(op,n): return 'sibad15_'+op+'_'+n
def finish(db,op,source,target,decision):
    for n in (source,target):
        with conn(n) as c:
            g=gid(op,n)
            if c.execute('SELECT 1 FROM pg_prepared_xacts WHERE gid=%s AND database=current_database()',(g,)).fetchone():
                c.execute(sql.SQL(('COMMIT' if decision=='COMMIT' else 'ROLLBACK')+' PREPARED {}').format(sql.Literal(g)))
            marker=c.execute('SELECT 1 FROM diario_lab WHERE op=%s',(op,)).fetchone()
            if bool(marker)!=(decision=='COMMIT'): raise RuntimeError('Inconsistencia: '+n)
    db.execute('UPDATE tx SET done=1 WHERE op=?',(op,)); db.commit()
def recover(db):
    for op,s,t,d in db.execute('SELECT op,source,target,decision FROM tx WHERE done=0').fetchall():
        if d is None:
            d='ROLLBACK'; db.execute('UPDATE tx SET decision=? WHERE op=?',(d,op)); db.commit()
        finish(db,op,s,t,d)
def prepare(n,op,delta):
    with conn(n) as c:
        c.execute('BEGIN')
        try:
            if not c.execute('UPDATE cartera_lab SET monto=monto+%s WHERE id=1 AND monto+%s>=0 RETURNING monto',(delta,delta)).fetchone(): raise ValueError('Fondos insuficientes')
            c.execute('INSERT INTO diario_lab VALUES (%s,%s)',(op,delta))
            c.execute(sql.SQL('PREPARE TRANSACTION {}').format(sql.Literal(gid(op,n))))
        except Exception:
            c.execute('ROLLBACK'); raise

def transfer(source,target,amount,mode='commit'):
    if (source,target) not in [('movil','core'),('core','atm')]: raise ValueError('Ruta no autorizada')
    if not amount.is_finite() or not Decimal('0.01')<=amount<=Decimal('1000000') or amount!=amount.quantize(Decimal('.01')): raise ValueError('Monto invalido')
    with journal() as db:
        recover(db); op=str(uuid.uuid4()); db.execute('INSERT INTO tx(op,source,target) VALUES (?,?,?)',(op,source,target)); db.commit()
        try:
            prepare(source,op,-amount)
            if mode=='rollback': raise ValueError('Fallo inducido')
            prepare(target,op,amount)
            if mode=='before': os._exit(70)
            db.execute("UPDATE tx SET decision='COMMIT' WHERE op=?",(op,)); db.commit()
            if mode=='after':
                with conn(source) as c: c.execute(sql.SQL('COMMIT PREPARED {}').format(sql.Literal(gid(op,source))))
                os._exit(71)
        except Exception:
            recover(db)
            if mode=='rollback': return {'op':op,'decision':'ROLLBACK'}
            raise
        finish(db,op,source,target,'COMMIT'); return {'op':op,'decision':'COMMIT'}
def status():
    with journal() as db:
        out={}
        for n in NODES:
            with conn(n) as c:
                out[n]={'saldo_lab':str(c.execute('SELECT monto FROM cartera_lab').fetchone()[0]),'tls':c.execute('SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()').fetchone()[0], 'preparadas':c.execute('SELECT count(*) FROM pg_prepared_xacts WHERE database=current_database() AND owner=current_user').fetchone()[0]}
        out['diario']=db.execute('SELECT op,source,target,decision,done FROM tx').fetchall(); return out

def check():
    for n in NODES:
        with conn(n) as c:
            assert c.execute('SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()').fetchone()[0]
        try:
            with conn(n,sslmode='disable'): pass
        except psycopg.OperationalError: pass
        else: raise RuntimeError('Conexion sin TLS aceptada')
        with conn(n) as c:
            try: c.execute('DELETE FROM cartera_lab WHERE false')
            except psycopg.errors.InsufficientPrivilege: pass
            else: raise RuntimeError('RBAC incorrecto')
    key='REPL-'+uuid.uuid4().hex[:12]
    with conn('core','lab_admin') as c: c.execute('INSERT INTO catalogo_replicado VALUES (%s,%s)',(key,'AHORROS'))
    for _ in range(60):
        with conn('movil') as c:
            if c.execute('SELECT 1 FROM catalogo_replicado WHERE numero_cuenta=%s',(key,)).fetchone(): break
        time.sleep(1)
    else: raise RuntimeError('Replicacion no confirmada')
    with conn('core','lab_admin') as c:
        print('FDW',c.execute('SELECT count(*),sum(saldo_real) FROM cuentas_reconstruidas').fetchone()); assert c.execute('SELECT sum(diferencia) FROM conciliacion').fetchone()[0]==20
    print('TLS verify-full, rechazo sin TLS, RBAC, replicacion y FDW: OK')
app=FastAPI(title='SIBAD LAB V1.5'); security=HTTPBasic()
def auth(c:HTTPBasicCredentials=Depends(security)):
    if not (secrets.compare_digest(c.username.encode(),b'operador') and secrets.compare_digest(c.password.encode(),os.environ['WEB_PASSWORD'].encode())): raise HTTPException(401,'Credenciales invalidas',headers={'WWW-Authenticate':'Basic'})
class Request(BaseModel): amount:Decimal; source:str; target:str
@app.get('/api/status',dependencies=[Depends(auth)])
def api_status(): return status()
@app.post('/api/transfer',dependencies=[Depends(auth)])
def api_transfer(r:Request):
    try: return transfer(r.source,r.target,r.amount)
    except ValueError as e: raise HTTPException(400,str(e))
    except Exception: raise HTTPException(503,'Operacion no finalizada; revisar diario y recuperar desde CLI')
@app.get('/',response_class=HTMLResponse,dependencies=[Depends(auth)])
def home():
    return '''<!doctype html><html lang="es"><meta charset="utf-8"><title>SIBAD LAB V1.5</title><style>body{font:16px system-ui;background:#edf3f8;color:#16365e;margin:0}header{background:#16365e;color:white;padding:25px}main{max-width:950px;margin:24px auto;padding:16px}section{background:white;padding:24px;border-radius:12px;margin:15px 0}button,input,select{font:inherit;padding:10px;margin:5px}button{background:#16365e;color:white;border:0;border-radius:6px}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><header><h1>SIBAD BANK | Laboratorio 1.5</h1>CORE · ATM · MÓVIL | Datos ficticios</header><main><section><h2>Operación distribuida 2PC</h2><p>Transferencia entre carteras de laboratorio; no es un retiro de efectivo ni una transferencia de cliente real.</p><select id="route"><option value="movil,core">MÓVIL → CORE</option><option value="core,atm">CORE → ATM</option></select><input id="amount" type="number" min="0.01" step="0.01" value="100"><button id="go">Ejecutar</button><button id="refresh">Actualizar estado</button><pre id="out"></pre></section><section><h2>Estado y diario de recuperación</h2><pre id="status"></pre></section></main><script>const q=id=>document.getElementById(id);async function refresh(){try{let r=await fetch('/api/status');q('status').textContent=JSON.stringify(await r.json(),null,2)}catch(e){q('status').textContent=String(e)}}q('refresh').onclick=refresh;q('go').onclick=async()=>{q('go').disabled=true;try{let [source,target]=q('route').value.split(',');let r=await fetch('/api/transfer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({source,target,amount:q('amount').value})});q('out').textContent=JSON.stringify(await r.json(),null,2);await refresh()}catch(e){q('out').textContent=String(e)}finally{q('go').disabled=false}};refresh();</script></html>'''
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='setup': setup()
    elif mode=='check': check()
    elif mode=='status': print(json.dumps(status()))
    elif mode=='recover':
        with journal() as db: recover(db)
        print(json.dumps(status()))
    elif mode in ('commit','rollback','before','after'): print(transfer('movil','core',Decimal(sys.argv[2] if len(sys.argv)>2 else '100'),mode))
    else: raise SystemExit('Comando desconocido')
