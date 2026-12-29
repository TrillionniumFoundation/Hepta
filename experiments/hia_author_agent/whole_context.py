# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Explicit full-module inspection and field editing when a bounded view cannot describe a cycle."""
import argparse
from collections import deque
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import defuse
from local_edit import IMAGE, changes, splice
from bridge import decode
from rename import LIMIT, digest, pinned, require, wire


def cycle(fn, label):
    """Shortest nonempty CFG path from this block back to itself, if one exists."""
    graph = {}
    for block in fn["blocks"]:
        end = block["term"]
        graph[block["id"]] = ([end["target"]] if end["op"] == "jump" else
                              [end["then"]["target"],end["else"]["target"]] if end["op"] == "branch" else [])
    queue = deque([label])
    parent = {label: None}
    while queue:
        key = queue.popleft()
        for target in graph[key]:
            if target == label:
                reverse = [key]
                while reverse[-1] != label:
                    reverse.append(parent[reverse[-1]])
                return [*reversed(reverse), label]
            if target not in parent:
                parent[target] = key
                queue.append(target)
    return []


def inspect(reader, raw, original, sites):
    from hepta.hia_agent_assembly import assemble_program_with_map
    require(digest(raw) == original, "stale_source")
    require(type(sites) is list and 1 <= len(sites) <= 16, "site_count")
    pinned(reader, defuse.IMAGE)
    program, locations = assemble_program_with_map(raw)
    doc = program.as_dict()
    indexes = {(f["name"], b["id"]):(i,j) for i,f in enumerate(doc["functions"])
               for j,b in enumerate(f["blocks"])}
    seen, info, template = set(), [], []
    for ordinal, site in enumerate(sites):
        require(type(site) is dict and set(site) == {"function", "output", "fields"} and
                type(site["function"]) is str and type(site["output"]) is str, "selector")
        fields = site["fields"]
        require(type(fields) is list and 1 <= len(fields) <= 3 and
                all(k in ("op", "args", "attrs") for k in fields) and len(fields) == len(set(fields)), "fields")
        name, result = site["function"], site["output"]
        rows = defuse.checked(reader, raw, program, locations, name, result)
        node, = (r for r in rows if r["kind"] == "def")
        require(node["site"] == "result", "select_instruction_result")
        label, oi = node["block"], node["op"]
        fi, bi = indexes[name, label]
        require((fi,bi,oi) not in seen, "repeated_instruction")
        seen.add((fi,bi,oi))
        fn = doc["functions"][fi]
        ins = fn["blocks"][bi]["ops"][oi]
        require(ins["op"] == node["opcode"] and ins["out"][node["item"]]["name"] == result,
                "instruction disagreement")
        info.append(dict(site=ordinal, selection=dict(function=name, block=label, output=result),
                         fields=sorted(fields), definition=node, operation=ins, position=[fi,bi,oi],
                         cfg_cycle=cycle(fn, label), def_use_sha256=digest(defuse.table(rows))))
        template.append(dict(function=name, block=label, output=result, changes={k:ins[k] for k in fields}))
    pinned(reader, defuse.IMAGE)
    view = dict(schema="hepta.experimental.hia.whole-module-context.v1", scope="whole_module",
                source=raw.decode(), source_sha256=original, core_sha256=program.sha256, sites=info,
                native_reader=defuse.IMAGE, bounded_slice=False, writes_sources=False, inputs_executed=False,
                cycle_basis="Static CFG edges. A cycle alone does not imply a feasible execution path.")
    pin = digest(wire(view))
    view.update(query_sha256=pin, template=dict(source_sha256=original, query_sha256=pin, edits=template))
    return view, program, locations


def prepare(reader, raw, original, sites):
    return inspect(reader, raw, original, sites)[0]


def apply(reader, editor, raw, original, query_sha256, edits):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_tools import PATCH_SCHEMA, apply_program_patch
    pinned(editor, IMAGE)
    require(type(edits) is list and 1 <= len(edits) <= 16, "site_count")
    selectors = []
    for row in edits:
        require(type(row) is dict and set(row) == {"function","block","output","changes"} and
                type(row["changes"]) is dict, "edit_shape")
        selectors.append(dict(function=row["function"], output=row["output"], fields=sorted(row["changes"])))
    view, before, locations = inspect(reader, raw, original, selectors)
    require(query_sha256 == view["query_sha256"], "stale_context")
    operators = []
    expected = before.as_dict()
    for site, edit in zip(view["sites"], edits, strict=True):
        fi,bi,oi = site["position"]
        require(site["selection"]["block"] == edit["block"], "stale_context")
        operation = {**site["operation"], **edit["changes"]}
        require(wire(operation) != wire(site["operation"]), "unchanged_site")
        expected["functions"][fi]["blocks"][bi]["ops"][oi] = operation
        operators.append(dict(action="replace_operation", function=edit["function"], block=edit["block"],
                              index=oi, operation=operation))
    target, receipt = apply_program_patch(before, dict(schema=PATCH_SCHEMA, expected_sha256=before.sha256,
                                                        edits=operators))
    require(receipt["claims"]["whole_module_rechecked"] and not receipt["interface_changes"] and
            verify_program(expected).canonical_bytes == target.canonical_bytes, "module patch mismatch")
    paths = {row["path"]:row for row in locations["nodes"] if row["kind"] == "instruction"}
    patches = []
    for site, action in zip(view["sites"], operators, strict=True):
        fi,bi,oi = site["position"]
        path = f"/functions/{fi}/blocks/{bi}/ops/{oi}"
        replacements = changes(raw, paths[path], site["operation"], action["operation"], site["site"])
        require(replacements, "empty_projection")
        patches.extend(replacements)
    patches.sort(key=lambda e:e["byte_start"])
    revised, inverse = splice(editor, raw, patches)
    restored, _ = splice(editor, revised, inverse)
    pinned(editor, IMAGE)
    require(raw == restored and assemble_program(revised).canonical_bytes == target.canonical_bytes,
            "module source mismatch")
    return dict(schema="hepta.experimental.hia.whole-module-edit.v1", scope="whole_module",
                original_sha256=original, source=revised.decode(), source_sha256=digest(revised),
                original_core_sha256=before.sha256, core_sha256=target.sha256, query_sha256=query_sha256,
                editor=IMAGE, native_reader=defuse.IMAGE, edits=patches, inverse=inverse, exact_inverse=True,
                receipt=receipt, bounded_slice=False, equivalence_proved=False,
                requires_review=True, writes_sources=False, inputs_executed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "reader", "request"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--editor", type=Path, help="supply the native text editor for a preview")
    arg = cli.parse_args()
    sys.path.insert(0, str(arg.root.resolve(strict=True)))
    source = sys.stdin.buffer.read(LIMIT+1)
    reader = arg.reader.resolve(strict=True)
    try:
        request = decode(arg.request.read_bytes())
        if arg.editor:
            require(set(request) == {"source_sha256","query_sha256","edits"}, "edit request")
            result = apply(reader, arg.editor.resolve(strict=True), source, request["source_sha256"],
                           request["query_sha256"], request["edits"])
        else:
            result = prepare(reader, source, digest(source), request)
        print(json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False))
    except ValueError as exc:
        raise SystemExit(str(exc))
