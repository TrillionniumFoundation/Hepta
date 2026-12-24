"""Reproduce the explicit local pure SSA v2 source, preserving v1 verbatim."""
import ast
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_core_admission as author
from tools import hia_native_diagnostic_codegen as codegen

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "hepta/_core_ssa_v2/core-admission-ssa-v2.hepta"

def req(condition, message):
    if not condition:
        raise ValueError(message)

def generate_source():
    original = (ROOT/"examples/hia_bootstrap/core_admission.hepta").read_bytes()
    req(sha256(original).hexdigest() == "8cc5460de17b1f3a56cf2e74952fbc4100f9a499c9d8ed20a296eba4ede75d83", "exact v1 source")
    req(render_assembly(author.document()).encode() == original, "v1 author reproduction")
    prev = codegen.instrument_diagnostics
    def instrument(nodes, **kwargs):
        req(kwargs=={'core': True},'whole Core only')
        result = prev(nodes, **kwargs)
        version=next(n for n in result if n.name=='diagnostic_begin')
        calls=[n for n in ast.walk(version) if isinstance(n,ast.Call) and ast.unparse(n)=='diagnostic_put(o, 8, 1)']
        req(len(calls)==1,'exact original trailer version')
        calls[0].args[2]=ast.Constant(2)
        block=next(n for n in result if n.name=='check_block')
        sites=[]
        for node in ast.walk(block):
            if not isinstance(node, ast.While) or ast.unparse(node.test)!='arg != 18446744073709551615':
                continue
            for i,stmt in enumerate(node.body[:-1]):
                if ast.unparse(stmt)=='value(w, o, arg)' and ast.unparse(node.body[i+1])=='if get(o, 0) != 0:\n    return 0':
                    sites.append(node.body[i+1])
        req(len(sites)==1,'one precise native instruction value refusal')
        sites[0].body[:0]=ast.parse('''if get(o, 0) == 4294967285:
            diagnostic_put(o, 152, 1)
            diagnostic_put(o, 88, 0)
            diagnostic_arguments(w, o, ins)''').body
        return ast.fix_missing_locations(ast.Module(body=result,type_ignores=[])).body
    with patch.object(codegen, "instrument_diagnostics", instrument):
        result = render_assembly(author.document()).encode()
    req(sha256(result).hexdigest() == "c08d5d5321eb8054b394912d6474bd9d391ca0aa33b13b8ae1cd195f7c0d1441", "exact v2 source")
    return result

if __name__ == "__main__":
    req(generate_source() == SOURCE.read_bytes(), "checked-in v2 source differs")
    print("exact native SSA v2 source reproduced")
