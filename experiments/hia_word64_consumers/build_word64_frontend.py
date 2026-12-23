#!/usr/bin/env python3
"""Compile the complete word64 import-effect frontend through the unchanged current-G3 driver.

This produces an ordinary, independently re-admissible current-G3 consumer
report. It does not compile the object with a Python or LLVM native emitter.
"""
from __future__ import annotations
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def main():
    if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise ValueError("isolated Python without bytecode writes required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-root", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--baseline-report-sha256", required=True)
    parser.add_argument("--generations", type=Path, required=True)
    parser.add_argument("--generations-report-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    path = HERE / "run_word64_consumer.py"
    spec = importlib.util.spec_from_file_location("_hia_word64_frontend_build_driver", path)
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    w, root = driver.admission_module(), args.compiler_root.resolve(strict=True)
    a = w.current()
    # Avoid initializing historical authoring adapters before the original
    # runner creates its fresh output. Its bootstrap checks these import origins
    # and refuses ambient selectors before admitting or executing any image.
    sys.path.insert(0, str(root))
    from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer
    from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection
    a.require(Path(observer.__file__).resolve() == root /
        "experiments/hia_compiler_modules_v5_workspace/compile_workspace.py"
        and Path(selection.__file__).resolve() == root /
        "experiments/hia_compiler_modules_v5_workspace/owner_selection.py", "explicit compiler import origin required")
    pins, captures = w.snapshot(selection, observer)
    source, metadata = w.sibling("word64_frontend_admission").current_source(selection)
    result = w.current_driver().run(root, args.baseline, args.baseline_report_sha256,
        args.generations, args.generations_report_sha256, source.path, a.digest(source.raw),
        "word64_frontend", 4, args.output)
    for capture in (*captures, source, metadata):
        capture.recheck()
    a.require(w.snapshot(selection, observer)[0] == pins, "complete word64 authoring source changed during build")
    print(json.dumps({key: result[key] for key in ("status", "source_sha256", "completed_native_calls",
        "entry", "linked_image_sha256", "linked_payload_sha256")}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
