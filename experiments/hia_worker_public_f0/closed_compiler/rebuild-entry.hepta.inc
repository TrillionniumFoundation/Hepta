hia-asm.v1 hepta.hia.program.v9 closed_rebuild_frames
fn f0(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(src:readbuf,dst:mutbuf,tmp:mutbuf)
  len:usize = buffer.len(src)
  packer_len:usize = const() {"value":21096}
  group_len:usize = const() {"value":1703692}
  small:bool = compare.eq(len,packer_len)
  large:bool = compare.eq(len,group_len)
  known:bool = bool.or(small,large)
  branch known bounds(src,dst,tmp,small) reject()
block bounds(source:readbuf,output:mutbuf,scratch:mutbuf,is_packer:bool)
  available:usize = buffer.len(output)
  one:usize = const() {"value":20533}
  many:usize = const() {"value":1702004}
  need:usize = select(is_packer,one,many)
  fits:bool = compare.ge(available,need)
  workspace:usize = buffer.len(scratch)
  minimum:usize = const() {"value":1088}
  enough:bool = compare.ge(workspace,minimum)
  ok:bool = bool.and(fits,enough)
  branch ok verify(source,output,scratch,is_packer) full()
block reject()
  bad:u32 = const() {"value":4294967295}
  ret(bad)
block full()
  insufficient:u32 = const() {"value":4294967294}
  ret(insufficient)
block verify(raw:readbuf,digest:mutbuf,state:mutbuf,single:bool)
  size:u32 = call(raw,digest,state) {"function":"f1"}
  expected:u32 = const() {"value":32}
  hashed:bool = compare.eq(size,expected)
  branch hashed choose(raw,digest,single) reject()
block choose(input:readbuf,words:mutbuf,first:bool)
  branch first identify_packer(input,words) identify_group(input,words)
block identify_packer(p:readbuf,ph:mutbuf)
  a0:u64 = const() {"value":8032902743559013377}
  a1:u64 = const() {"value":2415079999000740772}
  a2:u64 = const() {"value":16502819587328315406}
  a3:u64 = const() {"value":12670164815418202325}
  ap:u64 = call(ph,a0,a1,a2,a3) {"function":"f6"}
  yes:u64 = const() {"value":1}
  allowed:bool = compare.eq(ap,yes)
  branch allowed packer(p,ph) reject()
block packer(obj:readbuf,frame:mutbuf)
  at0:usize = const() {"value":0}
  at8:usize = const() {"value":8}
  at16:usize = const() {"value":16}
  at64:usize = const() {"value":64}
  magic:u64 = const() {"value":3544386053794253128}
  extent:u64 = const() {"value":20517}
  count:usize = const() {"value":20517}
  _ = buffer.store.u64.le(frame,at0,magic)
  _ = buffer.store.u64.le(frame,at8,extent)
  _ = buffer.copy_range(frame,obj,at16,at64,count)
  packed:u32 = const() {"value":20533}
  ret(packed)
block identify_group(g:readbuf,gh:mutbuf)
  b0:u64 = const() {"value":255273811571089581}
  b1:u64 = const() {"value":16057172252700713947}
  b2:u64 = const() {"value":2672098136991557551}
  b3:u64 = const() {"value":7618030148260881749}
  bp:u64 = call(gh,b0,b1,b2,b3) {"function":"f6"}
  right:u64 = const() {"value":1}
  accepted:bool = compare.eq(bp,right)
  branch accepted group(g,gh) reject()
block group(objects:readbuf,bundle:mutbuf)
  h0:usize = const() {"value":0}
  h1:usize = const() {"value":8}
  h2:usize = const() {"value":16}
  h3:usize = const() {"value":24}
  h4:usize = const() {"value":32}
  h5:usize = const() {"value":40}
  header:u64 = const() {"value":3616478750935435592}
  guard:u64 = const() {"value":332012}
  policy:u64 = const() {"value":516444}
  frontend:u64 = const() {"value":225392}
  backend:u64 = const() {"value":628108}
  profile:u64 = const() {"value":1}
  _ = buffer.store.u64.le(bundle,h0,header)
  _ = buffer.store.u64.le(bundle,h1,guard)
  _ = buffer.store.u64.le(bundle,h2,policy)
  _ = buffer.store.u64.le(bundle,h3,frontend)
  _ = buffer.store.u64.le(bundle,h4,backend)
  _ = buffer.store.u64.le(bundle,h5,profile)
  out0:usize = const() {"value":48}
  out1:usize = const() {"value":332060}
  out2:usize = const() {"value":848504}
  out3:usize = const() {"value":1073896}
  in1:usize = const() {"value":332076}
  in2:usize = const() {"value":849100}
  in3:usize = const() {"value":1075068}
  n0:usize = int.cast(guard) {"mode":"wrap"}
  n1:usize = int.cast(policy) {"mode":"wrap"}
  n2:usize = int.cast(frontend) {"mode":"wrap"}
  n3:usize = int.cast(backend) {"mode":"wrap"}
  _ = buffer.copy_range(bundle,objects,out0,h0,n0)
  _ = buffer.copy_range(bundle,objects,out1,in1,n1)
  _ = buffer.copy_range(bundle,objects,out2,in2,n2)
  _ = buffer.copy_range(bundle,objects,out3,in3,n3)
  total:u32 = const() {"value":1702004}
  ret(total)
end
