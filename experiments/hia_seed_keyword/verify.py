"""Check the public pins or verify an entire retained keyword build."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CK = HERE.parent / "hia_native_keyword_build"
PHASES = ("E1", "E2", "E3", "M1", "M2", "M3", "R1", "R2", "R3")
FILES = ("init", "unit", "core", "frame", "packer", "flat", "object", "compiler")
PRODUCTS = {"flat": "flat", "object": "elf-object", "compiler": "elf-executable"}
PINS = {
    "products.sha256": "ea9cf3400c97f313ae8e07f8190ff7a22e3957a053501c65d17c226fcc840fc9",
    "change_frame.hepta": "8dfa1e8c9b3b3139db4ac0681914e8921e40083418503e7da07d4ea02cc1291b",
    "from_seed.sh": "084fea084dda3637eb8d7f6b271be8e287e200790c3ea31bc1836b8941470d55",
    "backend-b348e7a.json": "75cde6f6bdafaa9b87636ae23834d5566ffa44917315c2159a55a20796cf9504",
    "keyword-6234595.json": "3abd069be88f2c547bfc400bd1465c72f8f55016cb1b71b4425c5c8762a57168",
}


def need(ok, what):
    if not ok:
        raise ValueError(what)


def pin(f):
    need(f.is_file() and not f.is_symlink(), str(f))
    return sha256(f.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check(work=None):
    for item, expected in PINS.items():
        need(pin(HERE / item) == expected, item)
    products = {phase: {} for phase in PHASES}
    rows = (HERE / "products.sha256").read_text().splitlines()
    for row in rows:
        digest, name = row.split("  ")
        phase, kind = name.split("/")
        need(kind in FILES and kind not in products[phase], "unexpected product")
        products[phase][kind] = digest
        if work:
            need(pin(work / name) == digest, name)
    need(len(rows) == 72 and all(list(r) == list(FILES) for r in products.values()), "incomplete")
    reference = read(CK / "successors.json")["successors"]
    for phase, expected in reference.items():
        need({v: products[phase][k] for k, v in PRODUCTS.items()} == expected, phase)
    base = products["E1"]
    need(all(products[k] == base for k in ("E2", "E3", "R2", "R3")), "incomplete recovery")
    need(products["M2"] == products["M3"], "changed fixed point")
    for kind in ("core", *PRODUCTS):
        need(len({products[p][kind] for p in ("E1", "M1", "M2", "R1")}) == 4, kind)
    backend, keyword = (read(HERE / n) for n in ("backend-b348e7a.json", "keyword-6234595.json"))
    for report in (backend, keyword):
        need(report["status"] == "PASS" and not report["production_activated"]
             and report["cold_checks"] == 11 and report["unique_tests"] == 118, "host admission")
    need(backend["selected_image_count"] == 51 and backend["verified_manifests"] == 54
         and keyword["nested_qualification_checks"] == 5171 and keyword["profiles"] == 3, "products")
    if work:
        need(pin(work / "seed") == pin(work / "recovered") ==
             "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60", "compiler")
        need(pin(work / "original.flat") ==
             "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96", "flat")
        source = work / "src"
        before = (source / "core").read_bytes()
        after = (source / "modified").read_bytes()
        need(pin(source / "core") == "d11de980c66837a99f2fd8328b7ba4ad505c31d08f0cab6a035e9b79cfd9a942"
             and before[128233:128235] == b"64"
             and after == before[:128233] + b"80" + before[128235:], "edit")
        for phase in PHASES:
            folder = work / phase
            init, body = ((folder / f).read_bytes() for f in ("init", "core"))
            for tag, product in enumerate(PRODUCTS):
                frame = (folder / (product + ".frame")).read_bytes()
                need(int.from_bytes(frame[8:16], "little") == len(init)
                     and int.from_bytes(frame[16:24], "little") == len(body)
                     and int.from_bytes(frame[28:32], "little") == tag
                     and frame[32:] == init + body, "component frame")
    print("PASS 72 product pins, two fixed points and restored original outputs",
          "with local files" if work else "using public records")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path)
    check(parser.parse_args().work)
