"""Equivalent independently written C++/Rust reference parser over exact native HIA table data."""
import struct,sys,hashlib,json
from pathlib import Path
lookup,dst=map(Path,sys.argv[1:3])
CPP=r'''
#include <cstdint>
static constexpr uint64_t TABLE[] = {@TABLE@};
static constexpr uint64_t M=UINT64_MAX, COUNT=@COUNT@, TERMINAL=@TERM@;
static uint64_t transition(uint64_t p,uint64_t b){
 if(p>=COUNT||b>255)return M;
 uint64_t row=TABLE[p], tag=row&0xffffffffULL, val=row>>32;
 if(tag!=257)return tag==b?val:M;
 if((val&7)||val/8+3>=sizeof(TABLE)/sizeof(TABLE[0]))return M;
 for(unsigned i=0;i<4;i++){uint64_t q=TABLE[val/8+i];if((q&0xffffffffULL)==b)return q>>32;}
 return M;
}
extern "C" uint64_t raw_step(uint64_t state,uint64_t byte){
 if((state>>50)||byte>255)return M;
 uint64_t phase=state&1023;
 if(phase==1||phase==2){
  unsigned value_shift=phase==1?30:38,count_shift=phase==1?46:48;
  uint64_t value=(state>>value_shift)&255,n=(state>>count_shift)&3;
  if(byte>=48&&byte<=57){
   uint64_t v=value*10+byte-48;
   if(n==3||(n!=0&&value==0)||v>255)return M;
   uint64_t mask=~((255ULL<<value_shift)|(3ULL<<count_shift));
   return (state&mask)|(v<<value_shift)|((n+1)<<count_shift);
  }
  if(!n||byte!=(phase==1?41:40))return M;
  if(phase==2&&(((state>>30)&255)!=value||((state>>46)&3)!=n))return M;
  return (state&~1023ULL)|(phase==1?3:4);
 }
 uint64_t v=transition(phase,byte);
 return v==M?M:((state&~1023ULL)|v);
}
extern "C" uint64_t raw_finish(uint64_t state){
 if((state>>50)||(state&1023)!=TERMINAL)return M;
 uint64_t ex=(state>>30)&255,fn=(state>>38)&255,ne=(state>>46)&3,nf=(state>>48)&3;
 return ne&&ne==nf&&ex==fn?((state>>10)&0xfffff):M;
}
'''
RUST=r'''
static TABLE:[u64;@ROWS@]=[@TABLE@];
const M:u64=u64::MAX;const COUNT:u64=@COUNT@;const TERMINAL:u64=@TERM@;
fn transition(p:u64,b:u64)->u64{
 if p>=COUNT||b>255{return M;}
 let row=TABLE[p as usize];let tag=row&0xffffffff;let val=row>>32;
 if tag!=257{return if tag==b{val}else{M};}
 if val&7!=0||val/8+3>=TABLE.len() as u64{return M;}
 for i in 0..4{let q=TABLE[(val/8+i) as usize];if q&0xffffffff==b{return q>>32;}}
 M
}
#[unsafe(no_mangle)]
pub extern "C" fn raw_step(state:u64,byte:u64)->u64{
 if state>>50!=0||byte>255{return M;}
 let phase=state&1023;
 if phase==1||phase==2 {
  let (vs,ns)=if phase==1{(30,46)}else{(38,48)};
  let value=(state>>vs)&255;let n=(state>>ns)&3;
  if (48..=57).contains(&byte){
   let v=value*10+byte-48;
   if n==3||(n!=0&&value==0)||v>255{return M;}
   let mask=!((255u64<<vs)|(3u64<<ns));
   return (state&mask)|(v<<vs)|((n+1)<<ns);
  }
  if n==0||byte!=(if phase==1{41}else{40}){return M;}
  if phase==2&&(((state>>30)&255)!=value||((state>>46)&3)!=n){return M;}
  return (state&!1023)|(if phase==1{3}else{4});
 }
 let v=transition(phase,byte);
 if v==M{M}else{(state&!1023)|v}
}
#[unsafe(no_mangle)]
pub extern "C" fn raw_finish(state:u64)->u64{
 if state>>50!=0||(state&1023)!=TERMINAL{return M;}
 let ex=(state>>30)&255;let f=(state>>38)&255;let ne=(state>>46)&3;let nf=(state>>48)&3;
 if ne!=0&&ne==nf&&ex==f{(state>>10)&0xfffff}else{M}
}
'''
for n,count,term in [('diamond',634,633),('loop',695,694)]:
 raw=(lookup/n/'table.bin').read_bytes();vals=[x[0] for x in struct.iter_unpack('<Q',raw)]
 for lang,tmpl,tail in [('cpp',CPP,'ULL'),('rs',RUST,'u64')]:
  text=tmpl.replace('@TABLE@',','.join(hex(x)+tail for x in vals)).replace('@COUNT@',str(count)).replace('@TERM@',str(term)).replace('@ROWS@',str(len(vals)))
  (dst/n/f'reference.{lang}').write_text(text)
 (dst/n/'TABLE_RECEIPT.json').write_text(json.dumps({'native_hia_table_sha256':hashlib.sha256(raw).hexdigest(),'rows':len(vals)},sort_keys=True,indent=2)+'\n')
