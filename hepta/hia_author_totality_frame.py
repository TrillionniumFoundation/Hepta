"""Neutral AST kind/field/identifier transfer, no eligibility decisions."""
import ast,struct
MAGIC=int.from_bytes(b'HIATOT01','little')
KINDS={n:i+1 for i,n in enumerate(('Module','FunctionDef','arguments','arg','Name','Constant','Compare','BinOp','BoolOp','Call','Return','Assign','If','Add','Sub','Mult','BitAnd','BitOr','BitXor','While','Expr','Import','ImportFrom','UnaryOp','LShift','RShift','Div','FloorDiv','Mod','Pow','Attribute','keyword','Tuple','List','Subscript','Pass','AugAssign','AsyncFunctionDef','Eq','NotEq','Lt','LtE','Gt','GtE','And','Or','Not','USub','UAdd','Invert','alias','Starred','Lambda','AnnAssign','For','Try','Raise','Break','Continue','With','Dict','Set','IfExp','NamedExpr','Match','Await','Yield','YieldFrom','NoneType'))}
OTHER=255
ROLES={n:i+1 for i,n in enumerate(('body','orelse','test','targets','value','args','func','keywords','ops','left','comparators','op','right','values','returns','decorator_list','defaults','kw_defaults','vararg','kwarg','kwonlyargs','posonlyargs','annotation','type_params','names','target','iter','items','handlers','finalbody','slice','elts','keys','context_expr','optional_vars','exc','cause','generators','ifs','cases','pattern','guard'))}
ROLE_OTHER=255
SEED=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit','length','byte','store','load_word','store_word','fill_range','choose')
def _require(condition,reason):
 if not condition:raise ValueError("author totality frame: "+reason)
def frame(module):
 _require(type(module) is ast.Module,"parsed module required")
 _require(len(module.body)<=128,"top-level bounds")
 names=['']+list(SEED); ids={s:i for i,s in enumerate(names)};rows=[];refs=[];bindings={};objects=[]
 def ident(s):
  _require(type(s) is str and bool(s),"identifier spelling")
  if s not in ids:
   _require(len(names)<=1024,"identifier bounds");ids[s]=len(names);names.append(s)
  return ids[s]
 def walk(node,depth=0):
  _require(depth<=128,"AST depth bounds")
  k=KINDS.get(type(node).__name__,OTHER);i=0;child=[]
  if isinstance(node,ast.Name):i=ident(node.id)
  elif isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):i=ident(node.name)
  elif isinstance(node,ast.arg):i=ident(node.arg)
  if isinstance(node,ast.AST):
   for field,value in ast.iter_fields(node):
    # Context marker and primitive fields do not participate in the original author predicate.
    # All actual AST children and list positions, including kw_defaults None, are retained.
    if field=='ctx':continue
    role=ROLES.get(field,ROLE_OTHER)
    if isinstance(value,ast.AST):child.append((role,walk(value,depth+1)))
    elif isinstance(value,list):
     for item in value:child.append((role,walk(item,depth+1)))
  idx=len(rows)+1;_require(idx<=24576 and len(refs)+len(child)<=24575,"node/reference bounds");rows.append((k,i,len(refs),len(child)));refs.extend((role<<16)|j for role,j in child);objects.append(node)
  if isinstance(node,ast.AST):bindings[id(node)]=idx
  return idx
 root=walk(module);n=len(rows);e=len(refs);m=len(names)-1;_require(root==n and n<=24576 and e<=24575 and m<=1024,"projection bounds")
 packet=struct.pack('<8Q',MAGIC,n,e,m,root,0,0,0)+b''.join(struct.pack('<4Q',*r) for r in rows)+b''.join(struct.pack('<Q',v) for v in refs)
 return packet,names,objects,bindings,rows,refs
