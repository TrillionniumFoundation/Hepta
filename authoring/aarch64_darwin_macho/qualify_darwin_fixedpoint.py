"""Qualify the bounded Darwin ARM64 host4 fixed point with a complete HIA owner.

The selected current Mach-O owner has its complete source, both native target
images and every original full-buffer case bound before compiler execution.
This qualifies the explicit host4 fixed point, not a Darwin cold delivery or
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
        assert sum(m.size for m in members)<=64<<20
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
    source=(inputs/"host4-source.hepta").read_bytes()
    assert pin(source)=={"bytes":476437,"sha256":"79fde6b5c041ab0cff055b6eefe13737c8627c0de2a49681d5c2bb79def8bdc1"}
    b1=(inputs/"B1.flat").read_bytes()
    assert pin(b1)==cross["aarch64_b1"]
    full_cross=(inputs/"aarch64-b1.output.bin").read_bytes()
    assert pin(full_cross)==cross["aarch64_b1_complete_output"] and full_cross[:len(b1)]==b1
    assert len(full_cross)==4<<20 and full_cross[len(b1):]==b"\xa5"*((4<<20)-len(b1))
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
    observer=inputs/"darwin_host4_compiler_observer.c"
    assert pin(observer.read_bytes())=={"bytes":4766,"sha256":"68c298b369a38adf8344fbbf8eb89870e0a00629e6ce05515bfb7cdcd633d577"}
    relation=json.loads((inputs/"observer-relation.json").read_bytes())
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
    report={"schema":"hepta.hia.darwin-arm64-host4-current-owner-fixedpoint.v1",
            "status":"running","source_head":a.source_head,"source_tree":a.source_tree,
            "cross_report":pin(cross_raw),"archive":pin(a.archive.read_bytes()),
            "external_macho_owner_source_commit":profile["source_identity"]["head"],
            "external_macho_owner_complete_source_available":True,
            "current_macho_source_inputs":complete,"current_macho_profile":pin(profile_raw),
            "current_macho_original_41_buffers_rechecked":True,
            "source_closure_scope":"selected current Mach-O owner and host4 self-compiler",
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
    def compile_call(label,exe,raw,capacity=4<<20,worksize=1<<20):
        folder=out/label;folder.mkdir();src=folder/"input.hepta";src.write_bytes(raw)
        dst=folder/"complete-output.bin";work=folder/"complete-workspace.bin"
        epin=pin(exe.read_bytes())
        run,process=invoke([str(exe),str(src),str(dst),str(capacity),str(worksize),str(work)],folder/"process",20)
        receipt=json.loads(run.stdout)
        assert receipt["profile"]=="hepta.hia.aarch64-darwin-host4-compiler-observer.v1"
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
        for label,capacity,worksize in [("original-one-mib-output",1<<20,1<<20),("zero-output",0,1<<20),("zero-workspace",4<<20,0),("short-workspace",4<<20,(1<<20)-1)]:
            returned,whole,_=compile_call(label,exe2,source,capacity,worksize)
            assert returned==4294967294 and whole==b"\xa5"*capacity,label
        refusals=[]
        for label,capacity,worksize in [("negative","-1","0"),("leading-zero","00","0"),("output-limit","4194305","0"),("workspace-limit","512","1048577")]:
            folder=out/("observer-"+label);folder.mkdir()
            dst=folder/"must-not-exist";work=folder/"workspace-must-not-exist"
            argv=[str(exe2),str(inputs/"host4-source.hepta"),str(dst),capacity,worksize,str(work)]
            r=subprocess.run(argv,capture_output=True,timeout=20)
            (folder/"stdout").write_bytes(r.stdout);(folder/"stderr").write_bytes(r.stderr)
            assert r.returncode==2 and not dst.exists() and not work.exists()
            refusals.append({"name":label,"argv":argv,"returncode":r.returncode,"stderr":pin(r.stderr)})
        assert pin(packer.read_bytes())==packer_pin and pin(observer.read_bytes())==report["compiler_observer"]
        report.update(status="PASS",native_fixed_point_observed=True,native_fixed_point_qualified=True,
                      native_fixed_point_qualification_scope="bounded host4 three generations and original selected controls",
                      three_generation_image=pin(b1),
                      whole_output_equal_bytes=len(full2),whole_scratch_equal_bytes=len(work2),
                      original_one_mib_host_profile_remains_unqualified=True,observer_refusals=refusals,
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
