"""Local-only AAPCS64 Core and fold verification for the sealed Linux test profile."""
from __future__ import annotations

from base64 import b64encode
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
LEAF = (HERE.parent/"hia_a64_leaf").resolve()
sys.path.insert(0,str(LEAF))
from qualify_leaf import BINS, LOCKS, SEEDS, TOOLS, checked, core_for, invoke, pin, proof, src
BRIDGE = src.ROOT/"examples/hia_assembler/agent_bridge"
sys.path.insert(0,str(BRIDGE))
from backend import AUTHORITY, MAX_SOURCE, Rejected, admit, check

OBSERVATION = "c0c66b35ecdf50a5cfa994f6ce89223bcad8124154b47072c78eb2ba9eb2a0fe"
TARGET = "aarch64-unknown-linux-gnu"
PROFILE = "hepta.hia.local-assembler.aapcs64.mcp.v1"
SCOPE = dict(AUTHORITY,device_accessed=False,installation_authorized=False,network_service=False)


def examples(plan="a+b", compact=True):
    source = src.asm.render_assembly(core_for(plan)).encode()
    if compact:
        source = src.compact(source)
    count = (len(plan)+1)//2
    return dict(target=TARGET,source=source.decode(),source_sha256=pin(source),plan=plan,
                max_text_bytes=4*(count+1))


def evidence():
    report = json.loads(checked(LEAF/"observation.json",OBSERVATION))
    check(report["status"]=="PASS" and report["images"]==124 and report["generated"]==BINS
          and report["sources"]==LOCKS and report["seeds"]==SEEDS and report["tools"]==TOOLS
          and report["z3"]==proof.z.get_version_string(),"unbound_evidence")
    for name,digest in report["scripts"].items():
        checked(LEAF/name,digest)
    rows = {r["core"]:r for r in report["rows"]}
    check(len(rows)==62,"core_inventory")
    return rows,report["caller_query"]


