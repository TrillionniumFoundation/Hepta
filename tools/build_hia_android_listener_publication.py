#!/usr/bin/env python3
"""Build exclusive listener publication v3 as a real upgrade of the frozen original APK.

All native C/object/ELF business bytes are rebuilt normally and must equal the
original a0fc ELF in full. The historical business authority asset stays exact;
a separate manifest binds this new Java observer. Reuse an explicitly supplied
existing private debug keystore and verify the original certificate on both
APKs. This command never installs, calls ADB, starts a LAN listener or executes
the target. Missing historical requests are refused, never recomputed.
"""
from __future__ import annotations
import argparse
from hashlib import sha1,sha256
import json
import os
from pathlib import Path,PurePosixPath
import signal
import stat
import subprocess
import sys
import time
import traceback
import types
import zipfile

ROOT=Path(__file__).resolve().parents[1]
FIELDS=("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")
SOURCE_PATHS=("tools/build_hia_android_listener_publication.py","tools/hia_android_listener_recovery.py",
              "tools/hia_android_listener_publication.py",
              "tools/build_hia_android_aarch64_app.py","tools/hia_android_aarch64_bridge.py",
              "tools/hia_android_aarch64_sources.py","examples/hia_android_aarch64/retained/caller.c",
              "examples/hia_android_aarch64/retained/MainActivity.java",
              "examples/hia_android_aarch64/retained/AndroidManifest.xml",
              "examples/hia_android_aarch64/APP_SOURCE_PINS.json",
              "examples/hia_android_aarch64/listener_v2/HiaListenerState.java",
              "examples/hia_android_aarch64/listener_v2/RECOVERY_INVENTORY.json",
              "examples/hia_android_aarch64/listener_v3/HiaListenerPublication.java")


def need(ok,why):
    if not ok:raise ValueError("Android APK build: "+why)


def pin(raw):
    return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()


def read_file(path,limit,*,retain=True):
    path=Path(path)
    fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and 0<=before.st_size<=limit,"bounded ordinary input")
        h=sha256();git=sha1(b"blob "+str(before.st_size).encode()+b"\0");chunks=[];size=0
        while True:
            block=os.read(fd,min(65536,limit+1-size))
            if not block:break
            size+=len(block);need(size<=limit,"input byte bound");h.update(block);git.update(block)
            if retain:chunks.append(block)
        after=os.fstat(fd);terminal=path.lstat();physical={key:getattr(before,key) for key in FIELDS}
        need(size==before.st_size and all(physical[k]==getattr(after,k)==getattr(terminal,k) for k in FIELDS),
             "full input changed across descriptor/path read")
        return (b"".join(chunks) if retain else None),{"bytes":size,"sha256":h.hexdigest(),
                "git_blob":git.hexdigest(),"mode":stat.S_IMODE(before.st_mode),"physical":physical}
    finally:os.close(fd)


def source_admission(root,manifest_path,expected_sha256):
    root=Path(root)
    need(root.is_absolute() and root.resolve(strict=True)==root and
         stat.S_ISDIR(root.lstat().st_mode),"ordinary physical source root")
    root_before={key:getattr(root.lstat(),key) for key in FIELDS}
    raw,manifest_pin=read_file(manifest_path,1<<20)
    need(type(expected_sha256) is str and len(expected_sha256)==64 and
         pin(raw)["sha256"]==expected_sha256,"frozen source manifest bytes")
    manifest=json.loads(raw)
    need(set(manifest)=={"schema","parent_app_source","parent_observer_source","recovery_only",
                         "old_unknown_preserved","parent_listener_source","files"} and
         manifest["schema"]=="hepta.hia.android-listener-publication-source.v3" and
         manifest["parent_app_source"]=="a0fc5746d7866b01cb0823b2e6aea02f27172a83" and
         manifest["parent_observer_source"]=="9ff5abc56614b7b12e81bf90bcd05a7806463a7e" and
         manifest["parent_listener_source"]=="7d8c1a077bc055b01d11e89507b6e7f0998d2487" and
         manifest["recovery_only"] is True and manifest["old_unknown_preserved"] is True and
         type(manifest["files"]) is dict and set(manifest["files"])==set(SOURCE_PATHS),
         "closed source inventory and exact parents")
    actual={}
    for name in SOURCE_PATHS:
        p=PurePosixPath(name)
        need(not p.is_absolute() and ".." not in p.parts,"source path")
        cursor=Path(root)
        for component in p.parts[:-1]:
            cursor=cursor/component;need(stat.S_ISDIR(cursor.lstat().st_mode),"ordinary source directory")
        _,row=read_file(Path(root)/name,1<<20,retain=False)
        wanted=manifest["files"][name]
        need(type(wanted) is dict and set(wanted)=={"bytes","sha256","git_blob","mode"}
             and type(wanted["bytes"]) is int and type(wanted["mode"]) is int
             and {k:row[k] for k in wanted}==wanted,"full source bytes/blob/mode")
        actual[name]=row
    need(all(getattr(root.lstat(),key)==value for key,value in root_before.items()),"source root changed")
    return manifest,{"manifest":manifest_pin,"root_physical":root_before,"files":actual}


