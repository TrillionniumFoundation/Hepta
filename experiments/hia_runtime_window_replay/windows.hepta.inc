hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn windows(input:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(input:readbuf,output:mutbuf,work:mutbuf)
  sz:usize = buffer.len(input)
  lo:usize = const() {"value":16}
  hi:usize = const() {"value":37136}
  enough:bool = compare.ge(sz,lo)
  fits:bool = compare.le(sz,hi)
  sizeok:bool = bool.and(enough,fits)
  branch sizeok header(input,output,sz) bad()
block header(src:readbuf,dest:mutbuf,total:usize)
  zero:usize = const() {"value":0}
  eight:usize = const() {"value":8}
  sixteen:usize = const() {"value":16}
  raw:u64 = buffer.load.u64.le(src,zero)
  mode:u64 = buffer.load.u64.le(src,eight)
  maxraw:u64 = const() {"value":8388608}
  one:u64 = const() {"value":1}
  start:u64 = const() {"value":0}
  small:bool = compare.le(raw,maxraw)
  known:bool = compare.le(mode,one)
  legal:bool = bool.and(small,known)
  pr0xdelta:usize = const() {"value":0}
  pr0xat:usize = int.add.wrap(zero,pr0xdelta)
  pr0xword:u64 = const() {"value":55874195896748119}
  _ = buffer.store.u64.le(dest,pr0xat,pr0xword)
  pr1xdelta:usize = const() {"value":7}
  pr1xat:usize = int.add.wrap(zero,pr1xdelta)
  pr1xk:usize = const() {"value":4}
  _ = buffer.copy_range(dest,src,pr1xat,zero,pr1xk)
  prwidth:usize = const() {"value":11}
  prnext:usize = int.add.wrap(zero,prwidth)
  branch legal loop(src,dest,sixteen,total,prnext,mode,start,raw) bad()
block loop(msg:readbuf,buf:mutbuf,index:usize,limit:usize,cursor:usize,part:u64,prev:u64,wire:u64)
  done:bool = compare.eq(index,limit)
  branch done finish(msg,buf,cursor,part) span(msg,buf,index,limit,cursor,part,prev,wire)
block span(s:readbuf,o:mutbuf,i:usize,n:usize,p:usize,m:u64,prior:u64,consumed:u64)
  remaining:usize = int.sub.wrap(n,i)
  stride:usize = const() {"value":16}
  complete:bool = compare.ge(remaining,stride)
  branch complete check(s,o,i,n,p,m,prior,consumed) bad()
block check(data:readbuf,code:mutbuf,j:usize,end:usize,point:usize,flag:u64,last:u64,sent:u64)
  lenpos:usize = const() {"value":8}
  where:usize = int.add.wrap(j,lenpos)
  base:u64 = buffer.load.u64.le(data,j)
  count:u64 = buffer.load.u64.le(data,where)
  low:u64 = const() {"value":1}
  high:u64 = const() {"value":9500000}
  capacity:u64 = const() {"value":8388608}
  ordered:bool = compare.ge(base,last)
  positive:bool = compare.ge(count,low)
  dstok:bool = compare.le(base,high)
  countok:bool = compare.le(count,capacity)
  nextbase:u64 = int.add.wrap(base,count)
  nextwire:u64 = int.add.wrap(sent,count)
  within:bool = compare.le(nextbase,high)
  inlimit:bool = compare.le(nextwire,capacity)
  a:bool = bool.and(ordered,positive)
  b:bool = bool.and(dstok,countok)
  c:bool = bool.and(within,inlimit)
  d:bool = bool.and(a,b)
  ok:bool = bool.and(c,d)
  branch ok emit(data,code,j,end,point,flag,nextbase,nextwire,where) bad()
block emit(fields:readbuf,adapter:mutbuf,at:usize,bound:usize,pos:usize,choice:u64,stop:u64,bytes:u64,length:usize)
  st0xdelta:usize = const() {"value":0}
  st0xat:usize = int.add.wrap(pos,st0xdelta)
  st0xword:u64 = const() {"value":219358085744972}
  _ = buffer.store.u64.le(adapter,st0xat,st0xword)
  st1xdelta:usize = const() {"value":6}
  st1xat:usize = int.add.wrap(pos,st1xdelta)
  st1xk:usize = const() {"value":4}
  _ = buffer.copy_range(adapter,fields,st1xat,at,st1xk)
  st2xdelta:usize = const() {"value":10}
  st2xat:usize = int.add.wrap(pos,st2xdelta)
  st2xword:u64 = const() {"value":185}
  _ = buffer.store.u64.le(adapter,st2xat,st2xword)
  st3xdelta:usize = const() {"value":11}
  st3xat:usize = int.add.wrap(pos,st3xdelta)
  st3xk:usize = const() {"value":4}
  _ = buffer.copy_range(adapter,fields,st3xat,length,st3xk)
  st4xdelta:usize = const() {"value":15}
  st4xat:usize = int.add.wrap(pos,st4xdelta)
  st4xword:u64 = const() {"value":42227}
  _ = buffer.store.u64.le(adapter,st4xat,st4xword)
  stwidth:usize = const() {"value":17}
  stnext:usize = int.add.wrap(pos,stwidth)
  advance:usize = const() {"value":16}
  following:usize = int.add.wrap(at,advance)
  jump loop(fields,adapter,following,bound,stnext,choice,stop,bytes)
block finish(fin:readbuf,fout:mutbuf,from:usize,which:u64)
  initial:u64 = const() {"value":0}
  selected:bool = compare.eq(which,initial)
  branch selected first(fin,fout,from) second(fin,fout,from)
block first(firstmsg:readbuf,firstbuf:mutbuf,firstptr:usize)
  firstzero:usize = const() {"value":0}
  first0xdelta:usize = const() {"value":0}
  first0xat:usize = int.add.wrap(firstptr,first0xdelta)
  first0xword:u64 = const() {"value":48735}
  _ = buffer.store.u64.le(firstbuf,first0xat,first0xword)
  first1xdelta:usize = const() {"value":2}
  first1xat:usize = int.add.wrap(firstptr,first1xdelta)
  first1xk:usize = const() {"value":4}
  _ = buffer.copy_range(firstbuf,firstmsg,first1xat,firstzero,first1xk)
  first2xdelta:usize = const() {"value":6}
  first2xat:usize = int.add.wrap(firstptr,first2xdelta)
  first2xword:u64 = const() {"value":6969673366607306937}
  _ = buffer.store.u64.le(firstbuf,first2xat,first2xword)
  first3xdelta:usize = const() {"value":14}
  first3xat:usize = int.add.wrap(firstptr,first3xdelta)
  first3xword:u64 = const() {"value":9459899258770591989}
  _ = buffer.store.u64.le(firstbuf,first3xat,first3xword)
  first4xdelta:usize = const() {"value":22}
  first4xat:usize = int.add.wrap(firstptr,first4xdelta)
  first4xword:u64 = const() {"value":5188146771316443372}
  _ = buffer.store.u64.le(firstbuf,first4xat,first4xword)
  first5xdelta:usize = const() {"value":30}
  first5xat:usize = int.add.wrap(firstptr,first5xdelta)
  first5xword:u64 = const() {"value":14303793465942131843}
  _ = buffer.store.u64.le(firstbuf,first5xat,first5xword)
  first6xdelta:usize = const() {"value":38}
  first6xat:usize = int.add.wrap(firstptr,first6xdelta)
  first6xword:u64 = const() {"value":2361998675816742912}
  _ = buffer.store.u64.le(firstbuf,first6xat,first6xword)
  first7xdelta:usize = const() {"value":46}
  first7xat:usize = int.add.wrap(firstptr,first7xdelta)
  first7xword:u64 = const() {"value":22518001240637729}
  _ = buffer.store.u64.le(firstbuf,first7xat,first7xword)
  first8xdelta:usize = const() {"value":54}
  first8xat:usize = int.add.wrap(firstptr,first8xdelta)
  first8xword:u64 = const() {"value":22835914714359027}
  _ = buffer.store.u64.le(firstbuf,first8xat,first8xword)
  first9xdelta:usize = const() {"value":62}
  first9xat:usize = int.add.wrap(firstptr,first9xdelta)
  first9xword:u64 = const() {"value":195}
  _ = buffer.store.u64.le(firstbuf,first9xat,first9xword)
  firstwidth:usize = const() {"value":63}
  firstnext:usize = int.add.wrap(firstptr,firstwidth)
  firstsize:u32 = int.cast(firstnext) {"mode":"wrap"}
  ret(firstsize)
block second(secondmsg:readbuf,secondbuf:mutbuf,secondptr:usize)
  secondzero:usize = const() {"value":0}
  second0xdelta:usize = const() {"value":0}
  second0xat:usize = int.add.wrap(secondptr,second0xdelta)
  second0xword:u64 = const() {"value":48735}
  _ = buffer.store.u64.le(secondbuf,second0xat,second0xword)
  second1xdelta:usize = const() {"value":2}
  second1xat:usize = int.add.wrap(secondptr,second1xdelta)
  second1xk:usize = const() {"value":4}
  _ = buffer.copy_range(secondbuf,secondmsg,second1xat,secondzero,second1xk)
  second2xdelta:usize = const() {"value":6}
  second2xat:usize = int.add.wrap(secondptr,second2xdelta)
  second2xword:u64 = const() {"value":6969673366607306937}
  _ = buffer.store.u64.le(secondbuf,second2xat,second2xword)
  second3xdelta:usize = const() {"value":14}
  second3xat:usize = int.add.wrap(secondptr,second3xdelta)
  second3xword:u64 = const() {"value":9459899258770591989}
  _ = buffer.store.u64.le(secondbuf,second3xat,second3xword)
  second4xdelta:usize = const() {"value":22}
  second4xat:usize = int.add.wrap(secondptr,second4xdelta)
  second4xword:u64 = const() {"value":5188146771316443372}
  _ = buffer.store.u64.le(secondbuf,second4xat,second4xword)
  second5xdelta:usize = const() {"value":30}
  second5xat:usize = int.add.wrap(secondptr,second5xdelta)
  second5xword:u64 = const() {"value":14303793465942131843}
  _ = buffer.store.u64.le(secondbuf,second5xat,second5xword)
  second6xdelta:usize = const() {"value":38}
  second6xat:usize = int.add.wrap(secondptr,second6xdelta)
  second6xword:u64 = const() {"value":2361998675821985792}
  _ = buffer.store.u64.le(secondbuf,second6xat,second6xword)
  second7xdelta:usize = const() {"value":46}
  second7xat:usize = int.add.wrap(secondptr,second7xdelta)
  second7xword:u64 = const() {"value":18284194278932769}
  _ = buffer.store.u64.le(secondbuf,second7xat,second7xword)
  second8xdelta:usize = const() {"value":54}
  second8xat:usize = int.add.wrap(secondptr,second8xdelta)
  second8xword:u64 = const() {"value":18602107752654067}
  _ = buffer.store.u64.le(secondbuf,second8xat,second8xword)
  second9xdelta:usize = const() {"value":62}
  second9xat:usize = int.add.wrap(secondptr,second9xdelta)
  second9xword:u64 = const() {"value":195}
  _ = buffer.store.u64.le(secondbuf,second9xat,second9xword)
  secondwidth:usize = const() {"value":63}
  secondnext:usize = int.add.wrap(secondptr,secondwidth)
  secondsize:u32 = int.cast(secondnext) {"mode":"wrap"}
  ret(secondsize)
block bad()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
