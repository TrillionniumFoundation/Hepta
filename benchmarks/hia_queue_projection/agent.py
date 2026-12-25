"""Propose two additional pointwise candidates. Verification is independent of proposal."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN = "8ebc0db8fc1f89b524b6f070c88f0a3582bbd04e"
ENTRY = "3a19b1674255cac7396424bd7a53c0a9c32c3b7c75aae2f6b9fed34baf781d17"
FN = "c_checksum_byte"
SUBJECT = "legacy_checksum_chunk"
LIMITS = dict(max_allocation_op_executions=3, max_nonzero_allocation_requests=3,
              max_cumulative_requested_payload_bytes=32,max_live_payload_bytes=32)


def digest(b):
    return sha256(b).hexdigest()


def require(ok,k):
    if not ok:
        raise ValueError(k)


def mask_kernel():
    from hepta.hia_crc_kernel import kernel, _op
    fn = kernel()
    block = fn["functions"][0]["blocks"][0]
    ops = [_op("const",[],"one",value=1),_op("const",[],"zero",value=0)]
    v = "state"
    for i in range(8):
        low,mask,mix,shift,out = [key+str(i) for key in ("low","mask","mix","shift","out")]
        ops.extend([_op("bit.and",[v,"one"],low),_op("int.sub.wrap",["zero",low],mask),
                    _op("bit.and",[mask,"polynomial"],mix),_op("int.shr.checked",[v,"one"],shift),
                    _op("bit.xor",[shift,mix],out)])
        v = out
    block["ops"]=ops
    block["term"]["values"]=[v]
    return fn


def main(root,compiler,output):
    def clean():
        require(subprocess.check_output(["git","-C",root,"rev-parse","HEAD"]).decode().strip()==PIN
                and not subprocess.check_output(["git","-C",root,"status","--porcelain"]),"source checkout")
        require(digest(compiler.read_bytes())==ENTRY,"producer")
    clean()
    output.mkdir(mode=0o700)
    sys.path.insert(0,str(root))
    from tools.hia_agent_block_projection import propose,verify_projection
    from hepta.hia_program import verify_program
    from hepta.hia_crc_kernel import source_wrapper
    from hepta.hia_bounded_unroll import validate_bounded_translation, verify_bounded_translation_receipt
    from hepta.hia_heap_bound import analyze_entry_payload_bound
    source = (root/"tests/fixtures/hia_payload_bound/legacy_core.core.hepta").read_bytes()
    projected = propose(source)
    reduction = verify_projection(source,projected.canonical_bytes)
    require(reduction["max_after"]==10,"width")
    rows = {}
    for name,kernel in (("select",None),("mask",mask_kernel())):
        candidate = verify_program(source_wrapper(projected,kernel_document=kernel))
        options = dict(function=FN,max_backedges=8,timeout_ms=5000)
        receipt = validate_bounded_translation(projected,candidate,**options)
        require(receipt["status"]=="proved" and receipt["bound_solver"]["result"]=="unsat" and
                receipt["claims"]["first_trap_code_preserved"] is True, "bound and semantics "+str(receipt["reason"]))
        replay = verify_bounded_translation_receipt(projected,candidate,receipt,**options)
        require(replay["status"]=="proved","fresh equivalence verification")
        bad = deepcopy(candidate.as_dict())
        func = next(f for f in bad["functions"] if f["name"]==FN)
        func["blocks"][0]["term"]["values"] = [func["params"][0]["name"]]
        negative = validate_bounded_translation(projected,bad,**options)
        require(negative["status"]=="disproved","wrong but well-typed candidate")
        inadequate = validate_bounded_translation(projected,candidate,function=FN,max_backedges=7,timeout_ms=5000)
        require(inadequate["status"]=="disproved","insufficient traversal bound")
        bounds = []
        for raw in (source,projected.canonical_bytes,candidate.canonical_bytes):
            observation = analyze_entry_payload_bound(raw,SUBJECT)
            require(observation["entry_bounds"]==LIMITS,"payload")
            bounds.append(observation["sha256"])
        proc = subprocess.run([compiler],input=candidate.canonical_bytes,capture_output=True,cwd=output,
                              env={"PATH":"","LANG":"C"},timeout=20)
        require(proc.returncode==0 and not proc.stderr and proc.stdout.startswith(b"\x7fELF"),"candidate compilation")
        (output/(name+".o")).write_bytes(proc.stdout)
        (output/(name+".json")).write_bytes(candidate.canonical_bytes)
        rows[name] = dict(candidate=candidate.sha256,object=digest(proc.stdout),size=len(proc.stdout),
                          solver=receipt["bound_solver"]["version"],status=receipt["status"],
                          claims=receipt["claims"],reference=receipt["reference_sha256"],
                          checker=receipt["checker_sha256"],payloads=bounds,wrong_value=negative["status"],
                          short_bound=inadequate["status"],second_check=replay["status"])
        print(name, candidate.sha256, digest(proc.stdout),len(proc.stdout),flush=True)
    clean()
    facts = dict(commit=PIN,compiler=ENTRY,driver=digest(Path(__file__).read_bytes()),
                 function=FN,subject=SUBJECT,limits=LIMITS,projection=reduction,rows=rows,
                 runtime_selection_changed=False,whole_resource_refinement_proved=False)
    (output/"proof.json").write_text(json.dumps(facts,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
