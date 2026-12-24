use std::io::{self,Read,Write};
fn main()->io::Result<()>{
 let mut raw=Vec::new();io::stdin().read_to_end(&mut raw)?;if raw.len()%24!=0||raw.len()>16_777_216{return Err(io::Error::new(io::ErrorKind::InvalidData,"bounded complete triples"))}
 let mut out=io::BufWriter::new(io::stdout().lock());for row in raw.chunks_exact(24){let x=f64::from_bits(u64::from_le_bytes(row[0..8].try_into().unwrap()));let y=f64::from_bits(u64::from_le_bytes(row[8..16].try_into().unwrap()));let z=f64::from_bits(u64::from_le_bytes(row[16..24].try_into().unwrap()));let v=std::hint::black_box(x).mul_add(y,z);out.write_all(&(if v.is_nan(){0x7ff8000000000000}else{v.to_bits()}).to_le_bytes())?;}out.flush()
}
