"""Adversarial controls over a real completed native workspace input archive."""
from __future__ import annotations
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_android_workspace_input as input_gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--source-manifest", type=Path, required=True)
    args = parser.parse_args()
    original = args.archive.read_bytes(); manifest_raw = args.source_manifest.read_bytes()
    manifest = json.loads(manifest_raw); manifest_sha = sha256(manifest_raw).hexdigest()
    def admit(raw):
        return input_gate.admit(raw, archive_sha256=sha256(raw).hexdigest(),
            manifest_sha256=manifest_sha, manifest=manifest)
    admitted = admit(original)
    with zipfile.ZipFile(io.BytesIO(original)) as archive:
        original_files = {name: archive.read(name) for name in archive.namelist()}
    def rebuild(files):
        record = json.loads(files["WORKSPACE.json"])
        record["files"] = {name: input_gate.pin(raw) for name, raw in files.items() if name != "WORKSPACE.json"}
        files["WORKSPACE.json"] = input_gate.canonical(record)
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, raw in files.items(): archive.writestr(name, raw)
        return output.getvalue()
    controls = []
    def refuse(name, change, reason):
        files = dict(original_files); change(files); changed = rebuild(files)
        try: admit(changed)
        except ValueError as error:
            if reason not in str(error): raise AssertionError((name, str(error)))
            controls.append({"name": name, "refused": True, "archive": input_gate.pin(changed)})
        else: raise AssertionError("invalid native workspace input accepted: " + name)
    def result_change(key, value):
        def change(files):
            result = json.loads(files["RESULT.json"]); result[key] = value
            files["RESULT.json"] = input_gate.canonical(result)
        return change
    refuse("boolean return code cannot claim success", result_change("returncode", False), "complete successful")
    refuse("missing ECHILD cannot claim terminal", result_change("terminal_echild", False), "complete successful")
    refuse("surviving process group cannot claim terminal", result_change("process_group_empty", False), "complete successful")
    refuse("changed elapsed cost cannot borrow an owner interval", result_change("elapsed_ns", 1), "complete successful")
    def untyped_field(key, value):
        def change(files):
            for name in ("INTENT.json", "RESULT.json"):
                row = json.loads(files[name]); row[key] = value
                files[name] = input_gate.canonical(row)
        return change
    refuse("floating budget cannot replace integer authority", untyped_field("work_ns", 10000000000.0), "fixed original budget")
    refuse("floating CPU limits cannot replace integer authority", untyped_field("cpu_limit_seconds", [10.0, 10.0]), "fixed original budget")
    def extend(files):
        for name in ("INTENT.json", "RESULT.json"):
            row = json.loads(files[name]); row["work_ns"] += 1000000000; row["deadline_ns"] += 1000000000
            files[name] = input_gate.canonical(row)
    refuse("native budget cannot be renewed", extend, "fixed original budget")
    def core_swap(files):
        files["native-core.stdout"] += b" "
        result_change("stdout", input_gate.pin(files["native-core.stdout"]))(files)
    refuse("different Core cannot borrow completed owner", core_swap, "complete successful")
    refuse("missing native compiler bytes cannot be replaced by a claim",
        lambda files: files.__setitem__("native-compiler", files["native-compiler"][:-1]), "exact complete native compiler")
    refuse("prelinked Core cannot replace three modules",
        lambda files: files.__setitem__("workspace.json", files["native-core.stdout"]), "three-module business source")
    refuse("unrecorded object cannot enter producer archive",
        lambda files: files.__setitem__("business.o", b"not an admitted input"), "closed complete")
    print(json.dumps({"status": "PASS_NATIVE_WORKSPACE_INPUT_CONTROLS", "actual_original_input": input_gate.pin(original),
        "valid_original": True, "invalid_inputs_refused": len(controls), "controls": controls,
        "same_actual_native_core": admitted["binding"]["core"]}, sort_keys=True))


if __name__ == "__main__":
    main()
