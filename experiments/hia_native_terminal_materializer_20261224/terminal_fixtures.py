"""Diverse verified Core CFG subjects plus independent malformed frame controls."""
import struct
from terminal_frame import BLOCK,EDGE,MAX_BLOCKS,MAX_EDGES,put,U,sha
HEADER="hia-asm.v1 hepta.hia.program.v9 terminal_fixture\n"
def two_returns(same=True):
    return HEADER+'''fn f0(v0:bool,v1:u64,v2:u64) -> (u64) effects() entry(b0)
block b0(v0:bool,v1:u64,v2:u64)
  branch v0 b1(v1,v2) b2(v1,v2)
block b1(a:u64,b:u64)
  ret(a)
block b2(c:u64,d:u64)
  ret('''+("c" if same else "d")+''')
end
'''
def constant_types():
    return HEADER+'''fn f0(v0:bool,v1:u64,v2:u32) -> (u64) effects() entry(b0)
block b0(v0:bool,v1:u64,v2:u32)
  branch v0 b1(v1) b2(v2)
block b1(a:u64)
  c:u64 = const() {"value":18446744073709551615}
  ret(c)
block b2(b:u32)
  d:u64 = const() {"value":18446744073709551615}
  ret(d)
end
'''
def constant_pairs():
    return HEADER+'''fn f0(v0:bool,v1:u64) -> (u64) effects() entry(b0)
block b0(v0:bool,v1:u64)
  branch v0 b1(v1) b2(v1)
block b1(a:u64)
  c:u64 = const() {"value":18446744073709551615}
  ret(c)
block b2(b:u64)
  d:u64 = const() {"value":18446744073709551615}
  ret(d)
end
fn f1(p0:bool,p1:u64) -> (u64) effects() entry(b0)
block b0(p0:bool,p1:u64)
  branch p0 b1(p1) b2(p1)
block b1(p2:u64)
  p3:u64 = const() {"value":18446744073709551615}
  ret(p3)
block b2(p4:u64)
  p5:u64 = const() {"value":18446744073709551615}
  ret(p5)
end
fn f2(z:u64) -> (u64) effects() entry(b0)
block b0(z:u64)
  same:u64 = const() {"value":18446744073709551615}
  ret(same)
end
'''
def effects_and_traps():
    return HEADER+'''fn f0(v0:bool,v1:mutbuf,v2:usize) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:bool,v1:mutbuf,v2:usize)
  branch v0 b1(v1,v2) b2(v1,v2)
block b1(a:mutbuf,b:usize)
  q:u8 = const() {"value":42}
  _ = buffer.store(a,b,q)
  c:u64 = const() {"value":7}
  ret(c)
block b2(d:mutbuf,e:usize)
  r:u8 = const() {"value":42}
  _ = buffer.store(d,e,r)
  f:u64 = const() {"value":7}
  ret(f)
end
fn f1(which:bool,x:u64) -> (u64) effects(trap) entry(b0)
block b0(which:bool,x:u64)
  branch which b1(x) b2(x)
block b1(a1:u64)
  zero:u64 = const() {"value":0}
  v1x:u64 = int.div.checked(a1,zero)
  ret(v1x)
block b2(a2:u64)
  trap user
end
'''
def mixed_return_kinds():
    return HEADER+'''fn f0(v0:bool,v1:u64) -> (u64) effects() entry(b0)
block b0(v0:bool,v1:u64)
  branch v0 b1(v1) b2(v1)
block b1(a:u64)
  ret(a)
block b2(b:u64)
  x:u64 = const() {"value":0}
  ret(x)
end
'''
def max_graph():
    # 64 blocks, 126 edges; canonical distinct SSA names, repeated targets
    # in distinct branch arms remain independent exact edge records.
    lines=[HEADER.rstrip("\n"),"fn f0(p0:bool,q0:u64) -> (u64) effects() entry(b0)"]
    for i in range(63):
        lines.append(f"block b{i}(p{i}:bool,q{i}:u64)")
        lines.append(f"  branch p{i} b{i+1}(p{i},q{i}) b{i+1}(p{i},q{i})")
    lines+=["block b63(p63:bool,q63:u64)","  ret(q63)","end"]
    return "\n".join(lines)+"\n"
def many_terminals():
    # 64 blocks: 31 branches, one forwarding jump, 32 pure terminals.
    lines=[HEADER.rstrip("\n"),"fn f0(p0:bool,q0:u64) -> (u64) effects() entry(b0)"]
    for i in range(31):
        lines.append(f"block b{i}(p{i}:bool,q{i}:u64)")
        if i<30:lines.append(f"  branch p{i} b{31+i}(q{i}) b{i+1}(p{i},q{i})")
        else:lines.append(f"  branch p{i} b61(q{i}) b63(q{i})")
    for i in range(31,63):
        lines.append(f"block b{i}(q{i}:u64)")
        if i%3==0:lines.append(f"  ret(q{i})")
        else:
            lines.append(f'  c{i}:u64 = const() {{"value":{i%3}}}')
            lines.append(f"  ret(c{i})")
    lines+=["block b63(q63:u64)","  jump b62(q63)","end"]
    return "\n".join(lines)+"\n"
def subjects():
    return [("same-param",two_returns()),("different-param",two_returns(False)),("different-types",constant_types()),
            ("const-max-cross-function-entry",constant_pairs()),("effects-traps",effects_and_traps()),("param-vs-const",mixed_return_kinds()),
            ("max-graph",max_graph()),("many-terminals",many_terminals())]
def mutated(raw):
    n,e=U(raw,16),U(raw,24);bo=32;eo=32+n*BLOCK
    def change(name,at,v):
        x=bytearray(raw);put(x,at,v);return name,bytes(x)
    out=[("short-header",raw[:24]),("truncated-frame",raw[:-1]),("trailing-byte",raw+b"x"),
         change("bad-magic",0,0),change("bad-version",8,2),change("zero-blocks",16,0),change("too-many-blocks",16,65),change("too-many-edges",24,129),
         change("bad-function-id",bo,128),change("bad-label",bo+8,256),change("bad-entry",bo+16,2),change("bad-param-count",bo+24,17),
         change("duplicate-block-label",bo+BLOCK+8,U(raw,bo+8)),
         change("no-entry",bo+16,0),change("extra-entry",bo+BLOCK+16,1),
         change("duplicate-param-id",bo+56,U(raw,bo+48)),change("bad-op-count",bo+176,8193),
         change("bad-term",bo+232,5),change("bad-ret-count",bo+240,2),change("bad-effects",bo+264,16),
         change("bad-edge-source",eo,n),change("bad-edge-target",eo+8,n),change("bad-edge-arm",eo+16,4),change("bad-edge-argc",eo+24,17),
         change("edge-target-entry",eo+8,0),change("duplicate-arm",eo+EDGE+16,U(raw,eo+16)),change("bad-edge-pad",eo+48+15*8,1)]
    x=bytearray(raw);x[bo+32]=255;out.append(("bad-param-type",bytes(x)))
    x=bytearray(raw);x[bo+32+15]=1;out.append(("bad-param-padding",bytes(x)))
    x=bytearray(raw);x[eo+32]=255;out.append(("bad-edge-type",bytes(x)))
    x=bytearray(raw);x[eo+32+15]=1;out.append(("bad-edge-type-padding",bytes(x)))
    return out
