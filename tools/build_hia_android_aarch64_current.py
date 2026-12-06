#!/usr/bin/env python3
"""Build a separate Android APK using a newly current-direct-emitted A64 object.

The original frozen Linux artifact supplies business Core and unchanged finite
host fixtures. Current direct emission is a separate denied-process interpreter;
NDK compiles only the allocator and observer and links that new object. The
package identity is independent. No device, ADB or network operation occurs.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import traceback
import zipfile
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,""):sys.path.insert(0,str(ROOT))
from tools.hia_android_aarch64_current import (
    PROFILE,canonical,current_sources,load_helpers,need,pin,read_file,selected_package,source_admission)


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-manifest",type=Path,required=True)
    ap.add_argument("--source-manifest-sha256",required=True)
    ap.add_argument("--linux-artifact",type=Path,required=True)
    ap.add_argument("--workspace-archive",type=Path)
    ap.add_argument("--workspace-archive-sha256")
    ap.add_argument("--package-suffix")
    ap.add_argument("--sdk",type=Path,required=True)
    ap.add_argument("--java-home",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--debug-sign",action="store_true")
    args=ap.parse_args(argv)
    need((args.workspace_archive is None)==(args.workspace_archive_sha256 is None),"complete native workspace input selection")
    package=selected_package(native_workspace=args.workspace_archive is not None,suffix=args.package_suffix)
    need(sys.flags.isolated==1 and sys.dont_write_bytecode and sys.flags.optimize==0,"isolated -I -B source execution")
    output=args.output.resolve();need(output!=ROOT and ROOT not in output.parents,"independent output")
    output.mkdir(parents=True,mode=0o700,exist_ok=False)
    env=dict(os.environ);env["JAVA_HOME"]=str(args.java_home.resolve())
    env["PATH"]=str(args.java_home.resolve()/"bin")+os.pathsep+env.get("PATH","")
    manifest,source,texts=source_admission(ROOT,args.source_manifest,args.source_manifest_sha256)
    helpers=load_helpers(ROOT,texts)
    gate=helpers["build_hia_android_aarch64_app"].Gate(output,env);report=gate.report
    report["schema"]=PROFILE+".build";report["package"]=package
    report["claims"]["current_direct_object_emitted"]=False
    report["claims"]["foreground_reference_only"]=True
    try:
        manifest,source,texts=source_admission(ROOT,args.source_manifest,args.source_manifest_sha256)
        report["source"]=source;report["source_manifest"]=manifest;gate.save()
        captured=load_helpers(ROOT,texts)
        bridge=captured["hia_android_aarch64_bridge"];recipes=captured["hia_android_aarch64_sources"]
        artifact,artifact_pin=read_file(args.linux_artifact,2<<20)
        selected,parent=bridge.original_inputs(artifact);report["original_linux"]=parent
        business_core=selected["core.json"];workspace_binding=None;workspace_identity=None;workspace_arguments=[]
        if args.workspace_archive is not None:
            workspace_raw,workspace_identity=read_file(args.workspace_archive,4<<20)
            workspace_input=captured["hia_android_workspace_input"].admit(workspace_raw,
                archive_sha256=args.workspace_archive_sha256,manifest_sha256=args.source_manifest_sha256,manifest=manifest)
            business_core=workspace_input["core"];workspace_binding=workspace_input["binding"]
            workspace_path=output/"native-workspace-input.zip";workspace_path.write_bytes(workspace_raw)
            workspace_arguments=["--workspace-archive",workspace_path,"--workspace-archive-sha256",args.workspace_archive_sha256]
            report["native_workspace"]=workspace_binding;report["claims"]["native_workspace_linked"]=True
        retained={name:read_file(ROOT/"examples/hia_android_aarch64/retained"/name,1<<20)[0]
                  for name in ("caller.c","MainActivity.java","AndroidManifest.xml")}
        # The original Core is the business input. The historical object is
        # only a strict comparison reference; no linked object is copied from it.
        core_path=output/"business-core.json";core_path.write_bytes(business_core)
        emitted=output/"current-emission"
        producer_python=Path(sys.executable).resolve(strict=True)
        _,producer_python_pin=read_file(producer_python,128<<20,retain=False)
        report["producer_python"]={"path":str(producer_python),**producer_python_pin};gate.save()
        gate.run("emit-current-business-object",[sys.executable,"-I","-B",
            ROOT/"tools/emit_hia_android_aarch64_current.py",
            "--source-manifest",args.source_manifest,"--source-manifest-sha256",args.source_manifest_sha256,
            "--core",core_path,"--output",emitted,*workspace_arguments],seconds=30)
        fresh_object,fresh_pin=read_file(emitted/"business.o",1<<20)
        emission_raw,emission_pin=read_file(emitted/"EMISSION.json",1<<20)
        emission=json.loads(emission_raw)
        need(emission["schema"]==PROFILE+".emission" and emission["fresh_emission"] is True
             and emission["source_manifest_sha256"]==args.source_manifest_sha256
             and emission["source_commit"]==manifest["source_commit"]
             and emission["source_tree"]==manifest["source_tree"]
             and emission["core"]==pin(business_core) and emission["object"]==pin(fresh_object)
             and emission.get("native_workspace")==workspace_binding
             and emission["llvm_imported"] is False and emission["external_object_compiler_or_assembler"] is False,
             "actual current producer and exact input/output binding")
        need(fresh_object==selected["core.o"],"strict unchanged finite business object shape")
        current_inputs=dict(selected);current_inputs["core.o"]=fresh_object
        generated=current_sources(recipes.generate(current_inputs,retained),
            visibility=captured["hia_android_visible_session"],
            lease_java=texts["examples/hia_android_aarch64/current/HiaVisibleSession.java"],package=package)
        report["generated"]={n:pin(v) for n,v in generated.items()}
        report["emission"]=emission;report["emission_receipt"]=pin(emission_raw)
        report["claims"]["current_direct_object_emitted"]=True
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
        image=bridge.inspect_android(binary,fresh_object);report["image"]=image
        gate.run("readelf",[tools["readelf"],"-h","-l","-S","-s",binary_path])
        assets=output/"assets";assets.mkdir();classes=output/"classes";classes.mkdir();dex=output/"dex";dex.mkdir()
        application={"schema":"hepta.hia.android-aarch64-v9-apk-input.v1","profile":bridge.PROFILE,
            "package":package,"current_direct_emission":emission,"images":{"9":image},"source_manifest_sha256":args.source_manifest_sha256,
            "compiled_core":pin(business_core),"native_workspace":workspace_binding,
            "original_linux_artifact":pin(artifact),"original_core":pin(selected["core.json"]),
            "original_object":pin(selected["core.o"]),"linked_current_object":pin(fresh_object),"generated_sources":report["generated"],
            "claims":report["claims"]}
        app_raw=canonical(application);(assets/"android-manifest.json").write_bytes(app_raw)
        gate.run("javac",[tools["javac"],"-source","8","-target","8","-encoding","UTF-8","-classpath",jar,
                          "-d",classes,output/"MainActivity.java",output/"HiaVisibleSession.java"])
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
        final=aligned
        if args.debug_sign:
            key=output/"private-debug.keystore"
            gate.run("keytool",[tools["keytool"],"-genkeypair","-keystore",key,"-storepass","android",
                "-keypass","android","-alias","hia-android-current","-keyalg","RSA","-keysize","2048",
                "-validity","30","-dname","CN=HIA current direct Android reference,O=HIA,C=US"])
            key.chmod(0o600);final=output/"hia-android-current.apk"
            gate.run("apksigner",[tools["apksigner"],"sign","--ks",key,"--ks-pass","pass:android",
                "--key-pass","pass:android","--out",final,aligned])
            gate.run("verify-apk",[tools["apksigner"],"verify","--verbose","--print-certs",final])
            report["debug_signed"]=True
        apk,apk_pin=read_file(final,32<<20)
        with zipfile.ZipFile(final) as z:
            names=z.namelist();need(len(names)==len(set(names)),"unique APK entries")
            members={n:pin(z.read(n)) for n in names}
            need(z.read("lib/arm64-v8a/libhia_sha_v9.so")==binary and
                 z.read("assets/android-manifest.json")==app_raw,"complete packaged executable/application binding")
            need([n for n in names if n.startswith("lib/")]==["lib/arm64-v8a/libhia_sha_v9.so"],"one explicit native image")
        need(read_file(binary_path,64<<20)[1]==binary_pin and read_file(args.linux_artifact,2<<20)[1]==artifact_pin,
             "original and final image terminal physical binding")
        if workspace_identity is not None:
            need(read_file(args.workspace_archive,4<<20)[1]==workspace_identity
                 and read_file(output/"native-workspace-input.zip",4<<20)[0]==workspace_raw,
                 "terminal actual native workspace producer input")
        need(source_admission(ROOT,args.source_manifest,args.source_manifest_sha256)[1]==source,"source terminal binding")
        need(read_file(emitted/"business.o",1<<20)[1]==fresh_pin
             and read_file(emitted/"EMISSION.json",1<<20)[1]==emission_pin
             and read_file(output/"business.o",1<<20)[0]==fresh_object,
             "terminal current emission retained and linked bytes")
        need(Path(sys.executable).resolve(strict=True)==producer_python
             and read_file(producer_python,128<<20,retain=False)[1]==producer_python_pin,
             "current producer interpreter full physical binding")
        for name,path in tools.items():
            old=tool_pins[name];real=path.resolve(strict=True)
            need(str(real)==old["resolved_path"] and read_file(real,512<<20,retain=False)[1]==
                 {k:v for k,v in old.items() if k not in {"selected_path","resolved_path"}},"tool terminal bytes/physical binding")
        report.update(status="PASS_BUILD",passed=True,built=True,apk={"path":str(final),**apk_pin},
            apk_members=members,application=pin(app_raw),sources_unchanged=True,tools_unchanged=True)
    except BaseException as error:
        report.update(status="FAIL",error=type(error).__name__+": "+str(error),traceback=traceback.format_exc());raise
    finally:gate.save()
    print(json.dumps({"status":report["status"],"apk":report["apk"],"claims":report["claims"]},sort_keys=True))
    return 0


if __name__=="__main__":raise SystemExit(main())
