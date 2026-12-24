"""Deterministic literal author of the experiment's HIA assembly source.

This generator only writes program text. The native selected digest and all
dynamic record serialization run in the actual HIA program and SHA owner.
"""
from pathlib import Path
import argparse,struct,re
HERE=Path(__file__).resolve().parent
Q=1<<32;L=1_000_000*Q
def p32(x):return struct.pack(">I",x)
def idb(x):
    b=x.encode();return p32(len(b))+b
def axis_prefix(x):return p32(1)+idb(x)
AXES=("utility.net","risk.tail","resource.optimization","utility.net")
AXLEN=sum(len(axis_prefix(x))+8 for x in AXES)
POLICY=(b"hepta.ndu.evaluation-policy.v2"+idb("hia.compiler.complete-path.v1")+
    b"".join(axis_prefix(x)+b"\0" for x in AXES)+axis_prefix("utility.net")+b"\0"*8)
PROFILE1=b"hepta.ndu.utility-profile.v1"+idb("hia.compiler.v1")
PROFILE2=axis_prefix("utility.net")+b"\0"+axis_prefix("risk.tail")
PROFILE3=axis_prefix("resource.optimization")
PROFILE4=axis_prefix("hia.compiler")
BOUND=b"hia.ndu.compiler-candidate.v1\0"
CONTRIB=b"hepta.ndu.contribution.v1"
ORG=idb("hia.compiler")
EVAL=b"hepta.ndu.evaluation.v1"
V2=b"hepta.ndu.evaluation.v2"
def literal(name,data):
    lines=[f"fn {name}(dst:mutbuf,offset:u64) -> (u64) effects(write,trap) entry(start)", "block start(*)"]
    j=0
    for i in range(0,len(data),8):
        block=data[i:i+8]
        for k,val in [(0,int.from_bytes(block,"big"))] if len(block)==8 else list(enumerate(block)):
            at=i+k
            lines += [f"  a{j}:u64 = const {at}",f"  o{j}:u64 = int.add.wrap(offset,a{j})",
                      f'  p{j}:usize = int.cast(o{j}) {{"mode":"wrap"}}',
                      f"  v{j}:{'u64' if len(block)==8 else 'u8'} = const {val}",
                      f"  _ = buffer.store{'.u64.be' if len(block)==8 else ''}(dst,p{j},v{j})"]
            j+=1
    lines += [f"  sz:u64 = const {len(data)}","  next:u64 = int.add.wrap(offset,sz)","  ret(next)","end"]
    return "\n".join(lines)
def assert_exact_source():
    src=(HERE.parent/"hia_ndu_q32_receipt_20261224/q32_receipt_frame.hepta").read_text()
    rank=(HERE.parent/"hia_ndu_q32_rank_20261224/q32_rank.hepta").read_text()
    return [src[src.index("fn in_bounds"):src.index("fn event_offset")].strip(),
            src[src.index("fn digest_nonzero"):src.index("fn digest_equal")].strip(),
            rank[rank.index("fn rank_row"):rank.index("fn q32_rank")].strip()]
