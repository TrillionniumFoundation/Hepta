#!/usr/bin/env python3
"""Policy demo using issued discovery resources, never an execution or slot operation."""
import argparse
from copy import deepcopy
import gzip
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wire_client import Worker, wire, digest, require
from discover import discover


def text_size(elf):
    require(elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",elf,18)[0]==62, "expected x86-64 ELF")
    shoff = struct.unpack_from("<Q", elf,40)[0]
    size,count,ref = struct.unpack_from("<HHH", elf,58)
    require(size==64 and ref<count and shoff+count*64<=len(elf), "invalid ELF section table")
    def section(index):
        name,kind,flags,_,off,length = struct.unpack_from("<IIQQQQ",elf,shoff+index*size)
        return name,kind,flags,off,length
    _,_,_,start,n = section(ref)
    names = elf[start:start+n]
    found = []
    for i in range(count):
        name,kind,flags,off,length = section(i)
        if names[name:].startswith(b".text\0"):
            require(kind==1 and flags & 4 and off+length<=len(elf), "invalid .text")
            found.append(length)
    require(len(found)==1, "expected one executable .text section")
    return found[0]


def wrapping(fn, constants):
    """Synthetic input task. Keep the issued interface and its one-block shape."""
    out = deepcopy(fn)
    block, = out["blocks"]
    param, = block["params"]
    previous = param["name"]
    for i,k in enumerate(constants):
        delta, result = "delta"+str(i), "acc"+str(i)
        block["ops"].extend([
            dict(op="const",args=[],out=[dict(name=delta,type=param["type"])],attrs=dict(value=k)),
            dict(op="int.add.wrap",args=[previous,delta],out=[dict(name=result,type=param["type"])],attrs={})])
        previous = result
    block["term"]["values"] = [previous]
    return out


def choose(inspected, original, metric):
    """Only cancel two exactly recognized opposite additions on a pure u8 value."""
    require(metric=="artifact_bytes" and not inspected["effects"], "no applicable optimization")
    ops = inspected["blocks"][0]["ops"]
    require(len(ops)==4, "outside the four-operation policy")
    deltas = [ops[i]["attrs"]["value"] for i in (0,2)]
    require(all(type(k) is int and 0<=k<=255 for k in deltas) and sum(deltas)%256==0,
            "increments do not cancel")
    require(inspected==wrapping(original,deltas), "unrecognized data flow")
    return deepcopy(original)


def plan_from_capability(client, core, fn):
    backend = client.manifest["selected_capabilities"]["backend"]
    supported = backend["machine_plan_schemas"]
    require(backend["machine_plan_target"]=="x86_64-unknown-linux-gnu" and "shared" in backend["output_kinds"],
            "missing x86-64 delivery")
    choices = client.resources["plan_schema"]["oneOf"]
    props, = [s["properties"] for s in choices if s["properties"]["schema"]["const"] in supported
              and s["properties"]["schema"]["const"].endswith("machine-plan.v5")]
    schema = props["schema"]["const"]
    guide = client.resources["machine_plan_guide"]
    require("r8" in guide and "v5" in guide and fn["blocks"][0]["ops"]==[], "no known leaf register policy")
    available = props["value_registers"]["additionalProperties"]["additionalProperties"]["enum"]
    reg = next(v for v in ("r8","r9") if v in available)
    insn = dict(move_immediate="mov32_if_exact",alu_immediate="imm8_if_exact",scalar_select="cmov_scalar")
    for k,v in insn.items():
        require(v in props["instruction_selection"]["properties"][k]["enum"],"unsupported encoding")
    scratch = {k:k for k in props["scratch_registers"]["required"]}
    return dict(schema=schema, core_sha256=core["sha256"], function_order=[fn["name"]],
                block_order={}, scratch_registers=scratch, instruction_selection=insn,
                function_alignment=min(props["function_alignment"]["enum"]),
                value_registers={fn["name"]:{fn["params"][0]["name"]:reg}})


def run(client, external):
    sample = client.resources["examples"]
    templates = client.resources["verification_examples"]
    require(templates["example_references_issued"] is False and templates["execution_authority_granted"] is False,
            "untrusted template authority")
    requests = templates["examples"]
    schemas = client.resources["opcodes"]
    original = sample["core"]
    fn, = original["functions"]
    require(schemas["core_schema"]==original["schema"] and fn["returns"]==["u8"]
            and len(fn["params"])==1 and fn["params"][0]["type"]=="u8"
            and not fn["effects"] and fn==wrapping(fn,[]), "requires a discovered pure identity")
    require({"const","int.add.wrap"} <= {r["name"] for r in schemas["instructions"]}, "unavailable opcodes")
    require("hia-asm.v1" in client.resources["assembly_grammar"] and
            "int.add.wrap" in client.resources["assembly_grammar"] and "verify_program" in client.resources["core_language"], "review grammar and operations")
    workload,objective = sample["workload"],sample["objective"]
    k = workload["cases"][0]["arguments"][0]
    require(0<k<256 and objective["metric"]=="artifact_bytes", "inapplicable example")
    baseline = dict(original,functions=[wrapping(fn,[k,256-k])])
    seq = 0
    context = None
    p = client.profiles
    cat = client.pins["catalog_sha256"]

    def dispatch(tool,status="completed",**kw):
        nonlocal seq
        seq += 1
        required = client.schemas[tool]["inputSchema"]["required"]
        args = dict(kw,catalog_sha256=cat)
        if "request_key" in required:
            args["request_key"] = f"discovered-static/{seq}/{tool}"
        if "context" in required:
            args["context"] = context
        return client.call(tool,args,status)

    def artifact(value):
        text = value if isinstance(value,str) else wire(value).decode()
        return dispatch("hia_artifact",artifact_profile=p["artifact"],source=dict(kind="utf8",text=text))["artifact"]

    def read(ref):
        return json.loads(client.read(ref))

    def verify(candidate,subject,claims,base=None,status="completed"):
        result = dispatch("hia_verify",status,candidate=candidate,base_program=base,
                          validation_profile=p["validation"],subject=subject,claims=claims)
        if status=="completed":
            require(result["candidate"]==candidate and result["subject"]==subject
                    and result["adopted"] is False and [row["claim"] for row in result["checks"]]==claims,
                    "unbound verification")
        return result

    def proved(result):
        require(all(c["status"]=="proved" for c in result["checks"]),
                "verification incomplete "+str([(x["claim"],x["status"]) for x in result["checks"]]))
        return result["verification_receipt"]

    def freeze(base):
        result = dispatch("hia_context",compiler_profile=p["compiler"],target_profile=p["target"],
                          baseline_program=base,workload=work,objective=goal,budget=budget)
        require(result["context_is_execution_authority"] is False,"unexpected execution authority")
        return result["context"]

    work,goal,cost = map(artifact,(workload,objective,sample["cost_policy"]))
    budget = dict(max_candidates=8,max_model_tokens=0,max_total_wall_ms=1800000,
                  max_native_wall_ms=10000,max_memory_bytes="536870912",cost_policy=cost)
    context = freeze(None)
    base = dispatch("hia_candidate",change=dict(kind="import",format="core-json",source=artifact(baseline)))["candidate"]
    bootstrap = context
    context = freeze(base)
    require(context != bootstrap,"context did not change")
    base_check = verify(base,dict(kind="core"),["core_admission"])
    base_receipt = proved(base_check)
    inspected = dispatch("hia_inspect",program=base,view="function",selector=dict(function=fn["name"]))
    require(inspected["program"]==base,"wrong inspection")
    selected = choose(read(inspected["view_artifact"]),fn,objective["metric"])
    def patch(definition):
        return dict(schema="hepta.hia.patch.v1",expected_sha256=base["sha256"],edits=[
            dict(action="replace_function",function=fn["name"],definition=definition)])
    def revise(document):
        ref = artifact(document)
        args = dict(kind="patch",base_program=base,patch_schema=document["schema"],patch=ref)
        result = dispatch("hia_candidate",change=args)
        require(result["base_program"]==base and result["core_admitted"] and
                not result["behavior_equivalence_proved"] and not result["adopted"],"admission scope")
        return result["candidate"], args
    document = patch(selected)
    candidate,change = revise(document)
    require(candidate!=base and read(candidate)==original,"revision must recover the issued Core example")
    spec = requests["core_equivalence"]["arguments"]
    require(spec["validation_profile"]==p["validation"] and spec["catalog_sha256"]==cat,
            "equivalence template differs")
    good = verify(candidate,spec["subject"],spec["claims"],base)
    receipt = proved(good)
    coverage = read(good["checks"][1]["evidence_artifact"])
    require(coverage["complete"] and coverage["checked"]==coverage["required"]==256, "incomplete u8 proof")
    wrong, _ = revise(patch(wrapping(fn,[1])))
    rejected = verify(wrong,spec["subject"],spec["claims"],base)
    require([c["status"] for c in rejected["checks"]]==["proved","refuted"], "wrong behavior escaped policy")
    counter = read(rejected["checks"][1]["evidence_artifact"])
    require(counter["before"]["values"] != counter["after"]["values"], "no distinguishing witness")
    # Refusal belongs to the client policy for the refuted program. The
    # Worker independently refuses a stale patch and an inadmissible plan.
    stale = dispatch("hia_candidate","rejected",change=dict(change,base_program=candidate))
    plan = plan_from_capability(client,candidate,selected)
    def check_plan(value, status="completed"):
        ref = artifact(value)
        subject = dict(kind="agent_machine_plan",backend_profile=p["backend"],plan_profile=p["plan"],plan=ref)
        return ref, verify(candidate,subject,["lowering_refinement"],status=status)
    _,external_error = check_plan(external,"rejected")
    require(external_error["code"]=="E_HIA_SCHEMA" and stale["code"]=="E_HIA_REJECTED",
            "unexpected refusal reasons")
    plan_ref,plan_check = check_plan(plan)
    policy_receipt = proved(plan_check)
    plan_evidence = read(plan_check["checks"][0]["evidence_artifact"])
    require(plan_evidence["implicit_optimizer_used"] is False and plan_evidence["plan"]==plan,
            "unexpected plan choice")
    native_spec = requests["emitted_native"]["arguments"]
    require(native_spec["subject"]["backend_profile"]==p["backend"] and
            native_spec["validation_profile"]==p["validation"],"native template differs")
    canonical = dict(kind="canonical",lowering_profile=p["lowering"])
    planned = dict(kind="agent_plan",plan_profile=p["plan"],plan=plan_ref,verification_receipt=policy_receipt)
    alternative = deepcopy(plan)
    alternative["value_registers"][selected["name"]][selected["params"][0]["name"]] = "r9"
    require(alternative!=plan,"alternative plan must differ")
    mismatch = dispatch("hia_emit","rejected",candidate=candidate,backend_profile=p["backend"],
                        output_kind="shared",codegen=dict(planned,plan=artifact(alternative)),verification_receipts=[receipt])
    require(mismatch["code"]=="E_HIA_PLAN_RECEIPT", "mismatched plan was not rejected by the receipt check")
    def emit(program,codegen,proof):
        built = dispatch("hia_emit", candidate=program,backend_profile=p["backend"],output_kind="shared",
                         codegen=codegen,verification_receipts=[proof])
        require(built["codegen_backend"]=="hia-direct" and built["linker_used"] and all(built[k] is False for k in
                ("adopted","native_execution_observed","llvm_codegen_used","external_assembler_used")),
                "delivery boundary")
        subject = dict(native_spec["subject"],native_artifact=built["native_artifact"],
                       build_receipt=built["build_receipt"])
        native = verify(program,subject,native_spec["claims"])
        proved(native)
        evidence = read(native["checks"][1]["evidence_artifact"])
        binding = evidence["artifact_binding"]
        require(binding["candidate_core_sha256"]==program["sha256"]
                and binding["build_receipt"]==built["build_receipt"]
                and binding["native_artifact"]==built["native_artifact"]
                and binding["final_image_sha256"]==built["native_artifact"]["sha256"]
                and binding["object_sha256"]==binding["object_artifact"]["sha256"]
                and binding["output_kind"]=="shared", "native proof subject differs")
        image = client.read(built["native_artifact"])
        return dict(core_sha256=program["sha256"],elf_sha256=built["native_artifact"]["sha256"],
                    elf_bytes=len(image),text_bytes=text_size(image),
                    claims={c["claim"]:c["status"] for c in native["checks"]},
                    method=evidence["method"],solver=evidence["solver"],
                    queries=len(evidence["queries"]),domain=native["checks"][1]["domain"])
    builds = dict(baseline=emit(base,canonical,base_receipt),
                  folded=emit(candidate,canonical,receipt), planned=emit(candidate,planned,receipt))
    return dict(schema="hia.discovery.static-demo.v1",transport="official one-request Python Worker",
        mcp=False,target_executed=False,adopted=False,autonomous_learning_proved=False,
        net_benefit_proved=False,installation=client.pins,tools=sorted(client.schemas),example=sample,
        original_task=baseline,patch=document,plan=plan,bootstrap=bootstrap,context=context,
        behavior={k:coverage[k] for k in ["method","checked","required","complete"]},
        negative_controls=dict(wrong_core=wrong["sha256"],counterexample=counter["counterexample"],
                before=counter["before"],after=counter["after"],changed_base=stale["code"],
                external_plan_schema=external["schema"],external_refusal=external_error["code"],
                mismatched_plan=mismatch["code"]),
        builds=builds)


def read_objects(client,summary):
    # Extract the object references exclusively from previously authenticated
    # Worker evidence. No access to SQLite, private files or a live mapping.
    refs = {}
    plans = []
    parts = bytearray()
    for call in client.calls:
        if call["request"]["tool"]!="hia_read":
            continue
        page = call["report"]["response"]["result"]
        from base64 import b64decode
        parts.extend(page["content"].encode() if page["encoding"]=="utf8"
                     else b64decode(page["content"],validate=True))
        if page["next_cursor"] is not None:
            continue
        try:
            data = json.loads(parts)
        except (ValueError,UnicodeError):
            data = None
        parts.clear()
        if isinstance(data,dict) and data.get("method")=="checked_explicit_machine_choices":
            plans.append(data)
        if isinstance(data,dict) and isinstance(data.get("artifact_binding"),dict):
            binding=data["artifact_binding"]
            refs[binding["final_image_sha256"]] = binding["object_artifact"]
    require(len(refs)==3,"need three independent supplied-ELF bindings")
    for row in summary["builds"].values():
        ref=refs[row["elf_sha256"]]
        obj=client.read(ref)
        require(obj[16:18]==b"\x01\x00" and text_size(obj)==row["text_bytes"],"unexpected object format")
        row.update(object_sha256=ref["sha256"],object_bytes=len(obj))
    plan, = plans
    builds = summary["builds"]
    require(plan["core_sha256"]==builds["folded"]["core_sha256"]==builds["planned"]["core_sha256"]
            and plan["canonical_object_sha256"]==builds["folded"]["object_sha256"]
            and plan["planned_object_sha256"]==builds["planned"]["object_sha256"]
            and plan["plan"]==summary["plan"], "plan evidence does not identify delivered objects")
    base=builds["baseline"]
    summary["decision"] = dict(metric=summary["example"]["objective"]["metric"],
           original_elf_bytes=base["elf_bytes"],best_elf_bytes=min(b["elf_bytes"] for b in summary["builds"].values()),
           policy="keep baseline on a tie, review a strict improvement without automatic deployment")
    summary["decision"]["result"] = ("keep" if summary["decision"]["best_elf_bytes"]==base["elf_bytes"]
                                      else "review_required")


def save(client,summary,directory):
    read_objects(client,summary)
    from jsonschema import Draft202012Validator
    for item in client.calls:
        tool = client.schemas[item["request"]["tool"]]
        Draft202012Validator(tool["inputSchema"]).validate(item["request"]["arguments"])
        Draft202012Validator(tool["outputSchema"]).validate(item["report"]["response"])
    summary["calls"] = len(client.calls)
    directory.mkdir(mode=0o700)
    (directory/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    (directory/"transcript.json.gz").write_bytes(gzip.compress(wire(client.calls),mtime=0))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("hepta","runtime","external","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    with TemporaryDirectory(dir=HERE) as scratch:
        w = Worker(args.hepta.resolve(),Path(scratch))
        discover(w,args.runtime.resolve())
        result = run(w,json.loads(args.external.read_bytes()))
        save(w,result,args.out)
