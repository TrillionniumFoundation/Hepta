"""Inline only the fixed archive's one-return get wrapper.

Retain the wrapper, argument order, and every byte except selected callee
names. The existing word_load bounds and trap behavior remain. The admitted
source is the output of the original LZ branch stage. This source transform
grants no native execution, performance or whole-cold qualification.
"""
import ast
from hashlib import sha256

SOURCE_BYTES = 38319
SOURCE_SHA256 = '1a53b31468d66d0c63872ea21f89c8b4afdc6e49f3fa400d81e5308ab92f691f'
CALL_SITES = 303
GET = 'def get(w: mutbuf, at: u64) -> u64:\n    return word_load(w, at)'


def inline_archive_get(source):
    """Replace statically bound calls after all unchanged archive transforms."""
    if type(source) is not str:
        raise ValueError('archive get inlining requires source text')
    raw=source.encode('utf-8')
    if len(raw)!=SOURCE_BYTES or sha256(raw).hexdigest()!=SOURCE_SHA256:
        raise ValueError('complete admitted archive source changed or was already inlined')
    tree=ast.parse(source)
    definitions={}
    for node in tree.body:
        if not isinstance(node,ast.FunctionDef) or node.name in definitions:
            raise ValueError('archive get inlining requires unique original functions')
        definitions[node.name]=node
    get=definitions.get('get')
    if (get is None or ast.dump(get)!=ast.dump(ast.parse(GET).body[0])
            or 'word_load' in definitions):
        raise ValueError('archive get must be the original single primitive return')
    calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call)
           and isinstance(n.func,ast.Name) and n.func.id=='get']
    if len(calls)!=CALL_SITES or any(len(n.args)!=2 or n.keywords or
                                   any(isinstance(a,ast.Starred) for a in n.args) for n in calls):
        raise ValueError('archive get call inventory or argument shape changed')
    selected={id(n.func) for n in calls}
    for node in ast.walk(tree):
        if isinstance(node,ast.Name) and node.id=='get' and id(node) not in selected:
            raise ValueError('archive get has a non-call use')
        if isinstance(node,ast.arg) and node.arg in ('get','word_load'):
            raise ValueError('archive read primitive is shadowed')
        if isinstance(node,ast.Name) and node.id=='word_load' and not isinstance(node.ctx,ast.Load):
            raise ValueError('archive read primitive is rebound')
    line_starts=[0]
    for line in raw.splitlines(keepends=True):
        line_starts.append(line_starts[-1]+len(line))
    spans=[]
    for call in calls:
        name=call.func
        if name.lineno!=name.end_lineno:
            raise ValueError('archive get callee span changed')
        start=line_starts[name.lineno-1]+name.col_offset
        end=line_starts[name.end_lineno-1]+name.end_col_offset
        if raw[start:end]!=b'get':
            raise ValueError('archive get callee bytes changed')
        spans.append((start,end))
    spans.sort()
    output=bytearray();cursor=0
    for start,end in spans:
        if start<cursor:
            raise ValueError('archive get spans overlap')
        output.extend(raw[cursor:start]);output.extend(b'word_load');cursor=end
    output.extend(raw[cursor:])
    result=bytes(output)
    inverse=result
    for index,(start,end) in reversed(list(enumerate(spans))):
        at=start+index*6
        if inverse[at:at+9]!=b'word_load':
            raise ValueError('archive get inverse callee differs')
        inverse=inverse[:at]+b'get'+inverse[at+9:]
    if inverse!=raw:
        raise ValueError('archive get complete byte inverse differs')
    for call in calls:
        call.func.id='word_load'
    if ast.dump(ast.parse(result))!=ast.dump(tree):
        raise ValueError('archive get full AST correspondence differs')
    return result.decode('utf-8')
