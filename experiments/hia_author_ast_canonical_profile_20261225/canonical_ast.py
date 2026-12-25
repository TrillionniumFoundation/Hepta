"""New explicit author-only canonical AST custody profile; no old receipt normalization."""
import ast,json,hashlib
SCHEMA='hepta.hia.author-ast-canonical.v1'
POSITION=('lineno','col_offset','end_lineno','end_col_offset')
# Exact observed parser node domain of the frozen 126-function author source,
# independently identical on original CPython3.12.16 and pinned3.14.4.
FIELDS={
 'Module':(('body','type_ignores'),()),
 'FunctionDef':(('name','args','body','decorator_list','returns','type_comment','type_params'),POSITION),
 'arguments':(('posonlyargs','args','vararg','kwonlyargs','kw_defaults','kwarg','defaults'),()),
 'arg':(('arg','annotation','type_comment'),POSITION),
 'Assign':(('targets','value','type_comment'),POSITION),
 'BinOp':(('left','op','right'),POSITION),
 'BoolOp':(('op','values'),POSITION),
 'Call':(('func','args','keywords'),POSITION),
 'Compare':(('left','ops','comparators'),POSITION),
 'Constant':(('value','kind'),POSITION),
 'Expr':(('value',),POSITION),
 'If':(('test','body','orelse'),POSITION),
 'Name':(('id','ctx'),POSITION),
 'Return':(('value',),POSITION),
 'While':(('test','body','orelse'),POSITION),
 **{k:((),()) for k in ('Add','And','BitAnd','BitOr','BitXor','Eq','Gt','GtE','LShift','Load','Lt','LtE','Mult','NotEq','Or','RShift','Store','Sub')},
}
MAX_DEPTH=128;MAX_NODES=65536;MAX_SEQUENCE=65536;MAX_STRING_BYTES=4096;MAX_RECORD=16*1024*1024
class CanonicalASTError(ValueError):pass
def require(ok,msg):
 if not ok:raise CanonicalASTError(msg)
def canonical(node):
 """Complete tagged field/attribute tree, not a language-admission checker.
 No getattr fallback for physically omitted fields, no guessed empty defaults.
 Repeated immutable operator markers are recorded each occurrence; active cycle refused.
 """
 active=set();nodes=0
 def enc(value,depth=0):
  nonlocal nodes
  require(depth<=MAX_DEPTH,'canonical AST depth')
  if value is None:return ['none']
  if type(value) is bool:return ['bool',int(value)]
  if type(value) is int:
   require(abs(value)<1<<64,'canonical AST integer width');return ['int',str(value)]
  if type(value) is str:
   require(len(value.encode('utf-8'))<=MAX_STRING_BYTES,'canonical AST string extent');return ['str',value]
  if type(value) is list:
   require(len(value)<=MAX_SEQUENCE and id(value) not in active,'canonical AST list bound/cycle');active.add(id(value))
   try:return ['list',[enc(v,depth+1) for v in value]]
   finally:active.remove(id(value))
  require(isinstance(value,ast.AST),'canonical AST unknown primitive')
  kind=type(value).__name__;require(kind in FIELDS and type(value) is getattr(ast,kind),'canonical AST kind outside author profile')
  fields,attrs=FIELDS[kind];require(tuple(value._fields)==fields and tuple(value._attributes)==attrs,'canonical AST runtime schema changed')
  members=vars(value);require(set(members)==set(fields)|set(attrs),'canonical AST field/attribute presence differs')
  nodes+=1;require(nodes<=MAX_NODES and id(value) not in active,'canonical AST node bound/cycle');active.add(id(value))
  try:
   if attrs:
    l,c,e,d=(members[x] for x in attrs);require(all(type(x) is int and 0<=x<1<<32 for x in (l,c,e,d)) and l>=1 and (e>l or e==l and d>=c),'canonical AST source position differs')
   return ['ast',kind,[[f,enc(members[f],depth+1)] for f in fields],[[a,enc(members[a],depth+1)] for a in attrs]]
  finally:active.remove(id(value))
 require(isinstance(node,ast.AST),'canonical AST root required');value=[SCHEMA,enc(node)];raw=json.dumps(value,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii');require(len(raw)<=MAX_RECORD,'canonical AST output extent');return raw,nodes

def digest(node):
 raw,n=canonical(node);return {'schema':SCHEMA,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'nodes':n}
