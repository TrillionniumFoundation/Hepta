"""Test serialization, refusal and state ownership with the actual Store engine."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from threading import Event
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixture import guarded,need,pin,prepare


def snapshot(root):
    return {str(p.relative_to(root)):pin(p) for p in root.rglob("*") if p.is_file()}


def run(current,old,build,codec,work):
    work.mkdir(mode=0o700)
    sys.addaudithook(guarded)
    service,store,counters=prepare(current,old,build,codec,work)
    from original.hia_agent_store_native import StoreRefusal,StoreProtocolError
    from hepta.hia_owned_leases import LEASES
    refusals=[]
    def refuse(name,error,fn):
        try:
            fn()
        except error:
            refusals.append(name)
            return
        raise AssertionError(name)
    root=work/"paired"
    first,second=store(root),store(root)
    a,b=first.db,second.db
    try:
        query="SELECT 1 FROM sqlite_master WHERE type='table' AND name=?"
        need(a.execute(query,("leases",)).fetchone()==(1,) and
             a.execute(query,(LEASES,)).fetchone() is None,"journal schema")
        with patch.object(service,"AgentStore",store):
            s=service.HIAAgentService(work/"service")
            try:
                before=snapshot(s.store.root)
                refuse("managed-lease",StoreRefusal,lambda:s.owned_slot_leases("operator",{"run":1}))
                need(not s.store.db.in_transaction and snapshot(s.store.root)==before,"owner admission")
            finally:
                s.close()
        insert="INSERT INTO contexts VALUES (?,?,?,?,0)"
        values=("context","0"*64,"{}", "42")
        select="SELECT * FROM contexts WHERE id=?"
        started=Event()
        original=b._send
        def watch(kind,*args,**kwargs):
            original(kind,*args,**kwargs)
            if kind==21:
                started.set()
        def writer():
            with second.transaction():
                b.execute(insert,values)
            return b.generation
        with ThreadPoolExecutor(max_workers=1) as pool,patch.object(b,"_send",watch):
            a.execute("BEGIN")
            try:
                prior=a.generation
                need(a.execute(select,("context",)).fetchone() is None,"initial row")
                refuse("nested",ValueError,lambda:a.execute("BEGIN"))
                refuse("write",ValueError,lambda:a.execute(insert,values))
                refuse("unknown-query",StoreRefusal,lambda:a.execute("SELECT * FROM contexts"))
                job=pool.submit(writer)
                need(started.wait(3),"writer did not request transaction")
                need(a.execute(select,("context",)).fetchone() is None and a.generation==prior,"snapshot")
                overlapped=job.done()
            finally:
                a.execute("COMMIT")
            need(a.generation==prior and job.result(timeout=12)==prior+1,"commit generation")
            row=a.execute(select,("context",)).fetchone()
            need(row and row["id"]=="context" and row["attempts"]==0,"next generation")
        before=snapshot(root)
        a.execute("BEGIN")
        a.execute("ROLLBACK")
        need(snapshot(root)==before,"rollback wrote state")
        refuse("ddl",StoreRefusal,lambda:a.execute("CREATE TABLE x(v)"))
    finally:
        first.close()
        second.close()
    reject_root=work/"incompatible"
    reject_root.mkdir(mode=0o700)
    for suffix in ("","-wal","-shm","-journal"):
        name=reject_root/("state.sqlite3"+suffix)
        name.write_bytes(b"retained")
        before=snapshot(reject_root)
        refuse("sqlite"+suffix,ValueError,lambda:store(reject_root))
        need(snapshot(reject_root)==before,"existing state")
        name.unlink()
    link=work/"alias"
    link.symlink_to(root,target_is_directory=True)
    refuse("alias",ValueError,lambda:store(link))
    active=store(root)
    try:
        root.rename(work/"displaced")
        copy=store(root)
        copy.close()
        refuse("replacement",StoreProtocolError,lambda:active.db.execute(select,("context",)))
    finally:
        active.close()
    return dict(controls=refusals,counters=counters,reader_generation=prior,writer_generation=prior+1,
                writer_sent_before_second_read=True,writer_finished_at_second_read=overlapped,
                same_generation_during_observation=True,owned_slot_leases_supported=False)


if __name__=="__main__":
    print(json.dumps(run(*(Path(v).resolve() for v in sys.argv[1:])),sort_keys=True,indent=2))
