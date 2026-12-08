"""Coordinador académico 2PC. Un coordinador activo mediante advisory lock."""
import argparse, getpass, uuid, os, sys
from decimal import Decimal, InvalidOperation
from contextlib import ExitStack
import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
NODES={'core':('192.0.2.10',5433,'sibad_core'),'atm':('192.0.2.20',5433,'sibad_atm'),'movil':('192.0.2.30',5434,'sibad_movil')}
LOCK=761202610
class Rechazo(Exception): pass

def connect(n,password):
    h,p,d=NODES[n]
    return psycopg.connect(host=h,port=p,dbname=d,user='sibad_dtm',password=password,sslmode='verify-full',sslrootcert='/cert/ca.crt',connect_timeout=30,autocommit=True,row_factory=dict_row,options='-c statement_timeout=15000 -c lock_timeout=10000 -c synchronous_commit=on')
def gid(i,n): return f'sibad-v2:{i}:{n}'
def nodes(d): return ['core','atm' if d['tipo']=='retiro' else 'movil']
def decide(j,i,decision):
    r=j.execute('UPDATE dtm_control.decisiones SET decision=%s WHERE id=%s AND decision IS NULL RETURNING decision',(decision,i)).fetchone()
    if not r and j.execute('SELECT decision FROM dtm_control.decisiones WHERE id=%s',(i,)).fetchone()['decision']!=decision: raise RuntimeError('Decision global incompatible')
def finish(j,i,d,decision,pw):
    for n in nodes(d):
        with connect(n,pw[n]) as c:
            g=gid(i,n)
            p=c.execute('SELECT 1 FROM pg_prepared_xacts WHERE gid=%s AND database=current_database()',(g,)).fetchone()
            if p: c.execute(sql.SQL('{} PREPARED {}').format(sql.SQL(decision),sql.Literal(g)))
            marker=c.execute('SELECT 1 FROM dtm_control.aplicadas WHERE id=%s',(i,)).fetchone()
            if bool(marker)!=(decision=='COMMIT'): raise RuntimeError(f'{n}: marcador no coincide con decision; revisar manualmente')
            print(n,decision,flush=True)
    j.execute('UPDATE dtm_control.decisiones SET finalizada=true WHERE id=%s',(i,))
def recover(j,pw):
    for r in j.execute('SELECT * FROM dtm_control.decisiones WHERE NOT finalizada ORDER BY fecha').fetchall():
        i=r['id']; d=r['datos']; dec=r['decision'] or 'ROLLBACK'
        decide(j,i,dec); finish(j,i,d,dec,pw)
