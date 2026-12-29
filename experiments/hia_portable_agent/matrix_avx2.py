"""AVX2 validation on the locked four-column schedule. The arithmetic path is unchanged."""
from __future__ import annotations

import argparse
from array import array
from collections import Counter
from contextlib import ExitStack
import ctypes as C
from hashlib import sha1
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prove_ordered_gemm as proof
import time_four_columns as four
from time_four_columns import ordered, prior, ref, GEMM, observe, digest, wire, need
from typed_linux import fixed, sealed

SCHEMA = "hepta.hia.gemm-validation.v1"
SOURCE = digest((HERE/"ordered_avx2.hepta").read_bytes())
EMITTER = "7b9253923dd31b1fd228f48f360475d7aa2b4cbcd01323a74f628cce9913a8bd"
TEXT = "678539552711cdec429a1f2be40fb33c2f43eb696199c1326d80adf60146c73f"
PINS = {"ordered_avx2.s": "55157d636efa156e7ddf02d2a1254ef1aa059888",
        "ordered_avx2.hepta": "3f76e72af7d77f3835f1090ef5e4d959bcf667be",
        "prove_ordered_gemm.py": "7d8e6bfea9213e02aa4325339c7a4d6a2233ad89",
        "time_four_columns.py": "e61b441f1dc056b6b0333765a6088acadf151561"}
NAME = ordered.NAME
REQUEST = b"\x84"+bytes.fromhex(ordered.CORE)+NAME.encode()
CPP = [x if x != "-mno-avx" else "-mavx2" for x in prior.CPP]+["-mno-fma"]
RUST = [x if not x.startswith("-Ctarget-feature=") else "-Ctarget-feature=+sse2,+avx2,-fma"
        for x in prior.RUST]

# Replace only the input predicate in the frozen matched four-column sources.
CPP_VALID = b"""static inline bool valid(const Byte* p,u64 length){
    const auto bias=_mm256_set1_epi64x(863);
    const auto from=_mm256_set1_epi64x(-9223372036854774934LL);
    const auto limit=_mm256_set1_epi64x(-9223372036854775532LL);
    const auto mask=_mm256_set1_epi64x(1073741823);
    auto error=_mm256_setzero_si256();
    for(u64 j=0;j<length;j+=32){
        auto input=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(p+j));
        auto doubled=_mm256_slli_epi64(input,1);
        auto e=_mm256_srli_epi64(doubled,53);
        auto residue=_mm256_sllv_epi64(doubled,_mm256_sub_epi64(e,bias));
        auto outside=_mm256_cmpgt_epi64(_mm256_sub_epi64(e,from),limit);
        auto low=_mm256_and_si256(doubled,_mm256_or_si256(outside,mask));
        error=_mm256_or_si256(error,_mm256_or_si256(low,residue));
    }
    return _mm256_testz_si256(error,error)!=0;
}
"""

RUST_VALID = b"""unsafe fn valid(p:*const u8,bytes:usize)->bool{
    let bias=_mm256_set1_epi64x(863);
    let from=_mm256_set1_epi64x(-9223372036854774934);
    let limit=_mm256_set1_epi64x(-9223372036854775532);
    let mask=_mm256_set1_epi64x(1073741823);
    let mut error=_mm256_setzero_si256();
    let mut j=0;
    while j<bytes{
        let input=_mm256_loadu_si256(p.add(j).cast());
        let doubled=_mm256_slli_epi64::<1>(input);
        let e=_mm256_srli_epi64::<53>(doubled);
        let residue=_mm256_sllv_epi64(doubled,_mm256_sub_epi64(e,bias));
        let outside=_mm256_cmpgt_epi64(_mm256_sub_epi64(e,from),limit);
        let low=_mm256_and_si256(doubled,_mm256_or_si256(outside,mask));
        error=_mm256_or_si256(error,_mm256_or_si256(low,residue));
        j+=32;
    }
    _mm256_testz_si256(error,error)!=0
}
"""


