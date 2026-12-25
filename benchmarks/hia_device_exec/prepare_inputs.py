"""Produce inputs for local, uninstalled Android ART and Win64 consumer checks."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HEPTA = "31ee3bf8893e77efc850dc32b4e14b85afbb7fac"
ENTRY = "0cf71b5834c3b33abe3e11d705b5995414d6fec86163f0a7a0ab622b35a25585"
PAST = Path(__file__).resolve().parents[1] / "hia_context_comparison"


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def execute(source, compiler, dest):
    require(subprocess.check_output(["git", "-C", source, "rev-parse", "HEAD"]).decode().strip() == HEPTA
            and not subprocess.check_output(["git", "-C", source, "status", "--porcelain"]), "Hepta source")
    require(digest(compiler.read_bytes()) == ENTRY, "unrecognized compiler")
    sys.path.insert(0, str(source))
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program
    from hepta.hia_safe_core_elf import _ELF
    from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files
    mobile = json.loads((PAST / "evidence/portable-jni.json").read_bytes())
    inputs = {name: digest(data) for name, data in fixture_files().items()}
    require(digest(json.dumps(inputs, sort_keys=True).encode()) == mobile["fixture_map_sha256"], "fixture drift")
    files = {}
    windows = PAST / "HIAScalars-win64.zip"
    require(digest(windows.read_bytes()) == "64192eefbbad1b6801aa94f4c3edc330b0544011e5796fbb0cbfbbb438307995",
            "Win64 library")
    with ZipFile(windows) as z:
        for ext in ("dll", "lib", "h"):
            files["HIAScalars." + ext] = z.read("HIAScalars." + ext)
    apk = PAST / "HIA-ScalarCheck-arm64-test.apk"
    require(digest(apk.read_bytes()) == "5ad8fcf1ea819d1cb0a776da1bcbcba1740668e59fa7bcc40d428239e1fb0596",
            "previous APK")
    with ZipFile(apk) as z:
        files["classes.dex"] = z.read("classes.dex")
        files["arm.so"] = z.read("lib/arm64-v8a/libhia_scalars.so")
    with ZipFile(PAST / "hia-scalars-arm64.aar") as z:
        files["classes.jar"] = z.read("classes.jar")
        require(z.read("jni/arm64-v8a/libhia_scalars.so") == files["arm.so"], "original AAR and APK")
    win = ['#include "HIAScalars.h"', '#include <stdio.h>', 'static int check(void) {']
    bridge = ['#include <jni.h>', '#include <stdint.h>', '#include <string.h>']
    case_index = 0
    records = []
    for index, (case, previous) in enumerate(zip(fixtures(), mobile["entries"], strict=True)):
        program = verify_program(case["document"])
        name = case["name"]
        require(program.sha256 == previous["core"] and name == previous["symbol"], "previous Core")
        target = verify_program({**program.as_dict(), "exports": [name]})
        require(target.scalar_entrypoints == program.scalar_entrypoints == {name}, "public API")
        wire = target.canonical_bytes
        raw = render_assembly(target).encode()
        objects = []
        for action, data in (("compile", wire), ("assemble", raw)):
            result = subprocess.run([compiler, action], input=data, capture_output=True, timeout=20,
                                    env={"PATH": "", "LANG": "C"})
            require(result.returncode == 0 and not result.stderr and result.stdout, "HIA compiler " + name)
            objects.append(result.stdout)
        obj, second = objects
        require(obj == second, "JSON and assembly disagreement")
        elf = _ELF(obj, 1)
        require(not any(s["type"] in (4, 9) and s["size"] for s in elf.sections), "unexpected relocation")
        text = elf.section(".text")
        export, = [s for s in elf.symbols(".symtab") if s["name"]]
        require(export["name"] == name and export["info"] == 18 and export["shndx"] == text["index"]
                and export["size"] + export["value"] == len(text["data"]), "single export extent")
        files["f%d.o" % index] = obj
        argc = len(case["document"]["functions"][0]["params"])
        typ = {"u8": "uint8_t", "u32": "uint32_t", "u64": "uint64_t"}[case["type"]]
        jni = "Java_org_trillionnium_hia_ScalarDemo_f" + str(index)
        signature = ", ".join(["JNIEnv *env", "jclass type"] + ["jlong a%d" % i for i in range(argc)])
        call = ", ".join("(%s)a%d" % (typ, i) for i in range(argc))
        bridge += ["extern %s %s(%s);" % (typ, name, ", ".join([typ]*argc) or "void"),
                   "JNIEXPORT jlong JNICALL %s(%s) {" % (jni, signature),
                   "    (void)env; (void)type;",
                   "    uint64_t value = (uint64_t)%s(%s);" % (name, call),
                   "    jlong result; memcpy(&result, &value, 8); return result;", "}"]
        for c in case["cases"]:
            args = ", ".join("(%s)UINT64_C(%s)" % (typ, hex(i)) for i in c["arguments"])
            case_index += 1
            win.append("    if ((uint64_t)%s(%s) != UINT64_C(%s)) return %d;" %
                       (name, args, hex(c["expected"]), case_index))
        records.append(dict(symbol=name, jni=jni, core=program.sha256, explicit_core=target.sha256,
                            cases=len(case["cases"]), object=digest(obj), text=digest(text["data"]),
                            export_offset=export["value"], bytes=len(text["data"])))
    require(case_index == 868 and len(records) == 11 and digest(compiler.read_bytes()) == ENTRY, "corpus")
    win.extend(["    return 0;", "}", "int main(void) {", "    int a = check(), b = check();",
                '    if (a || b) { fprintf(stderr, "failed at %d/%d\\n", a, b); return 1; }',
                '    puts("HIA_WIN64 868 868"); return 0;', "}"])
    files["consumer.c"] = ("\n".join(win) + "\n").encode()
    files["bridge.c"] = ("\n".join(bridge) + "\n").encode()
    files["exports.map"] = b"{ global: Java_org_trillionnium_hia_ScalarDemo_*; local: *; };\n"
    files["inputs.json"] = (json.dumps({"hepta": HEPTA, "entry": ENTRY, "rows": records,
        "source_files": {k: digest(v) for k,v in files.items()},
        "driver": digest(Path(__file__).read_bytes())}, indent=2, sort_keys=True)+"\n").encode()
    with ZipFile(dest, "x") as z:
        for key, value in sorted(files.items()):
            z.writestr(ZipInfo(key), value, compress_type=ZIP_DEFLATED)
    print(digest(dest.read_bytes()), dest.stat().st_size)


if __name__ == "__main__":
    execute(*(Path(k).resolve() for k in sys.argv[1:]))
