#!/usr/bin/env python3
"""Re-admit and compare actual first-generation and self-hosted word64 products.

The first build is the complete v8 object source compiled by final G3. The
second is the same complete source/partition with only that object replacement.
Both original process receipts and every native product are re-admitted before
strict whole-payload, ELF, ABI, object and packet fixed-point comparisons.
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
    parser.add_argument("--object", type=Path, required=True)
    parser.add_argument("--object-report-sha256", required=True)
    parser.add_argument("--selfhost", type=Path, required=True)
    parser.add_argument("--selfhost-report-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    path = HERE / "run_word64_consumer.py"
    spec = importlib.util.spec_from_file_location("_word64_selfhost_driver", path)
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    w, root = driver.admission_module(), args.compiler_root.resolve(strict=True)
    a = w.current()
    output = args.output.resolve()
    a.require(output != root and root not in output.parents and output != HERE and HERE not in output.parents,
              "fresh verification evidence must be outside compiler and driver sources")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    context = a.CurrentG3(root, args.baseline, args.baseline_report_sha256,
        args.generations, args.generations_report_sha256, output)
    report = {"schema": "hepta.audit.current-G3-word64-selfhost-fixed-point.v1", "status": "HOLD",
        "first_report_sha256": args.object_report_sha256, "selfhost_report_sha256": args.selfhost_report_sha256,
        "baseline_chain_report_sha256": args.baseline_report_sha256,
        "generations_report_sha256": args.generations_report_sha256,
        "target_execution_qualified": False, "cold_qualified": False, "whole_product_native_complete": False}
    try:
        first = args.object.resolve(strict=True)
        second = args.selfhost.resolve(strict=True)
        a.require(first != second, "two distinct original bounded compilations required")
        first_image, first_abi, first_captures = a.admit_consumer(context, first, args.object_report_sha256)
        second_image, second_abi, second_captures = w.admit_consumer(context, second, args.selfhost_report_sha256)
        original = context.selection.capture_file(first / "report.json", 2 << 20)
        successor = context.selection.capture_file(second / "report.json", 2 << 20)
        before, after = a.document(original.raw), a.document(successor.raw)
        source, metadata = w.current_source(context.selection)
        a.require(after["object_folder"] == str(first)
            and after["object_report_sha256"] == args.object_report_sha256
            and before["source_sha256"] == after["source_sha256"] == a.digest(source.raw)
            and before["completed_native_calls"] == after["completed_native_calls"] == 10
            and before["workspace_sha256"] == after["workspace_sha256"]
            and before["partition_sha256"] == after["partition_sha256"]
            and first_image == second_image and first_abi == second_abi,
            "complete original v8 source or actual image/ABI self-hosting fixed point differs")
        rows, products = w.fixed_point_products(first, second, context.selection)
        for capture in (*first_captures, *second_captures, original, successor, source, metadata, *products):
            capture.recheck()
        context.recheck()
        report.update(status="CURRENT_G3_WORD64_COMPLETE_SELFHOST_FIXED_POINT_PASS",
            source_sha256=a.digest(source.raw), source_bytes=len(source.raw), products=rows,
            original_native_calls_admitted=20, new_native_calls=0,
            all_160_predecessor_calls_admitted=True, only_object_owner_replaced=True,
            complete_function_bodies_preserved=True, budgets_per_owned_process=a.BUDGETS)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        context.observer.save(output / "report.json", context.observer.canonical(report))
    print(json.dumps(report, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
