"""Fresh development cross build of the declared AArch64 host4 HIA source.

The existing a284 x86 cold compiler is an explicit input. This is not a cold
qualification of this new source tree and does not qualify a Darwin delivery.
"""
from __future__ import annotations
import argparse, hashlib, json, os, subprocess, sys, tarfile, time
from pathlib import Path

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-head", required=True)
    p.add_argument("--source-tree", required=True)
    p.add_argument("--compiler", type=Path, required=True)
    p.add_argument("--cold-report", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--macho-linux-report", type=Path, required=True)
    p.add_argument("--macho-darwin-report", type=Path, required=True)
    a = p.parse_args()
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import render_assembly
    from tools import generate_hia_selfhost_aarch64_host4 as author
    from tools import hia_aarch64_host_construction as construct
    from tools.qualify_hia_selfhost import compile_stage, readonly_call_source, invoke as ordinary_invoke
    git = lambda *args: subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()
    assert git("rev-parse", "HEAD") == a.source_head
    assert git("rev-parse", "HEAD^{tree}") == a.source_tree
    assert not git("status", "--porcelain", "--untracked-files=no")
    cold = a.cold_report.read_bytes()
    assert pin(cold) == {"bytes":263543,"sha256":"6cde503b6a45b8f4fd3aff79d8e81f68506e4d5598dde332a5a04161e90fae58"}
    compiler = a.compiler.read_bytes()
    assert pin(compiler) == {"bytes":645560,"sha256":"0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2"}
    os.umask(0o022)
    output = a.output.resolve()
    output.mkdir()
    started = time.monotonic()
    report = {"schema":"hepta.hia.aarch64-darwin-development-cross.v1",
              "source_head":a.source_head,"source_tree":a.source_tree,
              "native_qualifier":pin(Path(__file__).with_name("qualify_darwin_fixedpoint.py").read_bytes()),
              "current_source_cold_qualified":False,"darwin_fixed_point_observed":False,
              "whole_delivery_qualified":False,"status":"running",
              "explicit_compiler_input":{"source_head":"a28436a51eb2722897b518cc77da5a736bed5d72",
                "image":pin(compiler),"cold_report":pin(cold)}}
    profile_path=Path(__file__).with_name("current_owner_profile.json")
    profile_raw=profile_path.read_bytes();profile=json.loads(profile_raw)
    assert profile["schema"]=="hepta.hia.current-darwin-macho-owner-profile.v1"
    assert profile["unavailable_f901_hia_owner_or_image_used"] is False
    linux_raw=a.macho_linux_report.read_bytes();native_raw=a.macho_darwin_report.read_bytes()
    assert pin(linux_raw)==profile["linux_qualification"]
    assert pin(native_raw)==profile["darwin_qualification"]
    linux=json.loads(linux_raw);native=json.loads(native_raw)
    assert linux["status"]==native["status"]=="PASS"
    assert linux["source_identity"]==profile["source_identity"]
    assert linux["complete_current_source_inputs"]==profile["complete_source_inputs"]
    assert linux["source"]==native["source"]==profile["source"]
    assert linux["aarch64_image"]==native["aarch64_flat_image"]==profile["aarch64_image"]
    assert linux["macho_object"]==native["macho_object"]==profile["macho_object"]
    assert len(linux["complete_buffer_cases"])==len(native["complete_buffer_cases"])==41
    assert native["observer_refusals"]==["negative","leading-zero","output-limit","workspace-limit"]
    assert len(profile["complete_source_inputs"])==10
    selected_files={}
    for index,(name,expected) in enumerate(sorted(profile["complete_source_inputs"].items())):
        raw=(root/name).read_bytes();assert pin(raw)==expected,name
        filename="current-macho-source-%02d.bin"%index
        (output/filename).write_bytes(raw);selected_files[name]=filename
    (output/"current-macho-profile.json").write_bytes(profile_raw)
    (output/"current-macho-linux-qualification.json").write_bytes(linux_raw)
    (output/"current-macho-darwin-qualification.json").write_bytes(native_raw)
    report.update(current_macho_profile=pin(profile_raw),current_macho_source_files=selected_files,
                  complete_current_macho_source_inputs_compared=True,
                  unavailable_f901_hia_owner_or_image_used=False)
    def save():
        (output/"CROSS.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
    save()
    try:
        document, proof = author.document()
        source = (root/"examples/hia_bootstrap/selfhost_aarch64_host4.hepta").read_bytes()
        assert render_assembly(document).encode() == source
        assert pin(source)=={"bytes":476437,"sha256":"79fde6b5c041ab0cff055b6eefe13737c8627c0de2a49681d5c2bb79def8bdc1"}
        assert proof["operations"]==8178 and proof["blocks"]==1524 and len(document["functions"])==127
        (output/"host4-author-proof.json").write_text(json.dumps(proof,sort_keys=True,indent=2)+"\n")
        (output/"host4-source.hepta").write_bytes(source)
        cross, cross_receipt = compile_stage(output,"cross-host4",a.compiler,source)
        result, full = construct.invoke(output,"aarch64-b1",cross,source)
        b1 = construct.checked_output(result,full,image=cross.read_bytes(),source=source)
        assert len(b1)%4==0 and full[len(b1):]==b"\xa5"*(len(full)-len(b1))
        (output/"B1.flat").write_bytes(b1)
        examples = {"readonly-call":readonly_call_source(),
                    "constant":b"hia-asm.v1 hepta.hia.program.v8 constant\nfn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\nblock b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n  v3:u32 = const() {\"value\":42}\n  ret(v3)\nend\n"}
        examples.update({"empty":b"","invalid-opcode":examples["constant"].replace(b"const()",b"not.an.opcode()"),
                         "missing-end":examples["constant"][:-4]})
        rows=[]
        for label, text in examples.items():
            # The retained host4 wrapper requires nonempty custody files. The
            # original one-MiB observer admits the deliberate empty-source case.
            if label == "empty":
                rec, buf = ordinary_invoke(output,label,cross,text)
                observer_domain = "original-one-mib-compile-observer"
            else:
                rec, buf = construct.invoke(output,label,cross,text)
                observer_domain = "explicit-host4-compile-observer"
            assert rec["status"]=="returned" and rec["abi_status"]==0 and rec["source_unchanged"]
            if label in ("readonly-call","constant"):
                image=construct.checked_output(rec,buf,image=cross.read_bytes(),source=text)
                assert buf[len(image):]==b"\xa5"*(len(buf)-len(image))
                (output/(label+".flat")).write_bytes(image)
            else:
                assert rec["result_u64"]==4294967295 and rec["output_unchanged"]
                assert buf==b"\xa5"*len(buf)
            rows.append({"name":label,"source":pin(text),"output":pin(buf),"return_u64":rec["result_u64"],
                         "capacity":len(buf),"observer_domain":observer_domain})
        assert a.compiler.read_bytes()==compiler and a.cold_report.read_bytes()==cold
        assert profile_path.read_bytes()==profile_raw
        assert a.macho_linux_report.read_bytes()==linux_raw and a.macho_darwin_report.read_bytes()==native_raw
        assert all(pin((root/name).read_bytes())==expected for name,expected in profile["complete_source_inputs"].items())
        assert not git("status","--porcelain","--untracked-files=no")
        report.update(status="PASS",source_clean_after=True,compiler_cross=pin(cross.read_bytes()),
                      compiler_cross_receipt=cross_receipt,aarch64_b1=pin(b1),
                      aarch64_b1_complete_output=pin(full),aarch64_b1_receipt=result,
                      selected_compile_cases=rows,elapsed_seconds=time.monotonic()-started,
                      original_host4_wall_seconds=20,original_host4_cpu_seconds=10)
    except BaseException as exc:
        report.update(status="FAIL",error=repr(exc),elapsed_seconds=time.monotonic()-started)
        save()
        raise
    save()
    names=["host4-source.hepta","host4-author-proof.json","B1.flat","aarch64-b1.output.bin","aarch64-b1.receipt.json","CROSS.json"]
    for label in examples:
        names += [label+".input.bin",label+".output.bin",label+".receipt.json"]
    names += ["current-macho-profile.json","current-macho-linux-qualification.json","current-macho-darwin-qualification.json",*selected_files.values()]
    package=output/"darwin-fixedpoint-inputs.tar.gz"
    with tarfile.open(package,"w:gz") as tar:
        for name in names:tar.add(output/name,arcname=name,recursive=False)
        for name in ("darwin_host4_compiler_observer.c","observer-relation.json","origin.json"):
            tar.add(root/"authoring/aarch64_darwin_fixedpoint"/name,arcname=name,recursive=False)
    transfer={"path":str(package),**pin(package.read_bytes()),"source_head":a.source_head,"source_tree":a.source_tree,
              "cross_report":pin((output/"CROSS.json").read_bytes()),"aarch64_b1":pin(b1)}
    (output/"TRANSFER.json").write_text(json.dumps(transfer,sort_keys=True,indent=2)+"\n")
    print(json.dumps(transfer),flush=True)

if __name__=="__main__":
    main()
