"""Qualify the bounded Darwin ARM64 compact fixed point with a complete HIA owner.

The selected current Mach-O owner has its complete source, both native target
images and every original full-buffer case bound before compiler execution.
This qualifies the original 1 MiB compiler profile, not a Darwin cold delivery or
the complete public export ABI.
"""
from __future__ import annotations
import argparse, hashlib, json, os, platform, struct, subprocess, tarfile, time
from pathlib import Path

def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def canonical(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()

def expected_object(code):
    assert 0<len(code)<=4194064 and len(code)%4==0
    aligned=(len(code)+7)&~7
    header=struct.pack("<8I",0xfeedfacf,0x0100000c,0,1,2,176,0,0)
    segment=struct.pack("<II16sQQQQiiII",25,152,b"",0,len(code),208,len(code),7,7,1,0)
    section=struct.pack("<16s16sQQ8I",b"__text",b"__TEXT",0,len(code),208,4,0,0,0x80000400,0,0,0)
    symbols=struct.pack("<6I",2,24,208+aligned,1,224+aligned,16)
    entry=struct.pack("<IBBHQ",1,15,1,0,0)
    return header+segment+section+symbols+code+bytes(aligned-len(code))+entry+b"\0_hia_entry\0"+bytes(4)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--archive-sha256",required=True)
    p.add_argument("--cross-sha256",required=True)
    p.add_argument("--source-head",required=True)
    p.add_argument("--source-tree",required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--macho-native-root",type=Path,required=True)
    a=p.parse_args()
    assert platform.system()=="Darwin" and platform.machine()=="arm64"
    assert pin(a.archive.read_bytes())["sha256"]==a.archive_sha256
    os.umask(0o022)
    out=a.output.resolve();out.mkdir();inputs=out/"inputs";inputs.mkdir()
    with tarfile.open(a.archive,"r:gz") as tar:
        members=tar.getmembers()
        assert len(members)==len({m.name for m in members})
        assert sum(m.size for m in members)<=61<<20
        for m in members:
            assert m.isfile() and Path(m.name).name==m.name and 0<=m.size<=8<<20
            raw=tar.extractfile(m).read();assert len(raw)==m.size
            (inputs/m.name).write_bytes(raw)
    cross_raw=(inputs/"CROSS.json").read_bytes()
    assert pin(cross_raw)["sha256"]==a.cross_sha256
    cross=json.loads(cross_raw)
    assert pin(Path(__file__).read_bytes())==cross["native_qualifier"]
    assert cross["status"]=="PASS" and cross["source_head"]==a.source_head and cross["source_tree"]==a.source_tree
    assert cross["current_source_cold_qualified"] is False and cross["whole_delivery_qualified"] is False
    seed_raw=(inputs/"seed-construction-report.json").read_bytes()
    assert pin(seed_raw)==cross["explicit_compiler_input"]["seed_report"]
    seed=json.loads(seed_raw)
    assert seed["passed"] and seed["fresh_x86_fixed_point"] and seed["source_before_after_equal"]
    assert seed["source_identity_before"]==cross["explicit_compiler_input"]["seed_source"]
    complete_compact=cross["complete_compact_source_inputs"]
    for name,expected in complete_compact.items():
        assert not Path(name).is_absolute() and ".." not in Path(name).parts
        filename=expected["filename"];assert Path(filename).name==filename
        assert pin((inputs/filename).read_bytes())=={k:expected[k] for k in ("bytes","sha256")}
    for name,expected in seed["source_manifest"].items():
        assert {k:complete_compact[name][k] for k in ("bytes","sha256")}==expected
    qualifier_name="authoring/aarch64_darwin_compact/qualify_darwin_fixedpoint.py"
    assert (inputs/complete_compact[qualifier_name]["filename"]).read_bytes()==Path(__file__).read_bytes()
    source=(inputs/"compact-source.hepta").read_bytes()
    assert pin(source)=={"bytes":475855,"sha256":"4926f9b3b2648c591e24264b6ab5359e8c2c5b45ee62ab13f6e78bc947d3fffe"}
    b1=(inputs/"B1.flat").read_bytes()
    assert pin(b1)==cross["aarch64_b1"]
    full_cross=(inputs/"aarch64-b1.output.bin").read_bytes()
    assert pin(full_cross)==cross["aarch64_b1_complete_output"] and full_cross[:len(b1)]==b1
    assert len(full_cross)==1<<20 and full_cross[len(b1):]==b"\xa5"*((1<<20)-len(b1))
    profile_raw=(inputs/"current-macho-profile.json").read_bytes()
    assert pin(profile_raw)==cross["current_macho_profile"]
    profile=json.loads(profile_raw)
    assert profile["schema"]=="hepta.hia.current-darwin-macho-owner-profile.v1"
    assert profile["unavailable_f901_hia_owner_or_image_used"] is False
    complete=profile["complete_source_inputs"]
    assert len(complete)==10 and set(cross["current_macho_source_files"])==set(complete)
    for name,expected in complete.items():
        filename=cross["current_macho_source_files"][name]
        assert Path(filename).name==filename
        assert pin((inputs/filename).read_bytes())==expected,name
    assert complete["examples/hia_bootstrap/darwin_macho_current.hepta"]==profile["source"]
    linux_raw=(inputs/"current-macho-linux-qualification.json").read_bytes()
    assert pin(linux_raw)==profile["linux_qualification"]
    linux=json.loads(linux_raw)
    assert linux["status"]=="PASS" and linux["complete_current_source_inputs"]==complete
    assert linux["source_identity"]==profile["source_identity"]
    assert linux["source"]==profile["source"] and linux["aarch64_image"]==profile["aarch64_image"]
    assert linux["macho_object"]==profile["macho_object"]
    native_root=a.macho_native_root.resolve()
    native_report_raw=(native_root/"QUALIFICATION.json").read_bytes()
    assert pin(native_report_raw)==profile["darwin_qualification"]
    assert native_report_raw==(inputs/"current-macho-darwin-qualification.json").read_bytes()
    old_report=json.loads(native_report_raw);assert old_report["status"]=="PASS"
    assert old_report["source"]==profile["source"]
    assert old_report["aarch64_flat_image"]==profile["aarch64_image"]
    assert old_report["macho_object"]==profile["macho_object"]
    packer=native_root/"darwin-hia-observer"
    packer_pin=profile["native_executable"]
    assert old_report["executable"]==packer_pin and pin(packer.read_bytes())==packer_pin
    assert pin((native_root/"inputs/macho-owner.o").read_bytes())==profile["macho_object"]
    manifest=json.loads((native_root/"inputs/corpus.json").read_bytes())
    cases={row["name"]:row for row in manifest["cases"]}
    observed={row["name"]:row for row in old_report["complete_buffer_cases"]}
    assert len(cases)==len(observed)==41 and set(cases)==set(observed)
    assert manifest["source"]==profile["source"] and manifest["aarch64_image"]==profile["aarch64_image"]
    assert old_report["observer_refusals"]==["negative","leading-zero","output-limit","workspace-limit"]
    for name,case in cases.items():
        raw=(native_root/"inputs"/case["input"]).read_bytes()
        expected=(native_root/"inputs"/case["expected"]).read_bytes()
        actual=(native_root/name/"output.bin").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==case["input_sha256"]
        assert hashlib.sha256(expected).hexdigest()==case["expected_sha256"]
        assert actual==expected and pin(actual)==observed[name]["complete_output"]
        receipt=observed[name]["receipt"]
        assert receipt["return_u64"]==case["expected_return"]
        assert receipt["source_unchanged"] and receipt["workspace_unchanged"] and receipt["boundary_canaries_unchanged"]
        assert receipt["cpu_seconds"]==10 and receipt["file_bytes"]==16<<20 and receipt["descriptors"]==32 and receipt["core_bytes"]==0
    observer=inputs/"darwin_compact_compiler_observer.c"
    assert pin(observer.read_bytes())==cross["compiler_observer"]
    relation_raw=(inputs/"observer-relation.json").read_bytes()
    assert pin(relation_raw)==cross["observer_relation"]
    relation=json.loads(relation_raw)
    old=(native_root/"inputs/darwin_observer.c").read_bytes()
    assert pin(old)==relation["prior"] and pin(observer.read_bytes())==relation["source"]
    inverse=observer.read_text()
    for change in reversed(relation["changes"]):
        assert inverse.count(change["after"])==change["count"]
        inverse=inverse.replace(change["after"],change["before"])
    assert inverse.encode()==old
    sdk=Path(subprocess.check_output(["/usr/bin/xcrun","--show-sdk-path"],text=True).strip())
    for name,expected in old_report["primary_layout_headers"]["files"].items():
        assert pin((sdk/name).read_bytes())==expected,name
    original_link_stderr=(native_root/"link.stderr").read_bytes()
    assert pin(original_link_stderr)==profile["native_link_stderr"]
    original_object=str(native_root/"inputs/macho-owner.o").encode()
    assert original_link_stderr==b"ld: warning: no platform load command found in \'"+original_object+b"\', assuming: macOS\n"
    began=time.monotonic()
    report={"schema":"hepta.hia.darwin-arm64-compact-current-owner-fixedpoint.v1",
            "status":"running","source_head":a.source_head,"source_tree":a.source_tree,
            "cross_report":pin(cross_raw),"archive":pin(a.archive.read_bytes()),
            "external_macho_owner_source_commit":profile["source_identity"]["head"],
            "external_macho_owner_complete_source_available":True,
            "current_macho_source_inputs":complete,"current_macho_profile":pin(profile_raw),
            "current_macho_original_41_buffers_rechecked":True,
            "complete_compact_source_inputs":complete_compact,
            "explicit_seed_construction":pin(seed_raw),
            "source_closure_scope":"selected current Mach-O owner and original 1 MiB compact self-compiler",
            "external_macho_component_report":pin(native_report_raw),"external_macho_executable":packer_pin,
            "compiler_observer":pin(observer.read_bytes()),"observer_whole_original_source_inverse_exact":True,
            "native_fixed_point_observed":False,"native_fixed_point_qualified":False,
            "current_source_cold_qualified":False,"public_export_abi_qualified":False,
            "native_only_executable_linker_claimed":False,"whole_delivery_qualified":False,
            "platform":platform.platform(),"sdk":str(sdk),"rows":[]}
    def save():(out/"OBSERVATION.json").write_bytes(canonical(report))
    def invoke(argv,folder,timeout,expected_stderr=b""):
        folder.mkdir()
        start=time.monotonic()
        try:
            r=subprocess.run(argv,capture_output=True,timeout=timeout)
        except subprocess.TimeoutExpired as e:
            (folder/"stdout").write_bytes(e.stdout or b"");(folder/"stderr").write_bytes(e.stderr or b"")
            (folder/"process.json").write_bytes(canonical({"argv":argv,"timeout_seconds":timeout,"status":"timed_out"}))
            raise
        (folder/"stdout").write_bytes(r.stdout);(folder/"stderr").write_bytes(r.stderr)
        item={"argv":argv,"timeout_seconds":timeout,"returncode":r.returncode,"elapsed_seconds":time.monotonic()-start,
              "stdout":pin(r.stdout),"stderr":pin(r.stderr)}
        (folder/"process.json").write_bytes(canonical(item))
        assert r.returncode==0 and r.stderr==expected_stderr,item
        return r,item
    def link(label,code):
        folder=out/label;folder.mkdir()
        packet=struct.pack("<4Q",int.from_bytes(b"HIAMAC01","little"),len(code),0,1)+code
        request=folder/"input.bin";request.write_bytes(packet)
        obj=folder/"compiler.o";expected=expected_object(code)
        run,packing=invoke([str(packer),str(request),str(obj),str(len(expected)),"0"],folder/"packing",20)
        receipt=json.loads(run.stdout)
        assert receipt["return_u64"]==len(expected) and receipt["source_unchanged"] and receipt["workspace_unchanged"] and receipt["boundary_canaries_unchanged"]
        assert receipt["cpu_seconds"]==10 and receipt["file_bytes"]==16<<20 and receipt["descriptors"]==32 and receipt["core_bytes"]==0
        assert obj.read_bytes()==expected
        exe=folder/"compiler"
        argv=["/usr/bin/xcrun","clang","-std=c11","-O2","-Wall","-Wextra","-Werror",str(observer),str(obj),"-o",str(exe)]
        expected_link_stderr=original_link_stderr.replace(original_object,str(obj).encode())
        assert expected_link_stderr.count(str(obj).encode())==1
        _,linking=invoke(argv,folder/"link",30,expected_stderr=expected_link_stderr)
        linking["original_link_stderr"]=pin(original_link_stderr)
        linking["only_original_object_path_replaced"]=True
        _,signing=invoke(["/usr/bin/codesign","--verify","--strict",str(exe)],folder/"codesign",30)
        return exe,{"image":pin(code),"object":pin(expected),"executable":pin(exe.read_bytes()),
                    "packing":packing,"linking":linking,"signing":signing}
    def compile_call(label,exe,raw,capacity=1<<20,worksize=1<<20):
        folder=out/label;folder.mkdir();src=folder/"input.hepta";src.write_bytes(raw)
        dst=folder/"complete-output.bin";work=folder/"complete-workspace.bin"
        epin=pin(exe.read_bytes())
        run,process=invoke([str(exe),str(src),str(dst),str(capacity),str(worksize),str(work)],folder/"process",20)
        receipt=json.loads(run.stdout)
        assert receipt["profile"]=="hepta.hia.aarch64-darwin-compact-compiler-observer.v1"
        assert receipt["source_unchanged"] and receipt["boundary_canaries_unchanged"]
        assert receipt["cpu_seconds"]==10 and receipt["file_bytes"]==16<<20 and receipt["descriptors"]==32 and receipt["core_bytes"]==0
        assert receipt["darwin_address_limit_claimed"] is False
        output=dst.read_bytes();scratch=work.read_bytes()
        assert len(output)==capacity and len(scratch)==worksize and src.read_bytes()==raw and pin(exe.read_bytes())==epin
        row={"name":label,"source":pin(raw),"output":pin(output),"workspace":pin(scratch),"receipt":receipt,"process":process}
        report["rows"].append(row);save()
        return receipt["return_u64"],output,scratch
    save()
    try:
        exe1,first=link("B1",b1);report["B1"]=first;save()
        size2,full2,work2=compile_call("B1-to-B2",exe1,source)
        assert size2==len(b1) and full2==full_cross
        b2=full2[:size2];(out/"B2.flat").write_bytes(b2)
        for offset,value in cross["aarch64_b1_receipt"]["workspace_header"].items():
            assert int.from_bytes(work2[int(offset):int(offset)+8],"little")==value,offset
        exe2,second=link("B2",b2);report["B2"]=second;save()
        size3,full3,work3=compile_call("B2-to-B3",exe2,source)
        assert size3==size2 and full3==full2 and work3==work2
        (out/"B3.flat").write_bytes(full3[:size3])
        for row in cross["selected_compile_cases"]:
            label=row["name"];raw=(inputs/(label+".input.bin")).read_bytes();expected=(inputs/(label+".output.bin")).read_bytes()
            assert pin(raw)==row["source"] and pin(expected)==row["output"]
            actual,whole,_=compile_call("selected-"+label,exe2,raw,capacity=row["capacity"])
            assert actual==row["return_u64"] and whole==expected,label
        returned,whole,scratch=compile_call("original-one-mib-output",exe2,source,1<<20,1<<20)
        assert returned==len(b1) and whole==full2 and scratch==work2
        for label,capacity,worksize in [("zero-output",0,1<<20),("zero-workspace",1<<20,0),("short-workspace",1<<20,(1<<20)-1)]:
            returned,whole,_=compile_call(label,exe2,source,capacity,worksize)
            assert returned==4294967294 and whole==b"\xa5"*capacity,label
        refusals=[]
        for label,capacity,worksize in [("negative","-1","0"),("leading-zero","00","0"),("output-limit","4194305","0"),("workspace-limit","512","1048577"),("compact-output-limit","1048577","0"),("retained-host4-zero-workspace","4194304","0"),("retained-host4-short-workspace","4194304","1048575")]:
            folder=out/("observer-"+label);folder.mkdir()
            dst=folder/"must-not-exist";work=folder/"workspace-must-not-exist"
            argv=[str(exe2),str(inputs/"compact-source.hepta"),str(dst),capacity,worksize,str(work)]
            r=subprocess.run(argv,capture_output=True,timeout=20)
            (folder/"stdout").write_bytes(r.stdout);(folder/"stderr").write_bytes(r.stderr)
            assert r.returncode==2 and not dst.exists() and not work.exists()
            refusals.append({"name":label,"argv":argv,"returncode":r.returncode,"stderr":pin(r.stderr)})

        def golden(label):
            row=cross["compiler_change_witnesses"][label]
            raw=(inputs/(label+".input.bin")).read_bytes()
            expected=(inputs/(label+".output.bin")).read_bytes()
            assert pin(raw)==row["source"] and pin(expected)==row["output"] and len(expected)==1<<20
            return raw,expected,row["return_u64"]
        changed_source,expected_d1,expected_size1=golden("encoder-D1")
        second_source,expected_d2,expected_size2=golden("encoder-D2")
        restored_source,expected_r1,expected_restore_size=golden("encoder-R1")
        assert second_source==changed_source and restored_source==source
        change=cross["changed_encoder_relation"]
        assert change["source"]==pin(source) and change["changed_source"]==pin(changed_source)
        start=source.index(b"\nfn "+change["wrapper"].encode("ascii")+b"(")
        end=source.index(b"\nend\n",start)
        old=change["before"].encode("ascii");new=change["after"].encode("ascii")
        section=source[start:end];assert section.count(old)==1 and change["count"]==1
        assert change["a64_sub_sp_immediate"]=={"before":0xD10103FF,"after":0xD10143FF,
            "frame_before":64,"frame_after":80,"frame_alignment":16,
            "all_fp_relative_accesses_and_epilogue_unchanged":True}
        assert old==b'{"value":3506504703}' and new==b'{"value":3506521087}'
        assert changed_source==source[:start]+section.replace(old,new)+source[end:]
        size_d1,full_d1,work_d1=compile_call("encoder-B-to-D1",exe2,changed_source)
        assert size_d1==expected_size1 and full_d1==expected_d1
        d1=full_d1[:size_d1];exe_d1,linked_d1=link("D1",d1)
        report["D1"]=linked_d1;save()
        size_d2,full_d2,work_d2=compile_call("encoder-D1-to-D2",exe_d1,changed_source)
        assert size_d2==expected_size2 and full_d2==expected_d2
        d2=full_d2[:size_d2];assert d1!=d2
        exe_d2,linked_d2=link("D2",d2);report["D2"]=linked_d2;save()
        size_d3,full_d3,work_d3=compile_call("encoder-D2-to-D3",exe_d2,changed_source)
        assert size_d3==size_d2 and full_d3==full_d2 and work_d3==work_d2
        (out/"D1.flat").write_bytes(d1);(out/"D2.flat").write_bytes(d2);(out/"D3.flat").write_bytes(full_d3[:size_d3])
        size_r1,full_r1,work_r1=compile_call("restore-D2-to-R1",exe_d2,source)
        assert size_r1==expected_restore_size and full_r1==expected_r1
        r1=full_r1[:size_r1];assert r1!=b1
        exe_r1,linked_r1=link("R1",r1);report["R1"]=linked_r1;save()
        size_r2,full_r2,work_r2=compile_call("restore-R1-to-R2",exe_r1,source)
        assert size_r2==len(b1) and full_r2==full2 and work_r2==work2
        (out/"R1.flat").write_bytes(r1);(out/"R2.flat").write_bytes(full_r2[:size_r2])
        appended,expected_appended,appended_size=golden("appended-f127")
        marker=(b'fn f127() -> (u64) effects() entry(b0)\nblock b0()\n'
                b'  v0:u64 = const() {"value":72623859790382856}\n  ret(v0)\nend\n')
        assert appended==source+marker
        assert cross["appended_compiler_counts"]=={"functions":128,"blocks":1536,"operations":8129}
        size_a1,full_a1,work_a1=compile_call("append-B-to-A1",exe2,appended)
        assert size_a1==appended_size and full_a1==expected_appended
        a1=full_a1[:size_a1];assert a1!=b1
        exe_a1,linked_a1=link("A1",a1);report["A1"]=linked_a1;save()
        size_a2,full_a2,work_a2=compile_call("append-A1-to-A2",exe_a1,appended)
        assert size_a2==size_a1 and full_a2==full_a1 and work_a2==work_a1
        size_ar,full_ar,work_ar=compile_call("append-A1-restore-base",exe_a1,source)
        assert size_ar==len(b1) and full_ar==full2 and work_ar==work2
        overflow,expected_overflow,overflow_return=golden("function-limit-129")
        returned,whole,_=compile_call("original-function-limit-129",exe2,overflow)
        assert returned==overflow_return==4294967295 and whole==expected_overflow==b"\xa5"*(1<<20)
        report["changed_encoder"]={"D1":pin(d1),"D2":pin(d2),"D3":pin(full_d3[:size_d3]),
            "D1_differs_D2":True,"D2_equals_D3":True,"whole_output_and_workspace_equal":True,
            "complete_source_inverse":change}
        report["restoration"]={"R1":pin(r1),"R2":pin(full_r2[:size_r2]),
            "R1_differs_base":True,"R2_equals_base":True,"whole_output_and_workspace_equal":True}
        report["appended_function"]={"A1":pin(a1),"A2":pin(full_a2[:size_a2]),
            "counts":cross["appended_compiler_counts"],"original_limits_retained":True,
            "selfcompile_equal":True,"restores_base":True,"129_functions_rejected":True}
        assert pin(packer.read_bytes())==packer_pin and pin(observer.read_bytes())==report["compiler_observer"]
        report.update(status="PASS",native_fixed_point_observed=True,native_fixed_point_qualified=True,
                      native_fixed_point_qualification_scope="original 1 MiB compact three generations, all retained selected controls, changed-encoder generations and restoration, appended f127 and original function limit",
                      three_generation_image=pin(b1),
                      whole_output_equal_bytes=len(full2),whole_scratch_equal_bytes=len(work2),
                      original_one_mib_host_profile_remains_unqualified=False,original_one_mib_profile_qualified=True,
                      output_capacity_bytes=1048576,workspace_capacity_bytes=1048576,observer_refusals=refusals,
                      elapsed_seconds=time.monotonic()-began)
    except BaseException as exc:
        report.update(status="FAIL",error=repr(exc),elapsed_seconds=time.monotonic()-began)
        save();raise
    save()
    print(json.dumps({"status":"PASS","native_fixed_point_observed":True,"three_generation_image":pin(b1),
                      "rows":len(report["rows"]),"observer_refusals":len(report["observer_refusals"]),
                      "report":pin((out/"OBSERVATION.json").read_bytes()),"elapsed_seconds":report["elapsed_seconds"],
                      "source_closure_qualified":True,"source_closure_scope":report["source_closure_scope"]}),flush=True)

if __name__=="__main__":main()
