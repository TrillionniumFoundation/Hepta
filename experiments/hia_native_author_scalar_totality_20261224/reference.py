"""Independent original predicate reference; never selected native authoring."""
import ast

def reference_flags(gen,module,names,objects):
 total=gen.total_scalar_functions(module.body);scalar=set(gen.TYPES)-{'readbuf','mutbuf','buffer','chain'}
 b=object.__new__(gen.Builder);b.total_calls=total
 def expr(x):return b.total_scalar_expression(x)
 def statement(s):
  if isinstance(s,ast.Return):return expr(s.value)
  if isinstance(s,ast.Assign):return len(s.targets)==1 and isinstance(s.targets[0],ast.Name) and expr(s.value)
  if isinstance(s,ast.If):return expr(s.test) and all(statement(v) for v in [*s.body,*s.orelse])
  return False
 def arg(a):return isinstance(a,ast.arg) and isinstance(a.annotation,ast.Name) and a.annotation.id in scalar
 def args(a):return isinstance(a,ast.arguments) and not (a.defaults or a.kw_defaults or a.vararg or a.kwarg or a.kwonlyargs or a.posonlyargs) and all(arg(v) for v in a.args)
 def function(node):return isinstance(node,ast.FunctionDef) and isinstance(node.returns,ast.Name) and node.returns.id in scalar and not node.decorator_list and args(node.args) and all(statement(s) for s in node.body)
 def flag(n):
  if expr(n):return 1
  if statement(n):return 2
  if arg(n):return 4
  if args(n):return 8
  if function(n):return 16
  return 0
 flags=bytes(flag(o) for o in objects);members=bytes(int(n in total) for n in names)
 return total,flags,members
