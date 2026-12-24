// Independent ordinary Rust binary64 integer/Q32 conversion, explicit range before cast.
use std::io::{self,Read,Write};
fn reverse(bits:u64,scale:bool,signed:bool)->(u64,u64){
 let x=f64::from_bits(bits);
 if x.is_nan(){return (1,0)}
 if x.is_infinite(){return (2,0)}
 let q=(if scale {x*4294967296.0}else{x}).round_ties_even();
 // Original finite overflow during exact power-of-two scaling is range, not infinity status.
 if !q.is_finite(){return (3,0)}
 if signed {
  if q< -9223372036854775808.0 || q>=9223372036854775808.0{return (3,0)}
  (0,(q as i64) as u64)
 }else{
  if q<0.0 || q>=18446744073709551616.0{return (3,0)}
  (0,q as u64)
 }
}
fn main()->io::Result<()>{
 let mode=std::env::args().nth(1).unwrap_or_default();let mut raw=Vec::new();io::stdin().read_to_end(&mut raw)?;
 if raw.len()%8!=0 || raw.len()>16_777_216 || (mode!="forward" && mode!="reverse"){return Err(io::Error::new(io::ErrorKind::InvalidData,"bounded complete input and explicit mode required"))}
 let mut out=io::BufWriter::new(io::stdout().lock());
 for v in raw.chunks_exact(8){
  let b=std::hint::black_box(u64::from_le_bytes(v.try_into().unwrap()));
  let vals:Vec<u64>=if mode=="forward"{
   let u=b as f64;let s=(b as i64) as f64;let scale=f64::from_bits(0x3df0_0000_0000_0000);
   vec![u.to_bits(),s.to_bits(),(u*scale).to_bits(),(s*scale).to_bits()]
  }else{
   let a=reverse(b,false,false);let q=reverse(b,true,false);let s=reverse(b,true,true);
   vec![a.0,a.1,q.0,q.1,s.0,s.1]
  };
  for x in vals{out.write_all(&x.to_le_bytes())?;}
 }
 out.flush()
}
