// Append-only read-only observer for exact original zmij 1.0.23 source.
// MIT attribution and exact license notice carried from stage 1.
// The existing private to_decimal and normal/subnormal writer normalization
// are called without changing any upstream implementation.
pub fn observe_decimal_bits(bits: u64) -> (u64, i32, u8, bool) {
    let bin_exp = <f64 as FloatTraits>::get_exp(bits);
    let bin_sig = <f64 as FloatTraits>::get_sig(bits);
    if bin_exp == 2047 || (bin_exp == 0 && bin_sig == 0) {
        return (0, 0, 0, false);
    }
    let d = &STATIC_DATA;
    let dec = if bin_exp == 0 {
        let dec = to_decimal::<f64, u64>(bin_sig, 1, true, d);
        let mut dec_sig =
            dec.sig * 10 + (-i64::from(dec.has_last_digit) & i64::from(dec.last_digit));
        let mut dec_exp = dec.exp;
        while dec_sig < d.threshold.get() as i64 {
            dec_sig *= 10;
            dec_exp -= 1;
        }
        let d = div10(dec_sig as u64);
        let last_digit = dec_sig - d as i64 * 10;
        ToDecimalResult {
            sig: d as i64,
            exp: dec_exp,
            last_digit: last_digit as u8,
            has_last_digit: last_digit != 0,
        }
    } else {
        to_decimal::<f64, u64>(bin_sig | <f64 as FloatTraits>::IMPLICIT_BIT, bin_exp, bin_sig != 0, d)
    };
    (dec.sig as u64, dec.exp, dec.last_digit, dec.has_last_digit)
}
