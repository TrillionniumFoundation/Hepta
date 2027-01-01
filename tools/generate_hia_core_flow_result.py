"""Add six fixed-message terminator/edge reasons at original Core refusals.

This component composes the current raw Core source_program and value-result
annotations, including the retained diagnostic allocation. It does not compose
Core document() instrumentation. Only result records are added; no branch moves.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from hepta import hia_core_flow_result as result
from hepta import hia_core_diagnostic_protocol as retained_diagnostic
from tools import generate_hia_core_admission as core
from tools import generate_hia_core_value_result as prior
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions

FLOW_HELPER=r'''
def flow_record(w:mutbuf, o:mutbuf, reason:u64) -> u64:
    if vget(o, 48) != 0:
        return 0
    vset(o, 40, get(o, 0))
    vset(o, 48, reason)
    vset(o, 64, 1)
    vset(o, 88, 2)
    value_span(w, o, 96, field(w, get(o, 80), K_name))
    value_span(w, o, 112, field(w, get(o, 56) - 1, K_id))
    vset(o, 144, NONE)
    return 0
'''

# Occurrence indices refer to the complete original ordered nonzero status
# writes in each function, not to whichever branch happens to match at runtime.
SELECTED={
 'finish':{0:(4,0xfffffff6,'value_type(w, cond) != 11')},
 'finish_return':{
  0:(5,0xfffffff9,'count(w, values) != count(w, returns)'),
  1:(5,0xfffffff9,'value_type(w, definition(w, o, item(w, values, i))) != type_id(w, item(w, returns, i))'),
  2:(6,0xfffffff8,'get(o, rec(o, name) + 96) == mark'),
  5:(7,0xffffffef,'get(o, rec(o, name) + 96) == mark')},
 'transfer':{
  0:(8,0xfffffff6,'value_type(w, name) != type_id(w, field(w, item(w, params, i), 16777216))'),
  1:(9,0xffffffef,'get(o, at + 80) == stamp')}}
EXPECTED_WRITES={
 'finish':[0xfffffff6,0xfffffff7],
 'finish_return':[0xfffffff9,0xfffffff9,0xfffffff8,0xffffffee,0xffffffee,0xffffffef,0xffffffef],
 'transfer':[0xfffffff6,0xffffffef,0xffffffef,0xfffffff8,0xfffffff8,0xfffffff8]}

def status_write(statement):
    if not isinstance(statement,ast.Expr)or not isinstance(statement.value,ast.Call):return None
    call=statement.value
    if not isinstance(call.func,ast.Name)or call.func.id!='put'or len(call.args)!=3:return None
    if ast.dump(call.args[0])!=ast.dump(ast.Name('o',ast.Load())):return None
    if not isinstance(call.args[1],ast.Constant)or call.args[1].value!=0:return None
    if isinstance(call.args[2],ast.Constant)and call.args[2].value!=0:return call.args[2].value
    return None

def retained_functions():
    functions=prior.retained_functions()
    for fn in functions:
        if fn.name not in SELECTED:continue
        observed=[]
        class Annotate(ast.NodeTransformer):
            def visit_If(self,node):
                # Process this branch's own direct status write before nested
                # children, retaining exact original source-order enumeration.
                for at,statement in enumerate(list(node.body)):
                    status=status_write(statement)
                    if status is None:continue
                    index=len(observed);observed.append(status)
                    chosen=SELECTED[fn.name].get(index)
                    if chosen is None:continue
                    reason,want,predicate=chosen
                    if status!=want or ast.dump(node.test)!=ast.dump(ast.parse(predicate,mode='eval').body):
                        raise ValueError('original Core flow refusal predicate changed')
                    if len(node.body)!=2 or at!=0 or not isinstance(node.body[1],ast.Return):
                        raise ValueError('original Core flow refusal statements changed')
                    node.body.insert(1,ast.parse(f'flow_record(w, o, {reason})').body[0])
                return self.generic_visit(node)
        Annotate().visit(fn)
        if observed!=EXPECTED_WRITES[fn.name]:
            raise ValueError('original ordered Core flow refusal inventory changed')
    return functions

def source_program():
    text=prior.WRAPPER.replace('def core_value_result(','def core_flow_result(')
    if text.count('vset(o, 32, 4)')!=1:raise ValueError('prior result scope moved')
    text=text.replace('vset(o, 32, 4)','vset(o, 32, 6)')+'\n'+FLOW_HELPER
    constants={'TRAILER_BYTES':result.TRAILER_BYTES,'MAGIC':result.MAGIC,'ABI':result.ABI,
       'LIMIT':0xfffffffe,'NONE':result.NONE,
       'RETAINED_TABLE_BYTES':retained_diagnostic.TABLE_CAPACITY,
       'RETAINED_TRAILER_BYTES':retained_diagnostic.TRAILER_BYTES,
       **{'K_'+key:1<<index for index,key in enumerate(core.KEYS)}}
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            if node.id in constants:return ast.copy_location(ast.Constant(constants[node.id]),node)
            return node
    wrapper=Expand().visit(ast.parse(text)).body
    nodes=[wrapper[0],*retained_functions(),*wrapper[1:]]
    if len({n.name for n in nodes})!=len(nodes):raise ValueError('flow helper collision')
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))+'\n'

def document():
    nodes=ast.parse(source_program()).body
    names={n.name:'f'+str(i)for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id)for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        builder=Builder(node,names,signatures,total);builder.statements(node.body)
        functions.append({'name':names[node.name],'params':[builder.param(p)for p in builder.params],
          'returns':[builder.returns],'effects':['read','write','trap'],'entry':'b0','blocks':builder.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'core_flow_result','functions':functions})

if __name__=='__main__':
    target=Path(__file__).resolve().parents[1]/'examples/hia_bootstrap/core_flow_result.hepta'
    target.write_text(render_assembly(document()))
    print(target.name,target.stat().st_size)