def bills(rows,amount):
    # bounded search, deterministic, handles gaps in denominations
    target=int(amount); rows=[(int(r['denominacion']),r['cantidad']) for r in rows]
    def find(k,left):
        if left==0: return []
        if k==len(rows): return None
        v,q=rows[k]
        for count in range(min(q,left//v),-1,-1):
            tail=find(k+1,left-count*v)
            if tail is not None: return ([(v,count)] if count else [])+tail
        return None
    return find(0,target)
def core_work(c,i,d,pin):
    a=d['origen']; b=d.get('destino'); m=Decimal(d['monto'])
    acc=c.execute('SELECT numero_cuenta,saldo_real,estado FROM core.cuentas WHERE numero_cuenta=ANY(%s) ORDER BY numero_cuenta FOR UPDATE',([a,b] if b else [a],)).fetchall()
    x={r['numero_cuenta']:r for r in acc}
    if len(x)!=(2 if b else 1) or any(r['estado']!='ACTIVA' for r in acc): raise Rechazo('Cuenta no disponible')
    if not c.execute('SELECT dtm_control.pin_valido(%s,%s) AS ok',(a,pin)).fetchone()['ok']: raise Rechazo('PIN no valido')
    if x[a]['saldo_real']<m: raise Rechazo('Saldo insuficiente')
    for account,delta,mid in [(a,-m,i)]+([(b,m,uuid.uuid5(i,'credito'))] if b else []):
        before=x[account]['saldo_real']; after=before+delta
        if after>=Decimal('100000000000000'): raise Rechazo('Limite de saldo')
        c.execute('UPDATE core.cuentas SET saldo_real=%s WHERE numero_cuenta=%s',(after,account))
        c.execute('INSERT INTO core.movimientos(operacion_id,numero_cuenta,canal,tipo,monto,saldo_anterior,saldo_posterior) VALUES (%s,%s,%s,%s,%s,%s,%s)',(mid,account,'MOVIL' if b else 'ATM','TRANSFERENCIA' if b else 'RETIRO',m,before,after))
def atm_work(c,i,d):
    caj=d['cajero']; m=Decimal(d['monto'])
    r=c.execute('SELECT estado FROM atm.cajeros WHERE cajero_id=%s FOR UPDATE',(caj,)).fetchone()
    if not r or r['estado']!='OPERATIVO': raise Rechazo('Cajero no operativo')
    rows=c.execute('SELECT denominacion,cantidad FROM atm.inventario_efectivo WHERE cajero_id=%s ORDER BY denominacion DESC FOR UPDATE',(caj,)).fetchall()
    plan=bills(rows,m)
    if plan is None: raise Rechazo('Efectivo o denominaciones insuficientes')
    c.execute("INSERT INTO atm.transacciones(operacion_id,cajero_id,numero_cuenta,tipo,monto,estado) VALUES (%s,%s,%s,'RETIRO',%s,'APROBADA')",(i,caj,d['origen'],m))
    for v,q in plan:
        c.execute('UPDATE atm.inventario_efectivo SET cantidad=cantidad-%s WHERE cajero_id=%s AND denominacion=%s',(q,caj,v))
        c.execute('INSERT INTO atm.detalle_retiro(operacion_id,denominacion,cantidad) VALUES (%s,%s,%s)',(i,v,q))
def mobile_work(c,i,d):
    c.execute("INSERT INTO movil.solicitudes(operacion_id,origen,destino,monto,estado) VALUES (%s,%s,%s,%s,'CONFIRMADA')",(i,d['origen'],d['destino'],Decimal(d['monto'])))
def run(j,i,d,pin,pw,fallo):
    old=j.execute('SELECT * FROM dtm_control.decisiones WHERE id=%s',(i,)).fetchone()
    if old:
        if old['datos']!=d: raise Rechazo('UUID reutilizado con datos distintos')
        if not old['finalizada']: recover(j,pw)
        print(j.execute('SELECT decision,finalizada FROM dtm_control.decisiones WHERE id=%s',(i,)).fetchone()); return
    j.execute('INSERT INTO dtm_control.decisiones(id,datos) VALUES (%s,%s)',(i,Jsonb(d)))
    try:
        with ExitStack() as stack:
            cs={n:stack.enter_context(connect(n,pw[n])) for n in nodes(d)}
            for n,c in cs.items():
                c.execute('BEGIN')
                if n=='core': core_work(c,i,d,pin)
                elif n=='atm': atm_work(c,i,d)
                else: mobile_work(c,i,d)
                c.execute('INSERT INTO dtm_control.aplicadas VALUES (%s)',(i,))
            for n,c in cs.items():
                c.execute(sql.SQL('PREPARE TRANSACTION {}').format(sql.Literal(gid(i,n))))
                print(n,'PREPARED',flush=True)
            if fallo=='antes': os._exit(70)
        decide(j,i,'COMMIT')
        if fallo=='despues': os._exit(71)
    except Exception:
        # Never reverse an already durable COMMIT; on ambiguous connection failure recovery reads journal.
        r=j.execute('SELECT decision FROM dtm_control.decisiones WHERE id=%s',(i,)).fetchone()
        dec=r['decision'] or 'ROLLBACK'; decide(j,i,dec); finish(j,i,d,dec,pw); raise
    finish(j,i,d,'COMMIT',pw)
def main():
    p=argparse.ArgumentParser(); p.add_argument('accion',choices=['estado','recuperar','retiro','transferencia']); p.add_argument('--id',type=uuid.UUID); p.add_argument('--origen'); p.add_argument('--destino'); p.add_argument('--cajero'); p.add_argument('--monto'); p.add_argument('--fallo',choices=['antes','despues']); a=p.parse_args()
    d=None
    if a.accion in ('retiro','transferencia'):
        if not a.id or not a.origen or not a.monto: p.error('requiere id, origen y monto')
        try: m=Decimal(a.monto); assert m.is_finite() and 0<m<=100000 and m==m.quantize(Decimal('.01'))
        except (InvalidOperation,AssertionError): p.error('monto invalido, maximo 100000 y dos decimales')
        if a.accion=='retiro' and (not a.cajero or m%10): p.error('retiro requiere cajero y multiplo de 10')
        if a.accion=='transferencia' and (not a.destino or a.destino==a.origen): p.error('destino distinto requerido')
        d={'tipo':a.accion,'origen':a.origen,'monto':str(m.quantize(Decimal('.01')))}
        d.update({'cajero':a.cajero} if a.accion=='retiro' else {'destino':a.destino})
    pw={n:getpass.getpass('Clave sibad_dtm '+n+': ') for n in NODES}
    with connect('core',pw['core']) as j:
        if not j.execute('SELECT pg_try_advisory_lock(%s) AS ok',(LOCK,)).fetchone()['ok']: raise RuntimeError('Otro coordinador activo')
        if a.accion=='estado':
            for r in j.execute('SELECT * FROM dtm_control.decisiones ORDER BY fecha').fetchall(): print(r)
            for n in NODES:
                with connect(n,pw[n]) as c:
                    print(n,c.execute('SELECT current_user, current_database(), ssl, version FROM pg_stat_ssl WHERE pid=pg_backend_pid()').fetchone(),c.execute("SELECT gid,prepared FROM pg_prepared_xacts WHERE gid LIKE 'sibad-v2:%'").fetchall())
        elif a.accion=='recuperar': recover(j,pw)
        else:
            recover(j,pw)
            pin=getpass.getpass('PIN de cuenta origen: ')
            run(j,a.id,d,pin,pw,a.fallo)
if __name__=='__main__':
    try: main()
    except (Rechazo,RuntimeError,psycopg.Error) as e: print('Operacion no completada:', (type(e).__name__ + ' SQLSTATE=' + str(e.sqlstate)) if isinstance(e,psycopg.Error) else str(e),file=sys.stderr); sys.exit(1)
