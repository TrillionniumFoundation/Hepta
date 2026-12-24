// Independent typed Rust binary64 reference; not linked into the HIA artifact.
// Explicit range classification happens before the Rust saturating numeric cast.
use std::io::{self, Read, Write};
fn rne(bits: u64) -> (u32, i64) {
    let x = f64::from_bits(bits);
    if x.is_nan() { return (1, 0); }
    if x.is_infinite() { return (2, 0); }
    let rounded = x.round_ties_even();
    const TWO63: f64 = 9_223_372_036_854_775_808.0;
    if rounded < -TWO63 || rounded >= TWO63 { return (3, 0); }
    (0, rounded as i64)
}
fn main() -> io::Result<()> {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input)?;
    if input.len() % 8 != 0 || input.len() > 1_048_576 {
        return Err(io::Error::new(io::ErrorKind::InvalidData, "bounded complete u64 rows required"));
    }
    let mut out = io::BufWriter::new(io::stdout().lock());
    for row in input.chunks_exact(8) {
        let bits = u64::from_le_bytes(row.try_into().unwrap());
        let (status, value) = rne(bits);
        out.write_all(&status.to_le_bytes())?;
        out.write_all(&value.to_le_bytes())?;
    }
    out.flush()
}
