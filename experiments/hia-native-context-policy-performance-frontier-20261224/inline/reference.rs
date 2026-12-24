#[unsafe(no_mangle)]
pub extern "C" fn choose_profile(cap:u64,w:u64,p0:u64,p1:u64,p2:u64)->u64 {
 let tw=w&65535; let sw=(w>>16)&65535;
 let mut best=u64::MAX; let mut index=3;
 for (i,p) in [p0,p1,p2].into_iter().enumerate(){
  let b=p&0xffffffff; let t=p>>32; let cost=t*tw+b*sw;
  if b<=cap && cost<best {best=cost;index=i as u64;}
 }
 index
}
