"""Author the explicit HIASUB02 collection I/O profile.

HIASUB01 and its 512 MiB stdin/stdout limits remain unchanged. The collection
profile admits only a 2 GiB address-space budget, bounds stdout to HIASET01's
four-volume domain and stdin to that domain plus the original attestation
tail. Descriptor custody, seals, process ownership, cleanup and exec limits
are inherited without modification. Reply magic is separately HIASBR02.
"""
from __future__ import annotations
import argparse
import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document
from tools import generate_hia_subprocess as legacy
from tools import generate_hia_release_collection as collection

ROOT=Path(__file__).resolve().parents[1]
SET_LIMIT=collection.CONSTANTS["SET_LIMIT"]
INPUT_LIMIT=SET_LIMIT+65552

def source_program():
    tree=ast.parse(legacy.SOURCE)
    originals={node.name:ast.dump(node,include_attributes=False) for node in tree.body}
    edits=[]
    request=int.from_bytes(b"HIASUB01","little")
    reply=int.from_bytes(b"HIASBR01","little")
    class Profile(ast.NodeTransformer):
        def __init__(self):self.function=None
        def visit_FunctionDef(self,node):
            self.function=node.name
            result=self.generic_visit(node)
            if node.name=="admit":
                matched=[statement for statement in node.body if isinstance(statement,ast.If)
                         and "memory" in ast.unparse(statement.test)]
                if len(matched)!=1:
                    raise ValueError("legacy subprocess memory contract changed")
                matched[0].test=ast.parse("memory != 2147483648",mode="eval").body
                edits.append(("admit","address-space-exact-2GiB"))
            return result
        def visit_Constant(self,node):
            value=node.value
            replacement=None
            if value==request:
                if self.function!="admit":raise ValueError("request magic outside admission")
                replacement=int.from_bytes(b"HIASUB02","little")
            elif value==reply:
                replacement=int.from_bytes(b"HIASBR02","little")
            elif value==536870912:
                if self.function=="admit":replacement=SET_LIMIT
                elif self.function=="file_observation":replacement=INPUT_LIMIT
                else:raise ValueError("unreviewed legacy subprocess capacity")
            if replacement is not None:
                edits.append((self.function,value,replacement))
                return ast.copy_location(ast.Constant(replacement),node)
            return node
    tree=ast.fix_missing_locations(Profile().visit(tree))
    if len(edits)!=5:
        raise ValueError("subprocess profile sites changed: "+repr(edits))
    changed={node.name for node in tree.body if ast.dump(node,include_attributes=False)!=originals[node.name]}
    if len(changed)!=3 or not {"admit","file_observation"}<=changed:
        raise ValueError("unexpected subprocess functions changed: "+repr(changed))
    return ast.unparse(tree)+"\n",{"changed_functions":sorted(changed),"edits":edits,
       "request_magic":"HIASUB02","receipt_magic":"HIASBR02",
       "stdout_max":SET_LIMIT,"stdin_max":INPUT_LIMIT,"address_space_bytes":2147483648,
       "legacy_source_changed":False,"cleanup_limits_changed":False}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true");args=parser.parse_args()
    source,contract=source_program()
    raw=render_assembly(document(source,"subprocess_collection"))
    path=ROOT/"examples/hia_bootstrap/subprocess_collection.hepta"
    if args.check:
        if path.read_text()!=raw:raise SystemExit("collection subprocess HIA source differs")
    else:path.write_text(raw)
    print(path.name,len(raw.encode()),sha256(raw.encode()).hexdigest(),contract,flush=True)

if __name__=="__main__":main()
