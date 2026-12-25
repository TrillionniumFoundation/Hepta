"""Neutral canonical author AST token transport (no output JSON generation)."""
import ast,struct
from dataclasses import dataclass
MAGIC=int.from_bytes(b'HIAJSN01','little');HEADER=64;MAX_INPUT=65536;MAX_TOKENS=2048;MAX_OUTPUT=1048576;MAX_DEPTH=512;MAX_STRING=4096
SCHEMA='hepta.hia.author-ast-canonical.v1'
POS=('lineno','col_offset','end_lineno','end_col_offset')
FIELDS={'Module':(('body','type_ignores'),()),'FunctionDef':(('name','args','body','decorator_list','returns','type_comment','type_params'),POS),'arguments':(('posonlyargs','args','vararg','kwonlyargs','kw_defaults','kwarg','defaults'),()),'arg':(('arg','annotation','type_comment'),POS),'Assign':(('targets','value','type_comment'),POS),'BinOp':(('left','op','right'),POS),'BoolOp':(('op','values'),POS),'Call':(('func','args','keywords'),POS),'Compare':(('left','ops','comparators'),POS),'Constant':(('value','kind'),POS),'Expr':(('value',),POS),'If':(('test','body','orelse'),POS),'Name':(('id','ctx'),POS),'Return':(('value',),POS),'While':(('test','body','orelse'),POS),**{k:((),()) for k in ('Add','And','BitAnd','BitOr','BitXor','Eq','Gt','GtE','LShift','Load','Lt','LtE','Mult','NotEq','Or','RShift','Store','Sub')}}
START=1;END=2;TEXT=3;INTEGER_STRING=4;BOOLEAN_NUMBER=5
class WireError(ValueError):pass
def require(ok,msg):
 if not ok:raise WireError(msg)
def marker(k):return struct.pack('<3Q',k,0,0)
def text(v):
 require(type(v) is str,'raw text type');b=v.encode('utf-8');require(len(b)<=MAX_STRING,'raw text extent');return struct.pack('<3Q',TEXT,len(b),0)+b
def integer(v):require(type(v) is int and abs(v)<1<<64,'raw integer width');return struct.pack('<3Q',INTEGER_STRING,int(v<0),abs(v))
def boolean(v):require(type(v) is bool,'raw bool');return struct.pack('<3Q',BOOLEAN_NUMBER,0,int(v))
def neutral_ast_tokens(node):
 """Raw kind, field, list and tagged primitive transfer; never quotes or joins JSON."""
 active=set();nodes=0
 def value(v,depth=0):
  nonlocal nodes
  require(depth<=128,'AST depth');yield marker(START)
  if v is None:yield text('none')
  elif type(v) is bool:yield text('bool');yield boolean(v)
  elif type(v) is int:yield text('int');yield integer(v)
  elif type(v) is str:yield text('str');yield text(v)
  elif type(v) is list:
   require(len(v)<=65536 and id(v) not in active,'AST list bound/cycle');active.add(id(v));yield text('list');yield marker(START)
   try:
    for child in v:yield from value(child,depth+1)
   finally:active.remove(id(v))
   yield marker(END)
  else:
   require(isinstance(v,ast.AST),'unknown AST primitive');kind=type(v).__name__;require(kind in FIELDS and type(v) is getattr(ast,kind),'unknown AST node');fields,attrs=FIELDS[kind];require(tuple(v._fields)==fields and tuple(v._attributes)==attrs,'changed AST schema');members=vars(v);require(set(members)==set(fields)|set(attrs),'AST field presence differs');nodes+=1;require(nodes<=65536 and id(v) not in active,'AST nodes/cycle');active.add(id(v))
   try:
    if attrs:
     l,c,e,k=(members[a] for a in attrs);require(all(type(x) is int and 0<=x<1<<32 for x in (l,c,e,k)) and l>=1 and (e>l or e==l and k>=c),'AST position')
    yield text('ast');yield text(kind)
    for keys in (fields,attrs):
     yield marker(START)
     for f in keys:
      yield marker(START);yield text(f);yield from value(members[f],depth+1);yield marker(END)
     yield marker(END)
   finally:active.remove(id(v))
  yield marker(END)
 require(isinstance(node,ast.AST),'AST root required');yield marker(START);yield text(SCHEMA);yield from value(node);yield marker(END)

def chunks(tokens):
 """Deterministic original-bound complete-token batching, no host output punctuation."""
 rows=[];size=HEADER
 for t in tokens:
  require(type(t) is bytes and len(t)>=24 and len(t)+HEADER<=MAX_INPUT,'token extent')
  if rows and (size+len(t)>MAX_INPUT or len(rows)>=MAX_TOKENS):yield tuple(rows),False;rows=[];size=HEADER
  rows.append(t);size+=len(t)
 require(bool(rows),'empty token stream');yield tuple(rows),True
@dataclass(frozen=True)
class State:
 depth:int=0
 top:int=0
 root:int=0
 sequence:int=0

def frame(state,rows,final):
 require(type(state) is State and type(final) is bool and 1<=len(rows)<=MAX_TOKENS,'chunk frame geometry')
 return struct.pack('<8Q',MAGIC,len(rows),state.depth,state.top,state.root,int(final),state.sequence,0)+b''.join(rows)
def decode(output,prior,count,final):
 require(len(output)>=HEADER,'chunk receipt extent');magic,n,d,t,r,f,seq,size=struct.unpack_from('<8Q',output)
 require(magic==MAGIC and n==count and d<=MAX_DEPTH and t<=1 and r in (1,2) and f==int(final) and seq==prior.sequence+1 and size==len(output)-HEADER and len(output)<=MAX_OUTPUT,'chunk receipt geometry');require((d==0 and t==0 and r==2)==final and (final or d>0 and r==1),'chunk receipt terminal state');return State(d,t,r,seq),output[HEADER:]