def unique_ssa(text):
    # The canonical language has function-wide SSA uniqueness. Give each
    # authored block local values a stable scope without altering copied helpers.
    out=[];block=[];index=0
    def flush():
        nonlocal block,index
        if not block:return
        local=set(re.findall(r"([A-Za-z_][A-Za-z0-9_]*):[A-Za-z0-9_]+",block[0]))
        for line in block[1:]:
            if " = " in line:local.update(re.findall(r"([A-Za-z_][A-Za-z0-9_]*):[A-Za-z0-9_]+",line.split(" = ",1)[0]))
        mapping={v:f"b{index}_{v}" for v in local}
        def sub(value):return re.sub(r"\b[A-Za-z_][A-Za-z0-9_]*\b",lambda m:mapping.get(m.group(),m.group()),value)
        for line in block:
            if line.startswith("block "):
                a=line.index("(");line=line[:a]+sub(line[a:])
            elif " = " in line:
                lhs,rhs=line.split(" = ",1)
                a=rhs.find("(")
                if a>=0:
                    b=rhs.index(")",a);rhs=rhs[:a]+sub(rhs[a:b+1])+rhs[b+1:]
                line=sub(lhs)+" = "+rhs
            elif line.lstrip().startswith("branch "):
                m=re.match(r"(\s*branch )([A-Za-z_][A-Za-z0-9_]*)(.*)",line)
                line=m.group(1)+sub(m.group(2))+re.sub(r"\([^)]*\)",lambda v:sub(v.group()),m.group(3))
            else:line=re.sub(r"\([^)]*\)",lambda v:sub(v.group()),line)
            out.append(line)
        block=[];index+=1
    for line in text.splitlines():
        if line.startswith(("fn ","block ","end")):flush()
        if line.startswith("fn "):index=0;out.append(line)
        elif line.startswith("block "):block=[line]
        elif line=="end":out.append(line)
        elif block:block.append(line)
        else:out.append(line)
    flush();return "\n".join(out)
