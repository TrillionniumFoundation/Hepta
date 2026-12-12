"""Execute supplied exact 5e52 ARM objects using unchanged independent observers.
No producer invocation. This separately identified audit qualifies finite subjects,
not a whole release, whole ABI, refinement, benchmark or installation permit.
"""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path,PurePosixPath
import argparse,io,json,os,platform,re,stat,sys,time,traceback,zipfile
START=time.monotonic()
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--mode",choices=("mac","android"),required=True)
p.add_argument("--bundle",type=Path,required=True)
p.add_argument("--bundle-sha256",required=True)
p.add_argument("--tools",type=Path,required=True)
p.add_argument("--tools-sha256",required=True)
p.add_argument("--method-sha256",required=True)
p.add_argument("--output",type=Path,required=True)
p.add_argument("--device-directory")
p.add_argument("--temp-directory",type=Path,required=True)
args=p.parse_args()
MODE=args.mode;WHOLE=90 if MODE=="mac" else 240;RESERVE=0 if MODE=="mac" else 45
DEADLINE=START+WHOLE;OUT=args.output.resolve()
SUPPORT=json.loads("[{\"path\":\"hepta/__init__.py\",\"bytes\":93,\"sha256\":\"43cd8172431b605cf0dde08fded7f88fce808aab7018b2b0158334c114ff7fec\",\"git_blob\":\"e6552fb9c70e53bf50f4887bfc1cbaa1ee0c7d5e\"},{\"path\":\"hepta/clang_capture.py\",\"bytes\":17604,\"sha256\":\"6934e8a2f2dc0c53c135f590dce48811d14482d4c1b9c30cd5083505bd93ea6a\",\"git_blob\":\"91cdfcda1e9ad21eb5c6489f29963088a686ebfe\"},{\"path\":\"hepta/darwin_capture.py\",\"bytes\":7394,\"sha256\":\"e7d081c40a9f85c7b77e7d46ed16177e82a05c424f15507f968238b0e250699c\",\"git_blob\":\"bb9d8ce76f6fe3a023bff02cf7b4151d4db89d61\"},{\"path\":\"tools/qualify_hia_macos_arm64_scalar.py\",\"bytes\":23156,\"sha256\":\"44035426b0179efa0c859db61a56534dfb6ad7500b9f1ff995adbe42e6090810\",\"git_blob\":\"952efca4642d7db4c26ad2dda8a9e11e2b3883f4\"},{\"path\":\"tools/qualify_hia_android_arm64_scalar.py\",\"bytes\":28288,\"sha256\":\"a965570b12710b2abc0354db1419eb6976047a3a00fd4c3d0b7d02e31d0699e5\",\"git_blob\":\"dc72653e3c856628febd938a22fea04d2d472cd3\"},{\"path\":\"tools/macos_arm64_scalar_observer.c\",\"bytes\":4669,\"sha256\":\"af05550d9f373322b668ca410124fcecf5ef3ae0965a71ceee54fe22b51705e3\",\"git_blob\":\"b113387bdaa13a83797507da1d1c9c879a1d238d\"},{\"path\":\"tools/macos_arm64_scalar_observer.S\",\"bytes\":1732,\"sha256\":\"5f1b9b777c5821d80205b826f1dc84eebd2b55c7a4a4ee82b6ad02525bf4f6f0\",\"git_blob\":\"2c3903c113cb84228e502e136d922519344a5291\"},{\"path\":\"tools/android_arm64_scalar_observer.c\",\"bytes\":8650,\"sha256\":\"f46a76065c632ba6e6aeedf91b188a4e919db687d67c70841b4952c924d71b08\",\"git_blob\":\"5a938aeffbdfb86c432f0d8ec9defc6779a353e6\"},{\"path\":\"tools/android_arm64_scalar_observer.S\",\"bytes\":2110,\"sha256\":\"2a449cd7c0f10fa6ae6f232feee20eb9b2731adcadc33fec16c7f3997643eb2f\",\"git_blob\":\"d2d8f543478e024f327d2dc10d490bdaae26b4d0\"},{\"path\":\"tools/android_arm64_scalar_link.ld\",\"bytes\":1492,\"sha256\":\"2ffc67e742725b167384334e5670ce534ef948eaff327da57145df9eaf5e0fa8\",\"git_blob\":\"ae5b7a6e9df69396a5cc8511c921d2063ead9061\"}]")
COMMIT="5e52a3f1f43f2de78d9ae132e8f6698a5c136e64"
TREE="3a85f6bcc36abb387b6e2a6a0a4de52fb92d251d"
ORIGINAL_RECORD_SHA="26112de372fc6d176d18500d637df6dd08c66dcb806f1e2316ea4c6ed4a323ba"
OUT.mkdir(mode=0o700,parents=False,exist_ok=False)
R={"schema":"hepta.audit.supplied-native-owner-arm-device.v1","status":"STARTED","mode":MODE,
   "producer_source_commit":COMMIT,"producer_source_tree":TREE,"python":sys.version,
   "platform":platform.platform(),"whole_timeout_seconds":WHOLE,"capture_cleanup_seconds":3,
   "cleanup_reserved_within_whole_seconds":RESERVE,
   "mac_whole_budget_is_new_audit_supervision":MODE=="mac",
   "new_method_uses_original_consumer_and_command_caps":True,
   "whole_deadline_enforcement":"cooperative local checks plus separately retained original h process supervision",
   "outer_terminal_required_for_qualification":True,
   "commands":[],"reemission_used":False,"native_owner_entries_by_this_method":0,
   "mcp_worker_generation_by_this_method":False,"native_requests":0,"native_invocations":0,
   "device_directory_created":False,"device_directory_creation_unknown":False,
   "device_cleanup_confirmed":False,"device_execution_terminal_observed":False,
   "whole_release_qualified":False,"whole_language_qualified":False,"refinement_proof":False,
   "whole_abi_formally_proved":False,"benchmark":False,"install_or_adoption_authorized":False,
   "fp_simd_qualified":False,"bionic_jni_app_qualified":False,"gpu_npu_qualified":False,
   "detached_descendant_containment":False,"prior_raw_receipt_continuity_proved":False,
   "producer_complete_tree_rechecked_on_device":False,
   "observer_support_scope":"ten exact published files, from the independently pinned subject bundle",
   "tool_scope":"selected actual binary bytes; OS, shared libraries, SDK and implicit runtime remain trusted"}
