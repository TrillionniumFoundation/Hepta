"""Candidate finite seed lowering of adjacent constant byte/word accesses.

Every preceding constant and cast instruction remains.  Only exact adjacent
literal -> width-64 usize cast -> resource patterns are eligible.  Stable
entry marks prevent assuming a literal across a control entry.  The mirrored
16384-slot table at 700000..831072 is disjoint from the parent's fixed patch
table ending at 671744 and inside its original 1 MiB workspace admission.

For a compile-time index below 2**31-8, the old unsigned index/range checks
are equivalent to length >= index + width.  Exactly the original byte or
whole-word access follows.  All other instructions use the original emitter.
This source transformation preserves the original admission and complete
fallback emitter; component checks do not qualify the complete cold chain.
"""
import ast
import copy
from hashlib import sha256

HELPERS = '''
def fixed_access_index(s:readbuf,w:mutbuf,at:u64,slot:u64) -> u64:
    start = get(w,40)
    if at < start + 128:
        return 18446744073709551615
    if get(w,700000+((at-start)>>6)*8) != 0 or get(w,700000+((at-start-64)>>6)*8) != 0:
        return 18446744073709551615
    if word(s,at-128) != 32 or word(s,at-64) != 25:
        return 18446744073709551615
    if word(s,at-56) != slot or word(s,at-48) != word(s,at-120):
        return 18446744073709551615
    if word(s,at-24) != 64 or word(s,at-8) != 11:
        return 18446744073709551615
    index = word(s,at-112)
    if index > 2147483639:
        return 18446744073709551615
    return index

def resource_fixed_access(s:readbuf,o:mutbuf,w:mutbuf,at:u64) -> u64:
    site = word(s,at+8)
    code = word(s,site)
    inputs = word(s,at+16)
    if code == 4 or code == 5 or code == 24 or code == 25 or code == 26:
        index = fixed_access_index(s,w,at,word(s,inputs+8))
        if index != 18446744073709551615:
            width = choose(code == 4 or code == 5,1,8)
            value_load(o,w,0,word(s,inputs))
            load(o,w,2,0,8)
            immediate(o,w,11,index+width)
            enc(o,w,14,2,11,0,0,0)
            failure(o,w,2)
            load(o,w,0,0,0)
            if code == 5 or code == 26:
                value_load(o,w,2,word(s,inputs+16))
                if code == 5:
                    enc(o,w,8,2,0,index,0,0)
                else:
                    save(o,w,2,0,index)
                return 0
            if code == 4:
                enc(o,w,7,0,0,index,0,0)
            else:
                load(o,w,0,0,index)
                if code == 25:
                    emit(o,w,72)
                    emit(o,w,15)
                    emit(o,w,200)
            value_save(o,w,0,word(s,word(s,at+32)))
            return 0
    return resource(s,o,w,at)
'''


PARENTS = {
    'endian-shift': '5025085578c8da66338515c0ff3b729bc8e2fe7bc261f6bcdb64e348c4814081',
    'bulk-word': 'b1035c279fefcf5ac79dc4649701e722a8ceec025985c4306abd4bafbb17feaf',
}


def constant_access_program(source, *, profile):
    if profile not in ('endian-shift','bulk-word'):
        raise ValueError('unexpected profile')
    if sha256(source.encode()).hexdigest() != PARENTS[profile]:
        raise ValueError('constant-access parent source differs')
    original=ast.parse(source);tree=copy.deepcopy(original)
    functions={n.name:n for n in tree.body}
    name='instruction' if profile=='endian-shift' else 'instruction_cached'
    instruction=functions[name]
    calls=[n for n in ast.walk(instruction) if isinstance(n,ast.Call)
           and isinstance(n.func,ast.Name) and n.func.id=='resource']
    if len(calls)!=1 or [ast.unparse(x) for x in calls[0].args]!=['s','o','w','at']:
        raise ValueError('original resource dispatch changed')
    calls[0].func.id='resource_fixed_access'
    mark=functions['mark_shift_entries'];mirrors=0
    class Mirror(ast.NodeTransformer):
        def visit_Expr(self,node):
            nonlocal mirrors
            call=node.value
            if (isinstance(call,ast.Call) and isinstance(call.func,ast.Name)
                    and call.func.id=='put' and len(call.args)==3
                    and ast.unparse(call.args[0])=='w'):
                address=call.args[1]
                if (isinstance(address,ast.BinOp) and isinstance(address.op,ast.Add)
                        and isinstance(address.left,ast.Constant) and address.left.value==8192):
                    other=copy.deepcopy(node);other.value.args[1].left.value=700000
                    mirrors+=1;return [node,other]
            return self.generic_visit(node)
    Mirror().visit(mark)
    if mirrors!=5:raise ValueError(('original control-entry marks changed',mirrors))
    helpers=ast.parse(HELPERS).body
    if set(n.name for n in helpers).intersection(functions):
        raise ValueError('helper name collision')
    tree.body.extend(helpers)
    inverse=copy.deepcopy(tree);inverse.body=inverse.body[:-len(helpers)]
    for i,n in enumerate(inverse.body):
        if n.name in (name,'mark_shift_entries'):
            inverse.body[i]=copy.deepcopy(next(x for x in original.body if x.name==n.name))
    assert ast.dump(inverse)==ast.dump(original)
    result=ast.unparse(ast.fix_missing_locations(tree))+'\n'
    return result
