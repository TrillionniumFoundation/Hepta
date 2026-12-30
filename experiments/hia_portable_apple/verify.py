"""Inspect, link and test the fixed portable-kit packet on Apple Silicon."""
from base64 import b64decode
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
import zlib

PACKET_SHA = "edf71d4b6924daf0c56751c01be7a923480fa587b03ae3d3c1264c969b97bef6"
NAMES = ("shift", "flow_exchange", "fold_bytes", "copy_slice")
TARGETS = {"macosx": ("arm64-apple-macos13.0", 1, 13), "iphoneos": ("arm64-apple-ios16.0", 2, 16)}
EXTRA = r'''/* More deterministic inputs for the four fixed functions, macOS only. */
#include "shift.h"
#include "flow_exchange.h"
#include "fold_bytes.h"
#include "copy_slice.h"
#include <stdio.h>
#include <string.h>

extern int kit_example(void);
static uint8_t input[65535], out[65535], expected[65535];

int main(void) {
    int check = kit_example();
    if (check) return check;
    for (unsigned i = 0; i < 256; ++i) {
        if (shift((uint8_t)i) != (uint8_t)(i+51)) return 11;
        uint32_t a = UINT32_MAX - i, b = 19937u*i;
        if (flow_exchange(a,b,i) != (i & 1 ? b : a)) return 12;
    }
    for (unsigned i = 0; i < sizeof(input); ++i)
        input[i] = (uint8_t)(197*i+10);
    const uint32_t sizes[] = {0,1,2,7,8,9,15,16,17,31,32,33,127,128,129,
                              255,256,257,1023,1024,1025,4095,4096,4097,65534,65535};
    for (unsigned j = 0; j < sizeof(sizes)/sizeof(sizes[0]); ++j) {
        uint32_t n = sizes[j], acc = UINT32_MAX;
        for (unsigned i = 0; i < n; ++i)
            acc = acc*16777619u + input[i];
        if (fold_bytes(input,n,UINT32_MAX,16777619u) != acc) return 13;
        uint32_t count = n == 65535 ? 65534 : n;
        uint32_t start = 65535 - count;
        memset(out, 0xa5, sizeof(out));
        memset(expected, 0xa5, sizeof(expected));
        memcpy(expected+1, input+start, count);
        if (copy_slice(input,sizeof(input),out,sizeof(out),start,count) != count) return 14;
        if (memcmp(expected,out,sizeof(out))) return 15;
    }
    unsigned long long a = copy_slice(input,65536,out,8,0,3);
    unsigned long long b = copy_slice(NULL,1,out,8,0,1);
    unsigned long long c = copy_slice((const uint8_t *)UINTPTR_MAX,1,out,8,0,1);
    unsigned long long d = copy_slice(out,8,out+1,7,0,1);
    if (memcmp(expected,out,sizeof(out))) return 16;
    printf("%d %u %u %u %llu %llu %llu %llu %zu\n",check,(unsigned)shift(250),
           (unsigned)flow_exchange(7,19,3),(unsigned)flow_exchange(7,19,4),
           a,b,c,d,sizeof(sizes)/sizeof(sizes[0]));
    return 0;
}
'''


def need(value, reason):
    if not value:
        raise ValueError(reason)


def sha(data):
    return sha256(data).hexdigest()


def packet(wire):
    need(len(wire) <= 16384, "oversized packet")
    stream = zlib.decompressobj()
    raw = stream.decompress(b64decode(wire.strip(), validate=True), 65536)
    need(stream.eof and not stream.unused_data and not stream.unconsumed_tail, "payload extent")
    need(sha(raw) == PACKET_SHA, "unexpected SDK inputs")
    data = {name: bytes.fromhex(value) for name, value in json.loads(raw).items()}
    expect = {"caller.c"} | {name+".h" for name in NAMES}
    expect |= {sdk+"-"+name+".o" for sdk in TARGETS for name in NAMES}
    need(set(data) == expect, "file inventory")
    return data