def source(rust):
    data = (HERE/("four_columns.rs" if rust else "four_columns.cc")).read_bytes()
    begin = data.index(b"unsafe fn valid" if rust else b"static inline bool valid")
    end = data.index(b"#[inline(always)]\nunsafe fn store" if rust else b"static inline bool store")
    return data[:begin]+(RUST_VALID if rust else CPP_VALID)+data[end:]


def identity(seed):
    for name, oid in PINS.items():
        data = (HERE/name).read_bytes()
        need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == oid, name)
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), prior=four.identity(seed),
                source=SOURCE, emitter=EMITTER, text=TEXT, pins=PINS, request=REQUEST.hex(),
                cpp_options=CPP, rust_options=RUST, cpp_source=digest(source(False)),
                rust_source=digest(source(True)))


def vector_proof():
    """Compare the AVX2 lane predicate to the scalar guard, including shift saturation."""
    log = {}
    word = z.BitVec("word", 64)
    x = word << 1
    e = z.LShR(x, 53)
    outside = e-(2**63+874) > z.BitVecVal(2**63+276, 64)
    low = x & (z.If(outside, z.BitVecVal(-1, 64), z.BitVecVal(0, 64)) | ((1 << 30)-1))
    # VPSLLVQ uses the full unsigned count. SMT-LIB bvshl also returns
    # zero when the count is >=64, unlike scalar shifts through CL.
    residual = x << (e-863)
    reject = low | residual
    ok = z.Or(x == 0, z.And(z.UGE(e, 874), z.ULE(e, 1150),
              x & ((1 << 30)-1) == 0, z.Or(z.UGE(e, 897), (x << (e-863)) == 0)))
    proof.prove(log, "unsigned_interval", z.BoolVal(True), outside == z.Or(z.ULT(e, 874), z.UGT(e, 1150)))
    proof.prove(log, "predicate", z.BoolVal(True), (reject == 0) == ok)
    a, b, c, d, acc = z.BitVecs("a b c d acc", 64)
    proof.prove(log, "error_union", z.BoolVal(True), ((a | b | c | d | acc) == 0)
                == z.And(a == 0, b == 0, c == 0, d == 0, acc == 0))
    start, length, i = z.Ints("start length i")
    proof.prove(log, "scan32", z.And(start > 0, length > 0, length % 32 == 0, start+length < 1 << 64,
                i >= 0, 32*i < length),
                z.And(start+32*i+32 <= start+length, (32*i+32 == length) == (i+1 == length/32)))
    return log


def check_code(text, scalar):
    """Recognize the changed byte region and require exact unchanged outer/inner text."""
    proof.decode(scalar, 4)
    prefix = scalar.index(bytes.fromhex("4989fb4801fe4531c9"))
    suffix = scalar.index(bytes.fromhex("4883ec100fae1c24"))
    need(text[:prefix] == scalar[:prefix], "ABI checks")
    old = proof.Reader(scalar)
    proof.guards(old)
    need(all(pos < prefix for pos, label in old.jumps if label in
             ("begin", "extent", "null", "address", "alias", "shape")), "fixed return targets")
    r = proof.Reader(text)
    r.pc = prefix
    r.mark("constants")
    r.labels["domain"] = old.labels["domain"]
    for j, constant in enumerate((863, 2**63+874, 2**63+276, (1 << 30)-1), 4):
        length = 4 if constant < 1 << 32 else 8
        r.expect("b8" if length == 4 else "48b8")
        need(r.number(length) == constant, "constant")
        r.expect("c4e1f96e")
        need(r.number(1) == 0xc0+8*j, "VMOVQ")
        r.expect("c4e27d59")
        need(r.number(1) == 0xc0+9*j, "VPBROADCASTQ")
    r.expect("c5e5efdb 4989fb 4801fe 4531c9")
    r.mark("scan")
    r.expect("c4c17e6f03 c5fd73f001 c5f573d035")  # unaligned load, double, extract e
    r.expect("c5f5fbd4 c4e2fd47d2")             # count=e-863 and variable shift
    r.expect("c5f5fbcd c4e27537ce")             # signed comparison on biased e
    r.expect("c5f5ebcf c5f5dbc8 c5f5ebca c5e5ebd9")
    r.expect("4983c320 4939f3")
    r.jump("below", "scan")
    r.expect("4585c9")
    r.jump("different", "done")
    r.expect("41ffc1 4989d3 4c89d6 48c1e60a 4801d6")
    r.jump("always", "scan")
    r.mark("done")
    r.expect("c4e27d17db c5f877")              # VPTEST then VZEROUPPER, flags retained
    r.jump("different", "domain")
    need(text[r.pc:] == scalar[suffix:], "unchanged floating environment, loop and all exits")
    r.take(len(text)-r.pc)
    r.complete()
    return dict(common_prefix=prefix, common_suffix=len(scalar)-suffix, changed_bytes=len(text)-prefix-len(scalar)+suffix)


