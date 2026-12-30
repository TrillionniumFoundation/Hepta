"""SDK link and readback on Apple Silicon with opt-in local testing of reviewed inputs."""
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
import driver


TARGETS = {"macosx": ("arm64-apple-macos13.0", 1, 13), "iphoneos": ("arm64-apple-ios16.0", 2, 16)}
MAX_WIRE = (2 << 20)+1


def need(value, reason):
    if not value:
        raise ValueError(reason)


def sha(data):
    return sha256(data).hexdigest()


def packet(wire, approved_sha):
    need(len(wire) <= MAX_WIRE, "oversized packet")
    stream = zlib.decompressobj()
    raw = stream.decompress(b64decode(wire.strip(), validate=True), 32 << 20)
    need(stream.eof and not stream.unused_data and not stream.unconsumed_tail, "payload extent")
    need(sha(raw) == approved_sha, "unexpected SDK inputs")
    doc = json.loads(raw)
    names = tuple(p["api"]["name"] for p in doc["programs"])
    need(1 <= len(names) <= 128 and len(set(names))==len(names), "group size")
    data = {name: bytes.fromhex(value) for name, value in doc["files"].items()}
    expect = {name+".h" for name in names}
    expect |= {sdk+"-"+name+".o" for sdk in (*TARGETS, 'android') for name in names}
    need(set(data) == expect, "file inventory")
    data["caller.c"], counts = driver.caller(doc["programs"])
    return names, data, counts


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


def input_code(files, names):
    code, rows = {}, {}
    for name in names:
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
    def run(*cmd):
        result = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, capture_output=True,
                                env=env, timeout=90)
        if result.returncode:
            raise RuntimeError((Path(cmd[0]).name, result.returncode, result.stderr.decode()[:1100]))
        return result.stdout
    return run


def check_linked(image, sdk, kind, code):
    symbols, metadata = inspect(image, sdk, kind)
    need("_kit_example" in symbols, "missing ABI caller")
    if kind == 6:
        need(not metadata["has_signature_command"], "expected unsigned mobile library")
    else:
        need("_main" in symbols, "missing test main")
    for name, body in code.items():
        need(symbols["_"+name][:len(body)] == body, "linked text mismatch "+name)
    return metadata


def check_apple(work, sdk, code, run):
    triple, _, _ = TARGETS[sdk]
    xcrun = ["/usr/bin/xcrun", "--no-cache", "--sdk", sdk]
    sysroot = run(*xcrun,"--show-sdk-path").decode().strip()
    sdk_version = run(*xcrun,"--show-sdk-version").decode().strip()
    clang = run(*xcrun,"--find","clang").decode().strip()
    flags = ["-target",triple,"-isysroot",sysroot,"-O2","-Wall","-Wextra","-Werror"]
    if sdk == "macosx":
        flags.append("-DHIA_LOCAL_MAIN")
        options, kind, output = [], 2, "example"
    else:
        options = ["-dynamiclib", "-Wl,-install_name,@rpath/libhia_example.dylib",
                   "-Wl,-no_adhoc_codesign"]
        kind, output = 6, "libhia_example.dylib"
    obj = sdk+"-caller.o"
    run(clang,*flags,"-std=c11","-c","caller.c","-o",obj)
    run(clang,*flags,"-x","c++","-std=c++17","-fsyntax-only","caller.c")
    inputs = [sdk+"-"+name+".o" for name in code]
    run(clang,*flags,*options,"-Wl,-fatal_warnings",obj,*inputs,"-o",output)
    image = (work/output).read_bytes()
    metadata = check_linked(image, sdk, kind, code)
    # Reject a different deployment platform and a wrong expected byte for every symbol.
    controls = 0
    try:
        check_linked(image, "iphoneos" if sdk=="macosx" else "macosx", kind, code)
    except ValueError:
        controls += 1
    for name, body in code.items():
        bad = code.copy()
        bad[name] = bytes([body[0]^1])+body[1:]
        try:
            check_linked(image, sdk, kind, bad)
        except ValueError:
            controls += 1
    need(controls == len(code)+1, "Apple negative controls")
    return dict(metadata, sdk_version=sdk_version, compiler=run(clang,"--version").decode().splitlines()[0],
                unchanged_bodies=len(code), cxx_header_check=True, rejected_controls=controls, execution=None)


def check_android(ndk, work, files, run, names):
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
    objects = ["android-"+name+".o" for name in names]
    expected = {}
    for name, obj in zip(names, objects):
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
         all(s in inspection for s in [*names,"kit_example",out]), "NDK readelf")
    rejected = []
    for label, position in [("machine",18), ("api",locations["__api"]),
                            *[(n, locations[n]) for n in names]]:
        broken = bytearray(image)
        broken[position] ^= 1
        try:
            android_elf.verify_link(bytes(broken), expected)
        except ValueError:
            rejected.append(label)
    need(len(rejected)==len(names)+2,"undetected image mutation")
    return dict(details, abi="arm64-v8a", ndk_revision=revision,
                clang=run(cc,"--version").decode().splitlines()[0].split(" (https")[0],
                caller_sha256=sha((work/"android-caller.o").read_bytes()),
                archive=dict(sha256=sha((work/archive).read_bytes()), members=len(members),
                             bytes=(work/archive).stat().st_size),
                shared=dict(sha256=sha(image), bytes=len(image)), cxx_header_check=True,
                text_sha256={k:sha(v) for k,v in sorted(expected.items())},
                unchanged_bodies=len(expected), rejected_mutations=len(rejected), execution=None)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ndk", type=Path, required=True)
    parser.add_argument("--sha256", required=True, help="approved uncompressed packet digest")
    parser.add_argument("--run-macos", action="store_true", help="execute only a trusted reviewed corpus")
    options = parser.parse_args()
    need(sys.platform=="darwin" and platform.machine()=="arm64", "Apple Silicon build host required")
    names, files, counts = packet(sys.stdin.buffer.read(MAX_WIRE+1), options.sha256)
    code, _ = input_code(files, names)
    with tempfile.TemporaryDirectory(prefix="hia-sdk-") as tmp:
        work = Path(tmp).resolve()
        print("private build directory",work,file=sys.stderr,flush=True)
        for n, b in files.items():
            (work/n).write_bytes(b)
        run = runner(work)
        android = check_android(options.ndk.resolve(), work, files, run, names)
        texts = android.pop("text_sha256")
        need({k:sha(v) for k,v in code.items()} == texts, "Android and Apple object text disagreement")
        ios = check_apple(work, "iphoneos", code, run)
        mac = check_apple(work, "macosx", code, run)
        vectors = sum(item["vm"] for item in counts.values())
        statuses = sum(len(item["descriptor"]) for item in counts.values())
        if options.run_macos:
            expected = "passed "+str(vectors+statuses)+" calls"
            need(run(work/"example").decode().strip() == expected, "caller did not complete")
            mac["execution"] = dict(exit_code=0, all_calls=vectors+statuses, vm_returns=vectors,
                                    abi_rejections=statuses, stdout=expected)
        report = dict(input_sha256=options.sha256, host="darwin-arm64", android=android,
                      macos=mac, ios=ios, caller_sha256=sha(files["caller.c"]), checks=counts,
                      arm64_sha256=texts, emulator_started=False, device_run=False, deployed=False)
        print(json.dumps(report,sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
