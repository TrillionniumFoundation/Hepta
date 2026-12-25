"""Mechanical native node-to-typed-AST relay; no Python syntax parsing."""
import ast,struct
def tok(ledger,i):
 a,b,c,v=struct.unpack_from('<4Q',ledger,64+32*i);return {'kind':a&255,'sub':a>>8,'start':b&0xffffffff,'end':b>>32,'line':c&65535,'col':(c>>16)&65535,'end_line':(c>>32)&65535,'end_col':c>>48,'numeric':v}
def spelling(data,ledger,i):t=tok(ledger,i);return data[t['start']:t['end']].decode('ascii')
def locate(node,ledger,start,end):
 a,b=tok(ledger,start),tok(ledger,end);node.lineno=a['line'];node.col_offset=a['col'];node.end_lineno=b['end_line'];node.end_col_offset=b['end_col'];return node
def raw_name(data,ledger,i,ctx):return locate(ast.Name(id=spelling(data,ledger,i),ctx=ctx()),ledger,i,i)
BIN={6:ast.Add,7:ast.Sub,8:ast.Mult,9:ast.BitAnd,10:ast.BitOr,11:ast.BitXor,19:ast.LShift,20:ast.RShift};CMP={12:ast.Lt,13:ast.Gt,15:ast.Eq,16:ast.NotEq,17:ast.LtE,18:ast.GtE};BOOL={6:ast.And,7:ast.Or}
def materialize(data,ledger,desc,root,*,bindings=None):
 assert bindings is None or (type(bindings) is dict and not bindings)
 active=set();seen=set()
 def walk(i):
  assert 1<=i<=len(desc) and i not in active and i not in seen;active.add(i);seen.add(i);r=desc[i-1];k=r['kind'];op=r['subtype'];leaf=r['leaf_token'];children=[walk(j) for j in r['children']]
  if k==1:assert not children and leaf and op==0;node=ast.Name(id=spelling(data,ledger,leaf),ctx=ast.Load())
  elif k==2:
   assert not children and leaf;t=tok(ledger,leaf)
   if op==3:assert t['kind']==1 and t['sub'] in (8,9);value=t['sub']==8
   else:assert t['kind']==2 and t['sub']==op in (1,2);value=t['numeric']
   node=ast.Constant(value=value,kind=None)
  elif k==3:assert leaf==0 and len(children)==2;node=ast.BinOp(left=children[0],op=BIN[op](),right=children[1])
  elif k==4:assert leaf==0 and len(children)==2;node=ast.Compare(left=children[0],ops=[CMP[op]()],comparators=children[1:])
  elif k==5:assert leaf==0 and len(children)>=2;node=ast.BoolOp(op=BOOL[op](),values=children)
  elif k==6:assert leaf==0 and op==0 and children and type(children[0]) is ast.Name;node=ast.Call(func=children[0],args=children[1:],keywords=[])
  else:raise AssertionError('unknown native AST kind')
  node=locate(node,ledger,r['start_token'],r['end_token'])
  if bindings is not None:
   assert id(node) not in bindings;bindings[id(node)]=i
  active.remove(i);return node
 result=walk(root);assert len(seen)==len(desc);return result