def require(value,message):
    if not value:raise ValueError(message)
def digest(raw):return sha256(raw).hexdigest()
def canonical(value):return (json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()
def remaining():
    value=DEADLINE-time.monotonic()
    require(value>0,"original declared whole method deadline")
    return value
def read_file(path,*,owned=True,maximum=5<<20):
    st=path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_nlink==1,"ordinary nonlinked file: "+str(path))
    if owned:require(st.st_uid==os.geteuid() and not st.st_mode&0o022,"owned non-shared-write file")
    require(st.st_size<=maximum,"bounded input file")
    raw=path.read_bytes();after=path.lstat()
    require((st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_nlink)==
            (after.st_dev,after.st_ino,after.st_mode,after.st_size,after.st_mtime_ns,after.st_nlink),
            "file changed during read")
    return raw
def file_hash(path):
    st=path.lstat();require(stat.S_ISREG(st.st_mode),"ordinary tool/file")
    h=sha256()
    with path.open("rb") as stream:
        while True:
            remaining();part=stream.read(1<<20)
            if not part:break
            h.update(part)
    after=path.lstat()
    require((st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns)==
            (after.st_dev,after.st_ino,after.st_mode,after.st_size,after.st_mtime_ns),
            "tool/file changed during hash")
    return h.hexdigest()
def write_new(path,raw):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with path.open("xb") as stream:stream.write(raw)
    path.chmod(0o600)
def save():
    R["wall_seconds"]=time.monotonic()-START
    temporary=OUT/"summary.json.tmp"
    temporary.write_bytes(canonical(R));temporary.replace(OUT/"summary.json")
