"""Independent receipt checks with optional historical Core and object reconstruction."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PIN = "05d736d9e73bfdad3d42c043cac87c2c98700b4091897228ab60e5b10004ab75"
SECOND = "3a37333836710617c353ccfaa5584901f25fb3dd3b34c78eb8cbe8b85cf29843"
FULL_SECOND = "be1d7fdfbd93b823bcf5dcff0f9b8fde500886dda808c91ec09bc2bff72ecc1b"
PRIOR = "23e4b1893ed6591ec8092ce323c302327b78c8d49916e2359ccd6c11935c485c"
PLANNER = "d6d43c4c01556a392b01f808973c2feef8c1bb3324cc250604f29c0f9c279859"
SEEDS = ("initial-reader", "seed", "initial-writer")
ROLES = ("reader", "compiler", "writer")
CHILDREN = ("arm64_encoding", "arm64_scalar_packet", "arm64_scalar_lowering", "arm64_object_container",
            "bytesum", "controls", "partition", "selfhost")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pin(raw):
    return sha256(raw).hexdigest()


def chains():
    for i in range(1, 4):
        subjects = {k+str(i):k for k in ROLES}
        if i == 1:
            subjects["edit1"] = "edited"
        prior = SEEDS if i == 1 else tuple(k+str(i-1) for k in ROLES)
        yield prior, subjects, False, i == 3
    for current, nxt, source in (("edit1", "edit2", "edited"), ("edit2", "edit3", "edited"),
                                 ("edit3", "restored", "compiler"), ("restored", "roundtrip", "compiler")):
        yield ("reader3", current, "writer3"), {nxt:source}, current != "restored", False
    yield ("reader3", "compiler3", "writer3"), {k:k for k in CHILDREN}, False, True


def identity(d):
    prev_raw = (HERE.parent/"hia_compiler_android/results.json").read_bytes()
    need(pin(prev_raw) == PRIOR == d["predecessor"], "predecessor")
    previous = json.loads(prev_raw)
    need(d["schema"] == "hepta.hia.private-android-a64-self.v1" and d["commit"] == previous["commit"] and
         d["tree"] == previous["tree"] and d["tools"] == previous["tools"] and d["checks"]["relink"] is True
         and "incomplete" not in d, "provenance")
    for name in ("author.py", "reader.py", "packet.py", "device.py", "observe.c", "oracle.py", "objects.py",
                 "scalar.py", "link.py", "challenges.py", "run.py", "compiler.hepta", "reader.hepta", "writer.hepta"):
        need(pin((HERE/name).read_bytes()) == d["sources"][name], name)
    for role in ROLES:
        need(d["programs"][role]["source_sha256"] == d["sources"][role+".hepta"], role)
    for key in (*CHILDREN[:4], "bytesum", "selfhost"):
        path = "examples/hia_bootstrap/"+key+".hepta"
        need(d["programs"][key]["source_sha256"] == {**d["sources"], **previous["sources"]}[path], key)
    need(d["programs"]["partition"]["source_sha256"] ==
         pin((HERE.parent/"hia_native_partition/partition.hepta").read_bytes()), "planner source")
    return previous


def hardware(d):
    obs = d["android"]
    need(obs["pin_rechecked"] is True and obs["cleanup_confirmed"] is True and obs["abi"] == "arm64-v8a"
         and obs["api"] >= 26 and len(obs["runs"]) == 38, "Android hardware and cleanup")
    rows = []
    for b in obs["runs"]:
        k = b["key"]
        image = d["images"][k]
        code = image["text_sha256"]
        n = image["text_bytes"]
        need(b["loaded_before"] == code and len(set(r["name"] for r in b["rows"])) == len(b["rows"]),
             "unique calls and before text "+k)
        if b["status"] != 0:
            need(k == "controls" and b["status"] == 86 and b["loaded_after"] is None and
                 b["stdout_sha256"] == code and b["stdout_bytes"] == n and len(b["rows"]) == 1
                 and b["rows"][0]["trap_status"] == 86, "guard terminal")
            continue
        need(b["loaded_after"] == code and b["stdout_bytes"] == 2*n+sum(24+r["output_bytes"] for r in b["rows"])
             and b["wire_bytes"] == 4+sum(20+r["input_bytes"] for r in b["rows"]), "response extent "+k)
        for r in b["rows"]:
            rc, cap, area = r["rc"], r["cap"], r["area"]
            need(type(rc) is int and 0 <= rc < 1 << 32 and 0 <= cap <= 1 << 20 and 0 <= area <= 1 << 20
                 and type(r["elapsed_ns"]) is int and 0 < r["elapsed_ns"] <= 20000000000 and
                 r["output_bytes"] == (cap+8 if r["full"] else rc if rc <= cap else 0) and
                 (not r["full"] or area == 8) and type(r["output_unchanged"]) is bool, r["name"])
            rows.append(r)
    need(len(rows) == 316 and sum(r["rc"] >= 0xfffffffb for r in rows) == 109
         and sum(r["rc"] >= 0xfffffffb and not r["output_unchanged"] for r in rows) == 20,
         "positive or negative calls")
    for k, image in d["images"].items():
        cc, ld = image["commands"]
        need((k in SEEDS) == ("hosted_seed" in image) and cc[-4:] == ["-c", "observe.c", "-o", k+"/caller.o"]
             and ld[-5:] == [k+"/caller.o", "start.o", k+"/program.o", "-o", k+"/native"] and
             (k in SEEDS or "-DOFFSET=0" in cc), "observer-only commands "+k)


def generation_checks(d):
    runs, images = d["android"]["runs"], d["images"]
    known = set(SEEDS)
    need(len(d["generations"]) == 8, "generation count")
    for i, (prior, subjects, edited, controls) in enumerate(chains()):
        g = d["generations"][i]
        triple = runs[i*3:i*3+3]
        need(g["subjects"] == subjects and g["edited"] is edited and g["controls"] is controls and
             tuple(t["key"] for t in triple) == prior == tuple(g[k] for k in ROLES) and
             set(prior) <= known and not known.intersection(subjects), "dependency order")
        tables = [{r["name"]:r for r in t["rows"]} for t in triple]
        known.update(subjects)
        for key, name in subjects.items():
            src = d["programs"][name]
            read, lower, writer = [tab[key] for tab in tables]
            need(read["input_sha256"] == src["source_sha256"] and read["input_bytes"] == src["source_bytes"]
                 and read["output_sha256"] == lower["input_sha256"] == src["packet_sha256"] and
                 read["rc"] == lower["input_bytes"] == src["packet_bytes"] and
                 lower["output_sha256"] == images[key]["text_sha256"] and
                 lower["rc"] == images[key]["text_bytes"] == writer["input_bytes"]-66 and
                 writer["cap"] == 590856 and writer["rc"] == 0 and writer["full"] is True and
                 lower["fill"] == (165 if controls else 0), "native stage chain "+key)
        for table, negatives in zip(tables, (10, 17, 5)):
            extra = set(table)-set(subjects)
            need(len(extra) == (negatives if controls else 0), "control coverage")
            for k in extra:
                expected = (0xfffffffe if k.endswith(("-short", "-work")) else
                            0xffffffff if k.startswith(("ssa-", "reader-")) else 0xfffffffd)
                need(table[k]["rc"] == expected, "refusal "+k)
    need(set(images) == known and len(known) == 25, "all image producers")
    pins = {"reader1": "e4baccf6b27e4b11d19e3ebb341126316be41392da8d7fbd65ef59a234367fa7",
            "compiler1": "80d1fa5dcaa14ab5b2bd467736e64a773281964923124638238c62bb091e1a14",
            "writer1": "3529fcc94102a81a725f7567b619f118b80894e674c0303484f0cbdf9dc58507",
            "edit1": "ca27a74caaa367a7141dfdeadccd64400f2a65e0896f26266de17d23ef753e01",
            "edit2": "6cf9b9524e9d4bce5e913f67ef863bf4e0d33180cbc74eebc9406fbe971ed042",
            "restored": "30da905704f91074bfc174c8d2bafdb8dbb97c67fa3d9f01a0c890c4f747250b"}
    need(all(images[k]["object_sha256"] == digest for k, digest in pins.items()), "reviewed ELF objects")
    for field in ("object_sha256", "text_sha256", "executable_sha256"):
        for seed, role in zip(SEEDS, ROLES):
            need(images[seed][field] != images[role+"1"][field] ==
                 images[role+"2"][field] == images[role+"3"][field], "fixed point "+role)
        need(images["compiler1"][field] == images["roundtrip"][field] and
             images["edit2"][field] == images["edit3"][field] and
             len({images[k][field] for k in ("compiler1", "edit1", "edit2", "restored")}) == 4,
             "edit and restoration")


def children(d, previous):
    runs = d["android"]["runs"]
    need([b["key"] for b in runs[24:]] == ["bytesum", *(["controls"]*7), "partition", "selfhost",
          "arm64_scalar_packet", "arm64_scalar_lowering", "arm64_encoding", "arm64_object_container"] and
         [len(b["rows"]) for b in runs[24:]] == [6, 5, 1, 1, 1, 1, 1, 1, 62, 41, 13, 12, 35, 12],
         "program coverage")
    need([b["rows"][0]["name"] for b in runs[26:32]] ==
         ["byte-outside", "word-read", "word-write", "shift-64", "fill-overrun", "fill-offset"] and
         all(b["status"] == 86 for b in runs[26:32]), "fault coverage")
    raw = (HERE.parent/"hia_native_partition/records.json").read_bytes()
    need(pin(raw) == PLANNER, "held planner outputs")
    records = json.loads(raw)
    for r in runs[32]["rows"]:
        expected = records[r["name"]]
        n = expected["functions"]
        need(r["input_bytes"] == expected["bytes"]+1 and r["rc"] == 24+40*n+n*n and
             r["output_sha256"] == expected["native"] and r["area"] == 131072 and r["cap"] == 80000,
             "planner "+r["name"])
    need(d["checks"]["x86_compiler_object"] == previous["verification"]["compiler_object"], "x86 target")
    baseline = {r["key"]:r for run in previous["android"]["runs"] for r in run["rows"]}
    cross = runs[33]["rows"]
    for r, key in zip(cross[:4], ("selfhost", "compiler", "object", "edited")):
        need(r["input_sha256"] == baseline[key]["input_sha256"] and
             r["output_sha256"] == baseline[key]["output_sha256"] and r["rc"] == baseline[key]["return_u64"],
             "cross compiler "+key)
    need(all(row["rc"] == 0xffffffff and row["output_unchanged"] is True for row in cross[4:]), "cross refusals")
    scalar = d["android"]["scalar"]["observer"]
    need(scalar["programs"] == scalar["mapping_records_per_phase"] == 11 and scalar["cases"] == 868 and
         scalar["all_expected_results"] is True and scalar["actual_loaded_bytes_equal_before_after"] is True and
         scalar["loaded_mapping_permissions_observed"] is True and scalar["android_integer_abi_observed"] is True
         and scalar["whole_abi_formally_proved"] is False and scalar["fp_simd_registers_observed"] is False,
         "official scalar observations")
    need(d["checks"]["scalar_build"]["text_sha256"] ==
         "f2079666fd42a60704721ff937716ca8e45f890197187fafab34d24d7707b9e6", "scalar programs")
    for a, b, c in zip(runs[34]["rows"][:11], runs[35]["rows"][:11], runs[37]["rows"][:11]):
        need(a["name"] == b["name"] == c["name"] and a["output_sha256"] == b["input_sha256"]
             and a["rc"] == b["input_bytes"] and b["rc"] == c["rc"] == 0, "scalar packet chain")


def verify(d):
    prior = identity(d)
    hardware(d)
    generation_checks(d)
    children(d, prior)


def retained():
    raw = (HERE/"results.json").read_bytes()
    need(pin(raw) == PIN, "retained result")
    doc = json.loads(raw)
    verify(doc)
    return doc


def rebuild(doc, root):
    """Reconstruct all 22 device-produced text sections and object envelopes."""
    sys.path.insert(0, str(HERE))
    import run
    from hepta.hia_machine_aarch64_elf import write_elf_object
    from struct import pack
    need(doc["sources"] == run.sources(root), "historical implementation")
    units = run.programs(root)
    need({k:run.model(u) for k, u in units.items()} == doc["programs"], "all verified inputs")
    for i, (_, subjects, edit, _) in enumerate(chains()):
        rows = {r["name"]:r for r in doc["android"]["runs"][3*i+2]["rows"]}
        for key, name in subjects.items():
            text = run.reference(units[name], edited=edit)
            obj = write_elf_object(text, [{"name":"f0", "global":True, "offset":0, "size":len(text)}], [])
            image = doc["images"][key]
            wire = run.objects.envelope(text)
            witness = run.scalar.complete(key, wire, run.objects.CAP, pack("<Q", len(obj))+obj)
            need(pin(text) == image["text_sha256"] and pin(obj) == image["object_sha256"] and
                 rows[key]["input_sha256"] == pin(wire) and rows[key]["output_sha256"] == pin(witness.expected),
                 "reconstructed ELF and complete wire "+key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    doc = retained()
    if args.root:
        rebuild(doc, args.root.resolve(strict=True))
    print("PASS 3 seeds, 22 Android ELF successors, 322 tool calls and 868 scalar executions")
