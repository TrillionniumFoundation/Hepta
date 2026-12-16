"""Freeze a new data-only input set for normal CFG owner compilation."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import os
import stat

ROOT = Path(__file__).resolve().parent
PLATFORM = ROOT.parent
SOURCE_WORK = PLATFORM / "current-budgeted-cfg-001"
PREVIOUS = PLATFORM / "current-budgeted-build-002"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def row(path):
    s = path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_uid in (0, os.getuid())
    return {"path": str(path), "mode": stat.S_IMODE(s.st_mode), **pin(path.read_bytes())}


def save(name, raw):
    path = ROOT / name
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw
    return pin(raw)


def dump(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def main():
    old = json.loads((PREVIOUS / "INPUTS.json").read_bytes())
    additions = json.loads((SOURCE_WORK / "SOURCE_FILES.json").read_bytes())["new_files"]
    sources = dict(old["source_files"])
    for item in additions:
        assert item["path"] not in sources
        sources[item["path"]] = {k: item[k] for k in ("bytes", "sha256", "git_blob", "mode")}
    assert len(sources) == 123
    source_root = SOURCE_WORK / "source"
    actual = sorted(str(p.relative_to(source_root)) for p in source_root.rglob("*") if p.is_file())
    assert actual == sorted(sources)
    for name, expected in sources.items():
        actual = row(source_root / name)
        assert all(actual[k] == expected[k] for k in ("bytes", "sha256", "git_blob", "mode"))
    producers = old["producer_files"]
    assert len(producers) == 57
    for expected in producers:
        actual = row(Path(expected["path"]))
        assert all(actual[k] == expected[k] for k in ("bytes", "sha256", "git_blob", "mode"))
    canonical = {name: row(SOURCE_WORK / "author-attempt001" / (name + ".core.json"))
                 for name in ("frontend", "object", "linker")}
    images_root = PREVIOUS / "recovered-producers/div_continuation/images"
    images = {name: row(images_root / actual)
              for name, actual in (("assembly", "assembly"), ("projector", "projector"),
                                    ("v1", "base"), ("div", "div"))}
    retained_source = (ROOT / "retained/div_continuation.py").read_text()
    helpers = retained_source[retained_source.index("def pin(raw):"):retained_source.index("def main():")]
    assert pin(retained_source.encode())["git_blob"] == "294381a41d2b3c96cd644112ec9796516a8dd1e1"
    config = {
        "schema": "hepta.current-budgeted-cfg-owner-emission-inputs.v1",
        "source_candidate": "9315ae0627557c22330a0b757353dec43538e4a8",
        "source_tree": "4f653dbc0cd7a87a71e23aaa3c71de978972ce3b",
        "source_root": str(source_root), "source_files": sources,
        "physical_source_scope": "123-file complete declared dependency closure; not a full Git checkout",
        "before_observation": "new physical observations, not inherited historical stamps",
        "original_producer_commit": "9f7513a491766b1eff8784d01afc097e1f4a07e2",
        "producer_files": producers,
        "producer_report": row(PREVIOUS / "recovered-producers/div_continuation/RESULT.json"),
        "original_initial_report": row(PREVIOUS / "recovered-producers/initial/RESULT.json"),
        "original_seed_assembly_report": row(PREVIOUS / "recovered-producers/div_assembly/RESULT.json"),
        "normal_profile_source": row(SOURCE_WORK / "retained_preseed.py"),
        "canonical_author_report": row(SOURCE_WORK / "author-attempt001/AUTHOR_RESULT.json"),
        "canonical_core": canonical, "images": images,
        "selected_profiles": {"frontend": "v1", "object": "v1", "linker": "div"},
        "limits": {"compiler_calls": 9, "seconds_per_call": 30, "cleanup_seconds": [3, 3],
                   "machine_output_bytes_exclusive": 1048576},
        "scope": {"generated_target_executed": False, "installed_entry_executed": False,
                  "whole_compiler_qualified": False, "old_five_component_call_qualification_inherited": False}
    }
    config_pin = save("INPUTS.json", dump(config))
    io_raw = (PREVIOUS / "observation_io.py").read_bytes()
    assert pin(io_raw)["git_blob"] == "e05f32426fd720e2141bb1f918d1bfe2aa29ed3e"
    io_pin = save("observation_io.py", io_raw)
    header = ('"""Compile three new CFG owners through the existing normal v1/div profiles."""\n'
              'from pathlib import Path\nimport hashlib,json,os,platform,signal,subprocess,time,sys\n'
              'ROOT=Path(__file__).resolve().parent\n'
              'sys.path.insert(0,str(ROOT))\n'
              'from observation_io import capture,require_pin,parse_json,snapshot_tree,snapshot_paths,require_source,error_record\n'
              'INPUTS_PIN=' + repr(config_pin) + '\n'
              'IO_PIN=' + repr(io_pin) + '\n')
    observer = header + helpers + (ROOT / "main_body.py.txt").read_text()
    ast.parse(observer)
    observer_pin = save("observe.py", observer.encode())
    current_functions = {n.name: ast.get_source_segment(observer, n) for n in ast.parse(observer).body if isinstance(n, ast.FunctionDef)}
    old_functions = {n.name: ast.get_source_segment(retained_source, n) for n in ast.parse(retained_source).body if isinstance(n, ast.FunctionDef)}
    assert all(current_functions[name] == old_functions[name] for name in ("pin", "save", "stamp", "present", "run"))
    changes = "".join(difflib.unified_diff(retained_source.splitlines(True), observer.splitlines(True),
                                         fromfile="retained/div_continuation.py", tofile="observe.py"))
    diff_pin = save("SOURCE.diff", changes.encode())
    report = {"schema": "hepta.current-budgeted-cfg-emission-static.v1", "status": "SOURCE_BOUND",
              "observer": observer_pin, "inputs": config_pin, "io": io_pin, "diff": diff_pin,
              "retained_helper_functions_exact": ["pin", "save", "stamp", "present", "run"],
              "source_files": len(sources), "original_producer_files": len(producers),
              "selected_profiles": config["selected_profiles"], "native_calls_run": 0,
              "original_limits_preserved": config["limits"], "product_sources_modified": False}
    save("STATIC.json", dump(report))
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
