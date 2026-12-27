"""Check two new, hand-specified schedules with the original decoder and dual solver."""
from pathlib import Path
import gzip
import hashlib
import io
import json
import sys
import zipfile

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/'v5-arm-leaf'
RUN = HERE.parent/'v5-arm-run'
ORIGINAL = "aab3a7daa82a93f711dcd489eee82a62cf452b1c85b2f8103073e44ae4d27b1a"
FO = "wsp_local_fosd_select"
QU = "wsp_quality_gate"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(name, text, archive):
    src = v.core.read_source((OLD/"samples"/(name+".hepta")).read_text())
    canonical = v.core.read_source(src.normalized["source"])
    raw, steps = v.encoder.emit(src, text)
    assert (raw, steps) == v.encoder.emit(canonical, text) == v.encoder.emit(src, text)
    objects = {}
    for target in v.encoder.TARGETS:
        obj = v.encoder.wrap(raw, name, target)
        body, _ = v.encoder.bind(obj, name, target)
        assert body == raw and obj == v.encoder.wrap(raw, name, target)
        objects[target] = obj
    forms, listing = v.decode.inspect(raw, steps)
    proof, ledger = v.machine.prove(src, forms, steps, listing)
    concrete = v.check_cases(name, forms, archive)
    return dict(core_sha256=src.normalized["core_sha256"], source_sha256=sha(src.source),
                canonical_sha256=sha(canonical.source), plan_sha256=sha(text.encode()),
                proof=proof, text_sha256=sha(raw), text_bytes=len(raw), concrete_model=concrete,
                name=name, objects=[sha(objects[t]) for t in run.TARGETS]), objects, ledger


def pack(pins, files):
    pins["files"] = {p: sha(b) for p, b in files.items()}
    files["manifest.json"] = run.wire(pins)
    run.LOCK = sha(files["manifest.json"])
    files["__main__.py"] = (RUN/"run.py").read_bytes().replace(b"LOCK_PLACEHOLDER", run.LOCK.encode())
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    blob = stream.getvalue()
    run.read_package(blob)
    return blob


def build(args):
    global v, run
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site):
        raise SystemExit("CPython 3.12 -I -B -S required")
    for line in (HERE/"modules.sha256").read_text().splitlines():
        value, path = line.split("  ")
        assert sha((HERE.parent/path).read_bytes()) == value
    sys.path.extend([str(HERE), str(OLD), str(RUN)])
    import verify as v
    import run
    validate, head = v.setup(args)
    assert all(Path(m.__file__).resolve().parent == HERE for m in (v.encoder, v.decode, v.machine))
    data = (RUN/"arm-leaf-mac.zip").read_bytes()
    assert sha(data) == ORIGINAL
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        run.LOCK = sha(z.read("manifest.json"))
        assert z.read("__main__.py") == (RUN/"run.py").read_bytes().replace(b"LOCK_PLACEHOLDER", run.LOCK.encode())
    pins, files, _ = run.read_package(data)
    assert head == pins["hepta"]
    cases = json.loads(gzip.decompress(files["cases.json.gz"]))
    report = dict(hepta=head, prior=ORIGINAL, changes={})
    for name, mutations in [
        (FO, [("x4 @one 0", "x4 @one 4"), ("@zero 4", "@zero 0"), ("@three 2", "@three 0")]),
        (QU, [("x1 x2 1", "x1 x2 2"), ("x3 x5 2", "x3 x5 3"), ("x11 x7 2", "x11 x7 0"), ("x3 x6 2", "x3 x6 0")]),
    ]:
        text = (HERE/(name+".plan")).read_text()
        old = pins["plans"][name]
        new, objects, ledger = check(name, text, cases)
        assert new.keys() == old.keys()
        for k in ("source_sha256", "canonical_sha256", "core_sha256", "concrete_model"):
            assert old[k] == new[k]
        for i, t in enumerate(run.TARGETS):
            files["objects/%d/%s.o" % (i, name)] = objects[t]
        assert files["samples/"+name+".plan"] != text.encode()
        files["samples/"+name+".plan"] = text.encode()
        pins["plans"][name] = new
        rejects = []
        for match, replacement in mutations:
            assert text.count(match) == 1, match
            try:
                check(name, text.replace(match, replacement), cases)
            except v.core.Reject as e:
                assert e.details["code"] == "not_equivalent", e.details
                rejects.append(e.details)
            else:
                raise AssertionError("unexpected acceptance")
        report["changes"][name] = dict(original=old, candidate=new, instructions=ledger,
                                      failures=rejects, objects={t: sha(b) for t,b in objects.items()})
    pins["variant_of_archive"] = ORIGINAL
    assert pins["inputs"] == [run.stream(pins, files, i)[2] for i in range(2)]
    blob = pack(pins, files)
    report["archive_sha256"] = sha(blob)
    validate()
    return blob, report


if __name__ == "__main__":
    assert len(sys.argv) in (4, 5)
    archive, evidence = build(sys.argv[1:4])
    if sys.argv[4:] == ["--archive"]:
        sys.stdout.buffer.write(archive)
    else:
        print(json.dumps(evidence, sort_keys=True, indent=2))
