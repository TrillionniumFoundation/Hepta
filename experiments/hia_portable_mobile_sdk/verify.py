"""Cross-link the frozen mobile test inputs using an Android NDK and the iOS Simulator SDK."""
import argparse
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import android_elf

PACKET_SHA = "f25bff0c80d1f96ec0494a5e58332af8f9319c877b637067669e9b77d8b8ec5f"
NAMES = ("shift", "flow_exchange", "fold_bytes", "copy_slice")
TARGETS = {"iphonesimulator": ("arm64-apple-ios16.0-simulator", 7, 16), "iphoneos": ("arm64-apple-ios16.0", 2, 16)}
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
    expect |= {sdk+"-"+name+".o" for sdk in (*TARGETS, 'android') for name in NAMES}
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




def runner(work):
    env = dict(PATH="/usr/bin:/bin:/usr/sbin:/sbin", HOME=str(work), TMPDIR=str(work),
               CLANG_MODULE_CACHE_PATH=str(work/"modules"), LC_ALL="C")
    def run(*cmd, reject=False):
        result = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, capture_output=True,
                                env=env, timeout=90)
        if reject:
            diagnostic = result.stderr.decode()
            need(result.returncode != 0 and "iOS" in diagnostic and
                 "simulator" in diagnostic.lower(), "unexpected platform diagnostic")
            return diagnostic
        if result.returncode:
            raise RuntimeError((Path(cmd[0]).name, result.returncode, result.stderr.decode()[:1100]))
        return result.stdout
    return run


def check_apple(work, files, run):
    code, objects = input_code(files)
    sdk = "iphonesimulator"
    triple, _, _ = TARGETS[sdk]
    xcrun = ["/usr/bin/xcrun", "--no-cache", "--sdk", sdk]
    sysroot = run(*xcrun,"--show-sdk-path").decode().strip()
    sdk_version = run(*xcrun,"--show-sdk-version").decode().strip()
    clang = run(*xcrun,"--find","clang").decode().strip()
    flags = ["-target",triple,"-isysroot",sysroot,"-O2","-Wall","-Wextra","-Werror"]
    run(clang,*flags,"-std=c11","-c","caller.c","-o","sim-caller.o")
    run(clang,*flags,"-x","c++","-std=c++17","-fsyntax-only","caller.c")
    inputs = [sdk+"-"+name+".o" for name in NAMES]
    options = ["-dynamiclib", "-Wl,-install_name,@rpath/libhia_sim.dylib",
               "-Wl,-no_adhoc_codesign", "-Wl,-fatal_warnings","sim-caller.o"]
    run(clang,*flags,*options,*inputs,"-o","libhia_sim.dylib")
    symbols, metadata = inspect((work/"libhia_sim.dylib").read_bytes(),sdk,6)
    need("_kit_example" in symbols and not metadata["has_signature_command"], "caller or signature")
    for name, body in code.items():
        need(symbols["_"+name][:len(body)] == body, "linked text mismatch "+name)
    rejected = []
    for i, name in enumerate(NAMES):
        mismatched = inputs.copy()
        mismatched[i] = "iphoneos-"+name+".o"
        run(clang,*flags,*options,*mismatched,"-o","wrong-"+name+".dylib",reject=True)
        rejected.append(name)
    return dict(metadata, sdk_version=sdk_version, compiler=run(clang,"--version").decode().splitlines()[0],
                objects=objects, unchanged_bodies=sorted(code), cxx_header_check=True,
                rejected_device_inputs=rejected, execution=None)


