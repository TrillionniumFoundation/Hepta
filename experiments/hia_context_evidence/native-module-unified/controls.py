"""Mutation controls on in-memory copies only. Never enter Hepta, the VM, or a child."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import cli,pretty,need,HERE
import check


def run(args):
    need(pretty(check.run(args))==(HERE/"checked.json").read_bytes(),"intact baseline")
    prior=check.read
    def unset(row,k):
        row[k]="0"*64
    def at(doc,name):
        result,=[r for r in doc["records"] if r["name"]==name]
        return result
    rejects={}
    for test,source,mutate,reason in [
        ("missing_approval","vm",lambda d:at(d,"launch")["events"].remove("admit_f0"),"VM observation launch"),
        ("publication_on_refusal","vm",lambda d:at(d,"invalid_provider")["events"].append("make_frames"),
             "VM observation invalid_provider"),
        ("wrong_validated_body","vm",lambda d:at(d,"body_31").update(input_core_sha256=at(d,"launch")["input_core_sha256"]),
             "independent Core body_31"),
        ("wrong_abi_layer","vm",lambda d:at(d,"declared_two_actual_one").update(refusal="E_HIA_CALL"),
             "independent Core declared_two_actual_one"),
        ("temporary_leak","vm",lambda d:at(d,"launch")["resources"].update(live_bytes=1),"balance launch"),
        ("unbound_child","native",lambda d:unset(at(d,"alias"),"stdout_sha256"),"private process alias"),
        ("missing_termination","upper",lambda d:at(d,"signature_mismatch").update(termination_confirmed=False),
             "corpus coverage"),
        ("projection_overclaim","partition",lambda d:d.update(production_verified_program_issued=True),"partition"),
        ("unbounded_claim","proof",lambda d:d.update(normal_returns_only=False),"gate query report"),
        ("fragment_overclaim","portable",lambda d:d.update(individually_authorized=True),"assembly limits"),
    ]:
        def edited(name,pin=None):
            doc=prior(name,pin)
            if name==source:
                mutate(doc)
            return doc
        check.read=edited
        try:
            check.run(args)
        except ValueError as exc:
            need(str(exc)==reason,"unexpected refusal "+test)
            rejects[test]=reason
        else:
            raise ValueError("missed control "+test)
        finally:
            check.read=prior
    return rejects


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run(cli(False).parse_args())))
