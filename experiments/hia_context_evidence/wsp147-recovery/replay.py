"""Isolated Linux replay with process interruption after actual host filesystem operations."""
from collections import Counter
import argparse
import json
import os
from pathlib import Path
import resource
import shutil
import sys
from tempfile import TemporaryDirectory
import traceback

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fixtures import P,C,sha,identity,pin_public,interface,transition,negatives
from observations import ACTIVE,EVENTS,EXIT,NAMES,Watch,schedule,observe,role_of,file_stamp
from model import NORMAL,START,END,rank,closure,recovery_actions,model_step

SCRIPTS=("fixtures.py","observations.py","model.py","replay.py")


def key(s):
    return "/".join(map(str,s))


def run_path(m,root,actions,normal,stop=None):
    watch=Watch(actions,stop)
    assert m.os is os
    m.os=watch
    try:
        with m.RecoveryStore(root) as s:
            if normal:
                assert s.active()==P
                with s.candidate_trial(P,transition(P,C)):
                    assert s.active()==C and s.journal()["phase"]=="published"
                    row=s.recover(provided_parent=transition(s.active(),P))
                    assert row["backend"]=="provided_exact_parent" and row["active"]==identity(P)
                assert [r["backend"] for r in s.recoveries]==["provided_exact_parent","already_parent"]
            else:
                s.recover()
            assert s.active()==P
        watch.finish()
    finally:
        m.os=os


def interrupt(m,root,actions,normal,index):
    # No signals or process-wide monkeypatches. Only this fresh child takes _exit.
    pid=os.fork()
    if pid==0:
        try:
            run_path(m,root,actions,normal,index)
        except BaseException:
            traceback.print_exc()
        os._exit(74)
    waited,status=os.waitpid(pid,0)
    assert waited==pid and os.waitstatus_to_exitcode(status)==EXIT,(index,status)


def restore(m,root):
    before,token,backend,events,orphans=observe(root)
    keep={n:file_stamp(root/n) for n in NAMES.values() if (root/n).exists()}
    journal=before[0]!="none"
    want="no_journal" if not journal else "already_parent" if before[1]=="P" else "host_snapshot"
    # Neither a model, a candidate source nor an inverse is supplied to recover().
    with m.RecoveryStore(root) as s:
        row=s.recover()
        assert s.active()==P and row["active"]==identity(P)
        if journal:
            assert row["previous_phase"]==before[0] and row["backend"]==want
            assert row["complete_parent_bytes_equal"] and row["active_changed"]==(before[1]=="C")
            assert s.journal()["transaction_id"]==token
        else:
            assert row["status"]=="no_journal" and s.journal() is None
    st,t,b,e,temp=observe(root)
    assert temp==orphans and token==t
    assert st==(END if journal else before)
    if journal:
        assert b==want and e==events+["parent_restored."+want]
    else:
        assert e==events and b is None
    original=file_stamp(root/ACTIVE)
    with m.RecoveryStore(root) as s:
        repeat=s.recover()
        assert s.active()==P and repeat["active"]==identity(P)
        assert repeat.get("backend",repeat["status"])==("already_parent" if journal else "no_journal")
    assert file_stamp(root/ACTIVE)==original
    st2,t2,b2,e2,temp2=observe(root)
    assert (st2,t2,temp2)==(st,t,temp)
    assert e2==(e+["parent_restored.already_parent"] if journal else e)
    assert b2==("already_parent" if journal else None)
    assert all(file_stamp(root/n)==stamp for n,stamp in keep.items())
    return want


def all_stops(m,work,templates,start,normal):
    actions=NORMAL if normal else recovery_actions(start)
    source=templates[start]
    state,token,backend,events,orphans=observe(source)
    assert state==start and not orphans
    trace=[]
    for count,(action,step) in enumerate(schedule(actions),1):
        before=state
        authoritative=(step=="file_sync" if action.startswith("S.") else step=="replace")
        if authoritative:
            state=model_step(state,action)
            if action.startswith("E."):
                events.append(action[2:])
            if action.startswith("J.rolled_back."):
                backend=action.split(".")[-1]
        if not normal:
            assert rank(state)<=rank(before)
        with TemporaryDirectory(dir=work) as sub:
            root=Path(sub)/"store"
            shutil.copytree(source,root)
            interrupt(m,root,actions,normal,count)
            actual,owner,origin,history,temp=observe(root)
            assert (actual,origin,history)==(state,backend,events),(action,step,state,actual)
            if not normal:
                assert owner==token
            assert (owner is None)==(state[0]=="none")
            pending="absent"
            if not action.startswith("S.") and step in ("temp_open","file_sync","stage_directory_sync",
                                                        "stage_readback"):
                assert len(temp)==1
                name,=temp
                body=temp[name][-1]
                pending="empty" if step=="temp_open" else "complete"
                if pending=="empty":
                    assert body==b""
                else:
                    assert role_of(name,body)==action
            else:
                assert not temp
            if normal and state not in templates and not temp:
                templates[state]=work/("state-"+str(len(templates)))
                shutil.copytree(root,templates[state])
            recovered=restore(m,root)
            trace.append([action,step,key(state),pending,recovered])
    return trace