def capture(label,argv,cap,*,private=False,cleanup=False):
    effective=min(cap,remaining()-(0 if cleanup else RESERVE)-3)
    require(effective>0,"no declared budget for command plus reserved cleanup")
    row={"label":label,"argv":argv,"declared_timeout_seconds":cap,
         "effective_timeout_seconds":effective,"status":"STARTED",
         "identity_output_omitted":private,"cleanup_phase":cleanup}
    R["commands"].append(row);save()
    begun=time.monotonic();out=err=b""
    try:
        result=run_bounded(argv,cwd=OUT,timeout=effective,stdout_limit=1<<20,stderr_limit=1<<16)
        out=result.raw_stdout if result.raw_stdout is not None else result.stdout.encode()
        err=result.raw_stderr if result.raw_stderr is not None else result.stderr.encode()
        row.update(status="COMPLETED",returncode=result.returncode,
                   stdout_total_bytes=len(out),stderr_total_bytes=len(err))
        require(time.monotonic()-begun<=effective,"command returned after original cap: "+label)
        remaining();require(result.returncode==0,"command failed: "+label)
        return result.stdout
    except BaseException as error:
        failure=getattr(error,"capture",None)
        if failure is not None:
            out,err=failure.stdout,failure.stderr
            row.update(returncode=failure.returncode,stdout_total_bytes=failure.stdout_total_bytes,
                       stderr_total_bytes=failure.stderr_total_bytes)
        row.update(status="REJECTED",error=type(error).__name__+": "+str(error),
                   capture_error=getattr(error,"capture_error",None))
        raise
    finally:
        row["wall_seconds"]=time.monotonic()-begun
        for stream,raw in (("stdout",out),("stderr",err)):
            retained=b"[device identity bytes deliberately omitted]\n" if private else raw
            write_new(OUT/(label+"."+stream),retained)
            row[stream+"_original_prefix_bytes"]=len(raw);row[stream+"_original_prefix_sha256"]=digest(raw)
            row[stream+"_retained_bytes"]=len(retained);row[stream+"_retained_sha256"]=digest(retained)
        save()
def tools_identity(document):
    names=("python","clang") if MODE=="mac" else ("python","clang","linker","adb")
    result={}
    require(document.get("schema")=="hepta.audit.supplied-arm-observer-tools.v1"
            and document.get("mode")==MODE,"explicit matching tools manifest")
    for name in names:
        row=document[name];path=Path(row["invocation_path"])
        require(path.is_absolute() and ".." not in path.parts,"absolute pre-observed tool")
        resolved=path.resolve(strict=True)
        require(str(resolved)==row["resolved_binary"] and file_hash(resolved)==row["sha256"],
                "preobserved actual tool changed: "+name)
        result[name]={"invocation_path":str(path),"resolved_binary":str(resolved),"sha256":row["sha256"]}
    require(str(Path(sys.executable).resolve())==result["python"]["resolved_binary"],
            "the current interpreter must equal the pre-observed Python")
    return result
