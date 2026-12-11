"""Strictly rebuild both physical current component graphs twice.

This executes ordinary complete native construction with the admitted current
compiler and source builder. It does not transfer historical release, installed
Worker, or cold lifecycle qualification. No graph discovery is performed.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import resource
import sys
import time
import traceback

from tools import build_hia_current_prepare_products as constructor
from tools import hia_prepare_compiler_release_successor as products

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/verify_hia_current_prepare_products.py"


def run(compiler_path, builder_path, seed_path, output):
    output = Path(output).absolute()
    products.require(not output.is_relative_to(ROOT), "evidence output must be outside the captured source tree")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name in ("calls", "native-cas", "dependency-products", "products"):
        (output / name).mkdir()
    started = time.monotonic()
    report = {
        "schema": "hepta.hia.current-prepare-production-graph-replay.v1",
        "scope": "COMPLETE_CURRENT_PHYSICAL_COMPONENT_CONSTRUCTION",
        "passed": False, "native_calls": [], "dependencies": {}, "strict_replays": {},
        "source_modified": False, "historical_source_substitutions": False,
        "historical_qualification_transferred": False, "whole_cold_qualified": False,
        "whole_release_qualified": False, "same_installation_qualified": False,
        "native_recipe_qualification_claimed": False,
        "budget_seconds": 1830, "per_native_call_seconds": 120,
    }
    namespace = constructor.observer_view(ROOT, output, started, report)
    read, save = namespace["read"], namespace["save"]
    try:
        state = namespace["source_state"]()
        report["source_before"] = state
        compiler, builder, seed = read(compiler_path), read(builder_path), read(seed_path)
        products.require(products.pin(compiler) == products.COMPILER_PIN
                         and products.pin(builder) == products.BUILDER_PIN
                         and products.pin(seed) == products.SEED_PIN,
                         "complete current native construction inputs differ")
        provenance = json.loads(seed)
        products.require(provenance["passed"] is True
                         and provenance["scope"] == "EXPLICIT_SEED_ONLY_INPUT_CONSTRUCTION"
                         and provenance["whole_native_delivery_qualified"] is False
                         and provenance["generations"][-1]["product"] == products.pin(compiler)
                         and provenance["source_builder"]["product"] == products.pin(builder),
                         "complete normal seed provenance differs")
        namespace.update(compiler=compiler, builder=builder)
        actual_read = lambda name: read(ROOT / name)
        old, original = products.predecessors(actual_read)
        report["source_edges"] = {name: {"current": products.pin(actual_read(name)),
                                         "historical_predecessor": products.pin(old[name])}
                                   for name in products.NATIVE_PATHS}
        report["construction_evidence"] = {"compressed": products.REPORT_PIN, "expanded": products.EXPANDED_PIN}
        report["inputs"] = {"compiler": namespace["retain"](compiler),
                            "source_builder": namespace["retain"](builder),
                            "seed_report": namespace["retain"](seed)}
        report["observer"] = products.pin(actual_read(SELF))
        report["current_constructor"] = products.pin(actual_read(products.OBSERVER))
        report["retained_constructor"] = products.pin(actual_read(products.RETAINED_OBSERVER))
        raws = {}
        for stage, (count, comparisons, product) in constructor.SHAPES.items():
            raw = actual_read(constructor.BOOT + "release_stage_" + stage + ".hiastd")
            publications, nodes = namespace["parse_graph"](raw)
            products.require(publications == 1 and len(nodes) == count
                             and sum(row[0] == 8 for row in nodes) == comparisons
                             and namespace["encode_graph"](publications, nodes) == raw,
                             "complete current physical graph domain differs")
            raws[stage] = raw
            namespace["PINS"][stage] = len(raw), sha256(raw).hexdigest(), count, publications
        registry = namespace["Registry"](raws)
        save()
        for stage, (count, comparisons, product) in constructor.SHAPES.items():
            expected = original["strict_replays"][stage][0]["publications"]
            report["strict_replays"][stage] = []
            complete_products = None
            for ordinal in (1, 2):
                graph = namespace["Graph"](stage, raws[stage], {}, registry,
                                           stage + ":physical-strict-" + str(ordinal))
                actual = graph.execute()
                products.require(set(actual) == {product} and not graph.changes
                                 and len(graph.comparisons) == comparisons
                                 and all(row["matched"] for row in graph.comparisons)
                                 and {name: products.pin(raw) for name, raw in actual.items()} == expected,
                                 "complete current physical graph comparison/publication differs")
                if complete_products is None:
                    complete_products = actual
                else:
                    products.require(complete_products == actual, "independent complete product buffers differ")
                report["strict_replays"][stage].append(graph.observation())
                for name, raw in actual.items():
                    (output / "products" / (str(ordinal) + "-" + name)).write_bytes(raw)
                save()
            products.require(report["strict_replays"][stage][0] == report["strict_replays"][stage][1],
                             "independent complete physical graph observations differ")
        for module in tuple(sys.modules.values()):
            name = getattr(module, "__file__", None)
            if name and Path(name).is_relative_to(ROOT) and name.endswith(".py"):
                read(name)
        namespace["finalize_sources"](state)
        report.update(passed=True, complete_captured_inputs_unchanged=True,
                      complete_current_graph_replays_identical=True,
                      complete_source_author_inverses_verified=True,
                      max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        save()
        print(json.dumps({"passed": True, "native_calls": len(report["native_calls"]),
                          "source": state, "elapsed_seconds": report["elapsed_seconds"],
                          "max_child_rss_kib": report["max_child_rss_kib"],
                          "products": {stage: rows[0]["publications"]
                                       for stage, rows in report["strict_replays"].items()},
                          "whole_release_qualified": False}, sort_keys=True), flush=True)
    except BaseException:
        report["failure"] = traceback.format_exc()
        save()
        raise
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--source-builder", type=Path, required=True)
    parser.add_argument("--seed-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    run(args.compiler, args.source_builder, args.seed_report, args.output)


if __name__ == "__main__":
    main()
