"""Offline qualification for repeated fresh x86-64 emission, without running the emitted fixtures."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter_ns as ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from material import BACKENDS, FILES, REPEAT, digest, material, need

MAGIC = b"HIAREP01"
SCHEMA = "hepta.hia.agent-repeated-emission.qualification.v1"
MATERIAL = "d638ca2a4eb19a5e7e09d65ea2a048fc3185d2ea0f4ba13c82c1a74267671dfa"
SOURCES = {
    "shape": "3e393cf951143678c6b278857a90bd1fd4d56809f4732ef6f2b58d806e15c9d9",
    "full": "4ed41bb854a682f7c08834630dedf56989487b6f4c2debac56362e3411436b4d",
    "reader": "84549adc7bd1c014fa6804c3847b6028707ce31df3ba89f8465588e4111a14e9",
    "probe": "50597614481d3203837018ad70aa65aef5a26cf3b8d875a1bccfdb3e5eb4f3dd",
}
PRODUCTS = {
    "shape": "ff80c7ce1b9f9098ac8744a8207c79269cb8d64beaa5b77713c14aaabc1db5d1",
    "full": "6ccd777351a5752ab431a6da3e42500b0a950ae0cac490f06596c3e657548f54",
    "reader": "47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425",
    "probe": "8f8038938b788155a30a20ae7509b95a016b6b6edde684d2ae07e940d75d3611",
}
WORKLOADS = {
    "agent_snapshot": "c90c3f1a9f82b7249c404fa9cdafa4415827212ff2e0165779563edc2bce2d3f",
    "core_json_build": "d08457126a73a9d72d32d51089e34f542cc282628e4be3cfd1a594854d9de2fe",
    "bootstrap": "9d5a31d5eb35850e6c88e8b4e304a57b0fa7a43d6ebc5b642cd29016b4e609e6",
}
SEED = "daa38b02d656505708dda2635e9f74fd20e448b81044fa35ea16dd4ebc47912d"
ABI_DIFF = [244,245,303,343,368,373,381,382,387,388,415,432]


def wire(doc):
    return json.dumps(doc, sort_keys=True, separators=(",",":"), allow_nan=False).encode()


def checked(path, sha):
    raw = path.read_bytes()
    need(digest(raw) == sha, "source or image identity "+str(path))
    return raw


def regular(opts):
    return {"shape": opts.standalone/"second/compiler", "full": opts.profile/"full"}


def template(opts, role):
    return (opts.profile/"full.hepta" if role == "full" else opts.standalone/"compiler.hepta")


def variant(key, opts):
    if key in FILES:
        return material(key, template(opts, key))
    source = checked(template(opts, "shape"), FILES["shape"][0])
    header = source.split(b"\n", 1)[0]
    if key == "reader":
        return header+source[source.index(b"\nfn p0("):source.index(b"\nfn f0(")+1]
    need(key == "probe", "verifier")
    common = checked(HERE/"repeat.hia.inc", REPEAT)
    return header+b"\n"+(HERE/"verify.hia.inc").read_bytes()+common[common.index(b"fn agent_verify("):]


def run(binary, data):
    result = subprocess.run([str(binary.resolve(strict=True))], input=data, capture_output=True,
                            env={"PATH":""}, cwd=HERE, timeout=600)
    need(not result.stderr and result.returncode in (0, 2, 3), "unexpected compiler failure "+str(result.returncode))
    need(bool(result.stdout) == (result.returncode == 0), "output protocol")
    return result.returncode, result.stdout


def build(opts, key, destination):
    start = ns()
    compiler = regular(opts)["full"]
    checked(compiler, BACKENDS["full"])
    checked(HERE/"material.py", MATERIAL)
    source = variant(key, opts)
    need(digest(source) == SOURCES[key], key+" complete source")
    projected = ns()
    status, image = run(compiler, source)
    emitted = ns()
    need(status == 0 and digest(image) == PRODUCTS[key], key+" product")
    path = destination/key
    with path.open("xb") as stream:
        stream.write(image)
    checked(path, PRODUCTS[key])
    path.chmod(0o500)
    return dict(material=projected-start, compile=emitted-projected, verify_write=ns()-emitted)


def prepare(opts, destination):
    destination.mkdir(mode=0o700)
    return {key: build(opts, key, destination) for key in PRODUCTS}


def v2(text):
    need(text.startswith(b'hia-asm.v1 '), "v1")
    text = text.replace(b'hia-asm.v1 ', b'hia-asm.v2 ', 1)
    text, n = re.subn(rb'(entry\((\w+)\)\nblock \2)\([^\n]*\)', rb'\1(*)', text)
    text, c = re.subn(rb' = const\(\) \{"value":([0-9]+)\}', rb' = const \1', text)
    need(n and c, "v2 entry and integer abbreviations")
    return text


def spellings(reader, source):
    original = v2(source)
    a, plain = run(reader, source)
    b, abbreviated = run(reader, original)
    need(a == b == 0 and plain == abbreviated, "equal HIA assembly-reader output")
    canonical = wire(json.loads(plain))
    return {"v1":source, "v2":original, "core":canonical}


def example_sets(opts, reader):
    for name, pin in WORKLOADS.items():
        path = (opts.standalone/"bootstrap.hepta" if name == "bootstrap" else
                opts.root/"examples/hia_bootstrap"/(name+".hepta"))
        source = checked(path, pin)
        yield name, spellings(reader, source)
        if name == "agent_snapshot":
            altered = source.replace(b'const() {"value":64}', b'const() {"value":65}', 1)
            need(len(altered) == len(source) and altered != source, "same-size edit")
            yield "changed", {"v1":altered}


def facts(inputs):
    doc = json.loads(inputs["core"])
    f = doc["functions"]
    blocks = [b for fn in f for b in fn["blocks"]]
    return dict(functions=len(f), blocks=len(blocks), ops=sum(len(b["ops"]) for b in blocks), module=doc["module"])


def envelope(data, setting, repeats):
    return MAGIC+bytes((setting, repeats))+data


def rejects(text):
    yield "syntax", b'{', 2
    yield "duplicate", b'{"x":0,"x":1}', 2
    yield "depth", b'{"x":'+b'['*65+b'1'+b']'*65+b'}', 3
    yield "unknown_module", b'{}', 2
    yield "broken_v1", text[:-4], 2
    yield "broken_v2", v2(text)[:-4], 2
    yield "unknown_op", text.replace(b'buffer.len(', b'abcdxx.len(', 1), 2
    yield "wrong_type", text.replace(b'v3:usize', b'v3:bool', 1), 2
    yield "undeclared", text.replace(b'buffer.len(v2)', b'buffer.len(no)', 1), 2


def verify_comparison(probe):
    # Each mismatch location, including the residual bytes after the last full word.
    positive = negative = 0
    for n in range(1, 34):
        for position in [*range(n), 254, 255]:
            data = bytes([position])+bytes(i % 256 for i in range(n-1))
            outcome = run(probe, data)
            if position == 255:
                need(outcome == (0,data), "saved output identity")
                positive += 1
            else:
                need(outcome == (2,b""), "mismatch rejection")
                negative += 1
    return dict(equal=positive, rejected=negative)


def test_rejection(regular, batches, text):
    invalid = {}
    for name, bad, status in rejects(text):
        for key in regular:
            for exe, request in [(regular[key], bad), (batches[key], envelope(bad,0,3)),
                                  (batches[key], envelope(bad,1,3))]:
                need(run(exe, request) == (status,b""), key+" rejection "+name)
        invalid[name] = status
    wrong = [b"", MAGIC, MAGIC+b"\x01\x01", envelope(b"q",0,1), envelope(b"{}",2,1),
             envelope(b"{}",1,17), envelope(b"{}",0,0), b"BADFRAME"+bytes([1,1])+text]
    for key in batches:
        for request in wrong:
            need(run(batches[key], request) == (2,b""), "control rejected")
    return dict(unchanged=invalid, malformed_headers_per_profile=len(wrong))


def qualification(opts):
    checked(HERE/"material.py", MATERIAL)
    native = regular(opts)
    products = {key:opts.work/key for key in PRODUCTS}
    for key, binary in native.items():
        checked(binary, BACKENDS[key])
    for key, binary in products.items():
        checked(binary, PRODUCTS[key])
        need(digest(variant(key,opts)) == SOURCES[key], "HIA material "+key)
    batches = {key:products[key] for key in BACKENDS}
    report = dict(schema=SCHEMA, host=BACKENDS, originals={k:v[0] for k,v in FILES.items()},
                  driver=digest(Path(__file__).read_bytes()), material=MATERIAL, include=REPEAT,
                  sources=SOURCES, products=PRODUCTS, fixtures=WORKLOADS, examples={},
                  comparison=verify_comparison(products["probe"]),
                  scope="Both modes receive one immutable HIA module per batch. Reuse covers the "
                        "admitted text only. Every repeated machine emission has fresh buffers. "
                        "Only the pinned compilers, HIA assembly reader and equality probe run.")
    for label, items in example_sets(opts, products["reader"]):
        print("qualifying", label, file=sys.stderr, flush=True)
        if label == "agent_snapshot":
            report["refusals"] = test_rejection(native, batches, items["v1"])
        evidence = dict(inputs={k:dict(bytes=len(v),sha256=digest(v)) for k,v in items.items()}, results={})
        if "core" in items:
            evidence["shape"] = facts(items)
        expected = {}
        counts = [2] if label == "bootstrap" else [1,3]
        if label == "changed":
            counts = [16]
        for key, binary in native.items():
            for version, data in items.items():
                status, actual = run(binary, data)
                need(status == 0 and expected.setdefault(key,actual) == actual, key+" spelling "+version)
                for k in counts:
                    for mode in (0,1):
                        result = run(batches[key], envelope(data,mode,k))
                        need(result == (0,actual), "fresh rebuild "+key+" "+version+" "+str((mode,k)))
            evidence["results"][key] = dict(bytes=len(expected[key]), sha256=digest(expected[key]))
        if label == "bootstrap":
            need(digest(expected["full"]) == SEED, "reproduce original bootstrap seed")
        if label == "changed":
            for key, raw in expected.items():
                baseline = report["examples"]["agent_snapshot"]["results"][key]
                need(digest(raw) != baseline["sha256"] and len(raw) == baseline["bytes"], "stale result")
        first, second = expected["full"], expected["shape"]
        changes = [i for i,(x,y) in enumerate(zip(first,second,strict=True)) if x != y]
        need(changes == (ABI_DIFF if label in ("core_json_build","bootstrap") else []), "entry differences")
        evidence.update(differing_offsets=changes, counts=counts, modes=["complete","reuse"])
        report["examples"][label] = evidence
    return report


def configure(cli):
    cli.add_argument("--profile",type=Path,required=True,help="directory with full and full.hepta")
    cli.add_argument("--standalone",type=Path,required=True,help="directory with compiler.hepta, bootstrap.hepta and second/compiler")
    cli.add_argument("--root",type=Path,required=True,help="Hepta source tree with examples/hia_bootstrap")
    cli.add_argument("--work",type=Path,required=True,help="new directory to build, or existing build for --ready")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    configure(cli)
    cli.add_argument("--ready",action="store_true")
    cli.add_argument("--replay",type=Path)
    opts=cli.parse_args()
    if not opts.ready:
        prepare(opts,opts.work)
    record = wire(qualification(opts))+b"\n"
    if opts.replay:
        need(record == opts.replay.read_bytes(), "repeat qualification")
    sys.stdout.buffer.write(record)


if __name__ == "__main__":
    main()