def subjects():
    raw=read_file(args.bundle.resolve());require(digest(raw)==args.bundle_sha256,"exact supplied bundle")
    require(len(raw)<=5<<20,"bounded archive")
    payload={}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries=archive.infolist()
        require(1<=len(entries)<=128 and sum(x.file_size for x in entries)<=5<<20,"bounded fixed archive")
        require(len({x.filename for x in entries})==len(entries),"unique archive names")
        for entry in entries:
            name=entry.filename;parts=PurePosixPath(name)
            require(not parts.is_absolute() and ".." not in parts.parts and "\\" not in name
                and not entry.is_dir() and not entry.flag_bits&1
                and stat.S_ISREG(entry.external_attr>>16)
                and entry.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),"ordinary fixed archive member")
            data=archive.read(entry);require(len(data)==entry.file_size,"full member CRC and bytes")
            payload[name]=data
    manifest=json.loads(payload["bundle-manifest.json"])
    require(manifest["schema"]=="hepta.audit.5e52-retained-arm-subject-bundle.v1"
        and manifest["source_commit"]==COMMIT and manifest["source_tree"]==TREE
        and manifest["fixed_programs"]==11 and manifest["fixed_cases_per_target"]==868
        and manifest["observer_support"]==SUPPORT and manifest["prior_raw_receipt_continuity_proved"] is False,
        "fixed supplied source and finite subject scope")
    require(set(payload)==set(manifest["files"])|{"bundle-manifest.json"},"exact complete manifest membership")
    for name,row in manifest["files"].items():
        require(type(row["bytes"]) is int and len(payload[name])==row["bytes"]
                and digest(payload[name])==row["sha256"],"complete member hash: "+name)
    require(digest(payload["provenance/twenty-two-native-lowered-objects.json"])==ORIGINAL_RECORD_SHA,
            "original retained native-owner record identity")
    require(digest(payload["provenance/producer-source-manifest.json"])==
        "29b8e710f8bd6d478c0cf7717de9c98b4806a2028d7345f8d26d78d74f673ee3","original complete producer source identity")
    export=json.loads(payload["provenance/export-observation.json"])
    require(export["status"]=="EXPORTED_NO_TARGET_EXECUTION" and export["source_stable"] is True
        and export["retained_subjects_stable_during_export"] is True and export["reemission_used"] is False
        and export["producer_source_before"]==export["producer_source_after"]
        and export["producer_source_before"]["files"]==3201
        and export["producer_source_before"]["bytes"]==83486446,"actual full-source and subject export observation")
    for row in SUPPORT:
        name="support/"+row["path"]
        require(len(payload[name])==row["bytes"] and digest(payload[name])==row["sha256"],"exact original support")
        write_new(OUT/name,payload[name])
    support_root=OUT/"support";sys.path.insert(0,str(support_root))
    from tools import qualify_hia_macos_arm64_scalar as mac
    from tools import qualify_hia_android_arm64_scalar as android
    from hepta.clang_capture import run_bounded as bounded
    require(Path(mac.__file__).resolve()==support_root/"tools/qualify_hia_macos_arm64_scalar.py"
        and Path(android.__file__).resolve()==support_root/"tools/qualify_hia_android_arm64_scalar.py",
        "actual observer helper import origins")
    workload=mac.fixtures();frozen=mac.fixture_files()
    require(len(workload)==11 and len(frozen)==22 and sum(len(f["cases"]) for f in workload)==868,"fixed workload")
    for name,wanted in frozen.items():
        require(payload["fixtures/"+name]==wanted,"complete unchanged independent Core/case input")
        write_new(OUT/"fixtures"/name,wanted)
    original=json.loads(payload["provenance/twenty-two-native-lowered-objects.json"])
    selection=json.loads(payload["provenance/selection.json"])
    require(selection==manifest["original_native_selection"],"original native owners retained")
    require(len(manifest["subjects"])==22 and len(original["observations"])==22,"complete subjects and original observations")
    objects,texts,observations=[],[],[]
    for index,fixture in enumerate(workload):
        position=index*2+(0 if MODE=="mac" else 1);subject=manifest["subjects"][position]
        old=original["observations"][position];receipt=old["receipt"]
        name=fixture["name"];object_member="objects/"+MODE+"/"+name+".o";text_member="texts/"+MODE+"/"+name+".bin"
        target="arm64-apple-macos13" if MODE=="mac" else "aarch64-linux-android"
        require(subject["program"]==name and subject["mode"]==MODE and subject["target"]==target
            and subject["original_receipt_index"]==position and subject["object_member"]==object_member
            and subject["text_member"]==text_member and old["program"]==name and old["target"]==target,
            "exact ordered original target subjects")
        image,text=payload[object_member],payload[text_member]
        require(len(image)==subject["object_bytes"]==receipt["artifact_bytes"]
            and digest(image)==subject["object_sha256"]==receipt["artifact_sha256"]==old["artifact_sha256"]
            and len(text)==subject["text_bytes"]==receipt["text_bytes"]
            and digest(text)==subject["text_sha256"]==receipt["text_sha256"]
            and subject["canonical_core_sha256"]==receipt["core_sha256"]
            and subject["packet_sha256"]==original["packet_sha256"][position]
            and receipt["lowering_identity"]==selection["lowering_identity"]
            and receipt["container_identity"]==selection["container_identity"],
            "complete Core/object/text/owner correspondence")
        require(0<len(text)<=2464 and len(image)<=4096,"original scalar object bounds")
        actual=mac.macho_function(image,name,len(text)) if MODE=="mac" else android.elf_function(image,name,len(text))
        require(actual==text,"independently extracted exact supplied object text")
        path=OUT/(name+".o");write_new(path,image);objects.append(path);texts.append(text)
        observations.append(subject)
    R["bundle"]={"path":str(args.bundle.resolve()),"bytes":len(raw),"sha256":digest(raw),
        "manifest_sha256":digest(payload["bundle-manifest.json"]),"all_members_crc_and_hash_checked":True,
        "members":len(payload),"original_native_record_sha256":ORIGINAL_RECORD_SHA}
    R["subjects"]=observations;R["original_native_selection"]=selection
    R["producer_source_export"]=export
    R["fixed_fixture_sha256"]={n:digest(v) for n,v in frozen.items()}
    R["observer_support_before"]={r["path"]:file_hash(support_root/r["path"]) for r in SUPPORT}
    return raw,payload,manifest,mac,android,bounded,workload,texts,objects
