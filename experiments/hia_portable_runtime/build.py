"""Cross-link the fixed test corpus with the Android NDK static C runtime."""
from pathlib import Path
import argparse
import json
import os
import platform
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SDK = HERE.parent/"hia_portable_sdk_corpus"
sys.path.insert(0, str(SDK))
sys.path.insert(0, str(HERE))
from traps import PACKET
import verify
from verify import need, sha

TRAPS = "4aba3b7501612ef125ed8cf54a911e5e8f15461a572f69124939fd80b9b47cb3"
CAPACITY = 65536+32

PRELUDE = r"""
#include <signal.h>
#include <stdatomic.h>
#include <sys/mman.h>
#include <unistd.h>
#if !defined(__ANDROID__) || !defined(__aarch64__) || __ANDROID_API__ != 24
#error Expected the Android AArch64 API 24 ABI
#endif

/* Only a fixed test function is active. Emit its relative fault offset on
   the second pass. The first pass uses normal unhandled SIGILL behavior. */
_Static_assert(ATOMIC_LONG_LOCK_FREE == 2, "need lock-free uintptr_t");
static _Atomic(uintptr_t) HIA_test_base;
static void HIA_on_ill(int sig, siginfo_t *info, void *context) {
    (void)context;
    if (sig != SIGILL || info == NULL || info->si_code <= 0) _exit(88);
    uint64_t rel = (uintptr_t)info->si_addr - HIA_test_base;
    if (write(1, &rel, sizeof(rel)) != sizeof(rel)) _exit(89);
    _exit(86);
}

int main(int argc, char **argv) {
    if (argc == 1) {
        int rc = kit_example();
        if (rc != 0) return rc;
        return write(1, "passed 3177 calls\n", 18) == 18 ? 0 : 81;
    }
    if (argc != 2 || strlen(argv[1]) != 3) return 82;
    const char *arg = argv[1];
    if (arg[0] == 'c') {
        struct sigaction handler;
        memset(&handler, 0, sizeof(handler));
        handler.sa_sigaction = HIA_on_ill;
        handler.sa_flags = SA_SIGINFO;
        sigemptyset(&handler.sa_mask);
        if (sigaction(SIGILL, &handler, NULL)) return 83;
    } else if (arg[0] != 'u') return 84;
    if (arg[1]<'0' || arg[1]>'9' || arg[2]<'0' || arg[2]>'9') return 85;
    const unsigned index = 10*(arg[1]-'0') + arg[2]-'0';
    uint8_t *map = (uint8_t *)mmap(NULL, 2*HIA_SDK_CAPACITY,
            PROT_READ|PROT_WRITE, MAP_SHARED, 0, 0);
    if (map == MAP_FAILED) return 87;
    uint8_t *input = map + HIA_SDK_GUARD;
    uint8_t *output = input + HIA_SDK_CAPACITY;
    if (write(1, "enter\n", 6) != 6) return 90;
    switch (index) {
"""

POSTLUDE = r"""
        default: return 91;
    }
    return 92; /* a trapping case returned */
}
"""


def inputs(wire, trap_bytes):
    need(sha(trap_bytes)==TRAPS, "VM trap identity")
    names, files, counts = verify.packet(wire, PACKET)
    need(len(names)==49 and sum(r["vm"] for r in counts.values())==3098 and
         sum(len(r["descriptor"]) for r in counts.values())==79, "caller scope")
    cases, tests = json.loads(trap_bytes), []
    for i, row in enumerate(cases):
        fn = row["name"]
        need(fn in names, "trap symbol")
        argv = []
        for root, param in zip(row["roots"], ("input","output")):
            argv.extend([param,str(len(root)//2)])
        argv.extend("UINT32_C("+str(a)+")" for a in row["args"])
        tests.append(f"        case {i}: HIA_test_base = (uintptr_t)&{fn}; "
                     f"(void){fn}({', '.join(argv)}); break;")
    caller = files["caller.c"] + (PRELUDE + "\n".join(tests) + POSTLUDE).encode()
    return names, files, caller, cases


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ndk", type=Path, required=True)
    p.add_argument("--packet", type=Path, required=True)
    p.add_argument("--traps", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    tools = args.ndk.resolve()/"toolchains/llvm/prebuilt"
    host = {"linux":"linux-x86_64","darwin":"darwin-x86_64"}[sys.platform]
    cc = tools/host/"bin/aarch64-linux-android24-clang"
    readelf = tools/host/"bin/llvm-readelf"
    revision, = [s.split("=",1)[1].strip() for s in (args.ndk/"source.properties").read_text().splitlines()
                 if s.startswith("Pkg.Revision")]
    names, files, caller, _ = inputs(args.packet.read_bytes(),args.traps.read_bytes())
    with tempfile.TemporaryDirectory(prefix="hia-static-") as temp:
        work = Path(temp).resolve()
        print("private build directory",work,file=sys.stderr,flush=True)
        run = verify.runner(work)
        (work/"caller.c").write_bytes(caller)
        objects = ["android-"+name+".o" for name in names]
        for key in [*objects, *(name+".h" for name in names)]:
            (work/key).write_bytes(files[key])
        flags = ["-O2","-fno-builtin","-fdata-sections","-ffunction-sections","-Wall","-Wextra","-Werror"]
        run(cc,*flags,"-std=c11","-c","caller.c","-o","caller.o")
        run(cc,"-static","-Wl,--gc-sections,--build-id=sha1,-z,noexecstack,-z,max-page-size=16384",
            "caller.o",*objects,"-o","cases")
        image = (work/"cases").read_bytes()
        headers = run(readelf,"-h","-lW","-n","-sW","cases").decode()
        need("AArch64" in headers and "Android" in headers and "INTERP" not in headers and
             "DYNAMIC" not in headers, "static Android ELF")
        syms = headers.splitlines()
        for label in ["__libc_init","main","kit_example","write","mmap",*names]:
            need(any(line.endswith(" "+label) for line in syms), "missing "+label)
        report = dict(packet=PACKET, traps=TRAPS, ndk=revision, host=platform.system()+"-"+platform.machine(),
                      clang=run(cc,"--version").decode().splitlines()[0].split(" (https")[0],
                      abi="arm64-v8a", api=24, caller_sha256=sha(caller), image_sha256=sha(image),
                      image_bytes=len(image), built_on_host=True)
        with args.out.open("xb") as f:
            f.write(image)
        print(json.dumps(report, sort_keys=True))


if __name__=="__main__":
    main()
