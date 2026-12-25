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

from .hia_author_expression_plan_native import AuthorExpressionImage

def native_operation_record(event):
    """Mechanical copy of authoritative native request/output, not a recomputed plan."""
    return {k:event[k] for k in ('scope','arg_ids_types','frame_hex','receipt_hex','plan')}

class CanonicalAuthorExpressionImage(AuthorExpressionImage):
    """New explicit receipt observer, using the unchanged native image and old receipt.

    The inherited original receipt remains complete and unchanged, including its
    runtime-specific AST dump. Canonical receipt is a separate versioned record.
    """
    def __init__(self,*,manifest,manifest_sha256):
        super().__init__(manifest=manifest,manifest_sha256=manifest_sha256);self._canonical_events=[]
    def plan(self,node,args,signatures,scope):
        raw,n=canonical(node);result=super().plan(node,args,signatures,scope)
        if canonical(node)!=(raw,n):raise CanonicalASTError('native expression AST changed during planning')
        event=self._events[-1]
        if event['scope']!=scope or event['plan']!=result:raise CanonicalASTError('native expression receipt binding differs')
        self._canonical_events.append({'scope':scope,'canonical_ast_ascii':raw.decode('ascii'),'canonical_ast_sha256':hashlib.sha256(raw).hexdigest(),'canonical_ast_bytes':len(raw),'canonical_ast_nodes':n,'coordinate':len(self._canonical_events),'actual_native_operation':native_operation_record(event)})
        return result
    def canonical_receipt(self):
        legacy=super().receipt()
        if len(self._canonical_events)!=legacy['actual_events']:raise CanonicalASTError('canonical native expression receipt count differs')
        return {'schema':SCHEMA,'actual_expression_events':len(self._canonical_events),'canonical_event_ledger':list(self._canonical_events),'legacy_receipt_retained_separately':True,'native_entry_observed':True,'default_changed':False}

def canonical_module_plan(module,*,manifest,manifest_sha256):
    """Capture the exact module before/after original native totality, with legacy unchanged."""
    from .hia_author_totality_native import plan_author_scalar_totality
    raw,n=canonical(module);actual=plan_author_scalar_totality(module,manifest=manifest,manifest_sha256=manifest_sha256)
    if canonical(module)!=(raw,n):raise CanonicalASTError('native totality AST changed during planning')
    return (*actual,{'schema':SCHEMA,'canonical_module_ascii':raw.decode('ascii'),'canonical_module_sha256':hashlib.sha256(raw).hexdigest(),'canonical_module_bytes':len(raw),'canonical_module_nodes':n,'legacy_receipt_retained_separately':True,'native_entry_observed':True,'default_changed':False})