class Gate:
    def __init__(self,output,env):
        self.output=output;self.env=env
        self.report={"schema":"hepta.hia.android-listener-publication-apk-build.v3","status":"started",
            "passed":False,"built":False,"debug_signed":False,"commands":[],
            "claims":{"physical_device_execution":False,"android_installed":False,
                      "lan_recovery_qualified":False,"whole_native_delivery_qualified":False,
                      "business_host_compiler":False,"self_hosted_android_compiler":False,
                      "old_sequence_24_settled":False,"new_native_execution_permitted":False}}
        self.save()
    def save(self):
        temp=self.output/"REPORT.next";temp.write_bytes(canonical(self.report));os.replace(temp,self.output/"REPORT.json")
    def run(self,label,argv,*,seconds=120,stdout_limit=4<<20,stderr_limit=1<<20):
        folder=self.output/"commands"/f"{len(self.report['commands']):03}-{label}";folder.mkdir(parents=True)
        argv=[str(x) for x in argv];intent={"argv":argv,"cwd":str(self.output),"seconds":seconds,
            "cleanup_seconds":3,"stdout_limit":stdout_limit,"stderr_limit":stderr_limit}
        (folder/"INTENT.json").write_bytes(canonical(intent));start=time.monotonic_ns()
        proc=subprocess.Popen(argv,cwd=self.output,env=self.env,stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        timed_out=False;cleanup_error=None;out=err=b""
        try:
            try:out,err=proc.communicate(timeout=seconds)
            except subprocess.TimeoutExpired:
                timed_out=True
                try:os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                try:out,err=proc.communicate(timeout=3)
                except subprocess.TimeoutExpired as failure:
                    out=failure.output or b"";err=failure.stderr or b"";cleanup_error="cleanup timeout"
        finally:
            ended=time.monotonic_ns();echild=False
            if proc.returncode is not None:
                try:os.waitpid(-1,os.WNOHANG)
                except ChildProcessError:echild=True
            (folder/"stdout").write_bytes(out);(folder/"stderr").write_bytes(err)
            record={**intent,"started_ns":start,"ended_ns":ended,"elapsed_ns":ended-start,
                "returncode":proc.returncode,"timed_out":timed_out,"terminal_echild":echild,
                "cleanup_error":cleanup_error,"stdout":pin(out),"stderr":pin(err)}
            (folder/"RESULT.json").write_bytes(canonical(record));self.report["commands"].append(record);self.save()
        need(not timed_out and cleanup_error is None and proc.returncode==0 and echild and
             len(out)<=stdout_limit and len(err)<=stderr_limit,label+" command failed")
        return out


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-manifest",type=Path,required=True)
    ap.add_argument("--source-manifest-sha256",required=True)
    ap.add_argument("--linux-artifact",type=Path,required=True)
    ap.add_argument("--sdk",type=Path,required=True)
    ap.add_argument("--java-home",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--original-build-archive",type=Path,required=True)
    ap.add_argument("--reuse-debug-keystore",type=Path,required=True)
    args=ap.parse_args(argv)
    need(sys.flags.isolated==1 and sys.dont_write_bytecode and sys.flags.optimize==0,"isolated -I -B source execution")
    output=args.output.resolve();need(output!=ROOT and ROOT not in output.parents,"independent output")
    output.mkdir(parents=True,mode=0o700,exist_ok=False)
    env=dict(os.environ);env["JAVA_HOME"]=str(args.java_home.resolve())
    env["PATH"]=str(args.java_home.resolve()/"bin")+os.pathsep+env.get("PATH","")
    gate=Gate(output,env);report=gate.report
    try:
        manifest,source=source_admission(ROOT,args.source_manifest,args.source_manifest_sha256)
        report["source"]=source;report["source_manifest"]=manifest;gate.save()
        # Execute only the captured, already admitted helper bytes, without
        # probing a mutable package namespace or any bytecode cache.
        package=types.ModuleType("hia_android_build_capsule");package.__path__=[]
        sys.modules[package.__name__]=package
        captured={}
        for stem in ("hia_android_aarch64_bridge","hia_android_aarch64_sources","hia_android_listener_recovery","hia_android_listener_publication"):
            path=ROOT/"tools"/(stem+".py");raw,row=read_file(path,1<<20)
            need(row==source["files"]["tools/"+stem+".py"],"admitted helper capture")
            qualified=package.__name__+"."+stem;module=types.ModuleType(qualified)
            module.__file__=str(path);module.__package__=package.__name__
            sys.modules[qualified]=module;setattr(package,stem,module)
            exec(compile(raw,str(path),"exec"),module.__dict__);captured[stem]=module
        bridge=captured["hia_android_aarch64_bridge"];recipes=captured["hia_android_aarch64_sources"]
        recovery=captured["hia_android_listener_publication"]
        original_archive,original_archive_pin=read_file(args.original_build_archive,2<<20)
        originals,original_binding=recovery.original_build(original_archive)
        report["original_build"]=original_binding
        recovery_path=ROOT/"examples/hia_android_aarch64/listener_v2/RECOVERY_INVENTORY.json"
        recovery_raw,recovery_pin=read_file(recovery_path,1<<20)
        need(recovery_pin==source["files"][str(recovery_path.relative_to(ROOT))],"admitted recovery inventory")
        recovery.recovery_inventory(recovery_raw)
        helper_path=ROOT/"examples/hia_android_aarch64/listener_v2/HiaListenerState.java"
        helper_raw,helper_pin=read_file(helper_path,1<<20)
        need(helper_pin==source["files"][str(helper_path.relative_to(ROOT))],"admitted listener state source")
        publication_path=ROOT/"examples/hia_android_aarch64/listener_v3/HiaListenerPublication.java"
        publication_raw,publication_pin=read_file(publication_path,1<<20)
        need(publication_pin==source["files"][str(publication_path.relative_to(ROOT))],"admitted immutable publication source")
        key=args.reuse_debug_keystore
        need(key.is_absolute() and key.resolve(strict=True)==key,"explicit ordinary existing signing key")
        _,key_pin=read_file(key,1<<20,retain=False)
        need(key_pin["mode"]==0o600 and key_pin["physical"]["st_nlink"]==1 and
             key_pin["physical"]["st_uid"]==os.getuid() and key_pin["bytes"]>0,"private original key custody")
        report["signing_key"]={"selected_path":str(key),**key_pin}
        artifact,artifact_pin=read_file(args.linux_artifact,2<<20)
        selected,parent=bridge.original_inputs(artifact);report["original_linux"]=parent
        retained={name:read_file(ROOT/"examples/hia_android_aarch64/retained"/name,1<<20)[0]
                  for name in ("caller.c","MainActivity.java","AndroidManifest.xml")}
        generated=recipes.generate(selected,retained)
        historical=json.loads(originals["assets/android-manifest.json"])
        need(generated["MainActivity.java"]==originals["MainActivity.java"] and
             generated["AndroidManifest.xml"]==originals["AndroidManifest.xml"],"whole original normal Java/XML author")
        for name in ("runtime.c","observer.c","link.ld","business.o"):
            need(pin(generated[name])==historical["generated_sources"][name],"complete original native author source")
        generated["MainActivity.java"]=recovery.java_source(generated["MainActivity.java"],recovery_raw)
        generated["AndroidManifest.xml"]=recovery.android_manifest(generated["AndroidManifest.xml"])
        generated["HiaListenerState.java"]=helper_raw
        generated["HiaListenerPublication.java"]=publication_raw
        report["generated"]={n:pin(v) for n,v in generated.items()}
        for name,raw in generated.items():(output/name).write_bytes(raw)
        (output/"original-core.json").write_bytes(selected["core.json"])
        (output/"original-object.json").write_bytes(selected["object.json"])
        (output/"original-input-execution.json").write_bytes(selected["input-execution.json"])
        (output/"original-SCENARIO.json").write_bytes(selected["SCENARIO.json"])
        ndk=args.sdk/"ndk/28.2.13676358/toolchains/llvm/prebuilt/darwin-x86_64/bin"
        build=args.sdk/"build-tools/34.0.0";jar=args.sdk/"platforms/android-34/android.jar"
        java=args.java_home/"bin"
        tools={"driver":ndk/"aarch64-linux-android26-clang","compiler":ndk/"clang",
               "linker":ndk/"ld.lld","readelf":ndk/"llvm-readelf","javac":java/"javac",
               "java":java/"java","keytool":java/"keytool","aapt2":build/"aapt2",
               "d8":build/"d8","zipalign":build/"zipalign","apksigner":build/"apksigner",
               "android.jar":jar,"d8.jar":build/"lib/d8.jar","apksigner.jar":build/"lib/apksigner.jar"}
        tool_pins={}
        for name,path in tools.items():
            real=path.resolve(strict=True);_,row=read_file(real,512<<20,retain=False)
            tool_pins[name]={"selected_path":str(path),"resolved_path":str(real),**row}
        report["tools"]=tool_pins
        flags=["-std=c11","-O2","-fPIE","-ffreestanding","-fno-builtin","-fno-stack-protector",
               "-fvisibility=hidden","-fno-unwind-tables","-fno-asynchronous-unwind-tables"]
        for name in ("observer","runtime"):
            preprocessed=gate.run("preprocess-"+name,[tools["driver"],*flags,"-E","-P",output/(name+".c")])
            need(0<len(preprocessed)<=4<<20,"complete bounded caller preprocessing")
            (output/(name+".i")).write_bytes(preprocessed)
            gate.run("compile-"+name,[tools["driver"],*flags,"-c",output/(name+".i"),"-o",output/(name+".o")])
        binary_path=output/"libhia_sha_v9.so"
        gate.run("link",[tools["driver"],*flags,"-pie","-nostdlib","-Wl,--no-dynamic-linker",
            "-Wl,-e,_start","-Wl,--no-undefined","-Wl,-Bsymbolic","-Wl,-z,max-page-size=16384",
            "-Wl,-z,common-page-size=16384","-Wl,-z,noexecstack","-Wl,--build-id=none",
            "-Wl,-T,"+str(output/"link.ld"),output/"business.o",output/"observer.o",output/"runtime.o",
            "-o",binary_path])
        binary,binary_pin=read_file(binary_path,64<<20)
        image=bridge.inspect_android(binary,selected["core.o"]);report["image"]=image
        need(binary==originals["libhia_sha_v9.so"] and image==historical["images"]["9"],
             "normal NDK rebuild must equal the complete original ELF and image declaration")
        gate.run("readelf",[tools["readelf"],"-h","-l","-S","-s",binary_path])
        assets=output/"assets";assets.mkdir();classes=output/"classes";classes.mkdir();dex=output/"dex";dex.mkdir()
        app_raw=originals["assets/android-manifest.json"]
        observer_raw=recovery.application(app_raw,generated["MainActivity.java"],helper_raw,recovery_raw,
                                          args.source_manifest_sha256,publication_raw)
        (assets/"android-manifest.json").write_bytes(app_raw)
        (assets/"listener-observer.json").write_bytes(observer_raw)
        (assets/"recovery-inventory.json").write_bytes(recovery_raw)
        report["current_listener_observer"]=pin(observer_raw)
        report["historical_authority_source_is_current"]=False
        gate.run("javac",[tools["javac"],"-source","8","-target","8","-encoding","UTF-8","-classpath",jar,
                          "-d",classes,output/"MainActivity.java",output/"HiaListenerState.java",output/"HiaListenerPublication.java"])
        class_files=sorted(classes.rglob("*.class"));need(1<=len(class_files)<=32,"complete Java class count")
        gate.run("d8",[tools["d8"],"--min-api","26","--lib",jar,"--output",dex,*class_files])
        need([p.name for p in dex.iterdir()]==["classes.dex"],"single complete dex")
        resources=output/"resources.apk"
        gate.run("aapt2",[tools["aapt2"],"link","-o",resources,"-I",jar,"--manifest",output/"AndroidManifest.xml",
                          "--min-sdk-version","26","--target-sdk-version","34","-A",assets])
        unsigned=output/"unsigned.apk"
        with zipfile.ZipFile(resources) as incoming,zipfile.ZipFile(unsigned,"w",compression=zipfile.ZIP_DEFLATED) as z:
            for info in incoming.infolist():z.writestr(info,incoming.read(info))
            z.writestr("classes.dex",read_file(dex/"classes.dex",8<<20)[0])
            info=zipfile.ZipInfo("lib/arm64-v8a/libhia_sha_v9.so");info.external_attr=0o100755<<16
            info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,binary)
        aligned=output/"aligned.apk";gate.run("zipalign",[tools["zipalign"],"-f","-p","4",unsigned,aligned])
        original_apk=output/"original-signed-a0fc.apk"
        original_apk.write_bytes(originals["hia-android-v9.apk"]);original_apk.chmod(0o400)
        original_signature=gate.run("verify-original-apk",
            [tools["apksigner"],"verify","--verbose","--print-certs",original_apk])
        recovery.signature(original_signature)
        final=output/"hia-android-listener-recovery-v3.apk"
        gate.run("apksigner",[tools["apksigner"],"sign","--ks",key,"--ks-pass","pass:android",
            "--key-pass","pass:android","--out",final,aligned])
        current_signature=gate.run("verify-apk",
            [tools["apksigner"],"verify","--verbose","--print-certs",final])
        need(recovery.signature(current_signature)==recovery.signature(original_signature),"same original signer")
        report["debug_signed"]=True
        report["signature"]={"certificate_sha256":recovery.CERTIFICATE_SHA256,
            "original_full_verification":pin(original_signature),"current_full_verification":pin(current_signature),
            "new_key_created":False,"version_code":3}
        apk,apk_pin=read_file(final,32<<20)
        with zipfile.ZipFile(final) as z:
            names=z.namelist();need(len(names)==len(set(names)),"unique APK entries")
            members={n:pin(z.read(n)) for n in names}
            need(z.read("lib/arm64-v8a/libhia_sha_v9.so")==binary and
                 z.read("assets/android-manifest.json")==app_raw and
                 z.read("assets/listener-observer.json")==observer_raw and
                 z.read("assets/recovery-inventory.json")==recovery_raw,
                 "complete packaged native, historical authority and current observer binding")
            need([n for n in names if n.startswith("lib/")]==["lib/arm64-v8a/libhia_sha_v9.so"],"one explicit native image")
        need(read_file(key,1<<20,retain=False)[1]==key_pin,"original private signing key unchanged")
        need(read_file(args.original_build_archive,2<<20)[1]==original_archive_pin and
             read_file(original_apk,32<<20)[0]==originals["hia-android-v9.apk"],"original signed package stable")
        need(read_file(binary_path,64<<20)[1]==binary_pin and read_file(args.linux_artifact,2<<20)[1]==artifact_pin,
             "original and final image terminal physical binding")
        need(source_admission(ROOT,args.source_manifest,args.source_manifest_sha256)[1]==source,"source terminal binding")
        for name,path in tools.items():
            old=tool_pins[name];real=path.resolve(strict=True)
            need(str(real)==old["resolved_path"] and read_file(real,512<<20,retain=False)[1]==
                 {k:v for k,v in old.items() if k not in {"selected_path","resolved_path"}},"tool terminal bytes/physical binding")
        report.update(status="PASS_BUILD",passed=True,built=True,apk={"path":str(final),**apk_pin},
            apk_members=members,application=pin(app_raw),sources_unchanged=True,tools_unchanged=True,
            complete_original_native_bytes_equal=True,original_certificate_equal=True,
            original_key_unchanged=True,original_nine_recovery_only=True)
    except BaseException as error:
        report.update(status="FAIL",error=type(error).__name__+": "+str(error),traceback=traceback.format_exc());raise
    finally:gate.save()
    print(json.dumps({"status":report["status"],"apk":report["apk"],"claims":report["claims"]},sort_keys=True))
    return 0


if __name__=="__main__":raise SystemExit(main())
