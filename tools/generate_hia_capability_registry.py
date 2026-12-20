#!/usr/bin/env python3
"""Generate/check language discovery and measured compiler-source capacity.

Counts come from admitted Core, not source-line heuristics. The generator does
not build, execute or qualify a compiler. It preserves independent historical
observations outside the marked current-capacity section.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_capability_registry import capability_registry
from hepta.hia_program_selfhost import (
    KEYWORD_COMPONENT_SOURCES, KEYWORD_FAMILY, KEYWORD_SOURCE_FILES,
    MAX_SOURCE_BYTES, SOURCE_FILES,
)
from tools.hia_selfhost_limits import MAX_BLOCKS, MAX_FUNCTIONS, MAX_INSTRUCTIONS

SCHEMA = "hepta.hia.capability-source-inventory.v1"
JSON_PATH = "docs/HIA_CAPABILITY_REGISTRY.json"
MARKDOWN_PATH = "docs/HIA_CAPABILITY_REGISTRY.md"
CURRENT_PATH = "docs/CURRENT.md"
BEGIN = "<!-- BEGIN GENERATED HIA CAPACITY -->"
END = "<!-- END GENERATED HIA CAPACITY -->"


def source_inventory(root=ROOT):
    """Measure the explicit compiler families in this source export."""
    root = Path(root)
    limits = {"functions": MAX_FUNCTIONS, "blocks": MAX_BLOCKS,
              "operations": MAX_INSTRUCTIONS, "source_bytes": MAX_SOURCE_BYTES}
    families = {"classic-v1": SOURCE_FILES, KEYWORD_FAMILY: KEYWORD_SOURCE_FILES}
    roles = {path: role for role, path in KEYWORD_COMPONENT_SOURCES}
    roles.update({SOURCE_FILES[0]: "semantic", SOURCE_FILES[1]: "core-json-frontend",
                  SOURCE_FILES[2]: "core-json-cli-packer"})
    paths = sorted({name for names in families.values() for name in names
                    if name.endswith(".hepta")})
    images = []
    for name in paths:
        raw = (root / name).read_bytes()
        checked = assemble_program(raw)
        document = checked.as_dict()
        functions = document["functions"]
        blocks = [block for function in functions for block in function["blocks"]]
        measured = {"source_bytes": len(raw), "functions": len(functions),
                    "blocks": len(blocks), "operations": sum(len(b["ops"]) for b in blocks)}
        remaining = {key: limit - measured[key] for key, limit in limits.items()}
        images.append({
            "source": name, "source_sha256": sha256(raw).hexdigest(),
            "core_schema": document["schema"], "module": document["module"],
            "families": [family for family, names in families.items() if name in names],
            "role": roles[name], "measured": measured, "remaining": remaining,
            "within_structural_limits": all(value >= 0 for value in remaining.values()),
        })
    return {
        "schema": SCHEMA,
        "discovery": capability_registry(),
        "compiler_capacity": {
            "scope": "each named source image; not the whole module workspace",
            "measurement": "assemble_program and whole-Core admission; operations exclude terminators",
            "limits": limits,
            "limit_sources": ["tools/hia_selfhost_limits.py", "hepta/hia_program_selfhost.py"],
            "images": images,
            "native_build_performed": False,
            "self_generation_performed": False,
            "qualification_granted": False,
        },
    }


def capacity_table(inventory):
    lines = ["| Compiler source image | Functions | Blocks | Operations | Source bytes | Remaining functions / blocks / operations |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for row in inventory["compiler_capacity"]["images"]:
        measured, remaining = row["measured"], row["remaining"]
        lines.append("| `" + Path(row["source"]).name + "` | " + " | ".join(
            f"{measured[key]:,}" for key in ("functions", "blocks", "operations", "source_bytes"))
            + " | " + " / ".join(f"{remaining[key]:,}" for key in ("functions", "blocks", "operations")) + " |")
    return "\n".join(lines)


def render_current(inventory):
    limits = inventory["compiler_capacity"]["limits"]
    return "\n".join([
        BEGIN,
        "Generated from the admitted compiler sources by",
        "`python tools/generate_hia_capability_registry.py`. Per-image structural",
        f"limits are **{limits['functions']:,} functions / {limits['blocks']:,} blocks /",
        f"{limits['operations']:,} operations**, with {limits['source_bytes']:,} source bytes.",
        "Operations count Core instructions and exclude block terminators.", "",
        capacity_table(inventory), "",
        "These measurements establish source size and structural headroom. Native",
        "build success, fixed points and installed activation require their own",
        "source-bound acceptance. Module workspaces have separate profiles and limits.",
        "The [generated registry](HIA_CAPABILITY_REGISTRY.md) also keeps language,",
        "assembly, build, module, Agent-plan and proof scopes separate; exact source",
        "hashes and measurements are in [its JSON inventory](HIA_CAPABILITY_REGISTRY.json).",
        END,
    ])


def replace_current(text, replacement):
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise ValueError("CURRENT requires one generated HIA capacity marker pair")
    first, last = text.index(BEGIN), text.index(END)
    if last < first:
        raise ValueError("CURRENT HIA capacity markers are out of order")
    return text[:first] + replacement + text[last + len(END):]


def render_markdown(inventory):
    registry = inventory["discovery"]
    catalog = registry["language"]["instruction_catalog"]
    lines = [
        "# HIA current capability and compiler-source registry", "",
        "Generated by `python tools/generate_hia_capability_registry.py` from the",
        "same definitions consumed by the public checker, parser, build dispatch and",
        "Agent contracts. Use `--check` to reject stale generated data or current-capacity",
        "documentation. [HIA_CAPABILITY_REGISTRY.json](HIA_CAPABILITY_REGISTRY.json)",
        "contains the complete detached descriptors and measured source hashes.", "",
        "This is implementation discovery. Reading it performs no native build,",
        "proof, self-generation or device qualification, and grants no admission or",
        "execution authority. `hia capabilities` exposes the live package discovery",
        "under `authoring.registry`; compiler measurements require this source generator.", "",
        "The existing `hia_describe` language section publishes the same registry as",
        "a retained discovery artifact readable through paginated `hia_read`. Its",
        "package-wide definitions are separate from the response's issued backend",
        "profiles; reading available definitions does not select a producer.", "",
        "## Language and explicit assembly", "",
        f"The latest primitive schema is `{registry['language']['latest_core_schema']}`.",
        f"Its catalog has **{len(catalog['instructions'])} instructions** and **{len(catalog['types'])} types**.",
        "The parser, ownership/CFG checks, interpreter, backend and proof checkers",
        "remain separate implementations. Catalog membership does not qualify a backend",
        "entry ABI or a proof domain.", "",
        "| Primitive Core schema | Profile | Instructions | Feature gates |",
        "| --- | --- | ---: | --- |",
    ]
    for row in registry["language"]["primitive"]:
        lines.append(f"| `{row['schema']}` | `{row['profile']}` | {row['opcode_count']} | "
                     + (", ".join(row["features"]) or "none") + " |")
    lines += ["", f"Assembly uses `{registry['assembly']['wire_header']}` with these explicit schemas: "
              + ", ".join("`" + schema + "`" for schema in registry["assembly"]["core_schemas"]) + ".",
              "Parser line patterns and limits are taken directly from `hia_agent_assembly`.",
              "They are not a second parser. Attributes still require bounded strict JSON",
              "and the complete result must pass the whole-Core verifier.", "",
              "| Assembly limit | Value |", "| --- | ---: |"]
    lines.extend(f"| `{key}` | {value:,} |" for key, value in registry["assembly"]["limits"].items())
    lines += ["", "The same assembly module also declares the callable authoring interfaces:", "",
              "| Interface | Command | Result schema | Selection |",
              "| --- | --- | --- | --- |"]
    assembly_tools = registry["assembly"]["tools"]
    for name in ("default_diagnostic", "detailed_diagnostic", "source_edit"):
        row = assembly_tools[name]
        lines.append(f"| `{name}` | `{' '.join(row['command'])}` | `{row['result_schema']}` | "
                     + ("hosted opt-in" if row.get("hosted_only") else "existing CLI profile") + " |")
    lines += ["", "Request schemas, byte/column units, source snapshot bindings and native/MCP",
              "selection boundaries are retained verbatim in the JSON discovery. Publishing",
              "these descriptions does not add a tool or enable a frozen native CLI option."]
    lines += ["", "## Explicit build selections and target scope", "",
              "A target name does not select a backend. Public selectors, grammar support,",
              "artifact kind, producer ownership, required manifest options and qualification",
              "flags come from `build_profiles()`. Direct machine-code production and successful",
              "object construction do not imply execution acceptance on the target device.", "",
              "| Backend selector | Target | Core schemas | Producer | Artifact kinds |",
              "| --- | --- | --- | --- | --- |"]
    for name, row in registry["build_profiles"].items():
        versions = ", ".join(schema.rsplit(".", 1)[-1] for schema in row["core_schemas"])
        lines.append(f"| `{name}` | `{row['target']}` | {versions} | {row['producer']} | "
                     + ", ".join(row["kinds"]) + " |")
    modules = registry["modules"]
    lines += ["", "## Modules, ABI and Agent plans", "",
              f"Module framing is `{modules['workspace_schema']}`, with a {modules['maximum_transport_bytes']:,}-byte",
              "transport ceiling. It supplies explicit module/import/export graph semantics",
              "under one primitive feature version. Target calling conventions, foreign entry",
              "requirements, linking and execution remain properties of the selected producer",
              "and its actual acceptance contract. A graph framing limit does not enlarge a",
              "compiler image's limits or automatically enable every workspace producer.", "",
              f"Agent machine plans target `{registry['machine_plans']['target']}` and select",
              "finite checked realizations. Their input JSON schemas, permitted registers,",
              "instruction choices and alignments are copied from the existing contracts.",
              "The preservation check remains conditional on canonical lowering and encoding;",
              "the inventory does not claim universal optimization or performance superiority.", "",
              "## Compiler source capacity", "", capacity_table(inventory), "",
              "Counts use actual admitted Core, with terminators excluded from operations.",
              "Remaining capacity is arithmetic against the per-image authoring limits, not",
              "a prediction that every program with those dimensions fits emitted text,",
              "workspace, relocation or runtime bounds. Every measured source hash is retained",
              "in the JSON inventory. No compiler is built or executed by this generator.", "",
              "## Agent catalog and verification scope", "",
              f"The current source/package tool catalog contains **{registry['agent_tools']['count']} tools**:",
              ", ".join("`" + name + "`" for name in registry["agent_tools"]["names"]) + ".",
              "This count is read from the actual catalog. It does not replace the separately",
              "frozen native service's registrations or activate an installed Runtime.", "",
              "The Agent proof contract currently describes these service profiles. Each",
              "profile retains its original checker, exact subject requirements and domain.", "",
              "| Proof service profile | Declared domain |", "| --- | --- |"]
    for row in registry["verification"]["service_profiles"]:
        lines.append(f"| `{row['profile']}` | {row['domain'].replace('|', '&#124;')} |")
    lines += ["", "The separate Core optimization routes retain these declared scopes. Source",
              "admission and newer Core versions do not extend a checker's domain.", "",
              "| Checker | Scope | Successful outcome | Other outcomes |",
              "| --- | --- | --- | --- |"]
    for row in registry["verification"]["core_optimization_profiles"]:
        lines.append(f"| `{row['checker']}` | {row['scope']} | {row['success']} | "
                     + ", ".join(row["other_outcomes"]) + " |")
    lines += ["", "The x86 Safe Core model's recorded open obligations are:", ""]
    for row in registry["verification"]["safe_core_unproved_obligations"]:
        lines.append(f"- `{row['property']}` — {row['status']}: {row['reason']}")
    lines += ["", "Proof results require their complete subject, property, profile, assumptions,",
              "checker and unproved-obligation fields. Discovery does not produce such a",
              "result or authorize loading, execution, adoption or deployment.", ""]
    return "\n".join(lines)


def generated_outputs(root=ROOT):
    root = Path(root)
    inventory = source_inventory(root)
    return {
        JSON_PATH: json.dumps(inventory, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        MARKDOWN_PATH: render_markdown(inventory),
        CURRENT_PATH: replace_current((root / CURRENT_PATH).read_text(), render_current(inventory)),
    }


def main(argv=None, *, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    root = Path(root)
    try:
        outputs = generated_outputs(root)
    except (OSError, ValueError) as error:
        print("Capability registry generation failed: " + str(error), file=sys.stderr)
        return 1
    stale = []
    for name, expected in outputs.items():
        path = root / name
        if args.check:
            if not path.is_file() or path.read_text() != expected:
                stale.append(name)
        else:
            path.write_text(expected)
    if stale:
        print("Generated capability registry drift: " + ", ".join(stale), file=sys.stderr)
        return 1
    print("Capability registry/docs checked" if args.check else "Capability registry/docs generated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
