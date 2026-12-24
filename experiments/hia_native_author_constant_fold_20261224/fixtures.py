"""Independent closed authoring controls across unsigned/signed widths and effects."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from copy import deepcopy
TYPES=("u8","u16","u32","u64","usize","i8","i16","i32","i64","isize")
WIDTH={t:64 if t.endswith("size") else int(t[1:]) for t in TYPES}
def p(n,t):return {"name":n,"type":t}
def op(k,n,t,args=(),attrs=None):return {"op":k,"args":list(args),"out":[p(n,t)],"attrs":attrs or {}}
def const(n,t,v):return op("const",n,t,attrs={"value":v})
def fn(name,params,ret,ops,value,effects=()):
 return {"name":name,"params":params,"returns":[ret],"effects":list(effects),"entry":"entry","blocks":[{"id":"entry","params":deepcopy(params),"ops":ops,"term":{"op":"ret","values":[value]}}]}
def controls():
 fs=[]
 for a in TYPES:
  w=WIDTH[a];lo=-(1<<(w-1)) if a.startswith("i") else 0;hi=(1<<(w-1))-1 if a.startswith("i") else (1<<w)-1
  for b in TYPES:
   ops=[const("lo",a,lo),const("hi",a,hi),const("dup",a,hi),const("one",a,1),op("int.add.wrap","a",a,("dup","one")),op("int.sub.wrap","s",a,("lo","one")),op("int.mul.wrap","m",a,("a","s")),op("int.cast","v",b,("m",),{"mode":"wrap"}),op("int.cast","checked",b,("hi",),{"mode":"checked"}),op("int.add.checked","checkadd",a,("hi","one")),const("unused",a,2),const("bool_dead","bool",True)]
   fs.append(fn("width_"+a+"_"+b,[],b,ops,"v",("trap",)))
 # Used literals via unknown user params must survive; duplicate alias
 # replacement on ordinary checked/trap and term refs must remain exact.
 fs.append(fn("unknown_keep",[p("x","u64")],"u64",[const("one","u64",1),const("dup","u64",1),op("int.add.wrap","y","u64",("x","dup")),op("int.mul.wrap","z","u64",("y","dup")),op("int.cast","c","u64",("x",),{"mode":"checked"}),const("unused","u64",99)],"z",("trap",)))
 f={"name":"branch_keep","params":[p("x","u64")],"returns":["u64"],"effects":[],"entry":"entry","blocks":[{"id":"entry","params":[p("x","u64")],"ops":[const("a","u64",1),const("b","u64",1),op("compare.eq","c","bool",("x","b"))],"term":{"op":"branch","cond":"c","then":{"target":"yes","args":["b"]},"else":{"target":"no","args":["a"]}}},{"id":"yes","params":[p("y","u64")],"ops":[],"term":{"op":"ret","values":["y"]}},{"id":"no","params":[p("z","u64")],"ops":[const("a2","u64",1),op("int.add.wrap","v","u64",("z","a2"))],"term":{"op":"ret","values":["v"]}}]}
 fs.append(f)
 fs.append(fn("buffer_read",[p("b","readbuf")],"u8",[const("zero","usize",0),const("dup","usize",0),op("buffer.load","v","u8",("b","dup")),op("buffer.len","n","usize",("b",))],"v",("read","trap")))
 f=fn("buffer_write",[p("b","mutbuf")],"u32",[const("zero","usize",0),const("dup","usize",0),const("byte","u8",7),{"op":"buffer.store","args":["b","dup","byte"],"out":[],"attrs":{}},const("status","u32",0)],"status",("write","trap"))
 fs.append(f)
 return {"schema":"hepta.hia.program.v8","module":"author_fold_controls","functions":fs}