def stable_inputs():
    require(read_file(args.bundle.resolve())==bundle_raw,"supplied bundle changed")
    require(read_file(args.tools.resolve())==tools_raw,"preobserved tool/device manifest changed")
    require(file_hash(Path(__file__).resolve())==args.method_sha256,"audit method changed")
    require(tools_identity(tool_document)==R["tools_before"],"actual tool binaries changed")
    R["observer_support_after"]={r["path"]:file_hash(OUT/"support"/r["path"]) for r in SUPPORT}
    require(R["observer_support_after"]==R["observer_support_before"],"exact observer/capture support changed")
    require(all(read_file(OUT/"fixtures"/n)==v for n,v in mac.fixture_files().items()),"original fixture files changed")
    after={name:file_hash(OUT/name) for name in R["artifacts_before"]}
    R["artifacts_after"]=after;require(after==R["artifacts_before"],"supplied object or observer artifact changed")
    remaining()
save()
try:
    require(sys.flags.optimize==0,"assertion optimization must remain disabled")
    require(all(re.fullmatch(r"[0-9a-f]{64}",s) for s in
        (args.bundle_sha256,args.tools_sha256,args.method_sha256)),"explicit SHA256 input identities")
    require(file_hash(Path(__file__).resolve())==args.method_sha256,"actual audited method")
    require(not any(k.startswith("HEPTA_HIA_") and v for k,v in os.environ.items()),"no ambient native producer selection")
    require((sys.platform=="darwin" and platform.machine()=="arm64" and sys.version_info>=(3,13))
        if MODE=="mac" else (sys.platform=="linux" and platform.machine()=="x86_64"),"actual matching existing host")
    require(args.device_directory is None if MODE=="mac" else
        bool(re.fullmatch(r"/data/local/tmp/hepta-hia-android-a6095-[a-z0-9-]{16,64}",args.device_directory or "")),
        "exact finite device directory only for Android")
    temporary=args.temp_directory.resolve(strict=True)
    st=temporary.lstat()
    require(stat.S_ISDIR(st.st_mode) and st.st_uid==os.geteuid() and stat.S_IMODE(st.st_mode)==0o700
        and temporary.parent==OUT.parent and temporary.name.startswith("tmp-"+MODE+"-"),
        "existing same-task private temporary directory")
    require(os.environ.get("TMPDIR")==str(temporary),"original launch must select this exact task TMPDIR")
    import tempfile
    require(Path(tempfile.gettempdir()).resolve()==temporary,"actual standard-library temporary path")
    require(not any(temporary.iterdir()),"fresh task temporary directory")
    space=os.statvfs(temporary)
    R["temporary_directory"]={"path":str(temporary),"mode":stat.S_IMODE(st.st_mode),
        "free_bytes_observed":space.f_bavail*space.f_frsize,"quota_or_reservation_guaranteed":False,
        "selected_by_original_launch_environment":True,
        "used_by_capture_and_inherited_by_compiler":True}
    tools_raw=read_file(args.tools.resolve());require(digest(tools_raw)==args.tools_sha256,"frozen tools metadata")
    tool_document=json.loads(tools_raw);R["tools_before"]=tools_identity(tool_document)
    R["tools_manifest_sha256"]=digest(tools_raw);R["method_sha256"]=args.method_sha256
    bundle_raw,payload,manifest,mac,android,run_bounded,workload,texts,objects=subjects()
    write_new(OUT/"fixture.inc",mac._fixture_include(workload,texts).encode())
    clang=R["tools_before"]["clang"]["invocation_path"]
    artifacts={path.name:file_hash(path) for path in objects}
    if MODE=="mac":
        sdk=Path(tool_document["sdk"]["path"])
        require(sdk.is_absolute() and ".." not in sdk.parts and sdk.is_dir(),
                "pre-observed active macOS SDK directory")
        R["sdk"]={"path":str(sdk),"resolved_path":str(sdk.resolve()),
            "version_preobserved":tool_document["sdk"]["version"],
            "complete_sdk_contents_hashed":False,"sdk_remains_trusted":True}
        for origin,name in (("tools/macos_arm64_scalar_observer.c","observer.c"),
                            ("tools/macos_arm64_scalar_observer.S","observer.S")):
            write_new(OUT/name,payload["support/"+origin])
        capture("compiler-version",[clang,"--version"],10)
        executable=OUT/"observer"
        capture("link-observer",[clang,"-std=c11","-O2","-Wall","-Wextra","-Werror","-arch","arm64",
            "-mmacosx-version-min=13.0","-isysroot",str(sdk),str(OUT/"observer.S"),str(OUT/"observer.c"),
            *map(str,objects),"-o",str(executable)],30)
        final=read_file(executable,maximum=16<<20)
        for fixture,code in zip(workload,texts):
            require(mac.macho_function(final,fixture["name"],len(code))==code,"whole linked supplied function bytes")
        for name in ("fixture.inc","observer.c","observer.S","observer"):artifacts[name]=file_hash(OUT/name)
        R["artifacts_before"]=artifacts;R["object_to_executable_text_equal"]=True
        R["native_requests"]=1;R["native_invocations"]=None;save()
        output=capture("native-observer",[str(executable)],20)
        R["native_invocations"]=1;R["device_execution_terminal_observed"]=True
        R["observation"]=mac.validate_observer(output,workload,texts,True)
        R["loaded_mapping_permissions_observed"]=True
        stable_inputs();R.update(status="PASS",source_tests_executed=0,finite_subjects_qualified=True)
    else:
        linker=R["tools_before"]["linker"]["invocation_path"];adb=R["tools_before"]["adb"]["invocation_path"]
        expected=tool_document["device"];transport=expected["transport_id"]
        require(type(transport) is int and transport>0,"pre-observed unique device transport")
        adb_device=[adb,"-t",str(transport)]
        def device_binding(phase,cleanup=False):
            raw=capture("device-"+phase+"-list",[adb,"devices","-l"],5,private=True,cleanup=cleanup)
            online=[line.split() for line in raw.splitlines() if len(line.split())>=2 and line.split()[1]=="device"]
            require(len(online)==1 and "transport_id:"+str(transport) in online[0],"same unique online transport")
            boot=capture("device-"+phase+"-boot",adb_device+["shell","cat","/proc/sys/kernel/random/boot_id"],5,private=True,cleanup=cleanup).strip()
            fingerprint=capture("device-"+phase+"-build",adb_device+["shell","getprop","ro.build.fingerprint"],5,private=True,cleanup=cleanup).strip()
            binding=digest((online[0][0]+"\0"+boot+"\0"+fingerprint).encode())
            require(binding==expected["binding_sha256"],"same explicit device boot and build")
            return {"transport_id":transport,"binding_sha256":binding,"properties":expected["properties"],"serial_exposed":False}
        R["device_before"]=device_binding("before")
        R["device_features"]=android.require_shell_v2_feature(capture("device-features",adb_device+["features"],5))
        capture("compiler-version",[clang,"--version"],5);capture("linker-version",[linker,"--version"],5)
        for origin,name in (("tools/android_arm64_scalar_observer.c","observer.c"),
            ("tools/android_arm64_scalar_observer.S","observer.S"),("tools/android_arm64_scalar_link.ld","link.ld")):
            write_new(OUT/name,payload["support/"+origin])
        flags=["--target=aarch64-linux-gnu","-ffixed-x18","-mgeneral-regs-only","-ffreestanding",
            "-nostdinc","-fno-builtin","-fno-stack-protector","-fno-pie","-fno-asynchronous-unwind-tables",
            "-fno-unwind-tables","-O2","-Wall","-Wextra","-Werror","-std=c11"]
        capture("compile-c",[clang,*flags,"-c","observer.c","-o","observer-c.o"],35)
        capture("compile-assembly",[clang,"--target=aarch64-linux-gnu","-c","observer.S","-o","observer-s.o"],35)
        executable=OUT/"observer.elf"
        capture("link",[linker,"-m","aarch64linux","-static","-z","noexecstack","-z","max-page-size=65536",
            "-T","link.ld","observer-c.o","observer-s.o",*[p.name for p in objects],"-o",str(executable)],45)
        final=read_file(executable,maximum=16<<20)
        for fixture,code in zip(workload,texts):
            require(android.elf_function(final,fixture["name"],len(code),executable=True)==code,"whole linked supplied function bytes")
        for name in ("fixture.inc","observer.c","observer.S","link.ld","observer-c.o","observer-s.o","observer.elf"):
            artifacts[name]=file_hash(OUT/name)
        R["artifacts_before"]=artifacts;R["object_to_executable_text_equal"]=True
        R["declared_elf_segments_checked"]=True;R["loaded_mapping_permissions_observed"]=False
        target=args.device_directory+"/observer.elf";R["device_directory"]=args.device_directory
        R["device_directory_creation_unknown"]=True;save()
        capture("device-mkdir",adb_device+["shell","mkdir","-m","700",args.device_directory],5)
        R["device_directory_created"]=True;R["device_directory_creation_unknown"]=False;save()
        capture("device-push",adb_device+["push",str(executable),target],15)
        capture("device-chmod",adb_device+["shell","chmod","700",target],5)
        def device_artifact(phase):
            row=capture("device-"+phase+"-sha256",adb_device+["shell","sha256sum",target],5).split()
            require(row==[artifacts["observer.elf"],target],"exact full supplied-subject executable on device")
            return row[0]
        R["device_artifact_before"]=device_artifact("before")
        R["native_requests"]=1;R["native_invocations"]=None
        R["native_transport"]="adb shell -T with observed shell_v2 remote exit status"
        R["observer_own_resource_limits"]={"cpu_seconds":10,"stack_bytes":8388608,"core_bytes":0,
            "wall_alarm_seconds":20,"set_and_readback_required":True};save()
        output=capture("native",adb_device+["shell","-T",target],20)
        R["native_invocations"]=1;R["device_execution_terminal_observed"]=True
        R["observation"]=android.validate_android_observer(output,workload,texts)
        R["device_artifact_after"]=device_artifact("after");R["status"]="OBSERVATIONS_COMPLETE"
