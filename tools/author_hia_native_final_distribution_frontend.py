"""Retain the empty-cache frontend author through the complete final inverse."""
from __future__ import annotations
import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SELF='tools/author_hia_native_final_distribution_frontend.py'
PARENT='tools/author_hia_public_typed_native_distribution_frontend.py'
PARENT_PIN=(3294,'6ec7251e4769add08b9a85c6b89175de41abf61c2eb5ef304ada79e530bcf468')
CHANGES=((PARENT,SELF),
 ('tools/hia_public_typed_source_history.py','tools/hia_native_final_source_history.py'),
 ('public_typed_owner_source_selection','native_final_owner_source_selection'),
 ('retained_typed_owner','retained_public_owner'))

def require(value,message):
    if not value:raise ValueError(message)

def constants(tree,changes):
    counts=[0]*len(changes)
    class Replace(ast.NodeTransformer):
        def visit_Constant(self,node):
            for i,(before,after) in enumerate(changes):
                if type(node.value)is str and node.value==before:
                    counts[i]+=1
                    return ast.copy_location(ast.Constant(after),node)
            return node
    result=Replace().visit(tree)
    require(counts==[1]*len(changes),'exact complete author constants differ')
    return result

def history_import(tree,before,after):
    count=0
    for node in ast.walk(tree):
        if isinstance(node,ast.ImportFrom) and node.module=='tools' and len(node.names)==1:
            item=node.names[0]
            if item.name==before and item.asname=='history':item.name=after;count+=1
    require(count==1,'one exact deferred history import required')

def selected_program(raw):
    require((len(raw),sha256(raw).hexdigest())==PARENT_PIN,'complete public frontend author differs')
    original=ast.parse(raw)
    selected=constants(deepcopy(original),CHANGES)
    history_import(selected,'hia_public_typed_source_history','hia_native_final_source_history')
    outputs=[n for n in ast.walk(selected) if isinstance(n,ast.FunctionDef) and n.name=='output']
    require(len(outputs)==1 and isinstance(outputs[0].body[0],ast.ImportFrom),'deferred author differs')
    guard=ast.parse('if read_source(_FINAL_PARENT_PATH) != _FINAL_PARENT_SOURCE:\n'
                    '    raise ValueError("complete public author differs from Git capture")').body[0]
    outputs[0].body.insert(1,guard)
    restored=deepcopy(selected)
    output=[n for n in ast.walk(restored) if isinstance(n,ast.FunctionDef) and n.name=='output'][0]
    require(ast.dump(output.body[1],include_attributes=False)==ast.dump(guard,include_attributes=False),
            'complete added parent capture guard differs')
    del output.body[1]
    history_import(restored,'hia_native_final_source_history','hia_public_typed_source_history')
    restored=constants(restored,tuple((b,a) for a,b in CHANGES))
    require(ast.dump(restored,include_attributes=False)==ast.dump(original,include_attributes=False),
            'complete original frontend author AST inverse differs')
    return selected

def main():
    raw=(ROOT/PARENT).read_bytes()
    namespace={'__name__':'tools._native_final_retained_frontend_author',
       '__file__':str(ROOT/SELF),'__package__':'tools',
       '_FINAL_PARENT_PATH':PARENT,'_FINAL_PARENT_SOURCE':raw}
    exec(compile(ast.fix_missing_locations(selected_program(raw)),
                 '<native-final-complete-frontend-author>','exec'),namespace)
    return namespace['main']()

if __name__=='__main__':main()
