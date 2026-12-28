"""Reassemble original HIA and check every selector against every checked Core with Z3."""
import argparse
import json
from pathlib import Path
import plistlib
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import BUNDLES, binary, entries, info, inspect_bundles, prepare
from model import ARM, KEYS, PINS, PLATFORM, compare_all, digest, require, table

MODEL = "f066c1ada34ac09ee7be6dc5e884f143469c10f35d2bf5cf75d626ab75b4539d"


def read_build(rows, out):
    record = json.loads((out / "report.json").read_bytes())
    sdk, apps = record["sdk"], record["unsigned_apps"]
    require(record["schema"] == "hia.ios.build.v1" and sdk in PLATFORM and record["pins"] == PINS
            and apps in (0, len(BUNDLES)) and record["status"] == "PASS", "wrong build schema or status")
    require(record["build_sources"] == {p: digest((HERE / p).read_bytes())
            for p in ("model.py", "build.py", "App.m", "Vectors.c")}, "builder source changed")
    with tempfile.TemporaryDirectory() as tmp:
        expected = prepare(rows, Path(tmp), sdk)
        for p in Path(tmp).glob("*/*"):
            require((out / p.relative_to(tmp)).read_bytes() == p.read_bytes(), "build file mismatch " + p.name)
    if apps:
        expected.update(inspect_bundles(rows, out, sdk, expected["bundles"]))
        archive = (out / "suite" / "selectors.a").read_bytes()
        expected["bundles"]["suite"]["archive_sha256"] = digest(archive)
        require(archive.startswith(b"!<arch>\n"), "not a static archive")
        for member in entries("suite").values():
            obj = (out / "suite" / (member + ".o")).read_bytes()
            require(archive.count(obj) == 1, "archive does not include expected object " + member)
    require(all(record[key] == value for key, value in expected.items()), "build report mismatch")
    texts = {"direct": {}, "suite": {}}
    for bundle in BUNDLES:
        work = out / bundle
        if apps:
            data = binary(work).read_bytes()
            plist = plistlib.loads((binary(work).parent / "Info.plist").read_bytes())
            require(plist == info(bundle, sdk), "wrong application metadata")
        for key, name in entries(bundle).items():
            if apps:
                at = expected["bundles"][bundle]["text_file_offsets"][name]
            else:
                data, at = (work / (name + ".o")).read_bytes(), 320
            texts["suite" if bundle == "suite" else "direct"][key] = data[at:at + 12]
    require(texts["direct"] == texts["suite"], "suite code differs")
    return sdk, apps, texts["direct"]


def prove(root, out):
    rows = table(root)
    sdk, apps, texts = read_build(rows, out)
    partition = compare_all(rows, texts)
    require(digest((root / ARM / "pair12_model.py").read_bytes()) == MODEL, "pair model changed")
    sys.path[:0] = [str(root / ARM), str(root)]
    from hepta.hia_agent_assembly import assemble_program
    from pair12_model import compare
    import z3

    programs = {k: assemble_program(row["source"]) for k, row in rows.items()}
    require(all(programs[k].canonical_bytes == rows[k]["core"] for k in KEYS), "Core assembly mismatch")
    refuted, same = {}, 0
    for key, code in texts.items():
        for source, checked in programs.items():
            witness = compare(checked, code)
            agrees = source in partition["equivalent_core_keys"][key]
            require((witness is None) == agrees, "Z3 and unsigned partition disagree")
            if witness is None:
                same += 1
            else:
                refuted[key + "/" + source] = witness
    require(same == 40 and len(refuted) == 104, "incomplete matrix")
    return {"status": "PASS", "sdk": sdk, "input": "linked" if apps else "object",
            "report_sha256": digest((out / "report.json").read_bytes()),
            "solver": "Z3 " + z3.get_version_string(), "pair_model_sha256": MODEL,
            "distinct_leaves": len(texts), "diagonal_unsat": len(KEYS),
            "direct_equals_suite": True, "unsat": same, "sat": len(refuted),
            "sat_witness_x0_x1_by_machine_and_core": refuted}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[3])
    parser.add_argument("--build", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prove(args.root.resolve(), args.build.resolve()), sort_keys=True))


if __name__ == "__main__":
    main()