except BaseException as error:
    R.update(status="FAIL",error=type(error).__name__+": "+str(error),traceback=traceback.format_exc())
finally:
    if MODE=="android":
        if R["device_directory_created"]:
            R["cleanup_status"]="STARTED"
            try:
                R["device_after"]=device_binding("cleanup",cleanup=True)
                capture("device-remove-own-file",adb_device+["shell","rm","-f",target],5,cleanup=True)
                capture("device-remove-own-directory",adb_device+["shell","rmdir",args.device_directory],5,cleanup=True)
                R.update(device_cleanup_confirmed=True,cleanup_status="CONFIRMED")
            except BaseException as error:
                R.update(cleanup_status="NOT_CONFIRMED",cleanup_error=type(error).__name__+": "+str(error))
                if R["status"]=="OBSERVATIONS_COMPLETE":R.update(status="FAIL",error="known-created own-directory cleanup not confirmed")
        else:
            R["cleanup_status"]="NOT_OWNED_CREATION_UNKNOWN" if R["device_directory_creation_unknown"] else "NOT_CREATED"
        if R["status"]=="OBSERVATIONS_COMPLETE":
            try:
                stable_inputs();R.update(status="PASS",finite_subjects_qualified=True,source_tests_executed=0)
            except BaseException as error:
                R.update(status="FAIL",error=type(error).__name__+": "+str(error),traceback=traceback.format_exc())
    save()
print(json.dumps({"status":R["status"],"mode":MODE,"native_requests":R["native_requests"],
    "native_invocations":R["native_invocations"],"wall_seconds":R["wall_seconds"],
    "summary":str(OUT/"summary.json"),"error":R.get("error")},sort_keys=True),flush=True)
raise SystemExit(0 if R["status"]=="PASS" else 1)
