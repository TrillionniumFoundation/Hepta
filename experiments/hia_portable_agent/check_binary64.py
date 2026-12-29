"""Exercise the two isolated direct binary64 profiles in the pinned main checkout.

Use exact integer dyadics for reference arithmetic. Never switches or edits
the active backend. The source root is a separate, trusted local checkout.
"""
from __future__ import annotations

import argparse
from array import array
import ctypes as C
from hashlib import sha1, sha256
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

MAIN = "632c7a928a762b2de842fed56f4d658ad07ff675"
PINS = {
    "hia_program_native.py": "505343fd31b49fedcd1278fff05cd25532f0dc4f",
    "hia_current_module_sources.py": "264f4558ce1049e250d1f5d6e34d68d5dfb854f9",
    "hia_binary64_profile_dispatch.py": "aa7342c2bb00507b78a2de7d6bd828045e555d35",
    "hia_binary64_r50_reference.hepta": "7f6fa63152d6fcc4866b547e674c02983527e684",
    "hia_binary64_sse2.py": "c50907a20b62197ae537b2d82f99da151119a9d0",
    "hia_binary64_sse2_encoding.py": "2b4d1c97c86bfcc1dc337780e9f0979afb5c2c8d",
    "hia_binary64_gemm.py": "45ed5eec86212c312e9d140aee6978f3bfe340c3",
    "hia_binary64_gemm2x128_reference.hepta": "3f6ac58d6248418af515cb920d7b602d2d2b5bb7",
    "hia_program.py": "1b6d74cd96378ee5a5c229cf9aef22a9df2113f8",
    "hia_agent_assembly.py": "e197a77670b72a37b5e2ec34b8f8b7f76f8c06fa",
    "hia_native_byte_abi.py": "1c5e935b9544f824b1f589c36d34c8bf8a3aadce",
    "hia_machine_elf.py": "08c300e2fe8bb849c08d37e4ff57243a86576148",
}
SIGN = 1 << 63
FRAC = (1 << 52)-1
INF = 0x7ff0000000000000
NAN = 0x7ff8000000000000
ONE = 0x3ff0000000000000
MXCSR = (0x1f80, 0x3f80, 0x5f80, 0x7f80, 0x9f80, 0xffbf)
SHAPES = (1, 3, 17, 128, 512)
U = C.c_uint64
PTR = C.POINTER(U)
SCALAR = C.CFUNCTYPE(U, U, U)
GEMM = C.CFUNCTYPE(U, PTR, U, PTR, U, PTR, U, U)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def load_main(root):
    need((root/"pyproject.toml").is_file(), "checkout root")
    for name, oid in PINS.items():
        data = (root/"hepta"/name).read_bytes()
        need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == oid, "main file "+name)
    sys.path.insert(0, str(root))
    from hepta import hia_program_native as backend
    from hepta import hia_binary64_sse2 as scalar
    from hepta import hia_binary64_gemm as gemm
    for module in (backend, scalar, gemm):
        need(Path(module.__file__).resolve().parent == root/"hepta", "selected source")
    return backend, scalar, gemm


def rounded(sign, integer, scale):
    """Encode sign * integer * 2**scale in binary64, ties to even."""
    if not integer:
        return sign
    quantum = max(-1074, integer.bit_length()-53+scale)
    discard = quantum-scale
    if discard <= 0:
        digits = integer << (-discard)
    else:
        q, remainder = divmod(integer, 1 << discard)
        twice = remainder << 1
        digits = q + int(twice > (1 << discard) or (twice == 1 << discard and q & 1))
    if digits >= 1 << 53:
        digits >>= 1
        quantum += 1
    if digits < 1 << 52:
        need(quantum == -1074, "subnormal precision")
        return sign | digits
    biased = quantum+1075
    return sign | (INF if biased >= 2047 else (biased << 52) | (digits & FRAC))


def finite(word):
    exponent = (word >> 52) & 2047
    return (word & FRAC) + ((1 << 52) if exponent else 0), max(1, exponent)-1075