def inspect(image, sdk, kind):
    def fields(fmt, pos):
        return struct.unpack_from("<"+fmt, image, pos)
    magic, cpu, subtype, filetype, count, size, _, _ = fields("8I", 0)
    need((magic, cpu, subtype, filetype) == (0xfeedfacf,0x100000c,0,kind), "Mach-O kind")
    commands, pos, sections, idx = {}, 32, {}, 0
    for _ in range(count):
        cmd, length = fields("II", pos)
        need(8 <= length <= len(image)-pos, "command size")
        if cmd == 0x19:
            num, = fields("I", pos+64)
            need(72+80*num <= length, "section count")
            for j in range(num):
                idx += 1
                off = pos+72+80*j
                name, seg, addr, extent, start, _, _, relocs, flags = fields("16s16sQQIIIII", off)
                if name.rstrip(b"\0") == b"__text" and seg.rstrip(b"\0") == b"__TEXT":
                    need(start+extent <= len(image) and flags & 0x80000000, "machine code section")
                    need(not relocs, "unexpected text relocations")
                    sections[idx] = addr, image[start:start+extent]
        commands[cmd] = pos
        pos += length
    need(pos == 32+size and len(sections) == 1, "Mach-O command inventory")
    _, expected, minimum = TARGETS[sdk]
    platform_id, deployment, sdk_version = fields("III", commands[0x32]+8)
    need((platform_id, deployment) == (expected, minimum << 16), "platform or minimum")
    if kind == 1:
        need(0x1d not in commands and sdk_version == 0, "object metadata")
    else:
        need(sdk_version != 0 and 0x1b in commands, "linked SDK version and UUID")
    table, cnt, strings, names = fields("4I", commands[2]+8)
    need(table+cnt*16 <= len(image) and strings+names <= len(image), "symbol extents")
    symbols = {}
    for i in range(cnt):
        key, typ, sec, _, address = fields("IBBHQ", table+16*i)
        if sec not in sections or typ != 15:
            continue
        need(key < names, "symbol offset")
        symbol = image[strings+key:strings+names].split(b"\0",1)[0].decode()
        base, text = sections[sec]
        if kind == 2 and symbol == "__mh_execute_header" and address < base:
            continue  # Mach-O header marker, outside the first section.
        need(0 <= address-base < len(text) and symbol not in symbols,
             ("code symbol range", symbol, address-base, len(text)))
        symbols[symbol] = text[address-base:]
    return symbols, dict(platform=platform_id, min_os_major=minimum,
                         sdk=[sdk_version>>16, (sdk_version>>8)&255, sdk_version&255],
                         has_signature_command=0x1d in commands, bytes=len(image), sha256=sha(image))


def input_code(files):
    code, rows = {}, {}
    for name in NAMES:
        for sdk in TARGETS:
            path = sdk+"-"+name+".o"
            symbols, metadata = inspect(files[path], sdk, 1)
            need(set(symbols) == {"_"+name}, "unexpected object symbol")
            body = symbols["_"+name]
            need(len(body)>0 and len(body)%4==0, "arm64 body")
            need(name not in code or code[name] == body, "target text disagreement")
            code[name] = body
            rows[path] = dict(metadata, text_sha256=sha(body), text_bytes=len(body))
    return code, rows


def controls(files):
    """Corrupted inputs stay in Python byte arrays and never reach the linker."""
    failures = []
    for name in NAMES:
        obj = files["macosx-"+name+".o"]
        for label, image, sdk in [("platform",obj,"iphoneos"), ("magic",b"\0"+obj[1:],"macosx")]:
            try:
                inspect(image,sdk,1)
            except ValueError:
                failures.append([name,label])
    need(len(failures) == 8, "a negative control was accepted")
    return failures