def available():
    flags = [set(row.split(":", 1)[1].split()) for row in Path("/proc/cpuinfo").read_text().splitlines()
             if row.startswith("flags")]
    return bool(flags and all({"sse2", "avx", "avx2"} <= group for group in flags))


def build(compiler, work, gemm, stack, *, reference=None, expected=None):
    """Build from verified source, compare the full product, then map its one function."""
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
    from hepta.hia_machine_elf import _reference_write_elf_object
    need(available(), "all CPUs must admit AVX2")
    gemm.require_host()
    need(gemm.classify(gemm.reference_program()).sha256 == ordered.CORE and
         gemm.BUFFER_EXPORTS == ((NAME, 1 << 20),), "verified GEMM graph and extent")
    source_bytes = fixed(HERE/"ordered_avx2.hepta", SOURCE, 1 << 17)
    emitter = ordered.invoke(compiler, source_bytes, work)
    need(digest(emitter) == EMITTER, "emitter identity")
    linker = ordered.invoke(compiler, fixed(HERE.parent/"hia_multi_leaf/native/link.hepta",
                            ordered.LINK_SRC, 1 << 17), work)
    need(digest(linker) == ordered.LINKER, "linker identity")
    obj = ordered.invoke(emitter, REQUEST, work)
    image = ordered.invoke(linker, obj, work)
    bound = bind_scalar_leaf_artifact(obj, image, NAME)
    text = bound["text"]
    if reference is not None and text != reference:
        pos = next((i for i, (a, b) in enumerate(zip(text, reference)) if a != b),
                   min(len(text), len(reference)))
        raise ValueError(f"text differs at {pos}, {text[pos:pos+24].hex()} vs {reference[pos:pos+24].hex()}")
    need(digest(text) == TEXT and bound["entry"] == 0 and bound["text_vaddr"] == 4096,
         "body identity and mapping")
    info = dict(object=digest(obj), image=digest(image), text=digest(text), text_bytes=len(text))
    if expected is not None:
        need(expected == info, "certified product")
    else:
        need(reference is not None, "initial text oracle")
        normal = render_assembly(assemble_program(source_bytes)).encode()
        need(ordered.invoke(compiler, normal, work) == emitter, "normalized source")
        symbol = {"name": NAME, "global": True, "offset": 0, "size": len(reference)}
        need(obj == _reference_write_elf_object(reference, [symbol], []), "object oracle")
        for bad in (b"", REQUEST[1:], REQUEST+b"x", b"\x04"+REQUEST[1:],
                    REQUEST[:1]+b"x"+REQUEST[2:], REQUEST[:-1]+b"x"):
            ordered.invoke(emitter, bad, work, rejected=True)
    fd, path = stack.enter_context(sealed(image))
    lib = C.CDLL(path)
    fn = GEMM((NAME, lib))
    ptr = C.cast(fn, C.c_void_p).value
    need(C.string_at(ptr, len(text)) == text, "loaded bytes")
    observe(fd, ptr, text)
    return (lib, fn), (fd, ptr, text), info