def expected(op, a, b):
    u, v = a & (SIGN-1), b & (SIGN-1)
    if u > INF or v > INF:
        return NAN
    if op == "mul64":
        sign = (a ^ b) & SIGN
        if u == INF or v == INF:
            return sign | INF if min(u, v) else NAN
        x, i = finite(a)
        y, j = finite(b)
        return rounded(sign, x*y, i+j)
    need(op == "add64", "unknown operation")
    if u == INF and v == INF:
        return NAN if a != b else a
    if u == INF or v == INF:
        return a if u == INF else b
    x, i = finite(a)
    y, j = finite(b)
    scale = min(i, j)
    total = ((-x if a & SIGN else x) << (i-scale))+((-y if b & SIGN else y) << (j-scale))
    sign = (a & b & SIGN) if total == 0 else SIGN if total < 0 else 0
    return rounded(sign, abs(total), scale)


def lift(word):
    field = (word >> 23) & 255
    need(field != 255, "finite f32")
    coefficient = (word & 0x7fffff) + ((1 << 23) if field else 0)
    return rounded((word >> 31) << 63, coefficient, max(1, field)-150)


def scalar_cases(seed):
    # Include signed zero, very small and large subnormals, the transition to
    # normal, halfway additions, carry, overflow, infinities and both NaN kinds.
    positive = [0, 1, 2, 3, FRAC-1, FRAC, FRAC+1, FRAC+2, 970 << 52, 969 << 52,
                ONE-1, ONE, ONE+1, ONE+2, ONE+(1 << 51), 1024 << 52, INF-2, INF-1,
                INF, INF+1, NAN, NAN+17, SIGN-1]
    corpus = [v | sign for v in positive for sign in (0, SIGN)]
    cases = [(a, b) for a in corpus for b in corpus]
    rng = random.Random(seed)
    for _ in range(4096):
        cases.append((rng.getrandbits(64), rng.getrandbits(64)))
    for exponent in range(1, 2047):
        a = (exponent << 52) | rng.getrandbits(52)
        cases.extend(((a, (a-1) | SIGN), (a, rng.randrange(1, 1 << 52))))
    return cases


def scalar_table(seed, operation):
    words = array("Q")
    for a, b in scalar_cases(seed):
        words.extend((a, b, expected(operation, a, b)))
    return words


