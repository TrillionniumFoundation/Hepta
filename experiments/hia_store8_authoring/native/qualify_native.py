"""Rebuild the native store8 expander, parser and admission programs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MATERIALS = ROOT/"experiments/hia_worker_public_f0/native_source"
sys.path[:0] = [str(ROOT), str(MATERIALS), str(HERE.parent)]
import native as n
import store8
import test_store8 as fixtures
from tools.generate_hia_core_admission_cli import MAGIC
from hepta.hia_agent_assembly import assemble_program

SOURCE = "52f64b33a71e12c2af6586ea4245ecb2f7f3179bd98f4bae8c5fe4f18de9f1ad"
CORE = "8c50e8c140e04c42ec01df8d09e7482497e01018f99aba41435141df93aac096"
EXPANDER = "de6ca8b7f05c5388e96944b88cf132e0d1ee7d654d5f1f8c2e75083c4fabf2a6"
FRONT = "942d69bff889b80757e725fa80a3653b55e881f62ca08b830bc7b81ba4421e8b"
ADMIT = "1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b"


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(raw):
    return sha256(raw).hexdigest()


def cases():
    s = fixtures.EXAMPLE
    yield "example", s
    yield "last item at EOF", s[:s.index(b"\n  ret")]
    yield "no last newline", s.rstrip(b"\n")
    yield "utf8", s.replace(b"block", "# 旧版 💻\nblock".encode()).replace(
        b"last=a", b"last=a \t# @store8").replace(b"\n", b"\r\n")
    yield "whitespace", s.replace(b"  @store8 ", b"\t@store8\t").replace(b"3] ", b"3]\t\t")
    yield "long identifier", s.replace(b"first", b"_"*128)
    for power in range(1, 20):
        yield "decimal carry "+str(power), s.replace(b"1:usize", str(10**power-1).encode()+b":usize")
    yield "last usize", s.replace(b"1:usize", b"18446744073709551613:usize")
    for k in [1, 2, 8, 10, 32, 99, 128, 255, 256]:
        names = b",".join(b"n%d=b" % j for j in range(k))
        yield "list "+str(k), s.replace(b"  @store8", b"  @store8 out[0:usize,%d] " % k + names + b"\n  @store8")
    for bad in (b"01", b"18446744073709551614", b"18446744073709551616", b"1"*21, b"-1", b"+1", b""):
        yield "bad base "+bad.decode(), s.replace(b"1:usize", bad+b":usize")
    for bad in (b"0", b"03", b"257", b"256", b"1", b"-3", b""):
        yield "bad count "+bad.decode(), s.replace(b",3]", b","+bad+b"]")
    for i, (old, new) in enumerate((
        (b"@store8", b"@store64"), (b"@store8 ", b"@store8"), (b"@store8", b"#@store8"),
        (b"out[", b"1["), (b"out[", b"["), (b"out[", b"u"*129+b"["),
        (b"usize", b"u32"), (b"] ", b"]"), (b"second=b", b"second= b"),
        (b"first=a", b"first=#"), (b"first", b"a"*129), (b"first", b"0"),
        (b"second", b""), (b"last=a", b"last=1"), (b"last=a", b"last=a,"),
        (b"last=a", b"last=a rogue"), (b"out[", b"out[ "), (b"last=a", b"last=a\rx"),
        (b"hia-store8.v1", b"hia-asm.v2"))):
        yield "bad syntax "+str(i), s.replace(old, new)
    for i, x in enumerate([b"\0", b"\x7f", b"\x1f", b"\xef\xbb\xbf", b"\xc0\x80",
                           b"\x80", b"\xf5", b"\xe0\x9f\x80", b"\xf4\x90\x80\x80",
                           b"\xed\xa0\x80", b"\xe1\xbf", b"\xf0\x8f\x8f\xbf"]):
        yield "encoding "+str(i), s+b"#"+x
    yield "lines", s+b"\n"*16384
    yield "expanded lines", s+b"\n"*(16384-8)
    yield "source line", s+b"#"*16385
    block = b"#"*16383+b"\n"
    room = 1048576-len(s)
    padded = s+block*(room//16384)+b"#"*(room % 16384)
    yield "expanded bytes", padded
    yield "input bytes", padded+b"#"
    grow = len(store8._expand(s)[0])-len(s)
    yield "exact expanded budget", padded[:-grow]


def bootstrap(seed, call, work):
    old, v, prior = n.setup(ROOT)
    old.validate_seed(seed, ROOT)
    raw = (HERE/"expand.hepta").read_bytes()
    need(digest(raw) == SOURCE and assemble_program(raw).sha256 == CORE, "expander source")
    image = call(seed, old.SEED, raw)
    need(digest(image) == EXPANDER and len(image) == 75500, "expander")
    composer = call(seed, old.SEED, (MATERIALS/"compose.hepta").read_bytes())
    files, _ = n.assemble_tools(work, composer, n.materials(ROOT, v), prior["source_sha256"], controls=False)
    adapter = call(seed, old.SEED, files["adapter"])

    def wrap(key, pin):
        code = call(seed, old.SEED, files[key])
        need(digest(code) == v.FLAT[key], "component image")
        app = call(adapter, v.EXTRA["adapter"], struct.pack("<QQ", MAGIC, len(code))+code)
        need(digest(app) == pin and app[489:] == code, "wrapped component")
        return app
    return image, wrap("assembly_core_frontend", FRONT), wrap("core_admission", ADMIT)


def qualify(seed, work):
    def call(image, pin, data, refusal=False):
        return n.call(work, image, pin, data, refusal=refusal)

    expander, frontend, admission = bootstrap(seed, call, work)
    checked = []
    for label, raw in cases():
        try:
            expected, pairs = store8._expand(raw)
        except ValueError:
            expected = None
        if len(raw) > 1048576:
            from tools.hia_selfhost_native_observer import execute
            # The executable's input adapter reports an overlong stream before f0.
            p = execute(expander, raw, cwd=work, timeout=10, _sealed_stdin=True)
            need(expected is None and p.returncode == 3 and not p.stdout and not p.stderr, label)
            actual = b""
            status = 3
        else:
            actual = call(expander, EXPANDER, raw, expected is None)
            status = 2 if expected is None else 0
        if expected is not None:
            need(expected == actual, label)
        checked.append([label, digest(raw), digest(actual) if actual else None, len(actual), status])
    encoders = []
    for name, pin, sequence in fixtures.ENCODERS:
        raw = (ROOT/name).read_bytes()
        need(digest(raw) == pin, "changed encoder")
        ordinary, draft = fixtures.encoder_forms(raw, sequence)
        expanded = call(expander, EXPANDER, draft)
        wire = call(frontend, FRONT, expanded)
        need(not call(admission, ADMIT, wire), "unexpected admission output")
        output, canonical, audit = store8.check(draft, raw)
        core = assemble_program(raw)
        need(output == expanded == ordinary and canonical == raw, "front end mismatch")
        need(n.compact(json.loads(wire)) == n.compact(core.as_dict()), "native Core mismatch")
        encoders.append(dict(path=name, items=len(audit["items"]), draft_sha256=digest(draft),
                             expanded_sha256=digest(expanded), wire_sha256=digest(wire),
                             source_sha256=pin, core_sha256=core.sha256))
    rejected = []
    for name, bad in [("missing", b"second=unbound"), ("duplicate", b"first=b"), ("type", b"second=first")]:
        raw = fixtures.EXAMPLE.replace(b"second=b", bad)
        expanded = call(expander, EXPANDER, raw)
        need(expanded == store8._expand(raw)[0], "changed spelling")
        try:
            store8.check(raw)
        except store8.ExpansionRejected as exc:
            code = exc.code
        else:
            raise ValueError("bad source accepted")
        wire = call(frontend, FRONT, expanded)
        call(admission, ADMIT, wire, True)
        rejected.append([name, code, digest(wire)])
    return dict(status="PASS", profile="hia-store8.v1", seed_sha256=digest(seed),
                source_sha256=SOURCE, core_sha256=CORE, expander_sha256=EXPANDER,
                frontend_sha256=FRONT, admission_sha256=ADMIT, encoders=encoders,
                structural_cases=checked, accepted_expansions=sum(bool(x[-2]) for x in checked),
                refused_expansions=sum(not x[-2] for x in checked),
                semantic_refusals=rejected, ordinary_grammar_changed=False, permits_execution=False)


if __name__ == "__main__":
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize, "use -I -B")
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--seed", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        record = qualify(args.seed.read_bytes(), Path(temp))
    print(json.dumps(record, sort_keys=True, indent=2))
