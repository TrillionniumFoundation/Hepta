"""Neutral fixed typed AST expression transfer; no opcode or cast decisions."""
import ast,struct
MAGIC=int.from_bytes(b'HIAEXP01','little');INPUT=392;OUTPUT=184
BIN_AST=(ast.Add,ast.Sub,ast.Mult,ast.BitAnd,ast.BitOr,ast.BitXor,ast.LShift,ast.RShift)
CMP_AST=(ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE)
TYPE_NAMES=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')
TYPES={t:i+1 for i,t in enumerate(TYPE_NAMES)}
OP_NAMES=('int.add.wrap','int.sub.wrap','int.mul.wrap','bit.and','bit.or','bit.xor','int.shl.checked','int.shr.checked','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','buffer.len','buffer.load','buffer.store','buffer.load.u64.le','buffer.store.u64.le','buffer.fill_range','select','call')
def frame(node,args,signatures):
    name=b'';sig=None;flags=0
    if isinstance(node,ast.BinOp):kind=1;selector=BIN_AST.index(type(node.op))+1 if type(node.op) in BIN_AST else 0
    elif isinstance(node,ast.Compare):kind=2;selector=CMP_AST.index(type(node.ops[0]))+1 if len(node.ops)==1 and type(node.ops[0]) in CMP_AST else 0;flags=len(node.ops)
    elif isinstance(node,ast.Call):
        kind=3;selector=0;flags=len(node.keywords)
        if isinstance(node.func,ast.Name):name=node.func.id.encode('ascii');sig=signatures.get(node.func.id)
    else:raise ValueError('expression frame kind outside scope')
    if len(name)>64 or len(args)>16 or (sig is not None and len(sig[0])>16):raise ValueError('expression frame bounds')
    actual=[TYPES[t] for _,t in args];formal=[] if sig is None else [TYPES[t] for t in sig[0]]
    return struct.pack('<9Q64s32Q',MAGIC,kind,selector,len(actual),int(sig is not None),len(formal),0 if sig is None else TYPES[sig[1]],len(name),flags,name,*actual,*([0]*(16-len(actual))),*formal,*([0]*(16-len(formal))))
def decode(raw):
    if len(raw)!=OUTPUT:raise ValueError('expression receipt extent')
    m,op,body,post,n,*rest=struct.unpack('<23Q',raw)
    if m!=MAGIC or not 1<=op<=len(OP_NAMES) or body>16 or post>16 or n>16 or rest[16:]!=[0,0] or any(t>16 for t in rest[:n]) or any(rest[n:16]):raise ValueError('expression receipt geometry')
    names=lambda t:TYPE_NAMES[t-1] if t else None
    return OP_NAMES[op-1],names(body),names(post),tuple(names(t) for t in rest[:n])