def generate():
    s=["hia-asm.v2 hepta.hia.program.v9 ndu_q32_evaluation_digest",*assert_exact_source()]
    for name,data in (("lit_policy",POLICY),("lit_profile1",PROFILE1),("lit_profile2",PROFILE2),
          ("lit_profile3",PROFILE3),("lit_profile4",PROFILE4),("lit_bound",BOUND),("lit_contrib",CONTRIB),
          ("lit_organ",ORG),("lit_eval",EVAL),("lit_v2",V2),("lit_axis0",axis_prefix(AXES[0])),
          ("lit_axis1",axis_prefix(AXES[1])),("lit_axis2",axis_prefix(AXES[2]))):s.append(literal(name,data))
    s.append('''fn put_u64(dst:mutbuf,at:u64,value:u64) -> (u64) effects(write,trap) entry(start)
block start(*)
  pos:usize = int.cast(at) {"mode":"wrap"}
  _ = buffer.store.u64.be(dst,pos,value)
  eight:u64 = const 8
  next:u64 = int.add.wrap(at,eight)
  ret(next)
end
fn put_u8(dst:mutbuf,at:u64,value:u64) -> (u64) effects(write,trap) entry(start)
block start(*)
  p:usize = int.cast(at) {"mode":"wrap"}
  v:u8 = int.cast(value) {"mode":"wrap"}
  _ = buffer.store(dst,p,v)
  one:u64 = const 1
  next:u64 = int.add.wrap(at,one)
  ret(next)
end
fn put_u32(dst:mutbuf,at:u64,value:u64) -> (u64) effects(write,trap) entry(start)
block start(*)
  b24:u64 = const 24
  b16:u64 = const 16
  b8:u64 = const 8
  v0:u64 = int.shr.checked(value,b24)
  v1:u64 = int.shr.checked(value,b16)
  v2:u64 = int.shr.checked(value,b8)
  p1:u64 = call(dst,at,v0) {"function":"put_u8"}
  p2:u64 = call(dst,p1,v1) {"function":"put_u8"}
  p3:u64 = call(dst,p2,v2) {"function":"put_u8"}
  p4:u64 = call(dst,p3,value) {"function":"put_u8"}
  ret(p4)
end
fn copy_bytes(src:readbuf,dst:mutbuf,source:u64,target:u64,size:u64) -> (u64) effects(read,write,trap) entry(start)
block start(*)
  s:usize = int.cast(source) {"mode":"wrap"}
  d:usize = int.cast(target) {"mode":"wrap"}
  n:usize = int.cast(size) {"mode":"wrap"}
  _ = buffer.copy_range(dst,src,d,s,n)
  next:u64 = int.add.wrap(target,size)
  ret(next)
end
fn write_id(src:readbuf,dst:mutbuf,row:u64,at:u64) -> (u64) effects(read,write,trap) entry(start)
block start(*)
  len:u64 = call(src,row) {"function":"word"}
  eight:u64 = const 8
  pos:u64 = int.add.wrap(row,eight)
  next:u64 = call(dst,at,len) {"function":"put_u32"}
  done:u64 = call(src,dst,pos,next,len) {"function":"copy_bytes"}
  ret(done)
end
fn valid_char(byte:u8) -> (bool) effects() entry(start)
block start(*)''')
    for i,(lo,hi) in enumerate(((48,57),(65,90),(97,122))):
        s.extend([f"  lo{i}:u8 = const {lo}",f"  hi{i}:u8 = const {hi}",f"  ge{i}:bool = compare.ge(byte,lo{i})",f"  le{i}:bool = compare.le(byte,hi{i})",f"  ok{i}:bool = bool.and(ge{i},le{i})"])
    for i,ch in enumerate((46,95,45,58),3):s.extend([f"  c{i}:u8 = const {ch}",f"  ok{i}:bool = compare.eq(byte,c{i})"])
    s.extend(["  a:bool = bool.or(ok0,ok1)","  b:bool = bool.or(ok2,ok3)","  c:bool = bool.or(ok4,ok5)","  d:bool = bool.or(a,b)","  e:bool = bool.or(c,ok6)","  all:bool = bool.or(d,e)","  ret(all)","end"])
    s.append('''fn valid_id(src:readbuf,row:u64) -> (bool) effects(read,trap) entry(start)
block start(*)
  len:u64 = call(src,row) {"function":"word"}
  one:u64 = const 1
  max:u64 = const 128
  lo:bool = compare.lt(len,one)
  hi:bool = compare.gt(len,max)
  bad:bool = bool.or(lo,hi)
  eight:u64 = const 8
  off:u64 = int.add.wrap(row,eight)
  zero:u64 = const 0
  branch bad invalid() loop(src,off,len,zero)
block loop(l_src:readbuf,l_off:u64,l_len:u64,l_idx:u64)
  l_max:u64 = const 128
  l_done:bool = compare.eq(l_idx,l_max)
  branch l_done valid() one_byte(l_src,l_off,l_len,l_idx)
block one_byte(b_src:readbuf,b_off:u64,b_len:u64,b_idx:u64)
  b_pos:u64 = int.add.wrap(b_off,b_idx)
  b_p:usize = int.cast(b_pos) {"mode":"wrap"}
  b_v:u8 = buffer.load(b_src,b_p)
  b_within:bool = compare.lt(b_idx,b_len)
  b_char:bool = call(b_v) {"function":"valid_char"}
  b_zero:u8 = const 0
  b_padding:bool = compare.eq(b_v,b_zero)
  b_ok:bool = select(b_within,b_char,b_padding)
  b_one:u64 = const 1
  b_next:u64 = int.add.wrap(b_idx,b_one)
  branch b_ok loop(b_src,b_off,b_len,b_next) invalid()
block valid()
  yes:bool = const true
  ret(yes)
block invalid()
  no:bool = const false
  ret(no)
end
fn id_less(src:readbuf,left:u64,right:u64) -> (bool) effects(read,trap) entry(start)
block start(*)
  eight:u64 = const 8
  l:u64 = int.add.wrap(left,eight)
  r:u64 = int.add.wrap(right,eight)
  zero:u64 = const 0
  jump loop(src,l,r,zero)
block loop(i_src:readbuf,i_l:u64,i_r:u64,i_idx:u64)
  i_128:u64 = const 128
  i_done:bool = compare.eq(i_idx,i_128)
  branch i_done equal() compare_byte(i_src,i_l,i_r,i_idx)
block compare_byte(c_src:readbuf,c_l:u64,c_r:u64,c_idx:u64)
  c_lp:u64 = int.add.wrap(c_l,c_idx)
  c_rp:u64 = int.add.wrap(c_r,c_idx)
  c_lpos:usize = int.cast(c_lp) {"mode":"wrap"}
  c_rpos:usize = int.cast(c_rp) {"mode":"wrap"}
  c_a:u8 = buffer.load(c_src,c_lpos)
  c_b:u8 = buffer.load(c_src,c_rpos)
  c_eq:bool = compare.eq(c_a,c_b)
  c_lt:bool = compare.lt(c_a,c_b)
  c_one:u64 = const 1
  c_next:u64 = int.add.wrap(c_idx,c_one)
  branch c_eq loop(c_src,c_l,c_r,c_next) result(c_lt)
block result(x_result:bool)
  ret(x_result)
block equal()
  e_no:bool = const false
  ret(e_no)
end
fn valid_row(src:readbuf,row:u64) -> (bool) effects(read,trap) entry(start)
block start(*)
  okid:bool = call(src,row) {"function":"valid_id"}
  p1:u64 = const 136
  p2:u64 = const 144
  p3:u64 = const 152
  p4:u64 = const 160
  p5:u64 = const 168
  p6:u64 = const 176
  o1:u64 = int.add.wrap(row,p1)
  o2:u64 = int.add.wrap(row,p2)
  o3:u64 = int.add.wrap(row,p3)
  o4:u64 = int.add.wrap(row,p4)
  o5:u64 = int.add.wrap(row,p5)
  o6:u64 = int.add.wrap(row,p6)
  verified:u64 = call(src,o1) {"function":"word"}
  ubits:u64 = call(src,o2) {"function":"word"}
  utility:i64 = int.cast(ubits) {"mode":"wrap"}
  risk:u64 = call(src,o3) {"function":"word"}
  cost:u64 = call(src,o4) {"function":"word"}
  unc:u64 = call(src,o5) {"function":"word"}
  okdig:bool = call(src,o6) {"function":"digest_nonzero"}
  one:u64 = const 1
  Q:u64 = const 4294967296
  S:u64 = const 9223372036854775807
  okver:bool = compare.le(verified,one)
  okval:bool = call(utility) {"function":"in_bounds"}
  okrisk:bool = compare.le(risk,Q)
  okcost:bool = compare.le(cost,S)
  okunc:bool = compare.le(unc,Q)
  a:bool = bool.and(okid,okdig)
  b:bool = bool.and(okver,okval)
  c:bool = bool.and(okrisk,okcost)
  d:bool = bool.and(a,b)
  e:bool = bool.and(c,okunc)
  all:bool = bool.and(d,e)
  ret(all)
end
fn write_axes(src:readbuf,dst:mutbuf,row:u64,at:u64) -> (u64) effects(read,write,trap) entry(start)
block start(*)''')
    last="at"
    for i,(off,which) in enumerate(((144,0),(152,1),(160,2),(168,0))):
        s.extend([f"  c{i}:u64 = const {off}",f"  o{i}:u64 = int.add.wrap(row,c{i})",f'  v{i}:u64 = call(src,o{i}) {{"function":"word"}}',
                  f'  a{i}:u64 = call(dst,{last}) {{"function":"lit_axis{which}"}}',
                  f'  b{i}:u64 = call(dst,a{i},v{i}) {{"function":"put_u64"}}'])
        last=f"b{i}"
    s.extend([f"  ret({last})","end"])
    s.append('''fn candidate_record(src:readbuf,dst:mutbuf,row:u64,at:u64) -> (u64) effects(read,write,trap) entry(start)
block start(*)
  a:u64 = call(src,dst,row,at) {"function":"write_id"}
  b:u64 = call(src,dst,row,a) {"function":"write_axes"}
  c176:u64 = const 176
  p:u64 = int.add.wrap(row,c176)
  c32:u64 = const 32
  c:u64 = call(src,dst,p,b,c32) {"function":"copy_bytes"}
  zero:u64 = const 0
  d:u64 = call(dst,c,zero) {"function":"put_u8"}
  ret(d)
end
fn reason_count(mask:u64) -> (u64) effects() entry(start)
block start(*)
  zero:u64 = const 0
  one:u64 = const 1
  two:u64 = const 2
  four:u64 = const 4
  a:u64 = bit.and(mask,one)
  b:u64 = bit.and(mask,two)
  c:u64 = bit.and(mask,four)
  bb:bool = compare.ne(b,zero)
  cb:bool = compare.ne(c,zero)
  bi:u64 = select(bb,one,zero)
  ci:u64 = select(cb,one,zero)
  ab:u64 = int.add.wrap(a,bi)
  all:u64 = int.add.wrap(ab,ci)
  ret(all)
end
fn reject_record(src:readbuf,dst:mutbuf,row:u64,at:u64,mask:u64) -> (u64) effects(read,write,trap) entry(start)
block start(*)
  a:u64 = call(src,dst,row,at) {"function":"write_id"}
  count:u64 = call(mask) {"function":"reason_count"}
  b:u64 = call(dst,a,count) {"function":"put_u32"}
  zero:u64 = const 0
  one:u64 = const 1
  bits:u64 = bit.and(mask,one)
  has:bool = compare.ne(bits,zero)
  branch has hard(src,dst,mask,b) risk(src,dst,mask,b)
block hard(h_src:readbuf,h_dst:mutbuf,h_mask:u64,h_off:u64)
  h_tag:u64 = const 0
  h_next:u64 = call(h_dst,h_off,h_tag) {"function":"put_u8"}
  jump risk(h_src,h_dst,h_mask,h_next)
block risk(r_src:readbuf,r_dst:mutbuf,r_mask:u64,r_off:u64)
  r_two:u64 = const 2
  r_zero:u64 = const 0
  r_bit:u64 = bit.and(r_mask,r_two)
  r_has:bool = compare.ne(r_bit,r_zero)
  branch r_has risk_write(r_src,r_dst,r_mask,r_off) resource(r_src,r_dst,r_mask,r_off)
block risk_write(w_src:readbuf,w_dst:mutbuf,w_mask:u64,w_off:u64)
  w_tag:u64 = const 1
  w_next:u64 = call(w_dst,w_off,w_tag) {"function":"put_u8"}
  jump resource(w_src,w_dst,w_mask,w_next)
block resource(c_src:readbuf,c_dst:mutbuf,c_mask:u64,c_off:u64)
  c_four:u64 = const 4
  c_zero:u64 = const 0
  c_bit:u64 = bit.and(c_mask,c_four)
  c_has:bool = compare.ne(c_bit,c_zero)
  branch c_has resource_write(c_src,c_dst,c_off) done(c_src,c_dst,c_off)
block resource_write(f_src:readbuf,f_dst:mutbuf,f_off:u64)
  f_tag:u64 = const 2
  f_next:u64 = call(f_dst,f_off,f_tag) {"function":"put_u8"}
  jump done(f_src,f_dst,f_next)
block done(d_src:readbuf,d_dst:mutbuf,d_off:u64)
  ret(d_off)
end''')
    # Static literal frame emitter: mutbuf-only explicit owner.
    s.append(f'''fn policy_frame(dst:mutbuf) -> (u32) effects(write,trap) entry(start)
block start(*)
  size:usize = buffer.len(dst)
  expected:usize = const {len(POLICY)}
  good:bool = compare.eq(size,expected)
  branch good write(dst) bad(dst)
block write(w_dst:mutbuf)
  z:u64 = const 0
  n:u64 = call(w_dst,z) {{"function":"lit_policy"}}
  ok:u32 = const 0
  ret(ok)
block bad(b_dst:mutbuf)
  code:u32 = const 1
  ret(code)
end''')
    prof_len=len(PROFILE1)+64+len(PROFILE2)+8+len(PROFILE3)+8+len(PROFILE4)
    s.append(f'''fn profile_frame(src:readbuf,dst:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  ilen:usize = buffer.len(src)
  olen:usize = buffer.len(dst)
  il:usize = const 80
  ol:usize = const {prof_len}
  a:bool = compare.eq(ilen,il)
  b:bool = compare.eq(olen,ol)
  ok:bool = bool.and(a,b)
  branch ok check(src,dst) bad(src,dst)
block check(c_src:readbuf,c_dst:mutbuf)
  zero:u64 = const 0
  x32:u64 = const 32
  x64:u64 = const 64
  x72:u64 = const 72
  p:bool = call(c_src,zero) {{"function":"digest_nonzero"}}
  u:bool = call(c_src,x32) {{"function":"digest_nonzero"}}
  cap:u64 = call(c_src,x64) {{"function":"word"}}
  budget:u64 = call(c_src,x72) {{"function":"word"}}
  Q:u64 = const 4294967296
  S:u64 = const 9223372036854775807
  capok:bool = compare.le(cap,Q)
  budok:bool = compare.le(budget,S)
  x:bool = bool.and(p,u)
  y:bool = bool.and(capok,budok)
  good:bool = bool.and(x,y)
  branch good write(c_src,c_dst,cap,budget) bad(c_src,c_dst)
block write(w_src:readbuf,w_dst:mutbuf,w_cap:u64,w_budget:u64)
  z:u64 = const 0
  w64:u64 = const 64
  p1:u64 = call(w_dst,z) {{"function":"lit_profile1"}}
  p2:u64 = call(w_src,w_dst,z,p1,w64) {{"function":"copy_bytes"}}
  p3:u64 = call(w_dst,p2) {{"function":"lit_profile2"}}
  p4:u64 = call(w_dst,p3,w_cap) {{"function":"put_u64"}}
  p5:u64 = call(w_dst,p4) {{"function":"lit_profile3"}}
  p6:u64 = call(w_dst,p5,w_budget) {{"function":"put_u64"}}
  p7:u64 = call(w_dst,p6) {{"function":"lit_profile4"}}
  ok:u32 = const 0
  ret(ok)
block bad(b_src:readbuf,b_dst:mutbuf)
  code:u32 = const 1
  ret(code)
end
fn bound_frame(src:readbuf,dst:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  il:usize = buffer.len(src)
  ol:usize = buffer.len(dst)
  in_size:usize = const 160
  out_size:usize = const {len(BOUND)+160}
  a:bool = compare.eq(il,in_size)
  b:bool = compare.eq(ol,out_size)
  ok:bool = bool.and(a,b)
  zero:u64 = const 0
  branch ok check(src,dst,zero) bad(src,dst)
block check(c_src:readbuf,c_dst:mutbuf,c_idx:u64)
  m:u64 = const 160
  done:bool = compare.eq(c_idx,m)
  branch done write(c_src,c_dst) one(c_src,c_dst,c_idx)
block one(o_src:readbuf,o_dst:mutbuf,o_idx:u64)
  ok:bool = call(o_src,o_idx) {{"function":"digest_nonzero"}}
  size:u64 = const 32
  next:u64 = int.add.wrap(o_idx,size)
  branch ok check(o_src,o_dst,next) bad(o_src,o_dst)
block write(w_src:readbuf,w_dst:mutbuf)
  zero:u64 = const 0
  n:u64 = const 160
  p:u64 = call(w_dst,zero) {{"function":"lit_bound"}}
  x:u64 = call(w_src,w_dst,zero,p,n) {{"function":"copy_bytes"}}
  ok:u32 = const 0
  ret(ok)
block bad(b_src:readbuf,b_dst:mutbuf)
  code:u32 = const 1
  ret(code)
end
fn contribution_frame(src:readbuf,dst:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  il:usize = buffer.len(src)
  n:usize = const 248
  ok:bool = compare.eq(il,n)
  branch ok check(src,dst) bad(src,dst)
block check(c_src:readbuf,c_dst:mutbuf)
  zero:u64 = const 0
  row:u64 = const 40
  p32:u64 = const 32
  gen:u64 = call(c_src,p32) {{"function":"word"}}
  goodgen:bool = compare.ne(gen,zero)
  goodobj:bool = call(c_src,zero) {{"function":"digest_nonzero"}}
  goodrow:bool = call(c_src,row) {{"function":"valid_row"}}
  a:bool = bool.and(goodgen,goodobj)
  b:bool = bool.and(a,goodrow)
  idlen:u64 = call(c_src,row) {{"function":"word"}}
  constlen:u64 = const {len(CONTRIB)+4+len(ORG)+32+8+1+AXLEN+32}
  outsize:u64 = int.add.wrap(constlen,idlen)
  outlen:usize = buffer.len(c_dst)
  expected:usize = int.cast(outsize) {{"mode":"wrap"}}
  sizeok:bool = compare.eq(outlen,expected)
  ok:bool = bool.and(b,sizeok)
  branch ok write(c_src,c_dst,gen) bad(c_src,c_dst)
block write(w_src:readbuf,w_dst:mutbuf,w_gen:u64)
  zero:u64 = const 0
  row:u64 = const 40
  p32:u64 = const 32
  p176:u64 = const 176
  support:u64 = int.add.wrap(row,p176)
  verifiedpos:u64 = const 176
  ver:u64 = call(w_src,verifiedpos) {{"function":"word"}}
  one:u64 = const 1
  posture:u64 = int.sub.wrap(one,ver)
  a:u64 = call(w_dst,zero) {{"function":"lit_contrib"}}
  b:u64 = call(w_src,w_dst,row,a) {{"function":"write_id"}}
  c:u64 = call(w_dst,b) {{"function":"lit_organ"}}
  d:u64 = call(w_src,w_dst,zero,c,p32) {{"function":"copy_bytes"}}
  e:u64 = call(w_dst,d,w_gen) {{"function":"put_u64"}}
  f:u64 = call(w_dst,e,posture) {{"function":"put_u8"}}
  g:u64 = call(w_src,w_dst,row,f) {{"function":"write_axes"}}
  h:u64 = call(w_src,w_dst,support,g,p32) {{"function":"copy_bytes"}}
  ok:u32 = const 0
  ret(ok)
block bad(b_src:readbuf,b_dst:mutbuf)
  code:u32 = const 1
  ret(code)
end
fn evaluation_v2_frame(src:readbuf,dst:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  il:usize = buffer.len(src)
  ol:usize = buffer.len(dst)
  a72:usize = const 72
  outlen:usize = const {len(V2)+65}
  a:bool = compare.eq(il,a72)
  b:bool = compare.eq(ol,outlen)
  ok:bool = bool.and(a,b)
  branch ok check(src,dst) bad(src,dst)
block check(c_src:readbuf,c_dst:mutbuf)
  zero:u64 = const 0
  p32:u64 = const 32
  p64:u64 = const 64
  d:u64 = call(c_src,p64) {{"function":"word"}}
  two:u64 = const 2
  a:bool = compare.le(d,two)
  b:bool = call(c_src,zero) {{"function":"digest_nonzero"}}
  c:bool = call(c_src,p32) {{"function":"digest_nonzero"}}
  x:bool = bool.and(a,b)
  ok:bool = bool.and(x,c)
  branch ok write(c_src,c_dst,d) bad(c_src,c_dst)
block write(w_src:readbuf,w_dst:mutbuf,w_d:u64)
  zero:u64 = const 0
  n:u64 = const 64
  a:u64 = call(w_dst,zero) {{"function":"lit_v2"}}
  b:u64 = call(w_src,w_dst,zero,a,n) {{"function":"copy_bytes"}}
  c:u64 = call(w_dst,b,w_d) {{"function":"put_u8"}}
  ok:u32 = const 0
  ret(ok)
block bad(b_src:readbuf,b_dst:mutbuf)
  code:u32 = const 1
  ret(code)
end''')
    s.append(final_frame())
    return "\n".join(s[:4]+[unique_ssa("\n".join(s[4:]))])+"\n"
def final_frame():
    return (HERE/"evaluation_frame.hia.inc").read_text().strip().replace("@EVAL_FIXED@",str(len(EVAL)+32+32+1+8+1+4*3+1)).replace("@CAND_FIXED@",str(4+AXLEN+32+1))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args()
    path=HERE/"q32_evaluation_digest.hepta";data=generate().encode()
    if a.check:
        if path.read_bytes()!=data:raise SystemExit("checked HIA author drift")
    else:path.write_bytes(data)
if __name__=="__main__":main()
