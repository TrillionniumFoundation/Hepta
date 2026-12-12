"""Rebuild current prepare, sidecar and four-source root graphs twice each.

The three-source physical observer and its retained evidence stay unchanged.
This separate current-source entry runs every original comparison without
source overrides, with the original 1830-second/120-second construction caps.
It is component construction, not whole-cold or installed-product acceptance.
"""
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
from tools import hia_current_publication_root_replay_binding as binding
from tools import build_hia_current_publication_root as constructor
from tools import build_hia_current_prepare_products as component_constructor

SELF = "tools/verify_hia_current_publication_root_release.py"


def run(args):
    engine = constructor.engine
    output = args.output.resolve()
    binding.require(not output.is_relative_to(ROOT), "evidence output must be outside the source tree")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name in ("calls", "native-cas", "dependency-products", "products"):
        (output / name).mkdir()
    engine.OUT, engine.SOURCE, engine.started = output, ROOT, time.monotonic()
    engine.captured, engine.PINS = {}, {}
    report = {"schema": binding.SCHEMA, "scope": binding.SCOPE, "passed": False,
        "native_calls": [], "dependencies": {}, "strict_replays": {},
        "candidate_source_overrides": {}, "component_inputs_rebuilt": False,
        "budget_seconds": engine.LIMIT, "per_native_call_seconds": engine.PER_CALL,
        **dict.fromkeys(binding.FALSE_CLAIMS, False)}
    engine.report = report
    read = lambda name: engine.read(ROOT / name)
    try:
        state = constructor.source_state(args.base)
        report["source_before"] = state
        report["source_root"] = str(ROOT)
        report["observer"] = binding.pin(read(SELF))
        report["binding"] = binding.pin(read(binding.SELF))
        report["retained_constructor"] = binding.pin(read(constructor.ENGINE))
        binding.require(report["retained_constructor"] == constructor.ENGINE_PIN,
                        "complete retained construction engine changed")
        inputs = binding.RootInputs(read)
        report["source_binding"] = inputs.record()
        engine.compiler, engine.builder = engine.read(args.compiler), engine.read(args.source_builder)
        seed = engine.read(args.seed_report)
        binding.require(binding.pin(engine.compiler) == engine.COMPILER_PIN
                        and binding.pin(engine.builder) == engine.BUILDER_PIN
                        and binding.pin(seed) == component_constructor.SEED_PIN,
                        "complete native compiler or source builder differs")
        provenance = binding.json.loads(seed)
        binding.require(provenance["passed"] is True
                        and provenance["scope"] == "EXPLICIT_SEED_ONLY_INPUT_CONSTRUCTION"
                        and provenance["whole_native_delivery_qualified"] is False
                        and provenance["generations"][-1]["product"] == engine.COMPILER_PIN
                        and provenance["source_builder"]["product"] == engine.BUILDER_PIN,
                        "complete original component seed provenance differs")
        report["inputs"] = {"compiler": engine.retain(engine.compiler),
                            "source_builder": engine.retain(engine.builder),
                            "seed_report": engine.retain(seed)}
        component_view = component_constructor.observer_view(ROOT, output, engine.started, report)
        component_view.update(captured=engine.captured, PINS=engine.PINS,
                              compiler=engine.compiler, builder=engine.builder)
        # Reuse the original component constructor's complete checked source
        # projection, including its exact duplicate ELF-extent consumer guard.
        report["component_constructor"] = binding.pin(read("tools/build_hia_current_prepare_products.py"))
        raws = {}
        for stage in engine.RELEASE_DAGS:
            raw = read("examples/hia_bootstrap/release_stage_" + stage + ".hiastd")
            publications, nodes = constructor.parse_graph(raw)
            binding.require(constructor.encode_graph(publications, nodes) == raw,
                            "complete current graph round trip differs: " + stage)
            raws[stage] = raw
            engine.PINS[stage] = len(raw), binding.pin(raw)["sha256"], len(nodes), publications
        registry = engine.Registry(raws)
        all_products = {}
        for stage in binding.STAGES:
            binding.require(binding.pin(raws[stage]) == inputs.expected[stage]["graph"],
                            "actual complete stage graph differs: " + stage)
            rows, complete = [], None
            for ordinal in (1, 2):
                graph_type = (constructor.PublicationRootGraph if stage == "generation_root"
                              else component_view["Graph"])
                graph = graph_type(stage, raws[stage], {}, registry,
                                   "current-release-" + stage + "-" + str(ordinal))
                actual = graph.execute()
                observation = graph.observation()
                inputs.check_observation(stage, observation)
                binding.require(not graph.changes, "a physical replay changed an identity literal")
                if complete is None:
                    complete = actual
                else:
                    binding.require(actual == complete, "complete repeated product buffers differ: " + stage)
                rows.append(observation)
                report["strict_replays"][stage] = rows
                for name, raw in actual.items():
                    (output / "products" / (str(ordinal) + "-" + name)).write_bytes(raw)
                engine.save()
            binding.require(rows[0] == rows[1], "complete repeated graph observations differ: " + stage)
            all_products.update(complete)
            # These are products of the current full physical executions above.
            # No external historical product or source substitute is admitted.
            registry.external.update(complete)
        report["component_inputs_rebuilt"] = True
        binding.require({name: binding.pin(raw) for name, raw in all_products.items()} == binding.PRODUCTS,
                        "complete current physical product inventory differs")
        for module in tuple(sys.modules.values()):
            file = getattr(module, "__file__", None)
            if file and Path(file).is_relative_to(ROOT) and file.endswith(".py"):
                engine.read(file)
        inputs.verify()
        for name, (raw, identity) in tuple(engine.captured.items()):
            binding.require(engine.read(name) == raw, "complete terminal physical input differs: " + name)
        binding.require(constructor.source_state(args.base) == state, "actual current Git source changed")
        report["source_after"] = state
        report["input_captures"] = {name: dict(binding.pin(raw), physical_stamp=list(identity))
                                    for name, (raw, identity) in sorted(engine.captured.items())}
        report["source_inputs"] = {Path(name).relative_to(ROOT).as_posix(): binding.pin(raw)
                                   for name, (raw, identity) in sorted(engine.captured.items())
                                   if Path(name).is_relative_to(ROOT)}
        report.update(passed=True, complete_captured_inputs_unchanged=True,
            complete_current_graph_replays_identical=True,
            complete_source_author_inverses_verified=True,
            current_products={name: engine.retain(raw) for name, raw in all_products.items()},
            max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        # Do not persist a successful receipt before its independent consumer
        # has accepted the full current graph/source/product domain.
        report["elapsed_seconds"] = time.monotonic() - engine.started
        report["consumption"] = binding.consume_replay(report, expected_source=state,
                                                       product_bytes=all_products, read=read)
        for name, (raw, identity) in tuple(engine.captured.items()):
            binding.require(engine.read(name) == raw, "physical input changed during consumption: " + name)
        binding.require(constructor.source_state(args.base) == state, "source changed during evidence consumption")
        binding.require(time.monotonic() - engine.started < engine.LIMIT,
                        "complete construction and consumption exceeded the original deadline")
        engine.save()
        print(binding.json.dumps({key: report[key] for key in ("passed", "source_before", "current_products",
              "elapsed_seconds", "max_child_rss_kib", "whole_release_qualified")}, sort_keys=True), flush=True)
    except BaseException:
        report["passed"] = False
        report["failure"] = traceback.format_exc()
        engine.save()
        raise
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--source-builder", type=Path, required=True)
    parser.add_argument("--seed-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    run(args)


if __name__ == "__main__":
    main()
