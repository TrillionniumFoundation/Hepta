"""Author the separate current-budgeted CFG JSON frame; no admission shortcut."""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_borrowed_module_frontend as prior
from tools import generate_hia_scalar_helper_module_frontend as retained
from tools import generate_hia_core_json_frontend as frontend
from tools import hia_current_budgeted_loop_author as profile

SOURCE_PATH = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/current_budgeted_loop_frontend.hepta"
INPUT_SCHEMA = profile.INPUT_SCHEMA
KEYS = prior.KEYS
LITERALS = dict(prior.LITERALS, input_schema=INPUT_SCHEMA, readbuf="readbuf")
PACKET = profile.replace_once(prior.PACKET,
    "        index = 0\n        while param != 18446744073709551615:",
    "        index = 0\n        head = mp_type(w, param)\n"
    "        if head == 6 and count(w, params) < 2:\n            return 0\n"
    "        while param != 18446744073709551615:")
PACKET = profile.replace_once(PACKET,
    "            if (index == 0 and code != 7) or (index != 0 and code != 1):\n                return 0",
    "            if head == 6:\n"
    "                if (index == 0 and code != 6) or (index == 1 and code != 7) or (index > 1 and code != 1):\n"
    "                    return 0\n"
    "            else:\n"
    "                if (index == 0 and code != 7) or (index != 0 and code != 1):\n"
    "                    return 0")
PACKET = profile.replace_once(PACKET,
    "    if text_is(w, node, L_mutbuf) == 1:\n        return 7",
    "    if text_is(w, node, L_mutbuf) == 1:\n        return 7\n"
    "    if text_is(w, node, L_readbuf) == 1:\n        return 6")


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
        raise ValueError("incorrect current-budgeted CFG frontend inventory")
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))) + "\n"


def document():
    return profile.document(source_program(), "current_budgeted_loop_frontend", "pack_module")


def main():
    import sys
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("usage: python -m tools.generate_hia_current_budgeted_loop_frontend [--check]")
    raw = render_assembly(document()).encode()
    if sys.argv[1:]:
        if SOURCE_PATH.read_bytes() != raw:
            raise SystemExit("generated current-budgeted CFG frontend is stale")
    else:
        SOURCE_PATH.write_bytes(raw)
    print(SOURCE_PATH)


if __name__ == "__main__":
    main()
