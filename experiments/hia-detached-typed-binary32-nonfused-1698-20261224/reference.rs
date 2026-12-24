use std::io::{self,Read,Write};
fn canon(x:f32)->u32 { if x.is_nan(){0x7fc00000}else{x.to_bits()} }
fn main(){let mut raw=Vec::new();io::stdin().read_to_end(&mut raw).unwrap();assert!(raw.len()%8==0);let mut o=io::BufWriter::new(io::stdout().lock());for q in raw.chunks_exact(8){let a=f32::from_bits(u32::from_le_bytes(q[..4].try_into().unwrap()));let b=f32::from_bits(u32::from_le_bytes(q[4..].try_into().unwrap()));for v in [canon(a+b),canon(a-b),canon(a*b)]{o.write_all(&v.to_le_bytes()).unwrap();}}}
