"""Compose exact existing native decoder, private-arena binding and HIA owner.

No foreign arena is an input to this profile. The only binder modification
admits an internal arena whose used extent is authenticated against decoder
return. Bounded and full original raw-wire profiles are explicit entrypoints.
"""
from pathlib import Path
import ast,argparse,importlib.util,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
OLD=HERE.parent/"hia_ndu_q32_wire_binding_20261224"
def make_source():
    spec=importlib.util.spec_from_file_location("old_wire_author",OLD/"generate.py")
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    source=old.source()
    edits=(("length(s) > 131072 or length(a) < 64 or length(a) > 1048576","length(s) > 1048576 or length(a) < 64 or length(a) > 30408824"),
           ("n < 1 or n > 8192 or base != 64 + n * 56","n < 1 or n > 524289 or base != 64 + n * 56"),
           ("end != length(a) or end != load_word(a, 32) or base > end","end > length(a) or end != load_word(a, 32) or base > end"))
    for a,b in edits:
        if source.count(a)!=1:raise ValueError("exact prior private arena guard drift")
        source=source.replace(a,b)
    nodes=ast.parse(source).body;names={n.name:n.name for n in nodes}
    sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body)
        functions.append({"name":n.name,"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    private=compact_authoring_cfg({"schema":"hepta.hia.program.v9","module":"ndu_q32_owned_private_arena","functions":functions})
    original=assemble_program((OLD/"q32_wire_binding.hepta").read_bytes()).as_dict()
    before={n["name"]:n for n in original["functions"]};after={n["name"]:n for n in private["functions"]}
    if set(before)!=set(after) or {n for n in before if before[n]!=after[n]}!={"arena_ok"}:raise ValueError("non-arena binder semantic drift")
    decoder=assemble_program((ROOT/"examples/hia_bootstrap/json_decode.hepta").read_bytes()).as_dict()
    base={"schema":"hepta.hia.program.v9","module":"ndu_q32_owned_wire","functions":decoder["functions"]+private["functions"]}
    raw=render_assembly(base).replace("hia-asm.v1 ","hia-asm.v2 ",1).rstrip()+"\n"+(HERE/"owner.hia.inc").read_text().strip()+"\n"
    checked=assemble_program(raw.encode())
    actual={n["name"]:n for n in checked.as_dict()["functions"]}
    if any(actual[n["name"]]!=n for n in decoder["functions"]):raise ValueError("exact existing decoder function changed")
    return raw.encode()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args()
    path=HERE/"q32_owned_wire.hepta";data=make_source()
    if a.check:
        if path.read_bytes()!=data:raise SystemExit("owned wire source drift")
    else:path.write_bytes(data)
if __name__=="__main__":main()
