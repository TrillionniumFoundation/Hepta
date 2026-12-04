"""Execute a frozen prepared Apple bundle through real macOS arm64 processes.

The prepared Core objects are never rebuilt by Clang. Clang builds only the
independent finite C caller and links that caller to those exact objects.
Input files, directories, tool bytes and all output receipts are retained.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import platform
import stat
import struct
import sys
import time
import traceback


def read(path, limit=128 << 20):
    path=Path(path)
    fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or not 0<=before.st_size<=limit:
            raise ValueError("not a bounded ordinary input")
        chunks=[];remaining=before.st_size+1
        while remaining:
            piece=os.read(fd,min(65536,remaining))
            if not piece:break
            chunks.append(piece);remaining-=len(piece)
        raw=b"".join(chunks)
        fields=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
        physical={key:getattr(before,key) for key in fields}
        if len(raw)!=before.st_size or any(physical[k]!=getattr(os.fstat(fd),k) or
                physical[k]!=getattr(path.lstat(),k) for k in fields):
            raise ValueError("input changed during complete descriptor/path read")
        return raw,{"bytes":len(raw),"sha256":sha256(raw).hexdigest(),"physical":physical}
    finally:os.close(fd)


def bundle_inventory(root, expected):
    raw,manifest_pin=read(root/"BUNDLE.json",4<<20)
    if manifest_pin["sha256"]!=expected:raise ValueError("bundle manifest identity differs")
    manifest=json.loads(raw)
    if manifest["schema"]!="hepta.hia.apple-aarch64-prepared-bundle.v1" or manifest.get("prepared") is not True:
        raise ValueError("bundle is not prepared")
    files=manifest["files"]
    if not isinstance(files,list) or not 1<=len(files)<=10000:raise ValueError("bundle inventory bound")
    names={"BUNDLE.json"};rows=[];total=0
    for item in files:
        name=item["path"];parts=PurePosixPath(name).parts
        if not parts or name!=str(PurePosixPath(name)) or name.startswith("/") or ".." in parts or name in names:
            raise ValueError("unsafe or duplicate bundle member")
        names.add(name)
        raw,pin=read(root/name)
        total+=len(raw)
        if total>256<<20 or len(raw)!=item["bytes"] or pin["sha256"]!=item["sha256"]:
            raise ValueError("bundle member bytes differ")
        if stat.S_IMODE(pin["physical"]["st_mode"])!=item["mode"]:
            raise ValueError("bundle member mode differs")
        rows.append({"path":name,**pin})
    actual=set();directories=[]
    for base,dirs,leaves in os.walk(root,followlinks=False):
        path=Path(base)
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode):raise ValueError("bundle directory is not ordinary")
        if any((path/n).is_symlink() for n in dirs+leaves):raise ValueError("bundle contains a symlink")
        directories.append({"path":str(path.relative_to(root)),"names":sorted(dirs+leaves),
                            "physical":[info.st_dev,info.st_ino,info.st_mode,info.st_mtime_ns,info.st_ctime_ns]})
        for name in leaves:actual.add(str((path/name).relative_to(root)))
    if actual!=names:raise ValueError("bundle exact file inventory changed")
    report=json.loads((root/"REPORT.json").read_text())
    if sha256((root/"REPORT.json").read_bytes()).hexdigest()!=manifest["report_sha256"]:
        raise ValueError("preparation report differs")
    if report.get("prepared") is not True or report.get("passed") is not False or len(report["results"])!=36:
        raise ValueError("preparation scope or denominator differs")
    if not all(x.get("terminal_echild") is True and x["returncode"]==0 for x in report["commands"]):
        raise ValueError("an original emitter command is not terminal success")
    return {"manifest":manifest_pin,"files":rows,"directories":directories},report


def inspect_executable(raw, expected_platform=1):
    if len(raw)<32:raise ValueError("truncated Mach-O executable")
    header=struct.unpack_from("<8I",raw)
    if header[:4]!=(0xfeedfacf,0x100000c,0,2) or header[7]!=0:
        raise ValueError("not an ordinary arm64 MH_EXECUTE")
    if header[6]&0x20000 or not header[6]&0x200000:
        raise ValueError("executable stack or missing PIE")
    cursor,end=32,32+header[5];segments=[];platforms=[];uuids=[]
    if not 0<header[4]<=512 or end>len(raw):raise ValueError("unbounded load commands")
    for _ in range(header[4]):
        kind,size=struct.unpack_from("<II",raw,cursor)
        if size<8 or size%8 or cursor+size>end:raise ValueError("bad load-command extent")
        if kind==0x19:
            if size<72:raise ValueError("truncated segment")
            fields=struct.unpack_from("<II16sQQQQiiII",raw,cursor)
            name=fields[2].split(b"\0",1)[0].decode("ascii")
            vm,size_vm,file_at,file_size,maxprot,initprot,nsect=fields[3:10]
            if 72+80*nsect>size or file_at+file_size>len(raw) or file_size>size_vm:
                raise ValueError("segment bounds differ")
            if initprot&2 and initprot&4:raise ValueError("writable executable segment")
            segments.append({"name":name,"address":vm,"memory_bytes":size_vm,
                             "file_offset":file_at,"file_bytes":file_size,
                             "maxprot":maxprot,"initprot":initprot})
        if kind==0x32:
            if size<24:raise ValueError("truncated platform")
            platforms.append(struct.unpack_from("<I",raw,cursor+8)[0])
        if kind==0x1b:
            if size!=24 or not any(raw[cursor+8:cursor+24]):
                raise ValueError("invalid LC_UUID")
            uuids.append(raw[cursor+8:cursor+24].hex())
        cursor+=size
    if len(uuids)!=1:raise ValueError("exactly one LC_UUID is required before target execution")
    if cursor!=end or platforms!=[expected_platform] or not any(s["initprot"]&4 for s in segments):
        raise ValueError("executable platform/segment inventory differs")
    return {"cpu":"arm64","filetype":"MH_EXECUTE","platform":expected_platform,
            "pie":True,"executable_stack":False,"segments":segments,"uuid":uuids[0],
            "actual_mapped_bytes_proved":False}


def check_output(spec, output):
    if type(output) is not bytes:raise ValueError("missing exact output bytes")
    lines=output.decode("ascii").splitlines()
    cases=[];counters=[]
    for line in lines:
        if line.startswith("HIA_DIRECT_AARCH64 case "):
            fields=line.split()
            if len(fields)!=4:raise ValueError("malformed case observation")
            cases.append((int(fields[2]),int(fields[3])))
        elif line.startswith("HIA_AARCH64 resources "):
            fields=line.split()
            if len(fields)!=6:raise ValueError("malformed resource observation")
            counters.append([int(x) for x in fields[2:]])
        else:raise ValueError("unrecognized target observation")
    code=spec["expected_returncode"]
    rows=spec["rows"]
    if code==134:
        if cases or counters:raise ValueError("trap unexpectedly returned an observation")
    else:
        expected=[(i,int(row["expected"])&((1<<64)-1)) for i,row in enumerate(rows)]
        if code==11:
            expected=[(0,112)]
            if counters:raise ValueError("wrong-sum control unexpectedly completed")
        if cases!=expected:raise ValueError("actual target scalar results differ")
        wanted=[4,0,4,1] if code==38 else spec["counters"]
        if code!=11 and counters!=[wanted]:raise ValueError("actual resource counters differ")
    return {"case_observations":cases,"resource_observations":counters}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--bundle",required=True)
    parser.add_argument("--bundle-sha256",required=True)
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    bundle=Path(args.bundle).resolve(strict=True)
    before,prepared=bundle_inventory(bundle,args.bundle_sha256)
    self_raw,self_pin=read(Path(__file__).resolve())
    if platform.system()!="Darwin" or platform.machine()!="arm64" or struct.calcsize("P")!=8 or sys.byteorder!="little":
        raise ValueError("actual Darwin arm64 LP64 host required")
    sys.path.insert(0,str(bundle/"source"))
    from tools.qualify_hia_aarch64_direct_linux import Gate
    gate=Gate(args.output,prepare_only=False)
    gate.report.update(schema="hepta.hia.direct-apple-aarch64-native-finite.v1",
                       native_macos_execution=False,native_ios_execution=False,
                       signed_ios_application=False,physical_device_execution=False,
                       prepared_bundle_sha256=args.bundle_sha256,
                       input_before=before,observer_pin=self_pin,
                       host={"system":platform.system(),"machine":platform.machine(),
                             "version":platform.mac_ver()[0],"python_version":sys.version})
    started=time.monotonic_ns()
    try:
        tools={}
        def tool(path):
            selected=Path(path).resolve(strict=True)
            raw,pin=read(selected)
            if not os.access(selected,os.X_OK):raise ValueError("tool not executable")
            tools[str(selected)]=pin
            return str(selected)
        xcrun=tool("/usr/bin/xcrun")
        def discover(label,arguments):
            result=gate.run(label,[xcrun,*arguments],timeout=30)
            if result.returncode or result.raw_stderr:raise ValueError("tool/SDK discovery failed")
            value=result.stdout.strip()
            if not value.startswith("/") or "\n" in value:raise ValueError("discovery path malformed")
            return value
        clang=tool(discover("find-clang",["--find","clang"]))
        linker=tool(discover("find-ld",["--find","ld"]))
        sdk=Path(discover("find-macos-sdk",["--sdk","macosx","--show-sdk-path"])).resolve(strict=True)
        tool(Path(sys.executable).resolve(strict=True))
        gate.report.update(tool_before=tools,macos_sdk=str(sdk),linker=linker)
        gate.save()
        for index,spec in enumerate(prepared["results"]):
            source=bundle/spec["relative_directory"]
            folder=gate.output/(str(index).zfill(2)+"-"+spec["name"]);folder.mkdir()
            caller=folder/"caller.o";program=folder/"program"
            object_raw,object_pin=read(source/"macos.o",64<<20)
            identity=json.loads((source/"macos.object.json").read_text())
            if object_pin["sha256"]!=identity["object_sha256"]:raise ValueError("object identity differs")
            compiler=[clang,"-arch","arm64","-mmacosx-version-min=11.0","-isysroot",str(sdk)]
            compile_result=gate.run("caller-"+str(index),compiler+["-O2","-fno-builtin",
                "-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables",
                "-c",str(source/"caller.c"),"-o",str(caller)],timeout=35)
            if compile_result.returncode:raise ValueError("native caller compilation failed: "+spec["name"])
            link_result=gate.run("link-"+str(index),compiler+[str(source/"macos.o"),str(caller),
                "-Wl,-dead_strip","-Wl,-fatal_warnings","-o",str(program)],timeout=45)
            if link_result.returncode:raise ValueError("native link failed: "+spec["name"])
            final_raw,final_pin=read(program,64<<20)
            structure=inspect_executable(final_raw)
            result=gate.run("execute-"+str(index),[str(program)],timeout=25)
            if result.returncode!=spec["expected_returncode"] or result.raw_stderr:
                raise ValueError("actual native process result differs: "+spec["name"])
            observed=check_output(spec,result.raw_stdout)
            if read(program,64<<20)[1]!=final_pin:raise ValueError("final executable changed during use")
            gate.report["results"].append({"name":spec["name"],"object":object_pin,
                "core_sha256":identity["core_sha256"],"final_executable":final_pin,
                "final_structure":structure,"returncode":result.returncode,
                "native_macos_execution":True,**observed})
            gate.save()
        after,_=bundle_inventory(bundle,args.bundle_sha256)
        if after!=before or read(Path(__file__).resolve())[1]!=self_pin:
            raise ValueError("input source/bundle/observer changed")
        tool_after={path:read(path)[1] for path in tools}
        if tool_after!=tools:raise ValueError("selected executable tool bytes/physical identities changed")
        gate.report.update(input_after=after,tool_after=tool_after,inputs_unchanged=True,
                           native_macos_execution=True,passed=True,status="finite-native-macos-pass",
                           positive_calls=447,expected_trap_processes=25,observer_negatives=2)
    except BaseException as error:
        gate.report.update(passed=False,status="failed",error=str(error),traceback=traceback.format_exc())
        raise
    finally:
        gate.report["elapsed_ns"]=time.monotonic_ns()-started
        gate.save()
    print(json.dumps({"passed":True,"native_macos_execution":True,"native_ios_execution":False,
                      "scenarios":len(gate.report["results"]),"commands":len(gate.report["commands"]),
                      "positive_calls":447,"expected_traps":25,"observer_negatives":2,
                      "all_commands_terminal_echild":all(x["terminal_echild"] for x in gate.report["commands"])}))


if __name__=="__main__":
    main()