class ARMBackend:
    """The operator selects the two pinned programs once, never from a request."""

    def __init__(self, assembler, emulator):
        self.rows,self.caller = evidence()
        self.qemu = emulator.resolve(strict=True)
        checked(self.qemu,TOOLS["qemu"])
        self.assembler = checked(assembler,SEEDS["status"])
        self.tools = {}
        with TemporaryDirectory(prefix="hia-a64-tools-") as work:
            for name in ("object","link"):
                source = checked(LEAF/(name+".hepta"),LOCKS[name+".hepta"])
                product = invoke(self.assembler,self.qemu,source,Path(work))
                check(pin(product)==BINS[name+".arm"],"tool_pin")
                self.tools[name] = product
            check(not list(Path(work).iterdir()),"unexpected_tool_files")
        checked(self.qemu,TOOLS["qemu"])
        self.identities = dict(assembler_sha256=SEEDS["status"],linker_sha256=BINS["link.arm"],
            emitter_sha256=BINS["object.arm"],evidence_sha256=OBSERVATION,emulator_sha256=TOOLS["qemu"])

    def guide(self):
        demo = examples()
        return dict(status="available",target=TARGET,abi="AAPCS64",syntax=["hia-asm.v1","hia-asm.v2"],
                    scope="Only the two canonical spellings of each of 62 approved pure v8 combine functions.",
                    template_rule="Use the exact examples by arity. Change only int.add.wrap and int.sub.wrap. "
                                  "Hash the full UTF-8 source including the final LF.",
                    plan_rule="Use a to f in order, once each. Example a+b-c means (a+b)-c modulo 256.",
                    metric="linked_combine_bytes",container="HIA ET_REL",max_source_bytes=MAX_SOURCE,
                    final_layout="Fixed Linux AArch64 ET_EXEC with test entry. Any relink needs new verification.",
                    limits="Only verified objects are returned. No speed, deployment or device claims.",
                    example_build={k:demo[k] for k in ("target","source","source_sha256")},
                    example_fold=demo,templates=[examples(x) for x in ("a+b","a+b-c","a+b-c+d",
                                                                 "a+b-c+d-e","a+b-c+d-e+f")],
                    **self.identities)

    def verify(self, work, raw, row, mode, packet=None):
        tool = self.assembler if mode=="ordinary" else self.tools["object"]
        obj = invoke(tool,self.qemu,raw if mode=="ordinary" else packet,work)
        check(696<=len(obj)<=1024,"unexpected_object_size")
        image = invoke(self.tools["link"],self.qemu,obj,work)
        check(len(image)==66160,"unexpected_image_size")
        if mode=="fold" and packet!=(row["plan"]+":combine").encode():
            # A well-formed alternate plan must generate a counterexample
            # against this Core. It never receives a positive decision.
            bound = proof.scalar.bind_arm64_scalar_object(obj,"combine",proof.scalar.OBJECT_TARGET)
            proof.envelope(image,len(bound.text))
            _,_,text = proof.scalar.linked_symbol(image,"combine")
            check(bound.text==text,"unbound_fold")
            bad = proof.prove(raw,text,mode)["queries"][0]
            check(bad["result"]=="sat","unproved_fold",verdict="unknown")
            raise Rejected("unproved_fold",verdict="refuted",counterexample=bad["counterexample"],
                           query_sha256=bad["smt2_sha256"])
        result = proof.linked(raw,obj,image,mode)
        trial = row[mode]
        check(result=={k:v for k,v in trial.items() if k!="calls"} and proof.caller_proof(image)==self.caller,
              "different_qualified_product")
        subject = dict(entry_symbol="combine",core_sha256=row["core"],object_sha256=pin(obj),
                       final_image_sha256=pin(image),text_sha256=result["text_sha256"])
        return dict(subject=subject,text_bytes=result["instructions"]*4,
                    stack_bytes=result["stack_bytes"],object_bytes=len(obj),elf_bytes=len(image),
                    queries=result["queries"],caller_query=self.caller,
                    prior_qemu_calls=trial["calls"],source_sha256=pin(raw),**self.identities),obj

    def dispatch(self, name, args):
        if name=="hia_asm_guide":
            check(not args,"unexpected_fields")
            return self.guide()
        check(name in ("hia_asm_build","hia_asm_fold"),"unknown_tool")
        fold = name=="hia_asm_fold"
        fields = {"target","source","source_sha256"}|({"plan","max_text_bytes"} if fold else set())
        check(set(args)==fields,"unexpected_fields")
        check(args.get("target")==TARGET,"target")
        check(type(args["source"]) is str and pin(args["source"].encode())==args["source_sha256"],
              "stale_source")
        raw,core,_ = admit(args["source"],"source")
        row = self.rows.get(core.sha256)
        check(row is not None,"unsupported_core")
        canonical = src.asm.render_assembly(core).encode()
        check(pin(canonical)==row["source"]["sha256"] and raw in (canonical,src.compact(canonical)),
              "unapproved_spelling")
        if fold:
            plan,limit = args["plan"],args["max_text_bytes"]
            check(type(limit) is int and 1<=limit<=65536,"budget")
            count = len(core.as_dict()["functions"][0]["params"])
            check(type(plan) is str and len(plan)==2*count-1 and plan[::2]=="abcdef"[:count]
                  and set(plan[1::2])<={"+","-"},"fold_arguments")
            packet = (plan+":combine").encode("ascii")
        checked(self.qemu,TOOLS["qemu"])
        with TemporaryDirectory(prefix="hia-a64-request-") as folder:
            work = Path(folder)
            ordinary,original = self.verify(work,raw,row,"ordinary")
            if fold:
                candidate,obj = self.verify(work,raw,row,"fold",packet)
            check(not list(work.iterdir()),"unexpected_request_files")
        checked(self.qemu,TOOLS["qemu"])
        identity = dict(status="verified",target=TARGET,abi="AAPCS64",container="HIA ET_REL",**self.identities)
        if not fold:
            ordinary["object_base64"] = b64encode(original).decode("ascii")
            return dict(identity,artifact=ordinary)
        delta = candidate["text_bytes"]-ordinary["text_bytes"]
        decision = ("candidate" if delta<0 and candidate["text_bytes"]<=limit else
                    "retain" if ordinary["text_bytes"]<=limit else "neither_fits")
        if decision=="candidate":
            candidate["object_base64"] = b64encode(obj).decode("ascii")
        return dict(identity,decision=decision,plan=plan,plan_sha256=pin(plan.encode()),
                    packet_sha256=pin(packet),original=ordinary,candidate=candidate,
                    metric="linked_combine_bytes",max_text_bytes=limit,text_byte_delta=delta)