def chain(m,work,templates):
    # Keep the same recovery directory across successive interrupted retries,
    # including the actual transaction ID and all existing staged files.
    state=("prepared","C",2)
    root=work/"chain"
    shutil.copytree(templates[state],root)
    original,token,_,_,old=observe(root)
    assert state==original and not old
    rows=[]
    for cut in (4,5,8,12,4,5,11):
        actions=recovery_actions(state)
        seq=schedule(actions)
        interrupt(m,root,actions,False,cut)
        for action,step in seq[:cut]:
            if step=="replace":
                state=model_step(state,action)
        actual,owner,_,_,now=observe(root)
        assert state==actual and token==owner
        assert all(now[n]==v for n,v in old.items())
        action,step=seq[cut-1]
        assert len(now)==len(old)+int(step!="replace")
        old=now
        rows.append([action,step,key(state),len(now)])
    assert state==END and len(old)==4 and restore(m,root)=="already_parent"
    return rows


def cancel_before_replace(m,root):
    class Cancelled(Exception):
        pass
    class CancelWatch(Watch):
        def advance(self,step,label=None):
            super().advance(step,label)
            if step=="stage_readback" and self.expected[self.index-1][0]=="J.prepared":
                raise Cancelled
    m.os=CancelWatch(NORMAL)
    try:
        with m.RecoveryStore(root) as s:
            try:
                with s.candidate_trial(P,transition(P,C)):
                    raise AssertionError("cancellation was skipped")
            except Cancelled:
                assert s.journal() is None and s.active()==P
    finally:
        m.os=os
    assert observe(root)==(("none","P",2),None,None,[],{})


def controls(m,work,templates):
    def clone(state,tag):
        root=work/tag
        shutil.copytree(templates[state],root)
        return root
    cancel_before_replace(m,clone(START,"cancel"))
    results={"pre_rename_cancel":"temporary_unlinked"}
    root=clone(START,"refuse")
    prior={f.name:file_stamp(f) for f in root.iterdir()}
    rejected={}
    with m.RecoveryStore(root) as s:
        for name,want,args in negatives():
            status,output=interface(*args)
            if not status:
                with s.candidate_trial(P,output):
                    raise AssertionError("unexpected acceptance")
            assert status==want and output==P and s.journal() is None
            assert {f.name:file_stamp(f) for f in root.iterdir()}==prior
            rejected[name]=status
        assert interface((4096,P),1656,(8192,P[480:]),1176,(8192,P[480:]),1176)==(0,P)
        try:
            with m.RecoveryStore(root):
                raise AssertionError("overlapping lock acquired")
        except m.LockBusy:
            results["other_writer"]="busy"
    results["refused_before_preparation"]=rejected
    results["readonly_input_alias"]="accepted"
    class TrialStop(Exception):
        pass
    for phase in ("prepared","published"):
        root=clone(START,"exception-"+phase)
        def on_replace():
            if phase=="prepared":
                assert s.journal()["phase"]=="prepared" and s.active()==C
                raise TrialStop(phase)
        with m.RecoveryStore(root) as s:
            try:
                with s.candidate_trial(P,transition(P,C),after_active_replace=on_replace):
                    assert phase=="published" and s.journal()["phase"]=="published" and s.active()==C
                    raise TrialStop(phase)
            except TrialStop as e:
                assert e.args==(phase,)
            else:
                raise AssertionError("missing controlled exception")
            assert s.active()==P and s.recoveries[-1]["previous_phase"]==phase
            assert s.recoveries[-1]["backend"]=="host_snapshot"
        assert observe(root)[0]==END and not observe(root)[-1]
        results["exception_"+phase]="host_snapshot"
    root=clone(("prepared","C",2),"owned")
    with m.RecoveryStore(root) as s:
        old=s.journal()["transaction_id"]
        prior={f.name:file_stamp(f) for f in root.iterdir()}
        try:
            with s.candidate_trial(P,C):
                raise AssertionError("pending owner replaced")
        except m.PendingTransaction:
            pass
        try:
            s.recover(provided_parent=C)
        except m.SnapshotInvalid:
            pass
        else:
            raise AssertionError("wrong restore accepted")
        assert prior=={f.name:file_stamp(f) for f in root.iterdir()}
        assert s.active()==C and s.journal()["transaction_id"]==old
        s.recover()
        assert s.active()==P
        keep=[file_stamp(root/n) for n in NAMES.values()]
        with s.candidate_trial(P,transition(P,C)):
            assert s.journal()["transaction_id"]!=old
            assert s.active()==C
        assert s.active()==P and s.journal()["phase"]=="rolled_back"
        assert keep==[file_stamp(root/n) for n in NAMES.values()]
        events=[json.loads(line) for line in s.read(EVENTS).splitlines()]
        assert events[0]["transaction_id"]==events[1]["transaction_id"]==old
        assert [e["event"] for e in events]==["prepared","parent_restored","prepared","published","parent_restored"]
        assert all(e["transaction_id"]==s.journal()["transaction_id"] for e in events[2:])
    results.update(old_pending_trial_preserved=True,wrong_inverse_refused=True,
                   fresh_owner_reused_snapshots=True)
    return results


