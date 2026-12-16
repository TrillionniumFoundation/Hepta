"""Author the independently selected native durable-job-control release DAG.

The original fourteen-route controller graph and all of its publications stay
unchanged. This additional graph uses the ordinary source capture/compiler and
the original independent complete-ELF delivery checker. Python is an authoring
tool; the installed release executes only the resulting HIASTD01 graph.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from tools.generate_hia_native_controller_release import (
    BOOT, DELIVERY, FILTER_POLICY, WIDE_FILTER, ControllerRecipe,
    specifications as original_specifications,
)
from tools.generate_hia_release_stage_recipes import Recipe
from tools import generate_hia_mcp_job_control_v1 as controls
from tools.generate_hia_worker_config_json import CONTROLLER_FILES


ROOT = Path(__file__).resolve().parents[1]
RECIPE = BOOT + "release_stage_job_control_v1.hiastd"
PROFILE = "hia-mcp-job-control-v1.json"
EXTENSION = "HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json"
ORIGINAL_CATALOG = "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
IDENTITY = BOOT + "source_worker_install_identity.hepta"
PRODUCTS = {
    "hia-mcp-job-bridge": "hia-mcp-job-bridge-v1",
    "hia-mcp-request-audit": "hia-mcp-request-audit-v1",
    "hia-mcp-service": "hia-mcp-service-jobs-v1",
}
REPLACEMENTS = {
    BOOT + "mcp_service_dispatch.hepta": BOOT + "mcp_jobs_v1_service_dispatch.hepta",
    BOOT + "mcp_service_response.hepta": BOOT + "mcp_jobs_v1_service_response.hepta",
    BOOT + "mcp_sdk_request.hepta": BOOT + "mcp_jobs_v1_sdk_request.hepta",
    **{BOOT + "mcp_job_bridge_" + role + ".hepta":
       BOOT + "mcp_jobs_v1_bridge_" + role + ".hepta"
       for role in ("bootstrap", "registry", "process", "result")},
    **{BOOT + "mcp_request_audit_" + role + ".hepta":
       BOOT + "mcp_jobs_v1_audit_" + role + ".hepta"
       for role in ("session", "records", "archive_query")},
}


def public_tool_counts():
    """Count the two complete admitted HIA catalogs and fixed public additions.

    The resource-read service alias is private and does not add a public tool.
    The unchanged SDK exposes history/archive/usage; jobs-v1 adds its two
    independently named controls. service_tool_roles rejects every other HIA
    name, order, missing entry and duplicate before either profile is written.
    """
    hia_count = controls.service_tool_roles()["PUBLIC_TOOL_MAX"]
    if controls.NAMES != ("hia_job_status_v1", "hia_job_cancel_v1"):
        raise ValueError("versioned public job-control tool names differ")
    original_count = hia_count + 3
    return original_count, original_count + len(controls.NAMES)


def selected_specifications():
    rows = []
    replaced = set()
    for original in original_specifications():
        if original["name"] not in PRODUCTS:
            continue
        row = dict(original)
        row["original_name"] = original["name"]
        row["name"] = PRODUCTS[original["name"]]
        row["parts"] = {}
        for role, path in original["parts"].items():
            if path in REPLACEMENTS:
                replaced.add(path)
            row["parts"][role] = REPLACEMENTS.get(path, path)
        rows.append(row)
    if [row["mode"] for row in rows] != [1, 2, 4] or replaced != set(REPLACEMENTS):
        raise ValueError("versioned controller composition no longer matches its original roles")
    return rows


def source_paths(rows):
    compiled = {
        BOOT + FILTER_POLICY, BOOT + WIDE_FILTER, BOOT + DELIVERY,
        BOOT + "native_filter_packer.hepta", BOOT + "source_build_packer.hepta",
        IDENTITY,
        *(row["packer"] for row in rows),
        *(path for row in rows for path in row["parts"].values()),
    }
    captured = compiled | {row["adapter"] for row in rows} | {
        ORIGINAL_CATALOG, "docs/" + EXTENSION, BOOT + "selfhost.hepta",
    }
    return tuple(sorted(compiled)), tuple(sorted(captured))


class JobControlRecipe(ControllerRecipe):
    def hex_digest(self, value):
        # This is the existing Worker identity owner's exact mode-2 protocol.
        # Keep its original input, workspace, output and process budgets.
        if not hasattr(self, "identity_owner"):
            owner, sources, images = self.kit(Path(IDENTITY).name, "source_build_packer.hepta")
            for alias, path in (("source_build_policy.hepta", IDENTITY),
                                ("source_build_packer.hepta", BOOT + "source_build_packer.hepta")):
                self.node(8, (sources[alias], self.source_views[path]))
                self.node(8, (images[alias], self.compiled[path]))
            self.identity_owner = owner
        raw = self.digest(value)
        wire = self.concat(self.literal(struct.pack("<8s3Q", b"HIAWID01", 2, 1, 32)), raw)
        encoded = self.run(self.identity_owner, wire)
        self.node(8, (self.length(encoded), self.q(64)))
        return encoded

    def pin_map(self, values):
        parts = [self.literal(b"{")]
        for index, (name, value) in enumerate(sorted(values.items())):
            prefix = (b"," if index else b"") + json.dumps(name).encode("ascii") + b':"'
            parts.extend((self.literal(prefix), self.hex_digest(value), self.literal(b'"')))
        parts.append(self.literal(b"}"))
        return self.concat(*parts)

    def profile(self, products, sources):
        # The profile is independent of an eventual installation path. Each
        # actual installed Worker still supplies its own original config and
        # v26 manifest hashes to the selected service's unchanged native ABI.
        original_count, selected_count = public_tool_counts()
        fields = {
            "schema": "hepta.hia.job-control-release-profile.v1",
            "contract": controls.CONTRACT,
            "selected_executable": PRODUCTS["hia-mcp-service"],
            "public_tool_count": selected_count,
            "original_selected_executable": "hia-mcp-service",
            "original_public_tool_count": original_count,
            "controller_schema": "hepta.hia.mcp.controller.v26",
            "controller_role_names": sorted(CONTROLLER_FILES),
            "catalog_extension": EXTENSION,
            "original_catalog_replaced": False,
            "runtime_arguments": ["runtime_config", "runtime_config_sha256",
                                  "controller_manifest", "controller_manifest_sha256"],
        }
        literals = json.dumps(fields, sort_keys=True, separators=(",", ":")).encode("ascii")
        # Pin both profile families. A consumer must select one explicitly;
        # the old service is not silently replaced by the new command name.
        original = {name: self.import_product(name) for name in PRODUCTS}
        return self.concat(
            self.literal(literals[:-1] + b',"files":'), self.pin_map(products),
            self.literal(b',"original_products":'), self.pin_map(original),
            self.literal(b',"source_files":'), self.pin_map(sources),
            self.literal(b"}\n"),
        )


def build_recipe(root=ROOT):
    root = Path(root)
    authored = controls.outputs()
    for name, expected in authored.items():
        if (root / name).read_bytes() != expected:
            raise ValueError("versioned job-control source is stale: " + name)
    rows = selected_specifications()
    compiled, captured = source_paths(rows)
    before = {name: (root / name).read_bytes() for name in captured}
    r = JobControlRecipe()
    r.compile_exact(compiled)
    for path in captured:
        r.source(path)
    r.wide_builder = r.checked_kit(WIDE_FILTER)
    r.small_builder = r.checked_kit("native_filter_packer.hepta")
    r.delivery = r.native_filter(r.compiled[BOOT + DELIVERY], wide=True)
    products = {}
    for row in rows:
        packer = r.native_filter(r.compiled[row["packer"]], wide=True)
        parts = []
        for role in row["roles"]:
            if row["mode"] == 4 and role in ("bridge", "audit"):
                dependency = "hia-mcp-job-bridge" if role == "bridge" else "hia-mcp-request-audit"
                parts.append(products[PRODUCTS[dependency]])
            else:
                parts.append(r.compiled[row["parts"][role]])
        pins = ([r.digest(products[PRODUCTS[name]]) for name in
                 ("hia-mcp-job-bridge", "hia-mcp-request-audit")] if row["mode"] == 4 else [])
        wire = r.concat(r.literal(row["magic"]), *(r.length(part) for part in parts), *pins, *parts)
        executable = r.run(packer, wire, 0)
        r.verify_delivery(row["mode"], wire, executable)
        r.publish(row["name"], executable)
        products[row["name"]] = executable
    extension = r.source("docs/" + EXTENSION)
    r.publish(EXTENSION, extension)
    products[EXTENSION] = extension
    descriptor = r.profile(products, {name: r.source_views[name] for name in captured})
    r.publish(PROFILE, descriptor)
    # All source bytes, including adapters and catalog data, are independently
    # recaptured before the ordinary native owner can accept this publication.
    for path in captured:
        r.node(8, (r.source_views[path], Recipe.source(r, path)))
    if any((root / name).read_bytes() != raw for name, raw in before.items()):
        raise ValueError("versioned release authoring inputs changed")
    raw = r.binary()
    if len(r.nodes) > 8192 or r.next_handle > 2049 or len(raw) > 1048576:
        raise ValueError("versioned controller exceeds the original native DAG limits")
    if r.published != [*PRODUCTS.values(), EXTENSION, PROFILE]:
        raise ValueError("versioned controller publication inventory changed")
    return raw, {"schema": "hepta.hia.job-control-release-authoring.v1",
                 "native_execution_qualified": False,
                 "source_files": {name: {"bytes": len(value), "sha256": sha256(value).hexdigest()}
                                  for name, value in before.items()},
                 "source_replacements": REPLACEMENTS,
                 "compiled_sources": len(compiled), "nodes": len(r.nodes),
                 "handles": r.next_handle - 1, "products": r.published,
                 "recipe": {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw, report = build_recipe(args.source)
    target = args.source / RECIPE
    if args.check:
        if target.read_bytes() != raw:
            raise ValueError("versioned job-control release DAG is stale")
    else:
        target.write_bytes(raw)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
