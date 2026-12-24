"""Generate separate developer Core v3 unknown-opcode diagnostic reason."""
import ast
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_core_admission as author
from tools import generate_hia_core_ssa_diagnostic_v2 as previous
from tools import hia_native_diagnostic_codegen as codegen

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'hepta/_core_opcode_v3/core-admission-opcode-v3.hepta'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def generate_source(root=ROOT):
    root=Path(root)
    v1=(root/'examples/hia_bootstrap/core_admission.hepta').read_bytes()
    v2=(root/'hepta/_core_ssa_v2/core-admission-ssa-v2.hepta').read_bytes()
    require(sha256(v1).hexdigest()=='8cc5460de17b1f3a56cf2e74952fbc4100f9a499c9d8ed20a296eba4ede75d83','exact v1 source')
    require(sha256(v2).hexdigest()=='c08d5d5321eb8054b394912d6474bd9d391ca0aa33b13b8ae1cd195f7c0d1441','exact v2 source')
    require(previous.generate_source()==v2,'reproduce v2 without alteration')
    original=codegen.instrument_diagnostics
    def instrument(nodes, **kwargs):
        require(kwargs=={'core':True},'whole Core only')
        result=original(nodes,**kwargs)
        version=next(n for n in result if n.name=='diagnostic_begin')
        calls=[n for n in ast.walk(version) if isinstance(n,ast.Call) and ast.unparse(n)=='diagnostic_put(o, 8, 1)']
        require(len(calls)==1,'exact original trailer version')
        calls[0].args[2]=ast.Constant(3)
        # Exactly the prior v2 undefined-value branch; cannot be mistaken for
        # the later opcode dispatch. Preserve status, path and related args.
        block=next(n for n in result if n.name=='check_block');sites=[]
        for node in ast.walk(block):
            if not isinstance(node,ast.While) or ast.unparse(node.test)!='arg != 18446744073709551615':continue
            for i,stmt in enumerate(node.body[:-1]):
                if ast.unparse(stmt)=='value(w, o, arg)' and ast.unparse(node.body[i+1])=='if get(o, 0) != 0:\n    return 0':sites.append(node.body[i+1])
        require(len(sites)==1,'one precise native instruction value refusal')
        sites[0].body[:0]=ast.parse('''if get(o, 0) == 4294967285:
            diagnostic_put(o, 152, 1)
            diagnostic_put(o, 88, 0)
            diagnostic_arguments(w, o, ins)''').body
        # Only after all known opcode name branches fail. Known-but-too-new
        # opcode branches use the same u32 status but are not this reason.
        instruction=next(n for n in result if n.name=='instruction')
        require([ast.unparse(x) for x in instruction.body[-3:]]==['diagnostic_arguments(w, o, ins)','put(o, 0, 4294967280)','return 0'],'exact terminal unknown opcode branch')
        require(all(isinstance(x,ast.If) for x in instruction.body[1:-3]),'exact dispatch shape')
        require(ast.unparse(instruction.body[0])==f"op = field(w, ins, {1<<author.KEYS.index('op')})",'opcode node captured by original dispatcher')
        instruction.body[-2:-2]=ast.parse('''diagnostic_put(o, 152, 2)
diagnostic_put(o, 64, diagnostic_string(w, op))''').body
        return ast.fix_missing_locations(ast.Module(body=result,type_ignores=[])).body
    with patch.object(codegen,'instrument_diagnostics',instrument):
        return render_assembly(author.document()).encode()


def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source-root',type=Path,default=ROOT);p.add_argument('--output',type=Path,default=SOURCE);p.add_argument('--check',action='store_true');a=p.parse_args()
    raw=generate_source(a.source_root)
    if a.check:require(a.output.read_bytes()==raw,'checked-in v3 generation drift')
    else:a.output.write_bytes(raw)
    print(sha256(raw).hexdigest(),len(raw))
if __name__=='__main__':main()
