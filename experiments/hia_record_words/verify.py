"""Compare byte lanes and complete records against the prior HIA implementation."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import signal
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ORIGINAL = "f0b494ad5c283a1432d543a30fe1702ea85ecc0a9ef86b6acd5b55472e37181b"
SRC = "093d447f7a7df4c6afcf206623e6de18c43fd50be6140c382d925d9ac233da79"
STRICT = "bc2c51684cb816daa02c01fab57ac07c9659ef2d14bad463c4a6b13a2605e125"
IMAGES = {"words":"109774be38d74c57746c629bfc5bc61aac8f83c18943ceca465f67dee555cf9a",
          "strict":"1311bdfd620f81a93f12e097c33f346eaeaa0d59b8a69fd7b196e35fbe244690"}


def pin(p):
    return sha256(p.read_bytes()).hexdigest()


def samples(m, b):
    yield from b["fixtures"](m)
    start = b'{"name":"'
    end = b'","params":[],"returns":[],"effects":[],"entry":"b","blocks":[{"id":"b","params":[],"ops":[],"term":{"op":"return","values":["v1"]}}]}'
    for lane in range(8):
        for x in range(256):
            frame = m["sample"](start + b"a"*lane + bytes([x]) + b"z"*9 + end)
            ok = 33 <= x <= 126 and x not in (34, 92)
            yield "valid-byte" if ok else "invalid-byte", frame, m["expected"](frame) if ok else None
    for size in range(65):
        frame = m["sample"](start+b"x"*size+end)
        yield "tail", frame, m["expected"](frame)


def main(root, previous, baseline, installed, work):
    measure = previous/"hia_record_compare/measure_records.py"
    old = previous/"hia_record_bulk/check.py"
    if pin(old) != ORIGINAL:
        raise ValueError("reference")
    b = runpy.run_path(str(old))
    require = b["require"]
    require(sys.flags.isolated and sys.dont_write_bytecode and pin(measure) == b["MEASURE"], "isolated")
    m = runpy.run_path(str(measure))
    m["validate"](root)
    exp = root/"experiments"
    e = runpy.run_path(str(exp/"hia_partition_compare/measure.py"))
    f = runpy.run_path(str(exp/"hia_workspace_frontend/producer.py"))
    require(work == work.resolve() and root not in work.parents and previous not in work.parents, "output")
    work.mkdir(mode=0o700)
    require(pin(installed/"compiler") == e["SEED"] and
            pin(installed/"exec") == "66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2",
            "installed builders")
    raw = (HERE/"generate.py").read_bytes()
    require(raw.count(b"return batch(s,o,w)") == 1 and pin(HERE/"words.hepta") == SRC, "author")
    (work/"strict.py").write_bytes(raw.replace(b"return batch(s,o,w)", b"return 4294967295"))
    for key, script in (("words", HERE/"generate.py"), ("strict", work/"strict.py")):
        data = subprocess.check_output([sys.executable, "-IB", script, root], timeout=30)
        require(sha256(data).hexdigest() == (SRC if key == "words" else STRICT), "source")
        for cmd in ([installed/"compiler"], [installed/"exec", "assemble"]):
            p = subprocess.run(cmd, input=data, capture_output=True, timeout=25, check=True,
                               env=e["ENV"], cwd=work)
            require(not p.stderr and sha256(p.stdout).hexdigest() == IMAGES[key], key)
        (work/key).write_bytes(p.stdout)
        (work/key).chmod(0o500)
    require(pin(baseline/"hia") == f["BATCH"], "original")
    signal.signal(signal.SIGALRM, e["time_limit"])
    frames, inventory = m["corpus"](root, baseline, f)
    for frame, ref in frames:
        for key in IMAGES:
            e["invoke"](work/key, frame, ref)
    counts, transcript = Counter(), sha256()
    for kind, frame, ref in samples(m, b):
        for exe in (baseline/"hia", work/"words"):
            e["invoke"](exe, frame, ref)
        if kind != "original":
            e["invoke"](work/"strict", frame, None if kind in ("fallback", "late") else ref)
        counts[kind] += 1
        transcript.update(sha256(frame).digest()+sha256(ref or b"").digest()+bytes([0 if ref else 2]))
    m["validate"](root)
    require(all(pin(work/k) == v for k, v in IMAGES.items()) and pin(baseline/"hia") == f["BATCH"], "drift")
    result = dict(source=m["HEAD_ID"], generator=pin(HERE/"generate.py"), checker=pin(Path(__file__)),
                  images=IMAGES, script=SRC, strict=STRICT, original=f["BATCH"], frames=len(frames),
                  inventory=sha256(m["wire"](inventory)).hexdigest(), controls=dict(counts),
                  transcript=transcript.hexdigest(), compiler=pin(installed/"compiler"), agent=pin(installed/"exec"))
    target = work/"result.json"
    target.write_text(json.dumps(result, sort_keys=True, indent=2)+"\n")
    print("HIA_RECORD_WORDS_PASS", pin(target), len(frames), sum(counts.values()))


if __name__ == "__main__":
    main(*(Path(p) for p in sys.argv[1:]))
