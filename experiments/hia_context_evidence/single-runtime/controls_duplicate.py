"""Pure local control cases. Builds synthetic events with no socket, worker or native execution."""
from pathlib import Path
from types import SimpleNamespace
import argparse
import copy
import hashlib
import json
import tempfile

HERE=Path(__file__).resolve().parent
BASE_CONTROLS="b7c4f41b700ec992e4a00370e53e4072604ecc06f54ea682a1c72210bae3964d"


def local(path,digest=None):
    data=path.read_bytes()
    if digest is not None and hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError("frozen source changed")
    scope={"__name__":"_fixture","__file__":str(path)}
    exec(compile(data,"<fixture>","exec"),scope)
    return SimpleNamespace(**{k:v for k,v in scope.items() if not k.startswith("_")})


def run(base):
    counter=local(HERE/"duplicate_count.py")
    r=counter.readback(base/"count.py")
    c=local(base/"controls.py",BASE_CONTROLS)
    d=local(HERE/"duplicate.py",counter.DRIVER)
    controls=[]
    positive=[]
    decline=[]
    for mixed in (True,False):
        with tempfile.TemporaryDirectory(dir=HERE) as scratch:
            trial=Path(scratch)
            c.build(trial,False,width=1,abrupt=True)
            obs=trial/"observation"
            summary=trial/"summary.json"
            p0=obs/"protocol-0.json"
            p1=obs/"protocol-1.json"
            journal=obs/"journal.jsonl"
            state=r.read(summary)
            zero,one=r.read(p0),r.read(p1)
            req=zero[2]["request"]
            args=req["params"]["arguments"]
            ref=args["artifact"]
            data=zero[0]["response"]["result"]["structuredContent"]["result"]["content"].encode()
            pending=zero.pop()["response"]["result"]["structuredContent"]
            final=one.pop(1)["response"]["result"]["structuredContent"]
            session=SimpleNamespace(catalog_sha256=args["catalog_sha256"])
            validator=[SimpleNamespace(validate=lambda *_:None)]*2
            events=[]
            def event(e):
                events.append(copy.deepcopy(e))

            class Fixture:
                def __init__(self,idx):
                    self.counter=idx
                    self.frames={}
                    self.protocol_records=[]
                    self.order=[11,23,7,9,8,10,*range(12,23)]
                    self.scenario="regular"
                def _write_message(self,frame,deadline):
                    assert frame["id"] not in self.frames and frame["params"]==req["params"]
                    self.frames[frame["id"]]=frame
                def _read_message(self,deadline):
                    i=self.order.pop(0)
                    if i==11:
                        assert len(self.frames)==16
                    val=final if mixed and i!=11 else pending
                    if self.scenario=="all_completed":
                        val=final
                    if self.scenario=="unknown":
                        val={"status":"unknown"}
                    if self.scenario=="changed_handle" and i==23:
                        val=copy.deepcopy(pending)
                        val["operation"]["job_id"]="2-a-f"
                    return c.result(self.frames[i],val)["response"]
                def rpc(self,method,params,deadline):
                    assert method=="tools/call" and params==req["params"]
                    self.counter+=1
                    val=pending if not mixed and self.counter==4 else final
                    packet=c.result({**req,"id":self.counter},val)
                    self.protocol_records.append(packet)
                    return packet["response"]["result"]
                @staticmethod
                def _domain_result(result):
                    return result["structuredContent"]
                @staticmethod
                def _pending_operation_identity(v):
                    job,key=r.identity(v)
                    return r.CONTRACT,"loopback",job,key

            t=Fixture(6)
            held,counts=d.burst(t,ref,data,session,16,61,event,validator)
            zero+=t.protocol_records
            t=Fixture(3)
            recovered=d.observe(t,held,data,ref,event,validator,trial)
            one[1:1]=t.protocol_records
            state["phases"][0]["bursts"]=[counts]
            state["phases"][1]["bursts"]=[recovered]
            c.store(summary,state)
            c.store(p0,zero)
            c.store(p1,one)
            def save_events(items):
                c.store(journal,b"".join(r.canon(e)+b"\n" for e in items))
            save_events(events)
            good=counter.run(trial,r)
            assert good["outcome"]=="CONSISTENT",good
            assert good["total_identical_calls"]==(19 if mixed else 20),good
            assert good["observed_terminal_before_restart"]==mixed
            assert good["matching_owner_inputs"]==1
            positive.append("mixed_completion" if mixed else "all_initial_accepted")
            if not mixed:
                continue

            def negative(path,alter,reason):
                raw=path.read_bytes()
                obj=r.parse(raw) if path!=journal else copy.deepcopy(events)
                alter(obj)
                if path==journal:
                    save_events(obj)
                else:
                    c.store(path,obj)
                bad=counter.run(trial,r)
                c.store(path,raw)
                assert bad["outcome"]=="INSUFFICIENT" and bad["reason"]==reason,(bad,reason)
                controls.append(reason)
            negative(journal,lambda e:e[0]["request"]["params"]["arguments"].update(max_bytes=575),
                     "identical_intents")
            negative(journal,lambda e:e[16].update(width=14),"write_boundary")
            negative(journal,lambda e:e[18].update(event="early"),"admission_boundary")
            negative(journal,lambda e:e[-1].update(stage="resume"),"resume_binding")
            negative(p0,lambda z:z.pop(2),"first_phase")
            negative(p0,lambda z:z[-1]["request"]["params"]["arguments"].update(max_bytes=1024),"first_params")
            negative(p1,lambda o:o.pop(1),"second_phase")
            negative(p1,lambda o:o[2]["request"]["params"]["arguments"].update(max_bytes=5730),"resumed_params")
            negative(summary,lambda v:v["phases"][0].update(exit=0),"exit_pair")
            negative(summary,lambda v:v.update(status="HOLD"),"trial_incomplete")
            negative(trial/"owner-state/jobs/1-a-1/exit.witness.json",
                     lambda w:w.update(exit_sha256="0"*64),"terminal_witness")
            negative(trial/"controller-state/jobs/1-a-0.json",
                     lambda w:w.update(idempotency_key="0"*64),"controller")
            extra=trial/"owner-state/jobs/1-a-f"
            extra.mkdir()
            assert counter.run(trial,r)["reason"]=="owner_inventory"
            extra.rmdir()
            controls.append("extra_owner")
            def change_both(index,label):
                new=copy.deepcopy(events)
                packet=copy.deepcopy(zero if index==17 else one)
                value=new[index]["reply"]
                if index==17:
                    value["operation"]["job_id"]="2-a-0"
                    packet[2]=c.result(packet[2]["request"],value)
                    path=p0
                else:
                    value["request_id"]="different-terminal"
                    packet[2]=c.result(packet[2]["request"],value)
                    path=p1
                save_events(new)
                original=path.read_bytes()
                c.store(path,packet)
                bad=counter.run(trial,r)
                save_events(events)
                c.store(path,original)
                assert bad["reason"]==label,bad
                controls.append(label)
            change_both(17,"owner_inventory")
            change_both(-1,"changed_terminal")
            assert counter.run(trial,r)==good
            for scenario in ("all_completed","unknown","changed_handle"):
                tr=Fixture(6)
                tr.scenario=scenario
                if scenario=="all_completed":
                    tr.order.remove(23)
                try:
                    d.burst(tr,ref,data,session,16,61,event,validator)
                except (ValueError,AssertionError):
                    decline.append(scenario)
                else:
                    raise AssertionError("driver admitted "+scenario)
    return dict(synthetic_only=True,private_trials_run=0,positive=positive,
                driver_refusals=decline,readback_refusals=controls)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path,help="Directory with frozen count.py and controls.py")
    print(json.dumps(run(parser.parse_args().base),sort_keys=True,indent=2))
