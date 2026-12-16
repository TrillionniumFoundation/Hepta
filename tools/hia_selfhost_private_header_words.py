"""Opt-in fixed-source specialization of the compiler's private 256-byte header."""
import ast
import hashlib

_SOURCE_BYTES = 111838
_SOURCE_SHA256 = "6e9a9813269872cf616268930c7501de70caf08f82e13cb85f03f6c24e8b0745"
_COUNTS = {0:6,8:49,24:8,40:39,56:41,80:5,88:11,96:5,112:3,120:4,224:4,240:2,248:2}
_HELPER = """
def private_header_word32(w:mutbuf, at:u64) -> u64:
    return word_load(w, at) & 4294967295
"""

def _fixed_source(source):
    if type(source) is not str:
        raise ValueError("complete fixed compiler source must be text")
    raw=source.encode()
    if len(raw)!=_SOURCE_BYTES or hashlib.sha256(raw).hexdigest()!=_SOURCE_SHA256:
        raise ValueError("complete private-header compiler source changed")

def specialize_private_header_reads(source):
    _fixed_source(source)
    tree=ast.parse(source)
    if len(tree.body)!=127 or any(not isinstance(n,ast.FunctionDef) for n in tree.body):
        raise ValueError("complete compiler function inventory changed")
    if any(n.name=="private_header_word32" for n in tree.body):
        raise ValueError("private header helper already present")
    calls=[]
    for n in ast.walk(tree):
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="state_get32":
            if len(n.args)!=2 or n.keywords or not isinstance(n.args[0],ast.Name) or n.args[0].id!="w":
                raise ValueError("state reader call domain changed")
            calls.append(n)
    selected=[n for n in calls if isinstance(n.args[1],ast.Constant)
              and type(n.args[1].value) is int and n.args[1].value in _COUNTS]
    if len(calls)!=187 or len(selected)!=179:
        raise ValueError("complete private and retained names-table read inventory changed")
    result=source
    for offset,count in _COUNTS.items():
        old=f"state_get32(w, {offset})"
        new=f"private_header_word32(w, {offset})"
        if result.count(old)!=count:
            raise ValueError("complete private header call spelling changed")
        result=result.replace(old,new)
    result+=_HELPER
    if original_source(result)!=source:
        raise ValueError("complete private compiler inverse changed")
    return result

def original_source(candidate):
    if type(candidate) is not str or not candidate.endswith(_HELPER):
        raise ValueError("complete private header candidate suffix changed")
    source=candidate[:-len(_HELPER)]
    for offset,count in _COUNTS.items():
        old=f"state_get32(w, {offset})"
        new=f"private_header_word32(w, {offset})"
        if source.count(new)!=count:
            raise ValueError("complete private header candidate call spelling changed")
        source=source.replace(new,old)
    _fixed_source(source)
    return source