def controls(opts, work):
    paths = {k: Path(shutil.which(getattr(opts, k))).resolve(strict=True)
             for k in (*prior.COMPILERS, "ld", "objdump")}
    need(paths["rustc"].name != "rustup", "real rustc executable")
    def run(key, args, directory):
        result = subprocess.run([paths[key], *args], cwd=directory, capture_output=True, timeout=90)
        need(result.returncode == 0, result.stderr.decode("utf-8", "replace")[:1800])
        return result.stdout.decode("ascii", "replace")
    info = {k: dict(version=run(k, ["--version"], work).splitlines()[0], sha256=digest(path.read_bytes()))
            for k, path in paths.items()}
    products, targets = {}, []
    for key in prior.COMPILERS:
        folder = work/("avx_"+key)
        folder.mkdir()
        rust = key == "rustc"
        data = source(rust)
        (folder/("test.rs" if rust else "test.cc")).write_bytes(data)
        run(key, RUST if rust else CPP, folder)
        run("ld", prior.LD, folder)
        path = folder/"test.so"
        assembly = run("objdump", ["-d", "--no-show-raw-insn", "test.so"], folder)
        ops = Counter(re.findall(r"^\s*[0-9a-f]+:\s+([a-z0-9]+)", assembly, re.M))
        need(not any(k.startswith(("vfm", "vfnm")) for k in ops) and "zmm" not in assembly
             and ops["vpsllvq"] and ops["vaddpd"] and ops["vmulpd"], "ordered AVX2 control "+key)
        lib = C.CDLL(str(path))
        targets.append((lib, GEMM((NAME, lib))))
        products[key] = dict(source=digest(data), image=digest(path.read_bytes()), instructions=dict(ops))
    return targets, dict(tools=info, products=products)


def configure(cli):
    cli.add_argument("--compiler", type=Path)
    for key, value in zip((*prior.COMPILERS, "ld", "objdump"), ("g++", "clang++", "rustc", "ld", "objdump"),
                          strict=True):
        cli.add_argument("--"+key, default=value)


def independent(work):
    scalar = ordered.assemble_reference(4, work)
    assembly = HERE/"ordered_avx2.s"
    obj, binary = work/"avx.o", work/"avx.bin"
    subprocess.run(["as", "--64", assembly, "-o", obj], check=True)
    subprocess.run(["objcopy", "-O", "binary", "-j", ".text", obj, binary], check=True)
    data = binary.read_bytes()
    need(digest(data) == TEXT, "AVX2 text")
    return data, dict(layout=check_code(data, scalar), solver=z.get_version_string(),
                      obligations=vector_proof())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    configure(cli)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8, "word layout")
    seed = 620019
    report = identity(seed)
    with TemporaryDirectory(prefix="avx-domain-") as directory, ExitStack() as stack:
        work = Path(directory)
        text, report["proof"] = independent(work)
        if opts.replay:
            raw = opts.replay.read_bytes()
            record = json.loads(raw)
            need(raw == wire(record)+b"\n" and all(record[k] == v for k, v in report.items()),
                 "proof and source identity")
            need(set(record["checks"]) == set(four.PANEL) and record["candidate"]["text"] == TEXT and all(
                 item["domain"] == dict(finite=6373, rejected=102171) and item["unaligned"] == 12
                 and item["alias"] == 2
                 and item["bounded"] == dict(valid_calls=30, result_words=7932, rejected=19)
                 and item["spread"] == dict(valid_calls=72, result_words=26556, rejected=19) for item in record["checks"].values()),
                 "preflight")
            sys.stdout.buffer.write(raw)
            return
        need(opts.compiler is not None and available(), "qualification host")
        _, _, gemm = ref.load_main(opts.source_root.resolve(strict=True))
        compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
        candidate, binding, report["candidate"] = build(compiler, work, gemm, stack, reference=text)
        foreign, report["controls"] = controls(opts, work)
        observer, report["observer"] = ref.build_probe(work, opts.gxx)
        report["checks"] = four.qualify(seed, [candidate, *foreign], observer)
        observe(*binding)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
