import argparse, fcntl, json, os, sqlite3, uuid
from decimal import Decimal
import psycopg
from psycopg import sql
from contextlib import closing

NODES=('core','atm')
def connect(node):
    return psycopg.connect(host=node, dbname='lab', user='lab_admin', password=os.environ['LAB_PASSWORD'], connect_timeout=5, autocommit=True, options='-c statement_timeout=8000 -c lock_timeout=4000')
def gid(op,node): return 'sibad13_'+op+'_'+node
def emit(**kw): print(json.dumps(kw,default=str),flush=True)
def finish(db, op, decision):
    for node in NODES:
        with connect(node) as c:
            g=gid(op,node)
            prepared=c.execute('SELECT 1 FROM pg_prepared_xacts WHERE gid=%s AND database=current_database()', (g,)).fetchone()
            if prepared:
                c.execute(sql.SQL(('COMMIT' if decision=='COMMIT' else 'ROLLBACK')+' PREPARED {}').format(sql.Literal(g)))
            marker=c.execute('SELECT 1 FROM movimientos WHERE operacion=%s',(op,)).fetchone()
            if bool(marker)!=(decision=='COMMIT'):
                raise RuntimeError('Estado inconsistente en '+node+'; requiere revision manual')
            emit(operacion=op,nodo=node,decision=decision,verificado=True)
    db.execute('UPDATE journal SET done=1 WHERE op=?',(op,)); db.commit()
def recover(db):
    for op,decision in db.execute('SELECT op,decision FROM journal WHERE done=0').fetchall():
        if decision is None:
            decision='ROLLBACK'; db.execute('UPDATE journal SET decision=? WHERE op=?',(decision,op)); db.commit()
        finish(db,op,decision)
def prepare(node,op,delta):
    with connect(node) as c:
        c.execute('BEGIN')
        try:
            row=c.execute('UPDATE saldo SET monto=monto+%s WHERE id=1 AND monto+%s>=0 RETURNING monto',(delta,delta)).fetchone()
            if not row: raise RuntimeError('Fondos insuficientes')
            c.execute('INSERT INTO movimientos VALUES (%s,%s)',(op,delta))
            c.execute(sql.SQL('PREPARE TRANSACTION {}').format(sql.Literal(gid(op,node))))
        except BaseException:
            c.execute('ROLLBACK'); raise
    emit(operacion=op,nodo=node,estado='PREPARED')
def status(db):
    for node in NODES:
        with connect(node) as c:
            emit(nodo=node,saldo=c.execute('SELECT monto FROM saldo').fetchone()[0], movimientos=c.execute('SELECT count(*) FROM movimientos').fetchone()[0], preparados=c.execute('SELECT gid FROM pg_prepared_xacts WHERE database=current_database()').fetchall())
    emit(diario=db.execute('SELECT op,decision,done FROM journal').fetchall())
def run(db,mode,amount):
    recover(db)
    op=str(uuid.uuid4()); db.execute('INSERT INTO journal(op) VALUES (?)',(op,)); db.commit()
    try:
        prepare('core',op,-amount)
        if mode=='rollback': raise RuntimeError('Fallo inducido antes de preparar ATM')
        prepare('atm',op,amount)
        if mode=='crash-before': os._exit(70)
        db.execute("UPDATE journal SET decision='COMMIT' WHERE op=?",(op,)); db.commit()
        emit(operacion=op,decision='COMMIT',persistida=True)
        if mode=='crash-after':
            with connect('core') as c:
                c.execute(sql.SQL('COMMIT PREPARED {}').format(sql.Literal(gid(op,'core'))))
            os._exit(71)
    except Exception as e:
        emit(error=str(e),operacion=op)
        recover(db)
        if mode!='rollback': raise
        return
    finish(db,op,'COMMIT')
def main():
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['status','recover','commit','rollback','crash-before','crash-after']); p.add_argument('--amount',type=Decimal,default=Decimal('100')); a=p.parse_args()
    if not a.amount.is_finite() or not Decimal('0.01')<=a.amount<=Decimal('1000000') or a.amount!=a.amount.quantize(Decimal('.01')): p.error('Monto positivo con hasta dos decimales')
    with open('/state/lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with closing(sqlite3.connect('/state/journal.sqlite')) as db:
            db.execute('PRAGMA synchronous=FULL'); db.execute('CREATE TABLE IF NOT EXISTS journal(op TEXT PRIMARY KEY, decision TEXT, done INTEGER NOT NULL DEFAULT 0)'); db.commit()
            if a.mode=='status': status(db)
            elif a.mode=='recover': recover(db); status(db)
            else: run(db,a.mode,a.amount); status(db)
if __name__=='__main__': main()
