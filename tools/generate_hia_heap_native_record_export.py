"""Typed export of the actual document obtained from a VerifiedProgram.

The existing complete typed exporter retains its traversal and Value calls.
Only its source selector is bound to the earlier native record-field result;
the original HP_DOCUMENT issued permission is never rewritten or replaced.
"""
import ast

SOURCE=r'''
def hd_export(o:mutbuf) -> u32:
    if hd_source(o)==False or hget(o,HD_OPERATION)!=HP_DOCUMENT or hget(o,HD_READY)!=hget(o,HMC_SEQUENCE):
        return hfail(o,39700)
    result=hdx_step(o)
    if result!=0:
        return result
    if hget(o,HE_READY)!=hget(o,HMC_SEQUENCE) or hdx_source_unchanged(o)==False or hget(o,HE_BIND_N)!=0:
        return hfail(o,39701)
    n=hget(o,HE_USED)
    source=hget(o,HE_OUTPUT)
    if n<16 or source<HMC_DATA or hspan(o,source,n)==False or n>HMC_MAX-64:
        return hfail(o,39702)
    at=halloc(o,n+64)
    if at==0:
        return HMC_RESIZE
    hput(o,at,5)
    hput(o,at+16,2)
    end=hw_u64(o,at+24,hget(o,HD_RESULT_ID),hget(o,HMC_PROFILE))
    if end==0:
        return hfail(o,39703)
    hwithin(o,end,source,n)
    total=end+n-at
    hput(o,at+8,total-16)
    if hd_source(o)==False or hdx_source_unchanged(o)==False:
        return hfail(o,39704)
    hput(o,HD_WIRE,at)
    hput(o,HD_WIRE_N,total)
    hput(o,HMC_RESULT,at)
    hput(o,HMC_RESULT_N,total)
    hput(o,HMC_VALUE,hget(o,HD_RESULT_ID))
    hput(o,HMC_OBJECT_OUTCOME,0)
    hput(o,HMC_OBJECT_CLASSIFICATION,0)
    hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
    hput(o,HD_PHASE,0)
    hput(o,HE_PHASE,0)
    return 0
'''


def bind(source,common,protocol,pool,wire,objects,exporter,record):
    tree=ast.parse(exporter.SOURCE)
    functions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    assert {'he_start','he_source_unchanged','he_step'}<=functions.keys()
    selected=[]
    for name in ('he_start','he_source_unchanged'):
        before=ast.unparse(functions[name])
        needle='hget(o, HMC_ISSUED + 8)';assert before.count(needle)==1
        updated=before.replace(needle,'hget(o, HD_RESULT_ID)')
        needle='hget(o, HMC_ISSUED + 16)';assert updated.count(needle)==1
        updated=updated.replace(needle,'0')
        fn=ast.parse(updated).body[0]
        guard=ast.parse('if hd_source(o)==False or hget(o,HD_READY)!=hget(o,HMC_SEQUENCE) or hget(o,HD_OPERATION)!=HP_DOCUMENT:\n    return '+('False'if name=='he_source_unchanged'else 'hfail(o,39705)')).body[0]
        fn.body.insert(0,guard);functions[name]=fn
    for node in tree.body:
        if isinstance(node,ast.FunctionDef):selected.append(functions[node.name])
        else:selected.append(node)
    tree=ast.Module(body=selected,type_ignores=[])
    class PrivateNames(ast.NodeTransformer):
        def visit_FunctionDef(self,node):
            self.generic_visit(node)
            if node.name.startswith('he_'):node.name='hdx_'+node.name[3:]
            return node
        def visit_Name(self,node):
            if node.id.startswith('he_'):node.id='hdx_'+node.id[3:]
            return node
    tree=PrivateNames().visit(tree)
    existing={'hd_source','hd_bytes_unchanged'}
    held=[n for n in ast.parse(record.SOURCE).body if isinstance(n,ast.FunctionDef)and n.name in existing]
    assert {n.name for n in held}==existing
    integer_names={'ho_room','hi_unchanged','hi_enter','hi_issue','hi_complete'}
    integer=[n for n in ast.parse(objects.SOURCE).body if isinstance(n,ast.FunctionDef)and n.name in integer_names]
    assert {n.name for n in integer}==integer_names
    # The exporter owns its own phase; integer transport must not activate
    # the independent objects continuation while serializing a record.
    issue=next(n for n in integer if n.name=='hi_issue')
    phase_writes=[n for n in issue.body if ast.unparse(n)=='hput(o, HO_PHASE, 32014)']
    assert len(phase_writes)==1
    issue.body.remove(phase_writes[0])
    combined=ast.parse(source+'\n'+SOURCE+'\n'+pool.SOURCE+'\n'+wire.SOURCE)
    combined.body += tree.body+held+integer
    constants={**objects.C,**exporter.C,**record.C}
    class Constants(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load)and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]),node)
            return node
    return protocol.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(combined))),common)