def check_android(ndk, work, files, run):
    host = "darwin-x86_64"
    tools = ndk/"toolchains"/"llvm"/"prebuilt"/host/"bin"
    cc = tools/"aarch64-linux-android24-clang"
    cxx = tools/"aarch64-linux-android24-clang++"
    ar = tools/"llvm-ar"
    readelf = tools/"llvm-readelf"
    revision, = [s.split("=",1)[1].strip() for s in (ndk/"source.properties").read_text().splitlines()
                 if s.startswith("Pkg.Revision")]
    flags = ["-O2","-fPIC","-Wall","-Wextra","-Werror"]
    env_text = run(cc,"-dM","-E","-x","c","/dev/null").decode()
    need("#define __ANDROID__ 1" in env_text and "#define __aarch64__ 1" in env_text,
         "expected Android AArch64 predefines")
    (work/"api.h").write_text("#if __ANDROID_API__ != 24\n#error Unexpected API\n#endif\n")
    run(cc,*flags,"-std=c11","-include","api.h","-c","caller.c","-o","android-caller.o")
    run(cxx,*flags,"-std=c++17","-x","c++","-include","api.h","-fsyntax-only","caller.c")
    objects = ["android-"+name+".o" for name in NAMES]
    expected = {}
    for name, obj in zip(NAMES, objects):
        bodies, _, _ = android_elf.parse(files[obj],[name])
        expected[name] = bodies[name]
    archive = "libhia_example.a"
    members = ["android-caller.o", *objects]
    run(ar,"rcsD",archive,*members)
    need(run(ar,"t",archive).decode().splitlines()==members,"archive membership")
    for name in members:
        need(run(ar,"p",archive,name)==(work/name).read_bytes(),"archive bytes")
    out = "libhia_example.so"
    run(cc,"-shared","-Wl,-soname,"+out,"-Wl,-z,defs,-z,relro,-z,now,-z,noexecstack",
        "-Wl,-z,max-page-size=16384","-Wl,--whole-archive",archive,"-Wl,--no-whole-archive","-o",out)
    image = (work/out).read_bytes()
    locations, details = android_elf.verify_link(image, expected)
    inspection = run(readelf,"-h","-d","-n","--dyn-syms","--wide",out).decode()
    need("AArch64" in inspection and "Android" in inspection and
         all(s in inspection for s in [*NAMES,"kit_example",out]), "NDK readelf")
    rejected = []
    for label, position in [("machine",18), ("api",locations["__api"]),
                            *[(n, locations[n]) for n in NAMES]]:
        broken = bytearray(image)
        broken[position] ^= 1
        try:
            android_elf.verify_link(bytes(broken), expected)
        except ValueError:
            rejected.append(label)
    need(len(rejected)==6,"undetected image mutation")
    return dict(details, abi="arm64-v8a", ndk_revision=revision,
                clang=run(cc,"--version").decode().splitlines()[0].split(" (https")[0],
                caller_sha256=sha((work/"android-caller.o").read_bytes()),
                archive=dict(sha256=sha((work/archive).read_bytes()), members=members,
                             bytes=(work/archive).stat().st_size),
                shared=dict(sha256=sha(image), bytes=len(image)), cxx_header_check=True,
                text_sha256={k:sha(v) for k,v in sorted(expected.items())},
                unchanged_bodies=sorted(expected), rejected_mutations=rejected, execution=None)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ndk", type=Path, required=True)
    options = parser.parse_args()
    need(sys.platform=="darwin" and platform.machine()=="arm64", "Apple Silicon build host required")
    files = packet(sys.stdin.buffer.read(16385))
    with tempfile.TemporaryDirectory(prefix="hia-mobile-sdk-") as tmp:
        work = Path(tmp).resolve()
        print("private build directory",work,file=sys.stderr,flush=True)
        for n, b in files.items():
            (work/n).write_bytes(b)
        run = runner(work)
        android = check_android(options.ndk.resolve(), work, files, run)
        simulator = check_apple(work, files, run)
        for name in NAMES:
            obj = simulator["objects"]["iphonesimulator-"+name+".o"]
            need(android["text_sha256"][name] == obj["text_sha256"], "ARM64 text disagreement")
        report = dict(input_sha256=PACKET_SHA, host="darwin-arm64", android=android,
                      simulator=simulator, files={k:sha(b) for k,b in sorted(files.items())},
                      emulator_started=False, device_run=False, deployed=False)
        print(json.dumps(report,sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
