#!/usr/bin/env python3
"""Build and execute direct Apple arm64 code, and build an unsigned iOS App.

Apple clang compiles the native observer/application only. The business and
scalar-ABI functions are freshly emitted A64 instructions in native Mach-O.
The iOS artifact is AOT, normally linked, unsigned, and never installed here.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import plistlib
import re
import resource
import signal
import struct
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.emit_hia_darwin_aarch64_reference import (
    PROFILE, admit_source, canonical, input_workspace, need, pin, read_file,
)

ENTRY_NS = time.monotonic_ns()
WORK_NS = 600_000_000_000
CLEANUP_NS = 3_000_000_000
PAIRS = ((0, 0), (0, 1), (165, 55), (165, 56), (255, 63), (97, 64), (97, 65), (127, 127), (49, 128))

OBSERVER = r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
#include <limits.h>
#include <sys/resource.h>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <mach-o/dyld.h>
#include <mach-o/getsect.h>
#define OBS __attribute__((section("__TEXT,__observer,regular,pure_instructions"),noinline))
static const uint8_t *payload;
static unsigned long payload_bytes;
static OBS void hex_payload(void) {
  for (unsigned long i=0;i<payload_bytes;i++) printf("%02x",payload[i]);
}
static OBS int begin_record(void) {
  if (sizeof(void*)!=8 || sizeof(long)!=8 || sizeof(size_t)!=8 || sizeof(bool)!=1) return 90;
  const struct mach_header_64 *h=(const struct mach_header_64*)_dyld_get_image_header(0);
  if (!h || h->magic!=MH_MAGIC_64 || h->cputype!=CPU_TYPE_ARM64 || h->filetype!=MH_EXECUTE) return 91;
  payload=getsectiondata(h,"__TEXT","__text",&payload_bytes);
  if (!payload || !payload_bytes || payload_bytes>16777216) return 92;
  mach_vm_address_t address=(mach_vm_address_t)payload;mach_vm_size_t size=0;
  vm_region_basic_info_data_64_t info;mach_msg_type_number_t count=VM_REGION_BASIC_INFO_COUNT_64;
  mach_port_t object=MACH_PORT_NULL;
  kern_return_t kr=mach_vm_region(mach_task_self(),&address,&size,VM_REGION_BASIC_INFO_64,
      (vm_region_info_t)&info,&count,&object);
  if (object!=MACH_PORT_NULL) mach_port_deallocate(mach_task_self(),object);
  if (kr!=KERN_SUCCESS || address>(uintptr_t)payload ||
      (uintptr_t)payload+payload_bytes>address+size ||
      info.protection!=(VM_PROT_READ|VM_PROT_EXECUTE)) return 93;
  struct rlimit cpu,core;
  if(getrlimit(RLIMIT_CPU,&cpu) || getrlimit(RLIMIT_CORE,&core) ||
      cpu.rlim_cur!=10 || cpu.rlim_max!=10 || core.rlim_cur!=0 || core.rlim_max!=0) return 94;
  printf("{\"machine\":\"arm64\",\"payload_bytes\":%lu,\"actual_protection\":%d,"
      "\"cpu_limit_seconds\":[10,10],\"core_limit_bytes\":[0,0],\"payload_before_hex\":\"",
      payload_bytes,info.protection);
  hex_payload();printf("\",");return 0;
}
static OBS void end_record(void) {printf(",\"payload_after_hex\":\"");hex_payload();printf("\"}\n");}
'''

BUSINESS_CALLER = r'''
extern uint64_t digest(uint8_t,size_t,size_t);
OBS int main(void) {
  int failure=begin_record();if(failure)return failure;
  const uint8_t bytes[]={0,0,165,165,255,97,97,127,49};
  const size_t sizes[]={0,1,55,56,63,64,65,127,128};
  printf("\"business_word_calls\":36,\"results\":[");
  for(size_t i=0;i<9;i++){
    if(i)printf(",");printf("{\"byte\":%u,\"size\":%zu,\"digest\":\"",bytes[i],sizes[i]);
    for(size_t word=0;word<4;word++){
      uint64_t value=digest(bytes[i],sizes[i],word);
      for(size_t byte=0;byte<8;byte++)printf("%02x",(unsigned)((value>>(8*byte))&255));
    }
    printf("\"}");
  }
  printf("]");end_record();return 0;
}
'''

ABI_CALLER = r'''
#define PARAMS int8_t,uint16_t,int32_t,uint64_t,uint8_t,int16_t,int64_t,uint32_t
extern int8_t arg0(PARAMS);extern uint16_t arg1(PARAMS);extern int32_t arg2(PARAMS);
extern uint64_t arg3(PARAMS);extern uint8_t arg4(PARAMS);extern int16_t arg5(PARAMS);
extern int64_t arg6(PARAMS);extern uint32_t arg7(PARAMS);
#define ECHO_DECL(T,N) extern T echo_##N(T)
ECHO_DECL(int8_t,i8);ECHO_DECL(uint8_t,u8);ECHO_DECL(int16_t,i16);ECHO_DECL(uint16_t,u16);
ECHO_DECL(int32_t,i32);ECHO_DECL(uint32_t,u32);ECHO_DECL(int64_t,i64);ECHO_DECL(uint64_t,u64);
ECHO_DECL(intptr_t,isize);ECHO_DECL(size_t,usize);ECHO_DECL(bool,bool);
OBS int main(void) {
  int failure=begin_record();if(failure)return failure;unsigned calls=0;
  const int8_t a[]={INT8_MIN,INT8_MAX,-7};const uint16_t b[]={UINT16_MAX,0,3};
  const int32_t c[]={INT32_MIN,INT32_MAX,-8};const uint64_t d[]={UINT64_MAX,9,13};
  const uint8_t e[]={UINT8_MAX,0,29};const int16_t f[]={INT16_MIN,INT16_MAX,-4};
  const int64_t g[]={INT64_MIN,INT64_MAX,-27};const uint32_t h[]={UINT32_MAX,0,22};
  for(unsigned i=0;i<3;i++){
#define ARGS a[i],b[i],c[i],d[i],e[i],f[i],g[i],h[i]
#define ARG_CHECK(N,A) do{if(arg##N(ARGS)!=(A)[i])return 100+(N);calls++;}while(0)
    ARG_CHECK(0,a);ARG_CHECK(1,b);ARG_CHECK(2,c);ARG_CHECK(3,d);
    ARG_CHECK(4,e);ARG_CHECK(5,f);ARG_CHECK(6,g);ARG_CHECK(7,h);
  }
#define ECHO_CHECK(T,N,L,H) do{const T values[3]={(T)(L),(T)0,(T)(H)}; \
  for(unsigned i=0;i<3;i++){if(echo_##N(values[i])!=values[i])return 120;calls++;}}while(0)
  ECHO_CHECK(int8_t,i8,INT8_MIN,INT8_MAX);ECHO_CHECK(uint8_t,u8,1,UINT8_MAX);
  ECHO_CHECK(int16_t,i16,INT16_MIN,INT16_MAX);ECHO_CHECK(uint16_t,u16,1,UINT16_MAX);
  ECHO_CHECK(int32_t,i32,INT32_MIN,INT32_MAX);ECHO_CHECK(uint32_t,u32,1,UINT32_MAX);
  ECHO_CHECK(int64_t,i64,INT64_MIN,INT64_MAX);ECHO_CHECK(uint64_t,u64,1,UINT64_MAX);
  ECHO_CHECK(intptr_t,isize,INTPTR_MIN,INTPTR_MAX);ECHO_CHECK(size_t,usize,1,SIZE_MAX);
  ECHO_CHECK(bool,bool,false,true);
  if(calls!=57)return 121;
  printf("\"abi_calls\":%u,\"argument_registers\":8,\"scalar_types\":11",calls);
  end_record();return 0;
}
'''

IOS_CALLER = r'''
#import <UIKit/UIKit.h>
#import <objc/runtime.h>
#include <stdint.h>
#define OBS __attribute__((section("__TEXT,__observer,regular,pure_instructions"),noinline))
extern uint64_t digest(uint8_t,size_t,size_t);
static const char windowKey;
static OBS BOOL launch(id self,SEL selector,UIApplication *application,NSDictionary *options) {
  UIWindow *window=[[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
  UIViewController *controller=[UIViewController new];controller.view.backgroundColor=UIColor.systemBackgroundColor;
  UILabel *label=[[UILabel alloc] initWithFrame:controller.view.bounds];label.numberOfLines=0;
  label.autoresizingMask=UIViewAutoresizingFlexibleWidth|UIViewAutoresizingFlexibleHeight;
  label.font=[UIFont monospacedSystemFontOfSize:14 weight:UIFontWeightRegular];
  NSMutableString *text=[NSMutableString stringWithString:@"Direct native HIA SHA-256\n"];
  const uint8_t bytes[]={0,0,165,165,255,97,97,127,49};const size_t sizes[]={0,1,55,56,63,64,65,127,128};
  for(size_t i=0;i<9;i++){
    [text appendFormat:@"\n%u × %zu\n",bytes[i],sizes[i]];
    for(size_t word=0;word<4;word++){
      uint64_t value=digest(bytes[i],sizes[i],word);
      for(size_t byte=0;byte<8;byte++)[text appendFormat:@"%02x",(unsigned)((value>>(8*byte))&255)];
    }
    [text appendString:@"\n"];
  }
  label.text=text;[controller.view addSubview:label];window.rootViewController=controller;
  objc_setAssociatedObject(self,&windowKey,window,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
  [window makeKeyAndVisible];return YES;
}
OBS int main(int argc,char **argv){@autoreleasepool{
  Class delegate=objc_allocateClassPair(UIResponder.class,"HiaDirectDelegate",0);
  if(!delegate)return 100;
  if(!class_addProtocol(delegate,objc_getProtocol("UIApplicationDelegate")) ||
     !class_addMethod(delegate,sel_registerName("application:didFinishLaunchingWithOptions:"),(IMP)launch,"B@:@@"))return 101;
  objc_registerClassPair(delegate);
  return UIApplicationMain(argc,argv,nil,NSStringFromClass(delegate));
}}
'''


def macho(raw, expected_type):
    need(type(raw) is bytes and 32 <= len(raw) <= 64 << 20, "bounded native Mach-O")
    magic, cpu, subtype, kind, count, size, flags, reserved = struct.unpack_from("<8I", raw)
    need((magic, cpu, subtype, kind, reserved) == (0xfeedfacf, 0x0100000c, 0, expected_type, 0)
         and 0 < count <= 512 and 32 + size <= len(raw), "exact arm64 Mach-O header")
    offset = 32; sections = {}; symtab = dysymtab = None; platforms = []; entry = 0
    segments = []; signed = False
    for _ in range(count):
        command, length = struct.unpack_from("<II", raw, offset)
        need(length >= 8 and length % 8 == 0 and offset + length <= 32 + size, "Mach-O command bounds")
        if command == 0x19:
            need(length >= 72, "segment command")
            name, address, vm_size, file_at, file_size, maxprot, prot, nsec, segflags = struct.unpack_from("<16sQQQQiiII", raw, offset + 8)
            name = name.split(b"\0", 1)[0].decode("ascii")
            need(length == 72 + 80 * nsec and file_at + file_size <= len(raw), "segment file bounds")
            if expected_type == 2:
                need(prot & 6 != 6, "no writable executable final segment")
            segments.append({"name": name, "address": address, "bytes": vm_size, "protection": prot, "maximum_protection": maxprot})
            for index in range(nsec):
                row = struct.unpack_from("<16s16sQQIIIIIIII", raw, offset + 72 + 80 * index)
                section, segment = (x.split(b"\0", 1)[0].decode("ascii") for x in row[:2])
                need((segment, section) not in sections, "unique native section")
                at, length_bytes, disk, align, reloc, nreloc, attributes, r1, r2, r3 = row[2:]
                if attributes & 0xff not in {1, 12, 18}:
                    need(disk + length_bytes <= len(raw), "complete file section")
                need(reloc + nreloc * 8 <= len(raw), "complete relocation table")
                sections[segment, section] = {"address": at, "bytes": length_bytes, "offset": disk,
                    "alignment": align, "relocation_offset": reloc, "relocations": nreloc,
                    "flags": attributes, "reserved1": r1, "reserved2": r2}
        elif command == 2:
            need(symtab is None and length == 24, "one exact symbol table")
            symtab = struct.unpack_from("<4I", raw, offset + 8)
        elif command == 0x0b:
            need(dysymtab is None and length == 80, "one exact dynamic symbol table")
            dysymtab = struct.unpack_from("<18I", raw, offset + 8)
        elif command == 0x32:
            need(length >= 24, "build version command")
            platforms.append(struct.unpack_from("<I", raw, offset + 8)[0])
        elif command == 0x80000028:
            entry += 1
        elif command == 0x1d:
            signed = True
        offset += length
    need(offset == 32 + size and symtab is not None, "complete native commands")
    at, nsyms, strings_at, string_size = symtab
    need(at + 16 * nsyms <= len(raw) and strings_at + string_size <= len(raw), "complete native symbols")
    symbols = []; names = {}
    for i in range(nsyms):
        name_at, typ, section, description, value = struct.unpack_from("<IBBHQ", raw, at + i * 16)
        need(name_at < string_size, "symbol name offset")
        end = raw.find(b"\0", strings_at + name_at, strings_at + string_size)
        need(end >= 0, "terminated native symbol")
        name = raw[strings_at + name_at:end].decode("ascii")
        row = {"name": name, "type": typ, "section": section, "value": value}
        symbols.append(row)
        if name and typ & 0x0e == 0x0e:
            need(name not in names, "unique defined symbol"); names[name] = row
    return {"sections": sections, "symbols": symbols, "names": names, "platforms": platforms,
            "dysymtab": dysymtab, "entry_commands": entry, "segments": segments, "signed": signed}


def inspect_linked(obj, final, platform):
    source = macho(obj, 1); image = macho(final, 2)
    need(source["platforms"] == image["platforms"] == [platform]
         and image["entry_commands"] == 1, "normal native platform and LC_MAIN entry")
    original = source["sections"]["__TEXT", "__text"]; linked = image["sections"]["__TEXT", "__text"]
    need(original["bytes"] == linked["bytes"] and linked["flags"] & 0x80000400,
         "whole business instruction section retained")
    original_bytes = obj[original["offset"]:original["offset"] + original["bytes"]]
    final_bytes = final[linked["offset"]:linked["offset"] + linked["bytes"]]
    restored = bytearray(final_bytes); calls = []
    for index in range(original["relocations"]):
        offset, bits = struct.unpack_from("<II", obj, original["relocation_offset"] + index * 8)
        need(bits >> 24 == 0x2d and offset % 4 == 0 and offset + 4 <= len(final_bytes), "only actual Apple branch relocations")
        symbol = source["symbols"][bits & 0xffffff]
        instruction = struct.unpack_from("<I", final_bytes, offset)[0]
        need(instruction & 0xfc000000 == 0x94000000, "final actual BL instruction")
        displacement = instruction & 0x3ffffff
        if displacement & 0x2000000:
            displacement -= 0x4000000
        target = linked["address"] + offset + displacement * 4
        if symbol["type"] & 0x0e == 0x0e:
            need(target == linked["address"] + symbol["value"]
                 and image["names"][symbol["name"]]["value"] == target, "actual linked private/public call target")
            kind = "internal"
        else:
            stubs = image["sections"]["__TEXT", "__stubs"]
            need(stubs["reserved2"] > 0 and stubs["address"] <= target < stubs["address"] + stubs["bytes"]
                 and (target - stubs["address"]) % stubs["reserved2"] == 0, "actual import stub target")
            ordinal = stubs["reserved1"] + (target - stubs["address"]) // stubs["reserved2"]
            indirect_at, indirect_count = image["dysymtab"][12:14]
            need(ordinal < indirect_count and indirect_at + 4 * indirect_count <= len(final), "complete indirect import table")
            symbol_index = struct.unpack_from("<I", final, indirect_at + 4 * ordinal)[0]
            need(symbol_index < len(image["symbols"]) and image["symbols"][symbol_index]["name"] == symbol["name"],
                 "exact runtime import named by actual branch stub")
            kind = "runtime"
        calls.append({"offset": offset, "symbol": symbol["name"], "target": target, "kind": kind})
        restored[offset:offset + 4] = b"\0\0\0\x94"
    need(bytes(restored) == original_bytes, "every nonrelocation instruction byte is the fresh emitter's exact output")
    return {"object": pin(obj), "final": pin(final), "payload": pin(final_bytes), "payload_bytes": final_bytes,
            "calls": calls, "segments": image["segments"], "code_signature_present": image["signed"]}


class Owner:
    def __init__(self, output):
        self.output = output; self.deadline = ENTRY_NS + WORK_NS; self.commands = []

    def command(self, label, argv, *, seconds=120, allowed=(0,), native=False):
        folder = self.output / "commands" / (str(len(self.commands)).zfill(3) + "-" + label)
        folder.mkdir(parents=True, mode=0o700)
        started = time.monotonic_ns(); deadline = min(self.deadline, started + int(seconds * 1e9))
        need(started < deadline, "original Darwin owner deadline")
        intent = {"label": label, "argv": [str(x) for x in argv], "seconds": seconds, "cleanup_seconds": 3,
            "started_ns": started, "deadline_ns": deadline, "native_cpu_seconds": 10 if native else None,
            "address_space_limit_enforced": False}
        (folder / "INTENT.json").write_bytes(canonical(intent))
        def limits():
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            resource.setrlimit(resource.RLIMIT_FSIZE, (4 << 20, 4 << 20))
            if native:
                resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
        timed_out = False; process = None; cleanup_error = None
        with (folder / "stdout").open("xb") as stdout, (folder / "stderr").open("xb") as stderr:
            try:
                process = subprocess.Popen(intent["argv"], stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                    cwd=self.output, start_new_session=True, preexec_fn=limits)
                process.wait(timeout=max(0.001, (deadline - time.monotonic_ns()) / 1e9))
            except BaseException as failure:
                timed_out = isinstance(failure, subprocess.TimeoutExpired)
                if process is not None:
                    try: os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError: pass
                    try: process.wait(timeout=3)
                    except subprocess.TimeoutExpired: cleanup_error = "owned command cleanup timeout"
                if not timed_out:
                    cleanup_error = type(failure).__name__ + ": " + str(failure)
        group_empty = False
        if process is not None:
            try: os.killpg(process.pid, 0)
            except ProcessLookupError: group_empty = True
            if not group_empty:
                os.killpg(process.pid, signal.SIGKILL); cleanup_error = "surviving command process group"
        echild = False
        try: os.waitpid(-1, os.WNOHANG)
        except ChildProcessError: echild = True
        ended = time.monotonic_ns(); out = (folder / "stdout").read_bytes(); err = (folder / "stderr").read_bytes()
        row = {**intent, "ended_ns": ended, "elapsed_ns": ended - started,
            "returncode": None if process is None else process.returncode, "timed_out": timed_out,
            "process_group_empty": group_empty, "direct_children_echild": echild,
            "subreaper_supported": False, "cleanup_error": cleanup_error,
            "stdout": pin(out), "stderr": pin(err)}
        self.commands.append(row); (folder / "RESULT.json").write_bytes(canonical(row))
        need(not timed_out and cleanup_error is None and group_empty and echild
             and row["returncode"] in allowed and ended <= deadline, "actual complete bounded command: " + label)
        return out, err


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source-manifest", "workspace-archive", "producer-source-manifest"):
        parser.add_argument("--" + name, type=Path, required=True)
        parser.add_argument("--" + name + "-sha256", required=True)
    for name in ("clang", "otool", "codesign", "sdk-macos", "sdk-ios", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(argv)
    need(sys.platform == "darwin" and sys.flags.isolated == 1 and sys.dont_write_bytecode,
         "actual isolated Apple build host")
    manifest, source, _ = admit_source(args.source_manifest, args.source_manifest_sha256)
    linked, input_identity = input_workspace(args.workspace_archive, args.workspace_archive_sha256,
        args.producer_source_manifest, args.producer_source_manifest_sha256)
    output = args.output.resolve(); need(output != ROOT and ROOT not in output.parents, "independent new Apple build")
    os.umask(0o077); output.mkdir(mode=0o700, parents=False); owner = Owner(output)
    report = {"schema": PROFILE + ".build", "status": "RUNNING", "source_manifest": manifest,
        "source": source, "native_workspace": linked["binding"], "input_identity": input_identity,
        "entry_ns": ENTRY_NS, "original_work_ns": WORK_NS, "cleanup_ns": CLEANUP_NS,
        "original_deadline_ns": owner.deadline, "commands": owner.commands,
        "claims": {"macos_physical_execution": False, "ios_unsigned_aot_built": False,
            "ios_installed_or_executed": False, "ios_lan_recovery": False,
            "self_hosted_apple_compiler": False, "whole_common_installation_qualified": False}}
    try:
        report["host"] = {}
        for label, command in (("machine", ["/usr/bin/uname", "-m"]),
            ("model", ["/usr/sbin/sysctl", "-n", "hw.model"]),
            ("cpu", ["/usr/sbin/sysctl", "-n", "machdep.cpu.brand_string"]),
            ("os", ["/usr/bin/sw_vers", "-productVersion"])):
            out, err = owner.command("host-" + label, command, seconds=5)
            need(not err, "host metadata stdout only"); report["host"][label] = out.decode().strip()
        need(report["host"]["machine"] == "arm64", "physical Apple arm64 execution host")
        tools = {name: Path(getattr(args, name)).resolve(strict=True) for name in ("clang", "otool", "codesign")}
        tool_pins = {name: read_file(path, 256 << 20, retain=False)[1] for name, path in tools.items()}
        report["tools"] = {name: {"path": str(tools[name]), **identity} for name, identity in tool_pins.items()}
        emission = output / "emission"
        emit_args = [sys.executable, "-I", "-B", ROOT / "tools/emit_hia_darwin_aarch64_reference.py"]
        for name in ("source_manifest", "workspace_archive", "producer_source_manifest"):
            emit_args += ["--" + name.replace("_", "-"), getattr(args, name),
                "--" + name.replace("_", "-") + "-sha256", getattr(args, name + "_sha256")]
        owner.command("fresh-direct-macho", emit_args + ["--output", emission], seconds=30)
        emit_raw = (emission / "EMISSION.json").read_bytes(); emitted = json.loads(emit_raw)
        need(emitted["status"] == "PASS_FRESH_MACHO_EMISSION" and emitted["source_manifest"] == manifest
             and emitted["native_workspace"] == linked["binding"], "same source and actual native business emission")
        report["emission"] = pin(emit_raw); report["emitted"] = emitted
        for name, body in (("business", BUSINESS_CALLER), ("abi", ABI_CALLER)):
            (output / (name + ".c")).write_text(OBSERVER + body)
            owner.command("link-macos-" + name, [tools["clang"], "-target", "arm64-apple-macos13.0",
                "-isysroot", args.sdk_macos, "-O0", "-fno-builtin", "-fno-stack-protector",
                output / (name + ".c"), emission / (name + "-macos.o"), "-o", output / name])
        app = output / "HiaDirectReference.app"; app.mkdir(mode=0o700)
        (output / "ios.m").write_text(IOS_CALLER)
        with (app / "Info.plist").open("xb") as stream:
            plistlib.dump({"CFBundleExecutable": "HiaDirectReference", "CFBundleIdentifier": "org.hepta.directarm64.iosreference",
                "CFBundleName": "HIA Direct Reference", "CFBundlePackageType": "APPL", "CFBundleVersion": "1",
                "CFBundleShortVersionString": "1.0", "MinimumOSVersion": "16.0", "UIDeviceFamily": [1, 2],
                "UILaunchScreen": {}}, stream, fmt=plistlib.FMT_XML)
        owner.command("link-ios-unsigned-aot", [tools["clang"], "-target", "arm64-apple-ios16.0",
            "-isysroot", args.sdk_ios, "-fobjc-arc", "-O0", "-fno-builtin", output / "ios.m",
            emission / "business-ios.o", "-framework", "Foundation", "-framework", "UIKit",
            "-Wl,-no_adhoc_codesign", "-o", app / "HiaDirectReference"])
        final_bindings = {}
        for name, object_name, final_path, platform in (
            ("business", "business-macos", output / "business", 1),
            ("abi", "abi-macos", output / "abi", 1)):
            object_raw = (emission / (object_name + ".o")).read_bytes(); final_raw = final_path.read_bytes()
            binding = inspect_linked(object_raw, final_raw, platform)
            disassembly, err = owner.command("disassemble-" + name, [tools["otool"], "-tvV", emission / (object_name + ".o")], seconds=30)
            need(not err and not re.search(rb"(?<![A-Za-z0-9_])[wx]18(?![A-Za-z0-9_])", disassembly),
                 "Apple disassembler finds no platform-reserved x18/w18 use")
            before = read_file(final_path, 64 << 20)[1]
            stdout, stderr = owner.command("execute-" + name, [final_path], seconds=30, native=True)
            need(not stderr, "native observer stderr empty")
            observed = json.loads(stdout)
            need(observed["machine"] == "arm64" and observed["actual_protection"] == 5
                 and bytes.fromhex(observed["payload_before_hex"]) == binding["payload_bytes"]
                 and bytes.fromhex(observed["payload_after_hex"]) == binding["payload_bytes"]
                 and read_file(final_path, 64 << 20)[1] == before, "actual entire loaded business bytes and stable final file")
            if name == "business":
                from hashlib import sha256
                expected = [{"byte": b, "size": n, "digest": sha256(bytes([b]) * n).hexdigest()} for b, n in PAIRS]
                need(observed["business_word_calls"] == 36 and observed["results"] == expected, "actual same nine SHA results")
            else:
                need(observed["abi_calls"] == 57 and observed["argument_registers"] == 8
                     and observed["scalar_types"] == 11, "actual Apple C caller ABI denominator")
            del binding["payload_bytes"]
            final_bindings[name] = {**binding, "native_stdout": pin(stdout), "observation": observed,
                "disassembly": pin(disassembly), "actual_loaded_bytes_equal": True}
        ios_raw = (app / "HiaDirectReference").read_bytes(); ios = macho(ios_raw, 2)
        need(ios["platforms"] == [2] and ios["entry_commands"] == 1 and ios["signed"] is False,
             "normal native iOS executable remains unsigned")
        ios_binding = inspect_linked((emission / "business-ios.o").read_bytes(), ios_raw, 2)
        del ios_binding["payload_bytes"]
        signed_out, signed_err = owner.command("observe-ios-unsigned", [tools["codesign"], "-d", "--verbose=4", app],
            seconds=15, allowed=(1,))
        need(b"not signed at all" in signed_err, "actual codesign observation of unsigned iOS app")
        need(admit_source(args.source_manifest, args.source_manifest_sha256)[1] == source
             and input_workspace(args.workspace_archive, args.workspace_archive_sha256,
                args.producer_source_manifest, args.producer_source_manifest_sha256)[1] == input_identity,
             "terminal same source and native producer input")
        need(all(read_file(tools[name], 256 << 20, retain=False)[1] == identity for name, identity in tool_pins.items()),
             "terminal same Apple tools")
        need(time.monotonic_ns() <= owner.deadline, "original whole Apple build deadline")
        report["macos"] = final_bindings
        report["ios"] = {"binary": pin(ios_raw), "info_plist": pin((app / "Info.plist").read_bytes()),
            "linked_business": ios_binding,
            "code_signature_present": False, "device_installed": False, "device_executed": False,
            "ordinary_aot_native_application": True}
        report["claims"].update(macos_physical_execution=True, ios_unsigned_aot_built=True)
        report["status"] = "PASS_MACOS_DIRECT_EXECUTION_AND_UNSIGNED_IOS_BUILD"
    except BaseException as failure:
        report.update(status="FAIL", error=type(failure).__name__ + ": " + str(failure), traceback=traceback.format_exc())
        raise
    finally:
        report["ended_ns"] = time.monotonic_ns()
        (output / "RESULT.json").write_bytes(canonical(report))
        print(json.dumps({"status": report["status"], "report": str(output / "RESULT.json"),
            "commands": len(owner.commands), "claims": report["claims"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
