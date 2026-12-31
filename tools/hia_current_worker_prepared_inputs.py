"""Stage admitted Store, prerequisite and MCP products in a separate source view.

Every ordinary copy has new physical custody. Original reports and paths are
kept, and complete first-capture/digest/recapture/publication DAGs precede the
consumer stage. This module does not install or execute a Worker.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import stat
from tools import hia_current_worker_producer_prelude as c

ROOT = Path(__file__).resolve().parents[1]
READER = "tools/hia_current_worker_prepared_inputs.py"
SCHEMA = "hepta.hia.current-worker-prepared-inputs.v2"
KINDS = ("store", "prerequisites", "mcp")
DOMAIN = "prepared_products"
STAGE_PATHS = {
    "store": ("examples/hia_bootstrap/release_stage_prepared_current_store.hiastd",
              "examples/hia_bootstrap/release_stage_current_agent_store.hiastd"),
    "prerequisites": ("examples/hia_bootstrap/release_stage_prepared_current_prerequisites.hiastd",
                      "examples/hia_bootstrap/release_stage_current_worker_prerequisites.hiastd"),
    "mcp": ("examples/hia_bootstrap/release_stage_prepared_current_mcp.hiastd",
            "examples/hia_bootstrap/release_stage_current_worker_mcp_products.hiastd"),
}
STORE_NAMES = ("hia-agent-store", "module-0.bin", "module-1.bin", "module-2.bin", "module-3.bin")
STORE_ALIASES = {"hia-agent-store": "current-store-v95-root.elf",
                 **{f"module-{i}.bin": f"current-store-v95-module-{i}.bin" for i in range(4)}}
SCOPE = {"core_checkout_modified": False, "prepared_products_are_core_sources": False,
         "original_receipts_rewritten": False, "worker_installation_qualified": False,
         "worker_request_qualified": False, "source_view_constructed": False,
         "requires_original_process_owner": True}


def paths(kind):
    c.require(type(kind) is str and kind in KINDS, "closed prepared group required")
    return STAGE_PATHS[kind][0]


def aliases(kind):
    paths(kind)
    if kind == "store":
        return dict(STORE_ALIASES)
    names = tuple(c.PREREQUISITE_NAMES.values()) if kind == "prerequisites" else c.MCP_NAMES
    return {name: "current-producer-" + name for name in names}


def expected_names(kind):
    return tuple(aliases(kind).values())


def _kind(selected):
    from tools import hia_current_store_prelude as store
    if type(selected) is store.StoreProducts:
        return "store"
    c.require(type(selected) is c.AdmittedProducts and selected.kind in ("prerequisites", "mcp"),
              "an actual admitted current producer is required")
    return selected.kind


def _records(selected):
    kind = _kind(selected)
    c.require(type(selected.records) is dict and type(selected.metadata) is dict,
              "complete actual producer product and metadata maps required")
    wanted = set(aliases(kind))
    c.require(not set(selected.records) & set(selected.metadata)
              and set(selected.records) | set(selected.metadata) == wanted,
              "actual producer does not cover its complete closed logical group")
    c.require(set(selected.metadata) == (set(c.MCP_NAMES[3:]) if kind == "mcp" else set()),
              "only the two regenerated current MCP documents are metadata products")
    return kind, dict(selected.records), dict(selected.metadata)


def _write(capture, output, original, metadata, alias, recheck):
    """Copy only admitted bytes and keep every destination descriptor to closure."""
    products, controller, _, _ = c.modules()
    output = c.canonical_path(output)
    c.require(type(original) is dict and type(metadata) is dict and type(alias) is dict
              and set(original).isdisjoint(metadata) and set(original) | set(metadata) == set(alias),
              "exact original products, metadata and private aliases required")
    from tools.hia_release_prelude_recipe import product_name
    c.require(len(alias) == len(set(alias.values())), "prepared aliases must be unique")
    for name, private in alias.items():
        product_name(name); product_name(private)
    before = dict(original)
    products_dir = output / DOMAIN
    c.require(not products_dir.exists() and not products_dir.is_symlink(), "fresh prepared product namespace required")
    published = products.Outputs()
    products_dir.mkdir(mode=0o700)
    staged, relations = {}, {}
    primary = None
    closed = None
    try:
        if metadata:
            directory = output / "metadata"
            directory.mkdir(mode=0o700)
            for name, raw in metadata.items():
                c.require(type(raw) is bytes and 0 < len(raw) <= 64 << 20, "complete bounded metadata required")
                original[name] = products.write_new(directory / name, raw)
                c.require(capture.pinned(original[name]) == raw, "metadata bytes changed while publishing")
        for name, reference in original.items():
            controller.checked_pin(reference)
            raw = capture.pinned(reference)
            physical = capture.held[reference["path"]][1]
            path = products_dir / alias[name]
            result = products.write_new(path, raw, 0o400, outputs=published)
            ref = {key: result[key] for key in ("path", "bytes", "sha256")}
            c.require(capture.pinned(ref) == raw, "prepared copy differs from its original complete product")
            after = capture.held[str(path)][1]
            c.require(c.same(after, result["physical"]) and after["st_nlink"] == 1
                      and stat.S_IMODE(after["st_mode"]) == 0o400,
                      "prepared copy has the wrong physical identity or mode")
            staged[alias[name]] = ref
            relations[alias[name]] = {"original": reference, "original_physical": physical,
                "prepared": ref, "prepared_physical": after, "mode": 0o400,
                "source_view_path": DOMAIN + "/" + alias[name], "authority_domain": "prepared-product",
                "core_source_qualification_inherited": False, "bytes_equal": True}
        recheck()
        capture.close()
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            closed = published.close()
        except BaseException:
            if primary is None:
                raise
            raise
    c.require(closed is not None and set(closed) == {row["path"] for row in staged.values()}
              and {p.name for p in products_dir.iterdir()} == set(staged), "complete prepared output closure required")
    for name, reference in before.items():
        c.require(c.same(reference, original[name]), "original product reference was rewritten")
    return original, staged, relations, closed


def prepared_recipe(kind, refs):
    from tools.hia_release_prelude_recipe import PreludeRecipe, decode_prelude, product_name
    names = expected_names(kind)
    c.require(type(refs) is dict and set(refs) == set(names), "complete private prepared product set required")
    recipe, views = PreludeRecipe(), {}
    for name in names:
        product_name(name); c.modules()[1].checked_pin(refs[name])
        view = recipe.source(DOMAIN + "/" + name)
        views[name] = view
        recipe.node(8, (recipe.length(view), recipe.q(refs[name]["bytes"])))
        recipe.node(9, (view,), bytes.fromhex(refs[name]["sha256"]))
    recipe.recapture_paths(tuple(DOMAIN + "/" + name for name in names))
    for name in names:
        recipe.publish(name, views[name], refs[name]["sha256"])
    decoded = decode_prelude(recipe.binary())
    c.require(decoded["imports"] == () and decoded["outputs"] == names,
              "prepared capture stage may not import an unproduced product")
    return recipe


def _authority(capture, context, selected):
    root, rows, _ = c.modules()[3].core_inputs(capture, context)
    c.require(root == ROOT and not any(name == DOMAIN or name.startswith(DOMAIN + "/") for name in rows),
              "prepared product namespace overlaps real Core source authority")
    for name in (READER, c.READER):
        c.require(selected.sources.get(name) == c.digest(capture.read(ROOT / name)),
                  "prepared input reader is outside the same matching cold source")


def config_for(selected):
    kind = _kind(selected)
    cfg = {"compiler": selected.compiler, "cold_report": selected.cold_report}
    if kind == "store":
        cfg["build_root"] = str(selected.folder)
    else:
        cfg["producers"] = selected.report["producer_config"]
    return cfg


def select(kind, context, config):
    paths(kind)
    fields = {"compiler", "cold_report", "build_root" if kind == "store" else "producers"}
    c.require(type(config) is dict and set(config) == fields, "exact original producer configuration required")
    if kind == "store":
        from tools import hia_current_store_prelude as store
        return store.admit(config["build_root"], context, config["compiler"], config["cold_report"])
    method = c.admit_prerequisites if kind == "prerequisites" else c.admit_mcp
    return method(context, config["compiler"], config["cold_report"], config["producers"])


def prepare(selected, output):
    kind, original, metadata = _records(selected)
    output = c.canonical_path(output, fresh=True)
    c.require(not output.is_relative_to(ROOT), "prepared inputs must be outside Core")
    for ref in original.values():
        original_path = Path(ref["path"])
        c.require(not original_path.is_relative_to(output), "prepared directory overlaps original producer output")
    selected.recheck()
    capture = c.modules()[1].Capture()
    _authority(capture, selected.context, selected)
    output.mkdir(mode=0o700)
    originals, staged, relations, closed = _write(capture, output, original, metadata, aliases(kind), selected.recheck)
    recipes = (prepared_recipe(kind, staged), selected.prelude())
    stage_paths, stages = STAGE_PATHS[kind], {}
    for path, recipe in zip(stage_paths, recipes, strict=True):
        destination = output / "recipes" / path
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        ref = c.modules()[0].write_new(destination, recipe.binary())
        c.require(capture.pinned(ref) == recipe.binary(), "prepared stage writeback differs")
        stages[path] = ref
    report = {"schema": SCHEMA, "status": "CURRENT_PRODUCTS_PREPARED", "kind": kind,
        "context": selected.context, "compiler": selected.compiler, "cold_report": selected.cold_report,
        "producer_config": config_for(selected), "producer_admission": selected.report,
        "original_product_references": originals, "prepared_products": staged, "relations": relations,
        "prepared_root": str(output / DOMAIN), "prepared_outputs_closed": closed,
        "stage_paths": list(stage_paths), "stages": stages,
        "source_view_inputs": {row["source_view_path"]: {**row["prepared"],
            "physical": row["prepared_physical"], "authority_domain": "prepared-product"}
            for row in relations.values()}, **SCOPE}
    ref = c.modules()[0].json_new(output / "PREPARED_INPUTS.json", report)
    c.require(capture.pinned(ref) == c.encoded(report), "complete prepared manifest writeback differs")
    selected.recheck(); capture.close()
    return report, ref


def prepare_store(selected, context, output):
    c.require(_kind(selected) == "store" and c.same(selected.context, context), "same-source admitted Store required")
    return prepare(selected, output)


def prepare_worker(selected, output):
    c.require(_kind(selected) in ("prerequisites", "mcp"), "current Worker producer admission required")
    return prepare(selected, output)


@dataclass(frozen=True)
class PreparedInputs:
    reference: dict
    capture: object
    original: object
    report: dict

    def recheck(self):
        self.original.recheck(); self.capture.close()
        c.require({path.name for path in Path(self.report["prepared_root"]).iterdir()} == set(self.report["prepared_products"]),
                  "prepared product membership changed")


def admit_prepared(reference, context):
    capture = c.modules()[1].Capture()
    report = c.document(capture.pinned(reference))
    fields = {"schema", "status", "kind", "context", "compiler", "cold_report", "producer_config",
        "producer_admission", "original_product_references", "prepared_products", "relations",
        "prepared_root", "prepared_outputs_closed", "stage_paths", "stages", "source_view_inputs", *SCOPE}
    c.require(type(report) is dict and set(report) == fields and report["schema"] == SCHEMA
              and report["status"] == "CURRENT_PRODUCTS_PREPARED" and report["kind"] in KINDS
              and c.same(report["context"], context)
              and all(c.same(report[name], value) for name, value in SCOPE.items()),
              "closed current prepared manifest required")
    kind = report["kind"]
    selected = select(kind, context, report["producer_config"])
    actual_kind, originals, metadata = _records(selected)
    c.require(actual_kind == kind and c.same(report["producer_admission"], selected.report)
              and c.same(report["compiler"], selected.compiler)
              and c.same(report["cold_report"], selected.cold_report), "original complete producer binding differs")
    _authority(capture, context, selected)
    output = c.canonical_path(Path(reference["path"]).parent)
    c.require(Path(reference["path"]).name == "PREPARED_INPUTS.json" and not output.is_relative_to(ROOT)
              and report["prepared_root"] == str(output / DOMAIN), "prepared manifest or product location differs")
    for name, raw in metadata.items():
        originals[name] = c.pin(output / "metadata" / name, raw)
        c.require(capture.pinned(originals[name]) == raw, "freshly reconstructed MCP metadata differs")
    if metadata:
        c.require({path.name for path in (output / "metadata").iterdir()} == set(metadata),
                  "prepared MCP metadata membership differs")
    c.require(c.same(report["original_product_references"], originals), "original product references were rewritten")
    alias = aliases(kind)
    c.require(type(report["prepared_products"]) is dict and set(report["prepared_products"]) == set(alias.values())
              and type(report["relations"]) is dict and set(report["relations"]) == set(alias.values()),
              "complete prepared product domain required")
    view, expected_closed = {}, {}
    for name, original in originals.items():
        private = alias[name]
        prepared = report["prepared_products"][private]
        c.modules()[1].checked_pin(prepared)
        c.require(prepared["path"] == str(output / DOMAIN / private), "prepared input left its fixed plain slot")
        raw = capture.pinned(original)
        c.require(capture.pinned(prepared) == raw, "complete prepared input differs from the original product")
        identity = capture.held[prepared["path"]][1]
        c.require(stat.S_IMODE(identity["st_mode"]) == 0o400, "prepared product mode differs")
        relation = {"original": original, "original_physical": capture.held[original["path"]][1],
            "prepared": prepared, "prepared_physical": identity, "mode": 0o400,
            "source_view_path": DOMAIN + "/" + private, "authority_domain": "prepared-product",
            "core_source_qualification_inherited": False, "bytes_equal": True}
        c.require(c.same(report["relations"][private], relation), "original/prepared custody relationship differs")
        view[DOMAIN + "/" + private] = {**prepared, "physical": identity, "authority_domain": "prepared-product"}
        expected_closed[prepared["path"]] = {**prepared, "physical": identity, "mode": 0o400}
    c.require(c.same(report["source_view_inputs"], view) and c.same(report["prepared_outputs_closed"], expected_closed),
              "complete prepared domain or closed output set differs")
    stage_paths = list(STAGE_PATHS[kind])
    c.require(report["stage_paths"] == stage_paths and type(report["stages"]) is dict
              and set(report["stages"]) == set(stage_paths), "prepared stage must immediately precede its consumer")
    for path, recipe in zip(stage_paths, (prepared_recipe(kind, report["prepared_products"]), selected.prelude()), strict=True):
        ref = report["stages"][path]
        c.require(ref["path"] == str(output / "recipes" / path) and capture.pinned(ref) == recipe.binary(),
                  "complete prepared DAG differs from current original producer binding")
    result = PreparedInputs(reference, capture, selected, report)
    result.recheck()
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--action", choices=("prepare", "admit"), required=True)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output", type=Path)
    args = p.parse_args(argv)
    cfg = c.document(args.input.read_bytes())
    if args.action == "prepare":
        c.require(type(cfg) is dict and set(cfg) == {"kind", "context", "producer_config"} and args.output is not None,
                  "explicit original producer and new prepared output required")
        _, ref = prepare(select(cfg["kind"], cfg["context"], cfg["producer_config"]), args.output)
    else:
        c.require(type(cfg) is dict and set(cfg) == {"context", "prepared_manifest"} and args.output is None,
                  "read admission requires the original prepared manifest")
        ref = admit_prepared(cfg["prepared_manifest"], cfg["context"]).reference
    print(json.dumps({"prepared_manifest": ref, "installation_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