def matrix(seed, n):
    rng = random.Random((seed << 16)+n)
    special = [0, 0x80000000, 1, 0x80000001, 0x007fffff, 0x00800000,
               0x7f7fffff, 0xff7fffff, 0x3f800000, 0xbf800000, 0x3f800001]
    def word(j):
        if j%5 == 0:
            return lift(special[(j//5) % len(special)])
        return lift((rng.getrandbits(1) << 31) | rng.randrange(0x7f800000))
    h = array("Q", (word(j) for j in range(256)))
    w = array("Q", (word(j+1) for j in range(128*n)))
    result = array("Q")
    for row in range(2):
        for col in range(n):
            bits = 0
            for k in range(128):
                prod = expected("mul64", h[row*128+k], w[col*128+k])
                bits = expected("add64", bits, prod)
            need(bits & INF != INF, "finite dot product")
            result.append(bits)
    return h, w, result


def fixtures(seed):
    scalar = {key: scalar_table(seed, key) for key in ("add64", "mul64")}
    gemm = {n: matrix(seed, n) for n in SHAPES}
    digests = dict(scalars={key: digest(data) for key, data in scalar.items()},
                   matrices={str(n): [digest(a) for a in inputs] for n, inputs in gemm.items()})
    return scalar, gemm, digests

PROBE = b"""#include <cstdint>
#include <immintrin.h>
using u64=std::uint64_t;
using Scalar=u64(*)(u64,u64);
using Gemm=u64(*)(const u64*,u64,const u64*,u64,u64*,u64,u64);
extern "C" u64 check_scalar(Scalar fn,const u64* table,u64 count,unsigned policy,u64* observed){
    const unsigned saved=_mm_getcsr();
    _mm_setcsr(policy);
    for(u64 i=0;i<count;++i){
        const u64 value=fn(table[3*i],table[3*i+1]);
        const unsigned actual=_mm_getcsr();
        if(actual!=policy || value!=table[3*i+2]){
            observed[0]=value;
            observed[1]=actual;
            _mm_setcsr(saved);
            return i+1;
        }
    }
    _mm_setcsr(saved);
    return 0;
}
extern "C" u64 check_matrix(Gemm fn,const u64* h,u64 a,const u64* w,u64 b,
                            u64* y,u64 c,u64 n,unsigned policy,u64* observed){
    const unsigned saved=_mm_getcsr();
    _mm_setcsr(policy);
    const u64 result=fn(h,a,w,b,y,c,n);
    const unsigned actual=_mm_getcsr();
    _mm_setcsr(saved);
    observed[0]=actual;
    return result;
}
"""


def build_probe(work, name):
    compiler = Path(shutil.which(name)).resolve(strict=True)
    src, path = work/"observer.cc", work/"observer.so"
    src.write_bytes(PROBE)
    options = ["-std=c++17", "-O2", "-msse2", "-fPIC", "-shared", src.name, "-o", path.name]
    subprocess.run([compiler, *options], cwd=work, check=True, timeout=90)
    dll = C.CDLL(str(path))
    dll.check_scalar.argtypes = [SCALAR, PTR, U, C.c_uint32, PTR]
    dll.check_scalar.restype = U
    dll.check_matrix.argtypes = [GEMM, PTR, U, PTR, U, PTR, U, U, C.c_uint32, PTR]
    dll.check_matrix.restype = U
    return dll, dict(compiler=digest(compiler.read_bytes()), options=options, image=digest(path.read_bytes()))


def address(buffer):
    return (U*len(buffer)).from_buffer(buffer)


def scalar_check(probe, dll, tables):
    total = 0
    for name, data in tables.items():
        fn = SCALAR((name, dll))
        for policy in MXCSR:
            seen = (U*2)()
            error = probe.check_scalar(fn, address(data), len(data)//3, policy, seen)
            if error:
                a, b, want = data[(error-1)*3:error*3]
                raise ValueError(f"{name}({a:#x}, {b:#x}) returned {seen[0]:#x}, expected {want:#x}, "
                                 f"caller MXCSR {policy:#x}, observed {seen[1]:#x}")
            total += len(data)//3
    return total


def matrix_check(probe, dll, matrices):
    fn = GEMM(("r17_gemm2x128", dll))
    stats = dict(valid_calls=0, result_words=0, rejected=0)
    def run(n, h, w, out, csr, status, *, trim=False):
        seen = (U*1)()
        before = digest(h), digest(w)
        sentinel = bytes(out)
        actual = probe.check_matrix(fn, address(h), len(h)*8, address(w), len(w)*8,
                                    address(out), len(out)*8-int(trim), n, csr, seen)
        need(actual == status and seen[0] == csr, f"GEMM status {actual}, MXCSR {seen[0]:#x}")
        need(before == (digest(h), digest(w)), "read-only matrices")
        if status:
            need(bytes(out) == sentinel, "rejection modified the output")
            stats["rejected"] += 1
        else:
            stats["valid_calls"] += 1
            stats["result_words"] += len(out)

    for n, (h, w, reference) in matrices.items():
        for policy in MXCSR:
            output = array("Q", [NAN])*len(reference)
            run(n, h, w, output, policy, 0)
            need(output == reference, "matrix bits differ for N="+str(n))
    h, w, reference = matrices[1]
    result = array("Q", [NAN])*len(reference)
    for n in (0, 513):
        run(n, h, w, result, MXCSR[-1], 1)
    run(1, h, w, result, MXCSR[-1], 1, trim=True)
    for bad in (1, ONE+1, INF, INF | SIGN, NAN, INF+1, 873 << 52, 1151 << 52):
        a, b = h[:], w[:]
        a[-1] = bad
        run(1, a, w, result, MXCSR[-1], 2)
        b[-1] = bad
        run(1, h, b, result, MXCSR[-1], 2)
    return stats


def build(backend, profile, work, tag, *, software=False):
    program = profile.reference_program()
    scalar = hasattr(profile, "EXPORTS")
    exports = () if scalar else profile.BUFFER_EXPORTS
    selection = None if software else profile.SELECTION
    options = dict(binary64_sse2=selection, foreign_buffer_exports=exports)
    image = backend.emit_program_machine(program, **options)
    path = work/(tag+".so")
    receipt = backend.compile_program_machine(image, program=program, output=path, kind="shared",
                                               linker="ld", binary64_sse2=selection)
    if software:
        fresh = backend.emit_program_machine(program, **options)
        other = work/(tag+"-repeat.so")
        copy = backend.compile_program_machine(fresh, program=program, output=other,
                                              kind="shared", linker="ld")
        need(image == fresh and digest(other.read_bytes()) == receipt["artifact_sha256"]
             and copy["artifact_sha256"] == receipt["artifact_sha256"], "Core replication")
    else:
        check = profile.verify_binary64_library if scalar else profile.verify_gemm_library
        check(program, library=path, receipt=receipt, binary64_sse2=selection)
    need(digest(path.read_bytes()) == receipt["artifact_sha256"], "product identity")
    keep = ("core_sha256", "implementation_sha256", "machine_text_bytes", "machine_text_sha256",
            "object_sha256", "artifact_sha256", "profile", "exports", "foreign_buffer_exports")
    return path, {key: receipt[key] for key in keep}


def identity(seed):
    return dict(schema="hepta.hia.binary64-comparison.v1", main=MAIN, pins=PINS,
                driver=digest(Path(__file__).read_bytes()), observer=digest(PROBE),
                mxcsr=list(MXCSR), sizes=list(SHAPES), seed=seed)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--source-root", type=Path)
    group.add_argument("--replay", type=Path)
    cli.add_argument("--build-only", action="store_true")
    cli.add_argument("--gxx", default="g++")
    cli.add_argument("--seed", type=int, default=710203)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8, "u64 layout")
    seed = opts.seed
    if opts.replay:
        raw = opts.replay.read_bytes()
        report = json.loads(raw)
        seed = report["seed"]
        need(raw == wire(report)+b"\n" and all(report[k] == v for k, v in identity(seed).items()),
             "canonical report identity")
    need(type(seed) is int and 0 <= seed < 1 << 32, "seed")
    scalars, matrices, checks = fixtures(seed)
    if opts.replay:
        need(checks == report["reference_sha256"], "integer reference results")
        if "observed" in report:
            n = sum(len(a)//3 for a in scalars.values())*len(MXCSR)
            template = dict(valid_calls=len(matrices)*len(MXCSR), result_words=sum(SHAPES)*2*len(MXCSR),
                            rejected=19)
            need(report["observed"] == dict(scalar=n, scalar_core=n, matrix=template,
                 matrix_core=dict(valid_calls=6, result_words=12, rejected=19)), "counts")
        sys.stdout.buffer.write(wire(checks)+b"\n")
        return
    backend, scalar, gemm = load_main(opts.source_root.resolve(strict=True))
    report = dict(**identity(seed), reference_sha256=checks)
    with TemporaryDirectory(prefix="main-binary64-") as directory:
        work = Path(directory)
        pending, products = {}, {}
        for tag, profile, software in (("scalar", scalar, False), ("matrix", gemm, False),
                                       ("scalar_core", scalar, True), ("matrix_core", gemm, True)):
            path, record = build(backend, profile, work, tag, software=software)
            pending[tag] = path
            products[tag] = record
        report["products"] = products
        if not opts.build_only:
            probe, report["observer_build"] = build_probe(work, opts.gxx)
            observations = {}
            for tag, path in pending.items():
                library = C.CDLL(str(path))
                if tag.startswith("scalar"):
                    observations[tag] = scalar_check(probe, library, scalars)
                else:
                    tables = matrices if tag == "matrix" else {1: matrices[1]}
                    observations[tag] = matrix_check(probe, library, tables)
            report["observed"] = observations
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