def main(args):
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    os.umask(0o077)
    m,source=pin_public(args.runtime,args.proof)
    good,restarts=closure()
    with TemporaryDirectory(dir=HERE) as td:
        work=Path(td)
        first=work/"initial"
        first.mkdir(mode=0o700)
        with m.RecoveryStore(first) as s:
            s.initialize(P)
        templates={START:first}
        normal=work/"normal"
        shutil.copytree(first,normal)
        run_path(m,normal,NORMAL,True)
        final,owner,method,events,temp=observe(normal)
        assert final==END and not temp and method=="already_parent" and owner is not None
        normal_trace=all_stops(m,work,templates,START,True)
        assert set(templates)==good
        retry_trace={}
        for start in sorted(good):
            full=work/("uninterrupted-"+str(len(retry_trace)))
            shutil.copytree(templates[start],full)
            run_path(m,full,recovery_actions(start),False)
            assert observe(full)[0]==restarts[start][-1]
            retry_trace[key(start)]=all_stops(m,work,templates,start,False)
        extra=controls(m,work,templates)
        same_directory=chain(m,work,templates)
    retries=[point for trace in retry_trace.values() for point in trace]
    cuts=normal_trace+retries
    return dict(schema="hia.wsp147.recovery-host-synthetic.v1",upstream=source,
                scripts={name:sha((HERE/name).read_bytes()) for name in SCRIPTS},
                local=dict(parent=identity(P),candidate=identity(C),changed_words=87,changed_bytes=606,
                           normal_events=events,normal_order=NORMAL,controlled=extra,
                           trace_fields=["action","after","state","temp","first_recovery"],
                           primary_interruptions=normal_trace,interrupted_restarts=retry_trace,
                           same_directory_chain=same_directory,complete_recovery_identity=identity(P),
                           counts=dict(primary=len(normal_trace),retry=len(retries),total=len(cuts),
                                       second_recovery_checks=len(cuts),
                                       before_restart=Counter(t[2] for t in cuts),
                                       temporary=Counter(t[3] for t in cuts),
                                       restored_by=Counter(t[4] for t in cuts))),
                abstract=dict(universe=30,reachable=len(good),max_progress_rank=max(map(rank,good)),
                              retry_paths={key(k):list(map(key,v)) for k,v in restarts.items()}),
                limits=dict(native_target_loaded=False,native_target_executed=False,real_quality_gate=False,
                            production_adoption=False,power_failure=False,private_data=False,
                            upstream_model_replayed=False))


if __name__=="__main__":
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit("use python3 -I -S -B")
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--runtime",type=Path,required=True)
    a.add_argument("--proof",type=Path,default=HERE.parent/"wsp147-proof")
    print(json.dumps(main(a.parse_args()),sort_keys=True,indent=2))
