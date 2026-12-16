"""Author the separate current-budgeted complete-Core JSON frame; no admission shortcut."""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_borrowed_module_frontend as prior
from tools import generate_hia_scalar_helper_module_frontend as retained
from tools import generate_hia_core_json_frontend as frontend
from tools import hia_current_budgeted_core_author as profile

SOURCE_PATH = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/current_budgeted_core_frontend.hepta"
INPUT_SCHEMA = profile.INPUT_SCHEMA
KEYS = prior.KEYS
LITERALS = dict(retained.LITERALS, input_schema=INPUT_SCHEMA, readbuf="readbuf", mutbuf="mutbuf")
PACKET = retained.PACKET
PACKET = profile.replace_once(PACKET, "    put(o, 8, 2)\n", "    put(o, 8, 1)\n")
PACKET = profile.replace_once(PACKET,
    "if kind(w, params) != 5 or count(w, params) > 16:",
    "if kind(w, params) != 5 or count(w, params) == 0 or count(w, params) > 16:")
PACKET = profile.replace_once(PACKET,
    "if mp_type(w, child(w, returns)) == 0:",
    "if mp_type(w, child(w, returns)) != 1 and mp_type(w, child(w, returns)) != 3:")
PACKET = profile.replace_once(PACKET,
    "        param = child(w, params)\n        while param != 18446744073709551615:",
    "        param = child(w, params)\n        resources = 0\n        while param != 18446744073709551615:")
PACKET = profile.replace_once(PACKET,
    "            if mp_type(w, param) == 0:\n                return 0\n            param = next_node(w, param)",
    "            code = mp_type(w, param)\n            if code < 1 or code > 7:\n                return 0\n"
    "            if code == 6 or code == 7:\n                resources = resources + 1\n"
    "            param = next_node(w, param)\n        if resources > 3:\n            return 0")
PACKET = profile.replace_once(PACKET,
    "if mp_effects(w, field(w, item, K_effects)) == 16:",
    "if mp_effects(w, field(w, item, K_effects)) != 14:")
_type = profile.definition(PACKET, "mp_type")
_type = profile.replace_once(_type,
    "    if text_is(w, node, L_u16) == 1:\n        return 10\n",
    "    if text_is(w, node, L_readbuf) == 1:\n        return 6\n"
    "    if text_is(w, node, L_mutbuf) == 1:\n        return 7\n")
PACKET = profile.replace_definition(PACKET, "mp_type", _type)


def source_program():
    constants = {"K_" + name: 1 << i for i, name in enumerate(KEYS)}
    constants["MAGIC"] = profile.MAGIC
    literals = {"L_" + name: frontend.packed(value) for name, value in LITERALS.items()}

    class Expand(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            args = []
            for arg in node.args:
                if isinstance(arg, ast.Name) and arg.id in literals:
                    args.extend(ast.Constant(value) for value in literals[arg.id])
                else:
                    args.append(arg)
            node.args = args
            return node

        def visit_Name(self, node):
            if node.id in constants:
                return ast.Constant(constants[node.id])
            return node

    own = Expand().visit(ast.parse(PACKET))
    key = ["def key_id(w:mutbuf, node:u64) -> u64:",
           "    start = get(w, 64 + node * 56 + 40)",
           "    size = get(w, 64 + node * 56 + 48)"]
    for i, name in enumerate(KEYS):
        args = ", ".join(map(str, frontend.packed(name)))
        key += ["    if same(w, start, size, " + args + ") == 1:",
                "        return " + str(1 << i)]
    key += ["    return 0"]
    nodes = [*own.body, *retained._renderer_nodes(), *ast.parse("\n".join(key)).body]
    if nodes[0].name != "pack_module" or len({n.name for n in nodes}) != len(nodes):
        raise ValueError("incorrect current-budgeted complete-Core frontend inventory")
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))) + "\n"


def document():
    return profile.document(source_program(), "current_budgeted_core_frontend", "pack_module")


def main():
    import sys
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("usage: python -m tools.generate_hia_current_budgeted_core_frontend [--check]")
    raw = render_assembly(document()).encode()
    if sys.argv[1:]:
        if SOURCE_PATH.read_bytes() != raw:
            raise SystemExit("generated current-budgeted complete-Core frontend is stale")
    else:
        SOURCE_PATH.write_bytes(raw)
    print(SOURCE_PATH)


if __name__ == "__main__":
    main()
