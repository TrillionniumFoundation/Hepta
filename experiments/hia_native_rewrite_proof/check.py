"""Check a proposed HIA rewrite and the actual output of the native stdio assembler."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from hepta.hia_agent_assembly import MAX_SOURCE_BYTES, assemble_program
from hepta.hia_safe_core import validate_safe_core_artifact
from hepta.hia_safe_core_selfhost_elf import SELFHOST_SCALAR_LAYOUT, bind_selfhost_scalar_artifact
from hepta.hia_selfhost_scalar_shared import _admit
from hepta.hia_v8_leaf_translation import validate_v8_leaf_translation

# The ELF profile rebuilt by the three-generation native Agent replay.
ELF_AGENT = "856609eaee76c54f2e11013c2853db5398c25b3525ae1d5f90a3d8e0fcef71ec"
LINKER = Path("/usr/bin/ld")
ENV = {"PATH": "", "LC_ALL": "C"}


def digest(data):
    return sha256(data).hexdigest()


def read(path, limit):
    if not path.is_file():
        raise ValueError("expected a regular input file")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if not 0 < len(raw) <= limit:
        raise ValueError("input outside byte bounds")
    return raw


def admit(raw):
    checked, fn = _admit(assemble_program(raw).canonical_bytes)
    doc = checked.as_dict()
    if len(doc["functions"]) != 1 or doc.get("exports") != [fn["name"]]:
        raise ValueError("one explicitly exported function required")
    return checked, (doc["module"], fn["name"])


def invoke(command, data, directory):
    child = subprocess.run(command, input=data, cwd=directory, env=ENV,
                           capture_output=True, timeout=20)
    if child.returncode or child.stderr:
        raise ValueError(f"{command[0].name} refused input or issued diagnostics ({child.returncode})")
    return child.stdout


def check_bytes(raw, core, entry, agent, work):
    obj = invoke([agent, "assemble"], raw, work)
    # Independently admitted canonical Core must take the JSON path to the same object.
    if not obj or invoke([agent, "compile"], core.canonical_bytes, work) != obj:
        raise ValueError("native assembly and canonical Core produced different objects")
    (work / "code.o").write_bytes(obj)
    invoke([LINKER, "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
            "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both",
            "code.o", "-o", "code.so"], b"", work)
    final = read(work / "code.so", 1 << 20)
    proof = validate_safe_core_artifact(core.canonical_bytes, obj, final,
                                        artifact_layout=SELFHOST_SCALAR_LAYOUT)
    if not (proof["ok"] and proof["complete"] and proof["status"] == "smt_validated"):
        raise ValueError("final machine-code validation incomplete")
    bound = bind_selfhost_scalar_artifact(obj, final, entry)
    return {"assembly_sha256": digest(raw), "core_sha256": core.sha256,
            "object_sha256": digest(obj), "final_sha256": digest(final),
            "text_bytes": len(bound["text"]), "proof": proof}


def compare(before, after, agent):
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise ValueError("requires Linux x86-64")
    if any(key.startswith("HEPTA_HIA_") for key in os.environ):
        raise ValueError("standalone replay requires an unconfigured environment")
    original, identity = admit(before)
    candidate, other = admit(after)
    if identity != other:
        raise ValueError("module and export must match")
    entry = identity[1]
    relation = validate_v8_leaf_translation(original.canonical_bytes, candidate.canonical_bytes,
                                            function=entry)
    result = {"schema": "hepta.hia.native-rewrite-observation.v1",
              "status": relation["status"], "equivalence": relation, "entry": entry,
              "target_executed": False, "adopted": False, "speed_measured": False}
    if relation["status"] != "proved":
        return result
    image = read(agent, 1 << 20)
    if digest(image) != ELF_AGENT:
        raise ValueError("expected the reviewed native stdio ELF profile")
    linker_sha = digest(LINKER.read_bytes())
    with TemporaryDirectory(prefix="hia-rewrite-") as folder:
        root = Path(folder).resolve()
        exe = root / "agent"
        exe.write_bytes(image)
        exe.chmod(0o500)
        for label, raw, checked in (("before", before, original), ("after", after, candidate)):
            work = root / label
            work.mkdir(mode=0o700)
            result[label] = check_bytes(raw, checked, entry, exe, work)
        if digest(exe.read_bytes()) != ELF_AGENT or digest(LINKER.read_bytes()) != linker_sha:
            raise ValueError("tool changed during comparison")
    result.update(status="validated", agent_sha256=ELF_AGENT, external_linker_sha256=linker_sha,
                  text_bytes_saved=result["before"]["text_bytes"] - result["after"]["text_bytes"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", required=True, type=Path)
    parser.add_argument("--before", type=Path, default=HERE / "before.hepta")
    parser.add_argument("--after", type=Path, default=HERE / "after.hepta")
    args = parser.parse_args()
    try:
        result = compare(read(args.before, MAX_SOURCE_BYTES), read(args.after, MAX_SOURCE_BYTES),
                         args.agent)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "refused", "reason": str(error)}))
        return 2
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0 if result["status"] == "validated" else 1


if __name__ == "__main__":
    raise SystemExit(main())
