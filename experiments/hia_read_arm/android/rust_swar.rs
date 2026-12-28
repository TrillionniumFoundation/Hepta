#![no_std]

fn name_start(c: u8) -> bool {
    c.is_ascii_alphabetic() || c == b'_'
}

/// For nonempty inputs that pass the numeric guards the caller must supply
/// a live readable range, unchanged for the duration of the synchronous call.
#[no_mangle]
pub unsafe extern "C" fn rust_swar(p: *const u8, length: u64) -> u64 {
    if length > 1 << 20 { return 1 << 32; }
    if length == 0 { return 0; }
    if p.is_null() { return 2 << 32; }
    if (p as usize).checked_add(length as usize).is_none() { return 3 << 32; }
    let mut bytes = unsafe { core::slice::from_raw_parts(p, length as usize) };
    let mut count: u32 = 0;
    const BAD: u64 = u32::MAX as u64;
    loop {
        // Eight little-endian lanes. The last byte carries the open-name bit.
        const REP: u64 = 0x0101010101010101;
        const HIGH: u64 = 128*REP;
        let mut prior = 0;
        while let Some(head) = bytes.get(..8) {
            let x = u64::from_le_bytes(head.try_into().unwrap());
            let a = x & (127*REP);
            let f = x & (95*REP);
            let neq = |w: u64, ch: u64| (w ^ (ch*REP)).wrapping_add(127*REP);
            let heads = ((f+63*REP) ^ (f+37*REP)) | !neq(a, 95);
            let d = a ^ REP;
            let names = heads | ((d+81*REP) ^ (d+70*REP));
            let continuing = ((names << 8) | prior) & names;
            let counted = neq(a, 32) & neq(a, 10) & !continuing;
            let uncommon = neq(x & (58*REP), 40) & neq(a & (123*REP), 58) & neq(x & (63*REP), 61);
            let slow = (x | (uncommon & counted & !heads)) & HIGH;
            let first = slow & slow.wrapping_neg();
            count += (((counted & first.wrapping_sub(1) & HIGH) >> 7).wrapping_mul(REP) >> 56) as u32;
            if slow != 0 {
                bytes = &bytes[(slow.trailing_zeros() / 8) as usize..];
                prior = 0;
                if bytes.len() >= 25 && bytes[0] == b'{' {
                    bytes = &bytes[1..];
                    count += 1;
                    let key = u64::from_le_bytes(bytes[..8].try_into().unwrap());
                    if key == u64::from_le_bytes(*b"\"value\":") {
                        bytes = &bytes[8..];
                        count += 2;
                    } else if key == u64::from_le_bytes(*b"\"functio")
                        && u32::from_le_bytes(bytes[8..12].try_into().unwrap()) == u32::from_le_bytes(*b"n\":\"") {
                        bytes = &bytes[11..];
                        count += 2;
                    } else if key == u64::from_le_bytes(*b"\"mode\":\"") {
                        bytes = &bytes[7..];
                        count += 2;
                    }
                    continue;
                }
                break;
            }
            prior = names >> 56;
            bytes = &bytes[8..];
        }
        if prior & 128 != 0 {
            while let Some((&b, rest)) = bytes.split_first() {
                if !(name_start(b) || b.is_ascii_digit() || b == b'.') { break; }
                bytes = rest;
            }
        }
        let Some((&c, rest)) = bytes.split_first() else { break; };
        bytes = rest;
        match c {
            b' ' | b'\t' | b'\n' | b'\r' => continue,
            c if name_start(c) => {
                while let Some((&b, tail)) = bytes.split_first() {
                    if !(name_start(b) || b.is_ascii_digit() || b == b'.') { break; }
                    bytes = tail;
                }
            }
            b'0'..=b'9' => {
                while let Some((&b, tail)) = bytes.split_first() {
                    if !b.is_ascii_digit() { break; }
                    bytes = tail;
                }
            }
            b'"' => loop {
                let Some((&b, tail)) = bytes.split_first() else { return BAD; };
                bytes = tail;
                match b {
                    b'"' => break,
                    b'\\' => {
                        let Some((&escape, suffix)) = bytes.split_first() else { return BAD; };
                        match escape {
                            b'\\' | b'"' | b'/' | b'b' | b'f' | b'n' | b'r' | b't' => bytes = suffix,
                            _ => return BAD,
                        }
                    }
                    32..=126 => (),
                    _ => return BAD,
                }
            },
            b'(' | b')' | b'{' | b'}' | b'[' | b']' |
            b',' | b':' | b'=' | b'-' | b'>' | b'*' => (),
            _ => return BAD,
        }
        count += 1;
    }
    count as u64
}