def verify(files, work):
    code, objects = input_code(files)
    rejected = controls(files)
    env = dict(PATH="/usr/bin:/bin:/usr/sbin:/sbin", HOME=str(work), TMPDIR=str(work),
               CLANG_MODULE_CACHE_PATH=str(work/"modules"), LC_ALL="C")
    def run(*cmd):
        result = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, capture_output=True,
                                env=env, timeout=90)
        if result.returncode:
            raise RuntimeError((Path(cmd[0]).name, result.returncode, result.stderr.decode()[:800]))
        return result.stdout.decode().strip()
    for n, b in files.items():
        (work/n).write_bytes(b)
    (work/"exercise.c").write_bytes(EXTRA.encode())
    images = {}
    for sdk in ("iphoneos","macosx"):
        triple, _, _ = TARGETS[sdk]
        xcrun = ["/usr/bin/xcrun", "--no-cache", "--sdk", sdk]
        sysroot = run(*xcrun,"--show-sdk-path")
        sdk_version = run(*xcrun,"--show-sdk-version")
        clang = run(*xcrun,"--find","clang")
        flags = ["-target",triple,"-isysroot",sysroot,"-O2","-Wall","-Wextra","-Werror"]
        run(clang,*flags,"-std=c11","-c","caller.c","-o",sdk+"-caller.o")
        run(clang,*flags,"-x","c++","-std=c++17","-fsyntax-only","caller.c")
        inputs = [sdk+"-caller.o", *[sdk+"-"+name+".o" for name in NAMES]]
        target = "example" if sdk == "macosx" else "libhia_example.dylib"
        if sdk == "iphoneos":
            options = ["-dynamiclib","-Wl,-install_name,@rpath/libhia_example.dylib",
                       "-Wl,-no_adhoc_codesign"]
        else:
            run(clang,*flags,"-std=c11","-c","exercise.c","-o","exercise.o")
            options = ["exercise.o"]
        run(clang,*flags,*options,*inputs,"-o",target)
        symbols, metadata = inspect((work/target).read_bytes(),sdk,2 if sdk=="macosx" else 6)
        need("_kit_example" in symbols, "missing C caller")
        if sdk == "iphoneos":
            need(not metadata["has_signature_command"], "unexpected iOS signature")
        for name, body in code.items():
            need(symbols["_"+name][:len(body)] == body, "linked text mismatch "+name)
        images[sdk] = dict(metadata, unchanged_bodies=sorted(code), cxx_header_check=True,
                           execution=None, sdk_version=sdk_version,
                           compiler=run(clang,"--version").splitlines()[0])
    values = list(map(int,run(work/"example").split()))
    need(values == [0,45,19,7,1<<32,2<<32,3<<32,4<<32,26], "native caller result")
    images["macosx"]["execution"] = dict(exit=0, kit_example=values[0], shift_250=values[1],
        exchange_rounds_3_and_4=values[2:4], status_words=values[4:8],
        checked_shift_values=256, checked_exchange_rounds=256,
        fold_lengths=values[8], copy_lengths=values[8], compared_output_bytes_per_copy=65535)
    return dict(input_sha256=PACKET_SHA, objects=objects, linked=images, negative_controls=rejected,
                files={k:sha(b) for k,b in sorted(files.items())}, exercise_sha256=sha(EXTRA.encode()),
                os=run("/usr/bin/sw_vers","-productVersion"), architecture=platform.machine(),
                device_run=False, deployed=False)


def main(wire):
    need(sys.platform=="darwin" and platform.machine()=="arm64", "Apple Silicon Mac required")
    files = packet(wire)
    with tempfile.TemporaryDirectory(prefix="hia-apple-") as tmp:
        work = Path(tmp).resolve()
        print("private build directory",work,file=sys.stderr,flush=True)
        print(json.dumps(verify(files,work),sort_keys=True,indent=2))


if __name__ == "__main__":
    main(sys.stdin.buffer.read(16385))
