#![no_std]

fn name_start(c: u8) -> bool {
    c.is_ascii_alphabetic() || c == b'_'
}

/// For nonempty inputs that pass the numeric guards the caller must supply
/// a live readable range, unchanged for the duration of the synchronous call.
#[no_mangle]
pub unsafe extern "C" fn rust_scalar(p: *const u8, length: u64) -> u64 {
    if length > 1 << 20 { return 1 << 32; }
    if length == 0 { return 0; }
    if p.is_null() { return 2 << 32; }
    if (p as usize).checked_add(length as usize).is_none() { return 3 << 32; }
    let mut bytes = unsafe { core::slice::from_raw_parts(p, length as usize) };
    let mut count: u32 = 0;
    const BAD: u64 = u32::MAX as u64;
    while let Some((&c, rest)) = bytes.split_first() {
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
