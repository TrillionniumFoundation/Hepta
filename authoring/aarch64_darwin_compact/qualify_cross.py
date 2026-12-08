"""Bind fresh native compact seeds and original controls to a Darwin 1 MiB campaign.

The supplied seed construction is an explicit development trust boundary with
one Python x86 B0 and native HIA successors. This creates target inputs; actual
Darwin execution and complete cold/install qualification are separate results.
"""
from __future__ import annotations
import argparse,hashlib,json,os,subprocess,sys,tarfile,time
from pathlib import Path

def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-head",required=True)
    p.add_argument("--source-tree",required=True)
    p.add_argument("--seed-root",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--macho-linux-report",type=Path,required=True)
    p.add_argument("--macho-darwin-report",type=Path,required=True)
    a=p.parse_args()
    root=Path(__file__).resolve().parents[2]
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import render_assembly,_parse_assembly_document
    from hepta.hia_program import verify_program
    from tools import generate_hia_selfhost_aarch64_compact as author
    from tools import build_hia_aarch64_compact_selfbootstrap as seeds
    from tools.qualify_hia_selfhost import compile_stage,readonly_call_source,invoke as ordinary_invoke,_compile_observation_size
    git=lambda *args:subprocess.check_output(["git","-C",str(root),*args],text=True).strip()
    assert git("rev-parse","HEAD")==a.source_head
    assert git("rev-parse","HEAD^{tree}")==a.source_tree
    assert not git("status","--porcelain","--untracked-files=all")
    seed_path=a.seed_root/"REPORT.json";seed_raw=seed_path.read_bytes()
    assert pin(seed_raw)=={"bytes":170935,"sha256":"864b79ca15157d7c886378c05480d41d13ae6d352dbdfb89c10a216ceba49f8e"}
    seed=json.loads(seed_raw)
    assert seed["passed"] and seed["fresh_x86_fixed_point"] and seed["source_before_after_equal"]
    assert seed["scope"]=="DEVELOPMENT_COMPACT_1M_SEED_CONSTRUCTION_ONLY"
    assert seed["source_identity_before"]==seed["source_identity_after"]=={
        "commit":"727fa0d5ea1f4c509f68a9644c25fd864a27e4e5",
        "tree":"89d523ee57b34d718f665c3fe0f9f3074955c177","worktree_clean":True}
    assert not seed["native_target_executed"] and not seed["full_cold_qualified"]
    assert set(seed["source_manifest"])==set(seeds.SOURCE_FILES)
    for name,expected in seed["source_manifest"].items():
        assert pin((root/name).read_bytes())==expected,name
    compiler_path=a.seed_root/"x86-B3.image.bin";compiler=compiler_path.read_bytes()
    assert pin(compiler)=={"bytes":645560,"sha256":"0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2"}
    for label in ("x86-B1","x86-B2","x86-B3"):
        row=seed["stages"][label]
        assert (a.seed_root/(label+".image.bin")).read_bytes()==compiler
        assert row["produced_bytes"]==len(compiler) and row["produced_sha256"]==pin(compiler)["sha256"]
    os.umask(0o022)
    output=a.output.resolve();output.mkdir()
    began=time.monotonic()
    report={"schema":"hepta.hia.aarch64-darwin-compact-development-cross.v1",
        "source_head":a.source_head,"source_tree":a.source_tree,"status":"running",
        "native_qualifier":pin(Path(__file__).with_name("qualify_darwin_fixedpoint.py").read_bytes()),
        "current_source_cold_qualified":False,"darwin_fixed_point_observed":False,
        "whole_delivery_qualified":False,
        "explicit_compiler_input":{"seed_source":seed["source_identity_before"],"image":pin(compiler),
            "seed_report":pin(seed_raw),"initial_trust_boundary":seed["initial_seed_trust_boundary"]}}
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

    complete_files=tuple(dict.fromkeys((*seeds.SOURCE_FILES,*[
        str(path.relative_to(root)) for path in sorted(Path(__file__).parent.iterdir()) if path.is_file()])))
    captured={name:(root/name).read_bytes() for name in complete_files}
    source_files={}
    for index,(name,raw) in enumerate(sorted(captured.items())):
        filename="compact-source-%02d.bin"%index
        (output/filename).write_bytes(raw)
        source_files[name]={"filename":filename,**pin(raw)}
    (output/"seed-construction-report.json").write_bytes(seed_raw)
    report["complete_compact_source_inputs"]=source_files
    observer=Path(__file__).with_name("darwin_compact_compiler_observer.c").read_bytes()
    report["compiler_observer"]=pin(observer)
    relation_raw=Path(__file__).with_name("observer-relation.json").read_bytes()
    report["observer_relation"]=pin(relation_raw)
    def save():
        (output/"CROSS.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    def checked(result,full,image,raw):
        count=_compile_observation_size(result,full,image_format="flat-x86-64",
            compiler_sha256=pin(image.read_bytes())["sha256"],
            source_sha256=pin(raw)["sha256"],input_bytes=len(raw))
        assert count is not None and len(full)==1<<20
        assert full[count:]==b"\xa5"*(len(full)-count)
        return full[:count]
    def observe(label,image,raw,success):
        rec,buf=ordinary_invoke(output,label,image,raw)
        assert rec["status"]=="returned" and rec["abi_status"]==0 and rec["source_unchanged"]
        assert rec["forbidden_compiler_modules_loaded"]==[] and len(buf)==1<<20
        assert rec["limits"]["output_capacity"]==rec["limits"]["workspace_bytes"]==1<<20
        if success:
            value=checked(rec,buf,image,raw);(output/(label+".flat")).write_bytes(value)
        else:
            assert rec["result_u64"]==4294967295 and rec["output_unchanged"]
            assert buf==b"\xa5"*(1<<20)
        return {"name":label,"source":pin(raw),"output":pin(buf),"return_u64":rec["result_u64"],
                "capacity":len(buf),"observer_domain":"original-one-mib-compile-observer",
                "receipt":rec}
    save()
    try:
        document,proof=author.document()
        source=captured[seeds.SOURCE]
        assert render_assembly(document).encode()==source
        assert pin(source)=={"bytes":475855,"sha256":"4926f9b3b2648c591e24264b6ab5359e8c2c5b45ee62ab13f6e78bc947d3fffe"}
        assert proof["counts"]=={"functions":127,"blocks":1535,"operations":8128}
        assert proof["limits"]=={"functions":128,"blocks":1536,"operations":8192,
            "source_bytes":1048576,"output_bytes":1048576,"workspace_bytes":1048576}
        (output/"compact-author-proof.json").write_text(json.dumps(proof,sort_keys=True,indent=2)+"\n")
        (output/"compact-source.hepta").write_bytes(source)
        cross,cross_receipt=compile_stage(output,"cross-compact",compiler_path,source)
        result,full=ordinary_invoke(output,"aarch64-b1",cross,source)
        b1=checked(result,full,cross,source)
        assert len(b1)%4==0 and pin(b1)==seed["payload"]["C0.flat"]
        assert b1==(a.seed_root/"payload/C0.flat").read_bytes()
        (output/"B1.flat").write_bytes(b1)
        examples={"readonly-call":readonly_call_source(),
            "constant":b"hia-asm.v1 hepta.hia.program.v8 constant\nfn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\nblock b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n  v3:u32 = const() {\"value\":42}\n  ret(v3)\nend\n"}
        examples.update({"empty":b"","invalid-opcode":examples["constant"].replace(b"const()",b"not.an.opcode()"),
                         "missing-end":examples["constant"][:-4]})
        rows=[observe(label,cross,raw,label in ("readonly-call","constant")) for label,raw in examples.items()]
        wrapper=proof["function_names"]["wrapper"].encode("ascii")
        begin=source.index(b"\nfn "+wrapper+b"(");end=source.index(b"\nend\n",begin)
        # The compact author folds the original A64 SUB SP,SP immediate.
        # Increase only its 16-byte-aligned reservation; FP-relative argument
        # locations and the MOV SP,FP epilogue stay byte-identical.
        section=source[begin:end]
        old_word=3506439167 | (64 << 10);new_word=3506439167 | (80 << 10)
        assert old_word==0xD10103FF and new_word==0xD10143FF
        old=('{"value":%d}'%old_word).encode('ascii')
        new=('{"value":%d}'%new_word).encode('ascii')
        assert section.count(old)==1
        mutated=source[:begin]+section.replace(old,new)+source[end:]
        assert mutated.replace(section.replace(old,new),section,1)==source
        verify_program(_parse_assembly_document(mutated.decode()))
        mutated_cross,mutated_cross_receipt=compile_stage(output,"changed-encoder-cross",compiler_path,mutated)
        witnesses={}
        for label,image,raw in (("encoder-D1",cross,mutated),("encoder-D2",mutated_cross,mutated),
                               ("encoder-R1",mutated_cross,source)):
            witnesses[label]=observe(label,image,raw,True)
        d1=(output/"encoder-D1.flat").read_bytes();d2=(output/"encoder-D2.flat").read_bytes()
        r1=(output/"encoder-R1.flat").read_bytes()
        assert len(d1)==len(d2)==len(r1)==len(b1) and d1!=d2 and r1!=b1
        appended=seeds.changed_source(source)
        assert appended==(a.seed_root/"payload/compiler-changed.hepta").read_bytes()
        program=_parse_assembly_document(appended.decode());verify_program(program)
        counts={"functions":len(program["functions"]),"blocks":sum(len(f["blocks"]) for f in program["functions"]),
                "operations":sum(len(b["ops"]) for f in program["functions"] for b in f["blocks"])}
        assert counts=={"functions":128,"blocks":1536,"operations":8129}
        witnesses["appended-f127"]=observe("appended-f127",cross,appended,True)
        overflow=appended+b'fn f128() -> (u64) effects() entry(b0)\nblock b0()\n  v0:u64 = const() {"value":0}\n  ret(v0)\nend\n'
        witnesses["function-limit-129"]=observe("function-limit-129",cross,overflow,False)
        for name,raw in captured.items():assert (root/name).read_bytes()==raw,name
        assert compiler_path.read_bytes()==compiler and seed_path.read_bytes()==seed_raw
        assert profile_path.read_bytes()==profile_raw
        assert a.macho_linux_report.read_bytes()==linux_raw and a.macho_darwin_report.read_bytes()==native_raw
        assert all(pin((root/name).read_bytes())==expected for name,expected in profile["complete_source_inputs"].items())
        assert not git("status","--porcelain","--untracked-files=all")
        report.update(status="PASS",source_clean_after=True,compiler_cross=pin(cross.read_bytes()),
            compiler_cross_receipt=cross_receipt,aarch64_b1=pin(b1),aarch64_b1_complete_output=pin(full),
            aarch64_b1_receipt=result,selected_compile_cases=rows,
            compiler_change_witnesses=witnesses,changed_encoder_cross_receipt=mutated_cross_receipt,
            changed_encoder_relation={"wrapper":wrapper.decode(),"before":old.decode(),"after":new.decode(),
                "count":1,"source":pin(source),"changed_source":pin(mutated),"inverse_exact":True,
                "a64_sub_sp_immediate":{"before":old_word,"after":new_word,"frame_before":64,"frame_after":80,
                    "frame_alignment":16,"all_fp_relative_accesses_and_epilogue_unchanged":True}},
            appended_compiler_counts=counts,elapsed_seconds=time.monotonic()-began,
            original_wall_seconds=20,original_cpu_seconds=10,output_bytes=1048576,workspace_bytes=1048576)
    except BaseException as error:
        report.update(status="FAIL",error=repr(error),elapsed_seconds=time.monotonic()-began)
        save();raise
    save()
    names=["compact-source.hepta","compact-author-proof.json","B1.flat","aarch64-b1.output.bin",
        "aarch64-b1.receipt.json","CROSS.json","seed-construction-report.json"]
    for label in (*examples,*witnesses):
        names += [label+".input.bin",label+".output.bin",label+".receipt.json"]
    names += ["current-macho-profile.json","current-macho-linux-qualification.json",
        "current-macho-darwin-qualification.json",*selected_files.values(),
        *[row["filename"] for row in source_files.values()]]
    assert len(names)==len(set(names))
    package=output/"darwin-compact-fixedpoint-inputs.tar.gz"
    with tarfile.open(package,"w:gz") as tar:
        for name in names:tar.add(output/name,arcname=name,recursive=False)
        for name in ("darwin_compact_compiler_observer.c","observer-relation.json","origin.json"):
            tar.add(Path(__file__).with_name(name),arcname=name,recursive=False)
    transfer={"path":str(package),**pin(package.read_bytes()),"source_head":a.source_head,
        "source_tree":a.source_tree,"cross_report":pin((output/"CROSS.json").read_bytes()),"aarch64_b1":pin(b1)}
    (output/"TRANSFER.json").write_text(json.dumps(transfer,sort_keys=True,indent=2)+"\n")
    print(json.dumps(transfer),flush=True)

if __name__=="__main__":main()
