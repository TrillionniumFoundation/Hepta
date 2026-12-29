// Independent ordinary Rust 1.95 binary64 addition/subtraction reference.
// Raw u64 transport, canonical positive qNaN policy matches explicit candidate.
use std::io::{self, Read, Write};
const CANONICAL_NAN: u64 = 0x7ff8_0000_0000_0000;
fn canonical(x: f64) -> u64 {
    if x.is_nan() { CANONICAL_NAN } else { x.to_bits() }
}
fn main() -> io::Result<()> {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input)?;
    if input.len() % 16 != 0 || input.len() > 16_777_216 {
        return Err(io::Error::new(io::ErrorKind::InvalidData, "bounded complete binary input pairs required"));
    }
    let mut out = io::BufWriter::new(io::stdout().lock());
    for row in input.chunks_exact(16) {
        let a = f64::from_bits(u64::from_le_bytes(row[..8].try_into().unwrap()));
        let b = f64::from_bits(u64::from_le_bytes(row[8..].try_into().unwrap()));
        let a = std::hint::black_box(a);
        let b = std::hint::black_box(b);
        out.write_all(&canonical(a+b).to_le_bytes())?;
        out.write_all(&canonical(a-b).to_le_bytes())?;
    }
    out.flush()
}
