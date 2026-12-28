"""Bind the measured commands to an independent direct qualification and the earlier cold replay."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess


HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "analyze_words.py"))
W, require, read = (A[k] for k in ("W", "require", "read"))


def digest(raw):
    return sha256(raw).hexdigest()


def check(fixed, cold, trial):
    require(fixed["source"] == cold["base"] == trial["source"]
            and fixed["tree"] == cold["tree"] == trial["tree"]
            and fixed["patch"] == cold["patch"] == trial["patch"]
            and fixed["program"] == trial["words"] == W["WORDS"]
            and fixed["verifier"] == digest(Path(__file__).read_bytes()), "program identities")
    prior = cold["cold"]
    require(fixed["checks"] == prior["checks"] == 5157 and prior["cold_checks"] == 11
            and prior["sources"] == fixed["sources"] == 2110 and fixed["generation"] == prior["generations"]
            and fixed["modified"] == prior["modified_generations"] and prior["generations"] == [trial["flat_image"]] * 3
            and fixed["elapsed_ns"] > 0 and 0 < prior["elapsed_ns"] <= 180 * 10**9, "direct and cold checks")
    require(fixed["candidate_cli"] == trial["new_generations"][2]["sha256"]
            and fixed["compiled"] == [trial["binaries"]["borrow_words"]["sha256"]] * 4,
            "measured command binding")


def run(snapshot, work, records, program, borrow, replay):
    cold = read(replay)
    report = read(records / "report.json")
    A["bindings"](report, read(borrow / "report.json", A["PRIOR"]))
    git = ["git", "--no-replace-objects", "-C", snapshot]
    require(subprocess.check_output([*git, "rev-parse", "HEAD", "HEAD^{tree}"], text=True).split()
            == [cold["base"], cold["tree"]], "base")
    require(set(subprocess.check_output([*git, "diff", "--name-only", "HEAD"],
                                         text=True).splitlines()) == set(cold["changes"]), "source change set")
    direct = read(work / "fixed.json")
    manifest = direct["source_manifest"]
    require(len(manifest) == 2110 and all(manifest[k] == v for k, v in cold["changes"].items()), "changed files")
    for path, pin in manifest.items():
        require(digest((snapshot / path).read_bytes()) == pin, "source drift")
    require(direct["status"] == "SELF_HOSTED_FIXED_CORE_PASS" and len(direct["checks"]) == 5157
            and all(x is True for x in direct["checks"].values())
            and all(k in direct["checks"] for k in cold["cold"]["selected"]), "qualification")
    for field in ("generations", "modified_generations"):
        require(all(row["source_unchanged"] is True and not row["forbidden_compiler_modules_loaded"]
                    for row in direct[field]), "source and compiler provenance")
    result = dict(schema="hia.records.word-qualification.v1", source=cold["base"], tree=cold["tree"],
                  patch=cold["patch"], direct_sha256=digest((work / "fixed.json").read_bytes()),
                  sources=len(manifest), checks=len(direct["checks"]), elapsed_ns=direct["elapsed_ns"],
                  generation=[r["produced_sha256"] for r in direct["generations"]],
                  modified=[r["produced_sha256"] for r in direct["modified_generations"]],
                  verifier=digest(Path(__file__).read_bytes()), compiled=[], program=digest(program.read_bytes()),
                  candidate_cli=report["new_generations"][2]["sha256"])
    source = (snapshot / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
    require(result["program"] == W["WORDS"] and digest(source) == report["candidate"], "program")
    for i in range(4):
        out = records / f"build-{i}"
        cli = out / "new-2"
        require(digest(cli.read_bytes()) == result["candidate_cli"], "compiler")
        for filename, payload, expected in (("flat.bin", source, report["flat_image"]),
                                            ("borrow_words", program.read_bytes(), W["IMAGES"]["borrow_words"][0])):
            p = subprocess.run([cli], cwd=out, env={"PATH": "", "LANG": "C"}, capture_output=True, timeout=30,
                               input=payload)
            require(p.returncode == 0 and not p.stderr and digest(p.stdout) == expected
                    and p.stdout == (out / filename).read_bytes(), "fresh " + filename)
        result["compiled"].append(digest(p.stdout))
    check(result, cold, report)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("snapshot", "work", "records", "program", "borrow", "replay"):
        p.add_argument("--" + name, type=Path, required=True)
    print(json.dumps(run(**vars(p.parse_args())), sort_keys=True, indent=2))
