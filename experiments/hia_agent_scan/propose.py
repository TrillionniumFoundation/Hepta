"""Generate a family of auditable HIA v2 edits for one paired source metric."""
import sys


def candidate(words):
    if type(words) is not int or words not in (1, 2, 4, 8):
        raise ValueError("words must be 1, 2, 4 or 8")
    lines = [f"""hia-asm.v2 hepta.hia.program.v9 scan_pair
fn both(input:readbuf) -> (u32) effects(read,trap) entry(entry)
block entry(*)
  zero:usize = const 0
  initial:u32 = const 0
  jump batch(input,zero,initial)
block batch(data:readbuf,i:usize,pair:u32)
  extent:usize = buffer.len(data)
  remaining:usize = int.sub.checked(extent,i)
  stride:usize = const {8*words}
  ready:bool = compare.ge(remaining,stride)
  branch ready group(data,i,pair,stride) tail(data,i,pair)
block group(src:readbuf,off:usize,acc:u32,width:usize)
  hi:u64 = const 9259542123273814144
  lf:u64 = const 723401728380766730
  lo:u64 = const 9187201950435737471
  seven:u64 = const 7
  ones:u64 = const 72340172838076673
  shift:u64 = const 56
  lanes0:u64 = const 0
  heads0:u64 = const 0"""]
    for j in range(words):
        at = 'off'
        if j:
            lines.append(f"""  bias{j}:usize = const {j*8}
  idx{j}:usize = int.add.checked(off,bias{j})""")
            at = f'idx{j}'
        lines.append(f"""  w{j}:u64 = buffer.load.u64.le(src,{at})
  x{j}:u64 = bit.xor(w{j},lf)
  t{j}:u64 = bit.and(x{j},lo)
  s{j}:u64 = int.add.wrap(t{j},lo)
  nonzero{j}:u64 = bit.or(s{j},x{j})
  eq{j}:u64 = bit.not(nonzero{j})
  hit{j}:u64 = bit.and(eq{j},hi)
  byte{j}:u64 = int.shr.checked(hit{j},seven)
  lanes{j+1}:u64 = int.add.wrap(lanes{j},byte{j})
  twice{j}:u64 = int.add.wrap(w{j},w{j})
  inv{j}:u64 = bit.not(twice{j})
  cont{j}:u64 = bit.and(w{j},inv{j})
  lead{j}:u64 = bit.not(cont{j})
  head{j}:u64 = bit.and(lead{j},hi)
  tag{j}:u64 = int.shr.checked(head{j},seven)
  heads{j+1}:u64 = int.add.wrap(heads{j},tag{j})""")
    lines.append(f"""  sum:u64 = int.mul.wrap(lanes{words},ones)
  sum2:u64 = int.mul.wrap(heads{words},ones)
  lines:u64 = int.shr.checked(sum,shift)
  starts:u64 = int.shr.checked(sum2,shift)
  low:u32 = int.cast(lines) {{"mode":"wrap"}}
  high:u32 = int.cast(starts) {{"mode":"wrap"}}
  scale:u32 = const 65536
  packed:u32 = int.mul.wrap(high,scale)
  delta:u32 = int.add.wrap(packed,low)
  updated:u32 = int.add.wrap(acc,delta)
  after:usize = int.add.checked(off,width)
  jump batch(src,after,updated)
block tail(buf:readbuf,index:usize,count:u32)
  size:usize = buffer.len(buf)
  more:bool = compare.lt(index,size)
  branch more last(buf,index,count) done(count)
block last(chunk:readbuf,pos:usize,total:u32)
  b:u8 = buffer.load(chunk,pos)
  newline:u8 = const 10
  match:bool = compare.eq(b,newline)
  mask:u8 = const 192
  tag:u8 = bit.and(b,mask)
  marker:u8 = const 128
  start:bool = compare.ne(tag,marker)
  one:u32 = const 1
  unit:u32 = const 65536
  none:u32 = const 0
  inc:u32 = select(match,one,none)
  inc2:u32 = select(start,unit,none)
  add:u32 = int.add.wrap(inc,inc2)
  next:u32 = int.add.wrap(total,add)
  step:usize = const 1
  following:usize = int.add.checked(pos,step)
  jump tail(chunk,following,next)
block done(answer:u32)
  ret(answer)
end""")
    return '\n'.join(lines)+'\n'


if __name__ == "__main__":
    print(candidate(int(sys.argv[1])), end='')
