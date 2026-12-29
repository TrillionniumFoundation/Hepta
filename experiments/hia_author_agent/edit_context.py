# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build a read-only batch view from native def-use and display the original assembly lines."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bridge import decode
import defuse
from rename import LIMIT, digest, pinned, require


def prepare(tool, raw, original, selectors):
    from hepta.hia_agent_assembly import assemble_program_with_map
    from hepta.hia_edit_batch import MAX_QUERY_BYTES, prepare_batch, render_batch_context
    from hepta.hia_program_tools import bounded_json_wire
    require(digest(raw) == original, "stale_source")
    require(type(selectors) is list and 1 <= len(selectors) <= 16, "expected 1..16 selections")
    pinned(tool, defuse.IMAGE)
    program, locations = assemble_program_with_map(raw)
    selections, refs = [], []
    for choice in selectors:
        require(type(choice) is dict and set(choice) == {"function", "output", "fields"} and
                type(choice["function"]) is str and type(choice["output"]) is str and
                type(choice["fields"]) is list, "selector")
        fn, value = choice["function"], choice["output"]
        rows = defuse.checked(tool, raw, program, locations, fn, value)
        node, = (row for row in rows if row["kind"] == "def")
        require(node["site"] == "result", "select_instruction_result")
        selections.append(dict(choice, block=node["block"]))
        refs.append(dict(definition=node, source_line=raw[node["line_start"]:node["line_end"]].decode(),
                         references=sum(r["kind"] == "use" for r in rows),
                         def_use_sha256=digest(defuse.table(rows))))
    query = prepare_batch(program, selections)
    rendered = render_batch_context(query)
    sites, changes = [], []
    for item, info in zip(query["sites"], refs, strict=True):
        nested = item["query"]
        context = nested["context"]
        op = context["operation"]
        node = info["definition"]
        require(node["op"] == context["operation_index"] and node["opcode"] == op["op"] and
                op["out"][node["item"]] == dict(name=node["name"], type=node["type"]),
                "native selection and Core disagree")
        fields = nested["fields"]
        sites.append(dict(info, site=item["site"], fields=fields, operation=op,
                          dependencies=[r["index"] for r in context["dependencies"]],
                          consumers=[r["index"] for r in context["consumers"]],
                          downstream=[dict(block=block["id"], control_reachable=block["control_reachable"],
                                           affected_params=block["affected_params"])
                                      for block in context["downstream"]],
                          callees=[fn["name"] for fn in context["callees"]]))
        changes.append(dict(nested["selector"], changes={k:op[k] for k in fields}))
    pinned(tool, defuse.IMAGE)
    return dict(schema="hepta.experimental.hia.edit-context.v1", source_sha256=original, core_sha256=program.sha256,
                native_sha256=defuse.IMAGE, query_sha256=digest(bounded_json_wire(query, MAX_QUERY_BYTES)),
                sites=sites, view=rendered, template=dict(source_sha256=original, edits=changes),
                instruction="Replace values in every template changes object. Keep the selected fields and add the original source.",
                view_is_assembly=False, writes_sources=False, inputs_executed=False, equivalence_proved=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "defuse", "selectors"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--source-sha256")
    args = cli.parse_args()
    sys.path.insert(0, str(args.root.resolve(strict=True)))
    source = sys.stdin.buffer.read(LIMIT+1)
    try:
        result = prepare(args.defuse.resolve(strict=True), source,
                         args.source_sha256 if args.source_sha256 is not None else digest(source),
                         decode(args.selectors.read_bytes()))
        print(json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False))
    except ValueError as exc:
        raise SystemExit(str(exc))
