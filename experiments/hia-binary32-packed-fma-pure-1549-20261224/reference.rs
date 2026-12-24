use std::io::{self,Read,Write};
fn one(a:u32,b:u32,c:u32)->u32{let v=f32::from_bits(a).mul_add(f32::from_bits(b),f32::from_bits(c));if v.is_nan(){0x7fc00000}else{v.to_bits()}}
fn main()->io::Result<()>{
 let mut raw=Vec::new();io::stdin().read_to_end(&mut raw)?;if raw.len()%24!=0||raw.len()>16_777_216{return Err(io::Error::new(io::ErrorKind::InvalidData,"bounded packed triples"))}
 let mut out=io::BufWriter::new(io::stdout().lock());
 for row in raw.chunks_exact(24){let a=u64::from_le_bytes(row[0..8].try_into().unwrap());let b=u64::from_le_bytes(row[8..16].try_into().unwrap());let c=u64::from_le_bytes(row[16..24].try_into().unwrap());let lo=one(a as u32,b as u32,c as u32);let hi=one((a>>32) as u32,(b>>32) as u32,(c>>32) as u32);let v=lo as u64|((hi as u64)<<32);out.write_all(&v.to_le_bytes())?;}out.flush()
}
