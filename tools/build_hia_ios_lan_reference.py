#!/usr/bin/env python3
"""Source-bound Mac LAN component qualification and normal unsigned iOS AOT App.

The direct business object is freshly emitted from admitted native workspace
stdout. Apple clang builds the finite host adapter; it does not compile the
business Core. Physical iOS installation/LAN and common cold installation remain
separate unqualified claims.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import plistlib
import re
import stat
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools import emit_hia_darwin_aarch64_reference as emitter
from tools import build_hia_darwin_aarch64_reference as darwin
from tools import hia_android_workspace_input as workspace
from tools.hia_android_aarch64_current import FIELDS

PROFILE="hepta.hia.ios-lan-reference.v1"
LAN_PATHS=(
    "examples/hia_ios_aarch64/lan/HiaLan.h",
    "examples/hia_ios_aarch64/lan/HiaLan.m",
    "examples/hia_ios_aarch64/lan/MacMain.m",
    "examples/hia_ios_aarch64/lan/IosMain.m",
    "tools/hia_ios_lan_client.py",
    "tools/build_hia_ios_lan_reference.py",
    "tests/hia_ios_lan_component.py",
)
SOURCE_PATHS=tuple(sorted(set(emitter.SOURCE_PATHS)|set(LAN_PATHS)))
pin,need,read_file,canonical=emitter.pin,emitter.need,emitter.read_file,emitter.canonical

def admit_source(path,digest,emitter_path,emitter_digest):
    old,old_identity,_=emitter.admit_source(emitter_path,emitter_digest)
    raw,identity=read_file(path,1<<20);need(pin(raw)["sha256"]==digest,"complete iOS LAN source manifest")
    value=workspace.document(raw)
    need(type(value) is dict and set(value)=={"schema","source_commit","source_tree","files"}
         and value["schema"]==PROFILE+".source" and type(value["files"]) is dict
         and set(value["files"])==set(SOURCE_PATHS) and value["source_commit"]==old["source_commit"]
         and value["source_tree"]==old["source_tree"],"one exact source commit and complete closed inventory")
    need(ROOT.is_absolute() and ROOT.resolve(strict=True)==ROOT and stat.S_ISDIR(ROOT.lstat().st_mode),"ordinary independent source root")
    root={key:getattr(ROOT.lstat(),key) for key in FIELDS};files={}
    for name in SOURCE_PATHS:
        cursor=ROOT
        for part in Path(name).parts[:-1]:
            cursor/=part;need(stat.S_ISDIR(cursor.lstat().st_mode),"ordinary exact source directories")
        _,actual=read_file(ROOT/name,2<<20);expected=value["files"][name]
        need(type(expected) is dict and set(expected)=={"bytes","sha256","git_blob","mode"}
             and type(expected["bytes"]) is int and type(expected["mode"]) is int
             and {key:actual[key] for key in expected}==expected,"complete source bytes: "+name)
        if name in old["files"]:need(expected==old["files"][name],"same source identity in emitter subset")
        files[name]=actual
    need(all(getattr(ROOT.lstat(),key)==item for key,item in root.items()),"stable whole source root")
    return value,{"manifest":identity,"root":root,"files":files,"emitter":old_identity}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("source-manifest","emitter-source-manifest","workspace-archive","producer-source-manifest"):
        parser.add_argument("--"+name,type=Path,required=True);parser.add_argument("--"+name+"-sha256",required=True)
    for name in ("clang","otool","codesign","sdk-macos","sdk-ios","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    need(sys.platform=="darwin" and sys.flags.isolated==1 and sys.dont_write_bytecode,"actual isolated Apple build")
    source,identity=admit_source(args.source_manifest,args.source_manifest_sha256,args.emitter_source_manifest,args.emitter_source_manifest_sha256)
    linked,input_identity=emitter.input_workspace(args.workspace_archive,args.workspace_archive_sha256,
                                               args.producer_source_manifest,args.producer_source_manifest_sha256)
    output=args.output.resolve();need(output!=ROOT and ROOT not in output.parents,"independent new output")
    os.umask(0o077);output.mkdir(mode=0o700);owner=darwin.Owner(output)
    report={"schema":PROFILE+".build","status":"RUNNING","source_manifest":source,"source_identity":identity,
            "native_workspace":linked["binding"],"input_identity":input_identity,"entry_ns":darwin.ENTRY_NS,
            "original_work_ns":600_000_000_000,"cleanup_ns":3_000_000_000,"original_deadline_ns":owner.deadline,
            "commands":owner.commands,"claims":{"macos_tcp_component":False,"unsigned_ios_aot_app":False,
            "physical_ios_execution":False,"physical_ios_lan_recovery":False,"os_reboot":False,
            "alternative_image_adoption":False,"self_hosted_apple_compiler":False,"whole_common_installation":False}}
    try:
        report["host"]={}
        for label,command in (("machine",["/usr/bin/uname","-m"]),("model",["/usr/sbin/sysctl","-n","hw.model"]),
                              ("cpu",["/usr/sbin/sysctl","-n","machdep.cpu.brand_string"]),("os",["/usr/bin/sw_vers","-productVersion"])):
            out,err=owner.command("host-"+label,command,seconds=5);need(not err,"host metadata stderr")
            report["host"][label]=out.decode().strip()
        need(report["host"]["machine"]=="arm64","physical Apple arm64 execution")
        tools={name:Path(getattr(args,name)).resolve(strict=True) for name in ("clang","otool","codesign")}
        tool_identity={name:read_file(path,256<<20,retain=False)[1] for name,path in tools.items()}
        report["tools"]={name:{"path":str(tools[name]),**item} for name,item in tool_identity.items()}
        emission=output/"emission"
        command=[sys.executable,"-I","-B",ROOT/"tools/emit_hia_darwin_aarch64_reference.py",
                 "--source-manifest",args.emitter_source_manifest,"--source-manifest-sha256",args.emitter_source_manifest_sha256]
        for name in ("workspace_archive","producer_source_manifest"):
            command+=["--"+name.replace("_","-"),getattr(args,name),
                      "--"+name.replace("_","-")+"-sha256",getattr(args,name+"_sha256")]
        owner.command("fresh-direct-macho",command+["--output",emission],seconds=30)
        emitted_raw=(emission/"EMISSION.json").read_bytes();emitted=workspace.document(emitted_raw)
        need(emitted["status"]=="PASS_FRESH_MACHO_EMISSION" and emitted["source_manifest"]["source_commit"]==source["source_commit"]
             and emitted["source_manifest"]["source_tree"]==source["source_tree"] and emitted["native_workspace"]==linked["binding"],
             "same actual source and admitted native workspace output")
        report["emission"]=pin(emitted_raw);report["emitted"]=emitted
        host=ROOT/"examples/hia_ios_aarch64/lan"
        common=["-std=gnu11","-fobjc-arc","-O0","-fno-builtin","-fno-stack-protector","-Wall","-Wextra","-Werror",
                "-Wno-deprecated-declarations"]
        binary=output/"hia-ios-lan-component"
        owner.command("link-macos-component",[tools["clang"],"-target","arm64-apple-macos13.0","-isysroot",args.sdk_macos,*common,
                      "-DHIA_LAN_COMPONENT_CONTROLS=1",host/"HiaLan.m",host/"MacMain.m",emission/"business-macos.o",
                      "-framework","Foundation","-framework","Security","-o",binary])
        app=output/"HiaIosLanReference.app";app.mkdir(mode=0o700)
        plist={"CFBundleExecutable":"HiaIosLanReference","CFBundleIdentifier":"org.hepta.directarm64.ioslanreference",
               "CFBundleName":"HIA Native LAN","CFBundlePackageType":"APPL","CFBundleVersion":"1",
               "CFBundleShortVersionString":"1.0","MinimumOSVersion":"16.0","UIDeviceFamily":[1,2],
               "UIRequiredDeviceCapabilities":["arm64"],"UILaunchScreen":{},
               "UIApplicationSceneManifest":{"UIApplicationSupportsMultipleScenes":False,
                   "UISceneConfigurations":{"UIWindowSceneSessionRoleApplication":[{"UISceneConfigurationName":"HIA Native LAN",
                   "UISceneClassName":"UIWindowScene","UISceneDelegateClassName":"HiaIosLanSceneDelegate"}]}},
               "NSLocalNetworkUsageDescription":"Connect your selected client to this app's finite native computation session on the same private Wi-Fi network."}
        with (app/"Info.plist").open("xb") as f:plistlib.dump(plist,f,fmt=plistlib.FMT_XML)
        owner.command("link-ios-unsigned-aot",[tools["clang"],"-target","arm64-apple-ios16.0","-isysroot",args.sdk_ios,*common,
                      host/"HiaLan.m",host/"IosMain.m",emission/"business-ios.o","-framework","Foundation","-framework","UIKit",
                      "-framework","Security","-Wl,-no_adhoc_codesign","-o",app/"HiaIosLanReference"])
        bindings={};assets={}
        for name,platform,object_name,final_path,asset_path in (
            ("macos",1,"business-macos",binary,output/"MacAppInput.json"),
            ("ios",2,"business-ios",app/"HiaIosLanReference",app/"AppInput.json")):
            obj=(emission/(object_name+".o")).read_bytes();raw=final_path.read_bytes();image=darwin.macho(raw,2)
            linked_image=darwin.inspect_linked(obj,raw,platform)
            need(len(linked_image["calls"])==131 and sum(x["kind"]=="internal" for x in linked_image["calls"])==118,
                 "all original business calls linked, with no denominator reduction")
            section=image["sections"]["__TEXT","__text"];offset=image["names"]["_digest"]["value"]-section["address"]
            need(0<=offset<section["bytes"] and offset%4==0,"actual public native digest entry offset")
            if name=="ios":
                need(not image["signed"] and "_HIALanTestFault" not in image["names"] and "_faultPoint" not in image["names"],
                     "unsigned normal iOS App excludes all Mac crash-control definitions")
            else:
                need("_HIALanTestFault" in image["names"],"explicit Mac-only fault fixture")
            asset={"schema":"hepta.hia.ios-lan-app-input.v1","source_commit":source["source_commit"],"source_tree":source["source_tree"],
                   "source_manifest":pin(args.source_manifest.read_bytes()),"emitter_source":pin(args.emitter_source_manifest.read_bytes()),
                   "platform":name,"native_workspace_scope":"DEVELOPMENT_NOT_COLD_QUALIFICATION",
                   "workspace_input":pin(args.workspace_archive.read_bytes()),"core":emitted["business_core"],
                   "business_object":pin(obj),"loaded_payload":{**linked_image["payload"],"entry_offset":offset}}
            asset_path.write_bytes(canonical(asset));assets[name]=pin(asset_path.read_bytes())
            del linked_image["payload_bytes"];bindings[name]=linked_image
        disassembly,err=owner.command("disassemble-business",[tools["otool"],"-tvV",emission/"business-macos.o"],seconds=30)
        need(not err and not re.search(rb"(?<![A-Za-z0-9_])[wx]18(?![A-Za-z0-9_])",disassembly),"no platform-reserved register in business code")
        need((emission/"business-macos.text").read_bytes()==(emission/"business-ios.text").read_bytes(),"same target-independent scalar instruction body")
        _,unsigned=owner.command("observe-ios-unsigned",[tools["codesign"],"-d","--verbose=4",app],seconds=15,allowed=(1,))
        need(b"not signed at all" in unsigned,"actual unsigned code-signing observation")
        component=output/"component"
        owner.command("actual-native-lan-component",[sys.executable,"-I","-B",ROOT/"tests/hia_ios_lan_component.py",
                      "--binary",binary,"--app-input",output/"MacAppInput.json","--output",component,
                      "--deadline-ns",str(owner.deadline-3_000_000_000)],seconds=180)
        component_raw=(component/"RESULT.json").read_bytes();observed=workspace.document(component_raw)
        need(observed["status"]=="PASS_MAC_COMPONENT_AND_RETAINED_TCP_RECOVERY" and observed["binary"]==bindings["macos"]["final"]
             and observed["app_input"]==assets["macos"] and observed["main41"]["exchanges"]==41
             and observed["main41"]["native_word_calls"]==36 and observed["main41"]["same_id_receipts_byte_equal"]==9
             and observed["all_direct_children_echild"] is True,"same actual native image, complete component denominator and cleanup")
        need(admit_source(args.source_manifest,args.source_manifest_sha256,args.emitter_source_manifest,args.emitter_source_manifest_sha256)[1]==identity
             and emitter.input_workspace(args.workspace_archive,args.workspace_archive_sha256,args.producer_source_manifest,args.producer_source_manifest_sha256)[1]==input_identity,
             "terminal unchanged exact source and native workspace inputs")
        need(all(read_file(tools[name],256<<20,retain=False)[1]==item for name,item in tool_identity.items()),"terminal unchanged Apple tools")
        need(pin(binary.read_bytes())==bindings["macos"]["final"] and pin((app/"HiaIosLanReference").read_bytes())==bindings["ios"]["final"],
             "terminal actual linked binaries unchanged")
        need(time.monotonic_ns()<=owner.deadline,"original complete 600-second work deadline")
        report.update(linked=bindings,app_inputs=assets,component_report=pin(component_raw),component=observed,
                      ios_info_plist=pin((app/"Info.plist").read_bytes()),status="PASS_MAC_LAN_COMPONENT_AND_UNSIGNED_IOS_APP")
        report["claims"].update(macos_tcp_component=True,unsigned_ios_aot_app=True)
    except BaseException as error:
        report.update(status="FAIL",error=type(error).__name__+": "+str(error),traceback=traceback.format_exc());raise
    finally:
        report["ended_ns"]=time.monotonic_ns();report["elapsed_ns"]=report["ended_ns"]-darwin.ENTRY_NS
        (output/"RESULT.json").write_bytes(canonical(report))
        print(json.dumps({"status":report["status"],"report":str(output/"RESULT.json"),"commands":len(owner.commands),"claims":report["claims"]},sort_keys=True))
    return 0

if __name__=="__main__":raise SystemExit(main())
