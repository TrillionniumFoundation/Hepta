"""Portable source-to-Core data capture, invoked only by its bounded observer."""
import hashlib
import json
import os
import pathlib
import sys
import time
import traceback

root = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
phase = sys.argv[3]
assert phase == "capture"
sys.path.insert(0, str(root))
from hepta import hia_native_helpers as helpers
from hepta import hia_default_native_pin as pin
from hepta.hia_program import _VERIFIED_ADMISSION
from hepta.hia_agent_assembly import assemble_program


def portable():
    return (pin.RELEASE_PIN is None and not helpers.native_helpers_scope_active()
            and _VERIFIED_ADMISSION.get() is None
            and not any(k.startswith("HEPTA_HIA_") for k in os.environ))


def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


inputs = [
    ("frontend", 203000, "51e54b8bbe1a9a563aa115638b15a9ce4fdf0aa33f175cdfe01437f27ea2fe08", "eebfdb72fe6c2f016b7d88d26fe6a25c5eadd33d"),
    ("object", 265435, "627958246957ab92399823bd439f9e5912652f314fedac72535545904aa85b0d", "a0458accdc7615ee4358f072e6e668d0a7a2aaf4"),
    ("linker", 127320, "82f26b9f4a5587404210c964825876c2cd8555255796cdffe4462b32499b954f", "824cf52c90b50897cf30a8b1969a38d2e0222ba1"),
]
record = {"phase": phase, "portable_before": portable(), "target_executed": False,
          "native_product_gate": False, "executed_python_code_attested": False,
          "original_author_or_controls_repeated": False, "canonical": []}
ok = False
try:
    assert portable()
    for stem, size, sha, git in inputs:
        source = root / "examples/hia_bootstrap" / ("current_budgeted_word_" + stem + ".hepta")
        raw = source.read_bytes()
        expected = {"bytes": size, "sha256": sha, "git_blob": git}
        assert identity(raw) == expected
        started = time.monotonic_ns()
        checked = assemble_program(raw)
        canonical = checked.canonical_bytes
        output = out / ("canonical_" + stem + ".json")
        with output.open("xb") as stream:
            stream.write(canonical)
        assert output.read_bytes() == canonical
        record["canonical"].append({"source": str(source.relative_to(root)), "source_pin": expected,
            "output": output.name, "output_pin": identity(canonical), "elapsed_ns": time.monotonic_ns() - started})
        assert portable()
    ok = len(record["canonical"]) == 3
except BaseException as error:
    record["exception"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
    traceback.print_exc()
finally:
    loaded, errors = [], []
    for name, module in sorted(sys.modules.items()):
        file = getattr(module, "__file__", None)
        if file:
            path = pathlib.Path(file)
            if path.is_relative_to(root):
                try:
                    raw = path.read_bytes()
                    loaded.append({"module": name, "path": str(path.relative_to(root)),
                                   "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
                except BaseException as error:
                    errors.append({"module": name, "type": type(error).__name__, "message": str(error)})
    record.update({"loaded_source_files": loaded, "loaded_read_errors": errors, "portable_after": portable()})
    ok = ok and portable() and not errors
    record["success"] = ok
    (out / "CHILD_RESULT.json").write_text(json.dumps(record, indent=2) + "\n")
sys.exit(0 if ok else 1)
