"""Private fresh entry for a native whole-wheel build from captured Python sources."""
from pathlib import Path
import hashlib
import importlib.machinery
import json
import sys
import types

def main():
    request = json.loads(sys.argv[1])
    if set(request) != {"root", "output", "compiler", "cold_report", "result"}:
        raise ValueError("invalid native package construction request")
    root = Path(request["root"]).absolute()
    entry_path = root / "tools/hia_native_package_entry.py"
    imports_path = root / "tools/hia_native_package_imports.py"
    if (Path(__file__).absolute() != entry_path
            or entry_path.read_bytes() != _CAPTURING_ENTRY_BYTES
            or imports_path.read_bytes() != _CAPTURING_IMPORT_BYTES):
        raise ValueError("captured construction entry differs from physical source")
    name = "_hia_native_package_captured_imports"
    if name in sys.modules or any(n in ("tools", "hepta") or n.startswith(("tools.", "hepta."))
                                  for n in sys.modules):
        raise ValueError("native package requires a fresh implementation namespace")
    module = types.ModuleType(name)
    module.__file__ = str(imports_path)
    module.__package__ = ""
    module.__spec__ = importlib.machinery.ModuleSpec(name, loader=None, origin=str(imports_path))
    sys.modules[name] = module
    exec(compile(_CAPTURING_IMPORT_BYTES, str(imports_path), "exec",
                 dont_inherit=True, optimize=0), module.__dict__)
    context = module.CapturedImportContext(
        root, entry_bytes=_CAPTURING_ENTRY_BYTES, imports_bytes=_CAPTURING_IMPORT_BYTES,
        entry_module=sys.modules["__main__"], bootstrap=module)
    with context:
        from tools.build_hia_default_release import build
        wheel = build(Path(request["output"]), Path(request["compiler"]), Path(request["cold_report"]))
        context.verify()
        wheel_raw = module._physical(wheel, None)
        report_path = Path(request["output"]) / "build.json"
        report_raw = module._physical(report_path, None)
        report = json.loads(report_raw)
        if report["wheel_sha256"] != hashlib.sha256(wheel_raw).hexdigest():
            raise ValueError("native package source entry received a different wheel")
        result = {
            "schema": "hepta.hia.native-package-source-entry-result.v1",
            "wheel": str(wheel), "wheel_sha256": hashlib.sha256(wheel_raw).hexdigest(),
            "build_report_sha256": hashlib.sha256(report_raw).hexdigest(),
            "host_source_head": context.head, "host_execution": context.receipt,
            "whole_native_delivery_qualified": False,
        }
        result_raw = (json.dumps(result, sort_keys=True, indent=2) + "\n").encode()
        with Path(request["result"]).open("xb") as stream:
            stream.write(result_raw)
        context.verify()
        if (module._physical(wheel, None) != wheel_raw
                or module._physical(report_path, None) != report_raw
                or module._physical(Path(request["result"]), 64 << 20) != result_raw):
            raise ValueError("native package products changed before source entry return")
        print("NATIVE_PACKAGE_CAPTURED_SOURCE_ENTRY_PASS", str(wheel), flush=True)

if __name__ == "__main__":
    main()
