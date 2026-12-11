"""Execute the physical current root twice without candidate source overrides."""
from __future__ import annotations

import argparse
from pathlib import Path
import resource
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import build_hia_current_publication_root as constructor
from tools import hia_current_publication_root_successor as sources

SELF = "tools/verify_hia_current_publication_root.py"


def run(args):
    engine = constructor.engine
    output = args.output.resolve()
    sources.require(not output.is_relative_to(ROOT), "evidence output must be outside the source tree")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name in ("calls", "native-cas", "dependency-products", "products"):
        (output / name).mkdir()
    engine.OUT, engine.SOURCE, engine.started = output, ROOT, time.monotonic()
    engine.captured, engine.PINS = {}, {}
    report = {
        "schema": "hepta.hia.current-publication-root-physical-replay.v1",
        "scope": "COMPLETE_CURRENT_PHYSICAL_ROOT_COMPONENT_CONSTRUCTION",
        "passed": False, "native_calls": [], "dependencies": {}, "strict_replays": [],
        "candidate_source_overrides": {}, "historical_source_substitutions": False,
        "source_modified": False, "historical_qualification_transferred": False,
        "whole_cold_qualified": False, "whole_release_qualified": False,
        "same_installation_qualified": False, "native_recipe_qualification_claimed": False,
        "budget_seconds": engine.LIMIT, "per_native_call_seconds": engine.PER_CALL,
    }
    engine.report = report
    read = lambda name: engine.read(ROOT / name)
    try:
        state = constructor.source_state(args.base)
        report["source_before"] = state
        report["observer"] = sources.pin(read(SELF))
        old, candidate = sources.predecessors(read)
        report["source_edges"] = {name: {"current": sources.pin(read(name)),
                                         "historical_predecessor": sources.pin(old[name])}
                                  for name in sources.NATIVE_PATHS}
        report["candidate_evidence"] = {"compressed": sources.REPORT_PIN, "expanded": sources.EXPANDED_PIN}
        report["current_constructor"] = sources.pin(read(constructor.SELF))
        report["retained_constructor"] = sources.pin(read(constructor.ENGINE))
        engine.compiler, engine.builder = engine.read(args.compiler), engine.read(args.source_builder)
        sources.require(sources.pin(engine.compiler) == engine.COMPILER_PIN
                        and sources.pin(engine.builder) == engine.BUILDER_PIN,
                        "complete native compiler or source builder differs")
        report["inputs"] = {"compiler": engine.retain(engine.compiler),
                            "source_builder": engine.retain(engine.builder)}
        products, component_inputs = constructor.complete_component_inputs(
            args.component_report, args.prepare, args.sidecar)
        report["component_construction"] = component_inputs
        raws = {}
        for stage in engine.RELEASE_DAGS:
            raw = read("examples/hia_bootstrap/release_stage_" + stage + ".hiastd")
            publications, nodes = constructor.parse_graph(raw)
            sources.require(constructor.encode_graph(publications, nodes) == raw,
                            "complete canonical physical graph differs: " + stage)
            raws[stage] = raw
            engine.PINS[stage] = len(raw), sources.pin(raw)["sha256"], len(nodes), publications
        sources.require(sources.pin(raws["generation_root"]) == sources.GRAPH_PIN,
                        "complete actual root graph endpoint differs")
        registry = engine.Registry(raws, products)
        complete_product = None
        for ordinal in (1, 2):
            graph = constructor.PublicationRootGraph("generation_root", raws["generation_root"], {},
                                                     registry, "physical-root-strict-" + str(ordinal))
            actual = graph.execute()
            sources.require({name: sources.pin(raw) for name, raw in actual.items()} == {sources.PRODUCT: sources.PRODUCT_PIN}
                            and not graph.changes and len(graph.comparisons) == 578
                            and all(row["matched"] and row["left"] == row["right"] for row in graph.comparisons),
                            "complete physical root comparison/publication differs")
            observation = graph.observation()
            sources.require(observation == candidate["strict_replays"][ordinal - 1],
                            "complete physical observation differs from constructed candidate")
            if complete_product is None:
                complete_product = actual
            else:
                sources.require(actual == complete_product, "independent complete product buffers differ")
            report["strict_replays"].append(observation)
            for name, raw in actual.items():
                (output / "products" / (str(ordinal) + "-" + name)).write_bytes(raw)
            engine.save()
        sources.require(report["strict_replays"][0] == report["strict_replays"][1],
                        "complete actual physical root observations differ")
        for module in tuple(sys.modules.values()):
            file = getattr(module, "__file__", None)
            if file and Path(file).is_relative_to(ROOT) and file.endswith(".py"):
                engine.read(file)
        for name, (raw, identity) in tuple(engine.captured.items()):
            sources.require(engine.read(name) == raw, "complete final physical input differs: " + name)
        sources.require(constructor.source_state(args.base) == state, "complete actual Git source changed")
        report["source_after"] = state
        report["input_captures"] = {name: dict(sources.pin(raw), physical_stamp=list(identity))
                                    for name, (raw, identity) in sorted(engine.captured.items())}
        report.update(passed=True, complete_captured_inputs_unchanged=True,
                      complete_current_graph_replays_identical=True,
                      complete_source_author_inverses_verified=True,
                      current_products={name: engine.retain(raw) for name, raw in complete_product.items()},
                      max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        engine.save()
        print(sources.json.dumps({key: report[key] for key in ("passed", "source_before", "current_products",
              "elapsed_seconds", "max_child_rss_kib", "whole_release_qualified")}, sort_keys=True), flush=True)
    except BaseException:
        report["failure"] = traceback.format_exc()
        engine.save()
        raise
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--source-builder", type=Path, required=True)
    parser.add_argument("--component-report", type=Path, required=True)
    parser.add_argument("--prepare", type=Path, required=True)
    parser.add_argument("--sidecar", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    run(args)


if __name__ == "__main__":
    main()
