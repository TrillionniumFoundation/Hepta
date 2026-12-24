// Append-only ordinary read-only test entry after original Runtime json_size.rs.
// Reference invokes original serde_json Value serialization and original
// zmij private to_decimal through separate exact-source read-only observer.
fn main() -> io::Result<()> {
    use std::io::Read;
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input)?;
    if input.len() % 8 != 0 || input.len() > 2_097_152 {
        return Err(io::Error::new(io::ErrorKind::InvalidData, "bounded complete binary64 rows required"));
    }
    let mut out = io::BufWriter::new(io::stdout().lock());
    let mut direct = zmij_observed::Buffer::new();
    for row in input.chunks_exact(8) {
        let bits = u64::from_le_bytes(row.try_into().unwrap());
        let f = f64::from_bits(bits);
        let (sig, exp, digit, has) = zmij_observed::observe_decimal_bits(bits);
        let (length, writer_bytes) = match serde_json::Number::from_f64(f) {
            Some(n) => {
                let value = serde_json::Value::Number(n);
                let len = serialized_json_size(&value).unwrap();
                let v = serde_json::to_vec(&value).unwrap();
                let z = direct.format_finite(f).as_bytes();
                assert_eq!(v.as_slice(), z);
                assert_eq!(len, v.len());
                (len as u32, v)
            }
            None => (0xffff_ffff, Vec::new()),
        };
        out.write_all(&sig.to_le_bytes())?;
        out.write_all(&(i64::from(exp)).to_le_bytes())?;
        out.write_all(&(u64::from(digit)).to_le_bytes())?;
        out.write_all(&[u8::from(has)])?;
        out.write_all(&length.to_le_bytes())?;
        out.write_all(&[writer_bytes.len() as u8])?;
        out.write_all(&writer_bytes)?;
    }
    out.flush()
}
