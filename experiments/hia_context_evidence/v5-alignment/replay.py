"""Replay a closed Safe Core alignment patch in a temporary source copy. No target load."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
HEAD = "1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636"
TREE = "d575e448f791cbcc9763efabc61051bbc4a50575"
INVENTORY = "a3bf4a400aa24c16c18a28a8d0a6bc3b28d27b84a433bc065cdf0754c38e81de"
HELPER = "24d88246cac15b63ec93203cf8789742cd801f7dc12c335aba81becddbbd1a87"
ARTIFACTS = "9d6f7265249a2bc5c86366f4c9b014b7963b9112aaa9424d00139e0eb82fd0ff"
PATCH = "e29bb22c9f07c04fa3f6b53addf77a5e2560555dc076c7ebacd93ae12f45a948"
ORACLE = {"profile_v5.py":"71abf21b1007881481c3c0cf7fc55f6b2f3cacb99f942ab6fa6b3a110f1ff488",
          "elf_bytes.py":"0f84f0c1d479388587637fcf680244f2bdaf4df0fefe5d8567be9dfc49b8c0fd",
          "prove.py":"4f3fcb20cba0ebac16b7f7a601ff6937b7089bfee6c1606f0f2bc463b0ea0c6e",
          "model.py":"ee1f42dde9a615d1576e348625ad20e98b0734fe04e51b1f0e387bc9000cd509"}
TEST = "tests/test_hia_safe_core_aligned_borrow.py"
PATCHED = {"hepta/hia_safe_core.py":"63a335b727fe701f1406f2b27be84253a02954ba3aef6c4c5046b7d3f482efc4",
           "hepta/hia_safe_core_elf.py":"90626857b8da8455047147e306da0795146bd289043702ef28d045ddae6359c4",
           "hepta/hia_safe_core_x64.py":"e2cb2fdfe4bc8eaa673a4a6a6975cc72fd331e2a27cc368ad8b6d50b24fb5c16",
           TEST:"df7a4c8602fc9a72e9dc507818a77476fdc5ae79e4a09fa4d14d0083c4a48bde"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path, expected):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size < (16 << 20), "regular file")
    data = path.read_bytes()
    require(digest(data) == expected, "identity differs for " + path.name)
    return data


def stage(root, temp, prior):
    helper = root / "tools/hia_core_source_identity.py"
    pinned(helper, HELPER)
    state = runpy.run_path(str(helper))["_source_state"]

    def guard():
        data = state()
        manifest = json.dumps(data["files"],sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
        require(data["head"] == HEAD and data["tree"] == TREE and not data["status"] and
                len(data["files"]) == 4611 and digest(manifest) == INVENTORY, "reference checkout")
        return data["files"]

    inventory = guard()
    copies = {k:v for k,v in inventory.items() if k.startswith("hepta/") or k == "pyproject.toml"
              or k.startswith("docs/") and k.endswith("_ABI.json")}
    for file, key in copies.items():
        target = temp / file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(pinned(root / file,key))
    (temp / "tests").mkdir()
    subprocess.run(["git","apply","--whitespace=error","-"],cwd=temp,timeout=10,check=True,
                   input=pinned(HERE / "alignment.patch",PATCH),
                   env={**os.environ, "GIT_CEILING_DIRECTORIES":str(temp.parent)})
    copies.update(PATCHED)
    for file, key in copies.items():
        pinned(temp / file,key)
    oracle = temp / "oracle"
    oracle.mkdir()
    data = json.loads(pinned(prior / "artifacts.json", ARTIFACTS))
    for name,key in {**ORACLE, **{k+".hepta":v for k,v in data["sources"].items()}}.items():
        (oracle / name).write_bytes(pinned(prior / name,key))
    sys.path[:0] = [str(temp),str(oracle),str(root)]
    return guard, data


def regression(temp):
    spec = importlib.util.spec_from_file_location("alignment_tests",temp / TEST)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    names = [
        "tests.test_hia_safe_core.SafeCoreTests.test_all_input_obligations_and_exact_final_bytes_are_bound",
        "tests.test_hia_safe_core.SafeCoreTests.test_readonly_bounds_abort_matches_native_model_without_assuming_in_bounds_inputs",
        "tests.test_hia_safe_core_artifact.SafeCoreImmutableInputTests",
        "tests.test_hia_safe_core_artifact.SafeCoreArtifactTests.test_exact_supplied_bytes_and_scoped_checker_identity_are_bound",
        "tests.test_hia_safe_core_artifact.SafeCoreArtifactTests.test_emission_and_linking_can_be_disabled_during_consumer_validation",
        "tests.test_hia_safe_core_artifact.SafeCoreArtifactTests.test_last_identity_check_cannot_publish_a_proof_after_the_deadline",
        "tests.test_hia_safe_core_word_memory.WordMemoryDecoderTests",
        "tests.test_hia_safe_core_partitions",
        "tests.test_hia_plan_text.PlanTextTests.test_borrowed_opt_in_and_no_abi_fallback",
    ]
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite([loader.loadTestsFromModule(mod),loader.loadTestsFromNames(names)])
    selected = []
    def collect(case):
        if isinstance(case,unittest.TestSuite):
            for child in case:
                collect(child)
        else:
            selected.append(case.id())
    collect(suite)
    out = unittest.TextTestRunner(verbosity=1).run(suite)
    require(out.wasSuccessful() and not out.skipped and len(selected)==out.testsRun, "unit regressions")
    return selected


def projection(name, obj, final, alignment):
    """Reconstruct ELF and edges again without using the checker binding or decoder."""
    import z3
    from elf_bytes import code,compare,disassembly
    from prove import obligation_set
    body,m = compare(name,obj,final,allow_padding=True)
    listing = disassembly(final,m,body)
    ops = code(m,body,listing)
    start,end = m["private_size"],m["entry"]
    require(0 < end - start == (-start) % alignment and m["text_base"] % alignment == 0,
            "gap length and absolute alignment")
    require(ops[start-7] == (start-2,"call",["-16"]) and ops[start-2] == (start,"ud2",[]) and
            ops[len(body)-1] == (len(body),"ret",[]), "private and public terminators")
    gap = set(range(start,end))
    for pc,(following,op,operands) in ops.items():
        if pc in gap:
            require(op=="nop" and following==pc+1 and body[pc]==0x90,"canonical padding")
            continue
        successors = [] if op in {"ret","jmp","ud2"} else [following]
        if op.startswith("j") or op=="call":
            successors.append(int(operands[0]))
        for target in successors:
            require(target not in gap and (target in ops or (op=="call" and target==-16)), "edge enters padding")
            if op!="call":
                require((pc<start)==(target<start), "cross-function edge")
    require(gap.issubset(ops) and set(gap).isdisjoint((0,end)), "aligned boundaries")
    # Keep original coordinates and branch displacements. The oracle checks
    # dynamic RET against the exact continuation for every symbolic path.
    q = obligation_set(z3,name,m,{k:v for k,v in ops.items() if k not in gap})
    return m, q, len(ops)


def prove_all(temp,previous):
    from hepta import hia_safe_core as check
    from hepta.hia_safe_core_elf import SafeCoreELFRejected
    from hepta.hia_program_native import compile_program_machine
    from tools import hia_plan_text as tool
    from profile_v5 import CASES,source,edited,bundle
    require(Path(check.__file__)==temp/"hepta/hia_safe_core.py", "isolated validator")
    previous_solver = previous["records"][0]["official"]["solver"]
    def verify(name,obj,final,layout=None):
        extent,version,_ = CASES[name]
        p = tool.assemble_program(source(name))
        with patch("hepta.hia_program_native.emit_program_machine",side_effect=AssertionError("producer invoked")), \
             patch("hepta.hia_program_native.compile_program_machine",side_effect=AssertionError("linker invoked")):
            r = check.validate_safe_core_artifact(p,obj,final,foreign_buffer_exports=((name,extent),),
                                                 profile_version=version,artifact_layout=layout)
        require(r["complete"] and r["status"]=="smt_validated" and r["validation_mode"]=="independent_supplied_bytes"
                and not r["checker"]["producer_reemission_used"] and not r["claims"]["serialized_receipt_authorizes_execution"]
                and r["solver"]==previous_solver and r["subject"]["object_sha256"]==digest(obj)
                and r["subject"]["final_image_sha256"]==digest(final) and r["subject"]["core_sha256"]==p.sha256
                and tuple((x["name"],x["result"]) for x in r["obligations"])==check.ARTIFACT_OBLIGATIONS,
                "unchanged formal obligations")
        for k,v in PATCHED.items():
            if k.startswith("hepta/"):
                require(r["checker"]["source_identity"][Path(k).name]==v,"checker identity")
        return r

    def checks(r):
        return [{k:q[k] for k in ("name","query_sha256","result")} for q in r["obligations"]]

    untouched = []
    for prev in previous["records"]:
        name = prev["name"]
        obj,final = bytes.fromhex(prev["obj_hex"]),bytes.fromhex(prev["final_hex"])
        r = verify(name,obj,final)
        old = prev["official"]
        require("artifact_layout" not in r["subject"] and r["profile"]==old["profile"] and
                r["image_binding"]==old["binding"] and checks(r)==old["checks"] and
                r["model_counts"]==old["counts"],"legacy replay differs")
        try:
            verify(name,obj,final,check.ALIGNED_BORROW_LAYOUT)
        except SafeCoreELFRejected:
            pass
        else:
            raise ValueError("alignment profile requires nonempty gap")
        untouched.append([name,prev["variant"],digest(obj),digest(bundle(checks(r)))])
    controls = previous["controls"]["official_alignment_refusal"]
    rows = []
    summary = Counter()
    for name,(extent,version,_) in CASES.items():
        exports = ((name,extent),)
        src = source(name)
        raw = tool.template(src,borrowed=exports)
        for alignment in (16,32):
            sidecar = (edited(raw,None,alignment) if name=="length" else
                       raw.replace(b"align 1\n",f"align {alignment}\n".encode()))
            obj,receipt = tool.build(src,sidecar)
            plan = receipt["machine_plan"]
            p = tool.assemble_program(src)
            image = tool.emit_program_machine(p,machine_plan=plan,foreign_buffer_exports=exports)
            require(receipt["canonical_object_bytes_equal"] and image.object_bytes==obj and
                    plan["schema"]==tool.MACHINE_V5 and plan["function_alignment"]==alignment and
                    not receipt["executed"] and not receipt["deployment_authorized"], "direct v5 object")
            output = temp/f"{name}-{alignment}.so"
            link = compile_program_machine(image,program=p,output=output,linker="/usr/bin/ld",machine_plan=plan)
            output.chmod(0o400)
            final = output.read_bytes()
            require(link["status"]=="native_emitted_not_executed" and link["artifact_sha256"]==digest(final)
                    and link["object_sha256"]==digest(obj),"link receipt")
            try:
                verify(name,obj,final)
            except SafeCoreELFRejected as error:
                require(str(error)==controls["reason"],"legacy refusal changed")
            else:
                raise ValueError("default admitted an alignment gap")
            r = verify(name,obj,final,check.ALIGNED_BORROW_LAYOUT)
            m,q,count = projection(name,obj,final,alignment)
            b = r["image_binding"]
            require(r["subject"]["artifact_layout"]==check.ALIGNED_BORROW_LAYOUT and
                    r["profile"].endswith(f".aligned-supplied-elf.x86_64.v{version}") and
                    r["claims"]["canonical_unreachable_alignment_padding_checked"] and
                    b["alignment_padding"]==dict(alignment=alignment,offset=m["private_size"],size=m["alignment_gap"])
                    and b["entry_offset"]==m["entry"] and b["linked_text_sha256"]==m["linked_text_sha256"]
                    and count==r["model_counts"]["decoded_instructions"],"independent padding and instruction binding")
            if name=="length" and alignment==32:
                require(m==controls["meta"] and controls["identity"]["sidecar_sha256"]==digest(sidecar)
                        and controls["identity"]["machine_plan_sha256"]==image.machine_plan_sha256,
                        "must recover exact rejected control")
            summary.update("official_"+k["result"] for k in checks(r))
            summary.update("projection_"+k["result"] for k in q["queries"])
            summary.update(text_bytes=m["text_bytes"],nop_bytes=m["alignment_gap"],instructions=count,
                           pairs=1,structural_paths=q["path_count"])
            rows.append(dict(name=name,alignment=alignment,profile=r["profile"],core_sha256=p.sha256,
                        sidecar_sha256=digest(sidecar),machine_plan_sha256=image.machine_plan_sha256,
                        bytes=m,official=checks(r),projection=q))
            print(name,alignment,m["alignment_gap"],digest(obj)[:16],file=sys.stderr,flush=True)
    return dict(unchanged=untouched,paired=rows,totals=dict(summary),layout=check.ALIGNED_BORROW_LAYOUT,
                checker_identity_sha256=digest(bundle(r["checker"]["source_identity"])),solver=previous_solver)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--solver-dir",required=True,type=Path)
    cli.add_argument("--prior",default=HERE.parent/"v5-borrow-proof",type=Path)
    args = cli.parse_args()
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__,"use -I -B -S")
    require(not any(v and k.startswith(("HIA_","HEPTA_")) for k,v in os.environ.items()),"unset selectors")
    for key in tuple(os.environ):
        if key.startswith("GIT_"):
            del os.environ[key]
    os.environ.update(GIT_NO_LAZY_FETCH="1",GIT_NO_REPLACE_OBJECTS="1",GIT_ALLOW_PROTOCOL="",
                      GIT_OPTIONAL_LOCKS="0",PATH="/usr/bin:/bin",LC_ALL="C")
    with tempfile.TemporaryDirectory(dir=HERE) as workspace:
        temp = Path(workspace)
        tempfile.tempdir = workspace
        guard,data = stage(args.checkout.resolve(strict=True),temp,args.prior.resolve(strict=True))
        sys.path.append(str(args.solver_dir.resolve(strict=True)))
        selected = regression(temp)
        report = prove_all(temp,data)
        for file,key in PATCHED.items():
            pinned(temp/file,key)
        guard()
    report.update(schema="hia.experimental.aligned-borrow.v1",checkout=HEAD,patch_sha256=PATCH,
                  replay_sha256=digest(Path(__file__).read_bytes()),patched=PATCHED,prior_sha256=ARTIFACTS,
                  tests=selected,loaded=False,invoked=False,production_authority=False)
    print(json.dumps(report,sort_keys=True,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
