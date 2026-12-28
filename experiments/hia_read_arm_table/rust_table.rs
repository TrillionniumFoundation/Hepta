#![no_std]

// The portable Rust algorithm is shared by the host test and the AArch64
// control. The Rust toolchain's transparent vector storage type makes
// LLVM represent each argument as <2 x i64>. No x86 operations are used.
// These private declarations have no external ABI after inline expansion.
const REP: u128 = u128::MAX / 255;

const fn group(first: u8) -> u128 {
    let mut out = [0u8; 16];
    let mut i = 0;
    while i < 16 {
        out[i] = match first + i as u8 {
            b' ' | b'\n' => 0x20,
            b'0'..=b'9' | b'.' => 0x40,
            b'(' | b')' | b',' | b'-' | b':' | b'=' | b'>' | b'}' => 0x80,
            b'a'..=b'z' | b'A'..=b'Z' | b'_' => 0xc0,
            _ => 0,
        };
        i += 1;
    }
    u128::from_le_bytes(out)
}
const TABLE: [u128;8] = [group(0),group(16),group(32),group(48),
                          group(64),group(80),group(96),group(112)];

#[cfg(neon_ir)]
#[derive(Copy, Clone)]
#[repr(transparent)]
struct V(core::arch::x86_64::__m128i);

#[cfg(neon_ir)]
fn lanes(x:u128) -> V { unsafe { core::mem::transmute(x) } }
#[cfg(not(neon_ir))]
fn lanes(x:u128) -> u128 { x }

#[allow(improper_ctypes)]
#[cfg(neon_ir)]
extern "C" {
    fn load_unaligned(p:*const u8) -> V;
    fn v_and(x:V,y:V) -> V;
    fn v_xor(x:V,y:V) -> V;
    fn v_or(x:V,y:V) -> V;
    fn tbl4(a:V,b:V,c:V,d:V,x:V) -> V;
    fn tbx4(old:V,a:V,b:V,c:V,d:V,x:V) -> V;
    fn test_bits(x:V,bits:V) -> V;
    fn equals(x:V,y:V) -> V;
    fn precede(old:V,current:V) -> V;
    fn compact(x:V) -> u64;
    fn accumulate(sum:V,flags:V) -> V;
    fn total(sum:V) -> u32;
}

#[cfg(not(neon_ir))]
mod host {
    pub unsafe fn load_unaligned(p:*const u8) -> u128 { unsafe { p.cast::<u128>().read_unaligned() } }
    pub fn v_and(x:u128,y:u128) -> u128 { x & y }
    pub fn v_xor(x:u128,y:u128) -> u128 { x ^ y }
    pub fn v_or(x:u128,y:u128) -> u128 { x | y }
    #[inline]
    pub fn tbx4(old:u128,a:u128,b:u128,c:u128,d:u128,x:u128) -> u128 {
        let mut out=old.to_le_bytes();
        for (i,n) in x.to_le_bytes().into_iter().enumerate() {
            if n<64 { out[i]=[a,b,c,d][(n/16) as usize].to_le_bytes()[(n%16) as usize]; }
        }
        u128::from_le_bytes(out)
    }
    pub fn tbl4(a:u128,b:u128,c:u128,d:u128,x:u128) -> u128 { tbx4(0,a,b,c,d,x) }
    pub fn test_bits(x:u128,bits:u128) -> u128 {
        u128::from_le_bytes((x&bits).to_le_bytes().map(|b| if b!=0 {255} else {0}))
    }
    pub fn equals(x:u128,y:u128) -> u128 { !test_bits(x^y,u128::MAX) }
    pub fn precede(old:u128,current:u128) -> u128 { (old>>120)|(current<<8) }
    pub fn compact(x:u128) -> u64 {
        let mut out=0u64;
        for (i,b) in x.to_le_bytes().into_iter().enumerate() {
            out|=((b&15) as u64)<<(4*i);
        }
        out
    }
    pub fn accumulate(mut sum:u128,flags:u128) -> u128 {
        for i in 0..16 { sum+=((flags>>(8*i))&1)<<(32*(i/4)); }
        sum
    }
    pub fn total(sum:u128) -> u32 { (0..4).map(|i| (sum>>(32*i)) as u32).sum() }
}
#[cfg(not(neon_ir))]
use host::*;

fn name_start(c: u8) -> bool {
    c.is_ascii_alphabetic() || c == b'_'
}

/// For nonempty inputs after the numeric guards the caller must provide
/// a contiguous immutable readable loan for the duration of this call.
#[no_mangle]
pub unsafe extern "C" fn rust_table(p: *const u8, length: u64) -> u64 {
    if length > 1 << 20 { return 1 << 32; }
    if length == 0 { return 0; }
    if p.is_null() { return 2 << 32; }
    if (p as usize).checked_add(length as usize).is_none() { return 3 << 32; }
    let mut bytes = unsafe { core::slice::from_raw_parts(p, length as usize) };
    let mut count: u32 = 0;
    const BAD: u64 = u32::MAX as u64;
    loop {
        if bytes.len() >= 16 {
            let mut previous=lanes(0);
            let mut sum=lanes(0);
            let mut active=u64::MAX;
            let mut offset=0usize;
            loop {
                // offset <= bytes.len()-16 holds initially, after every
                // continuation, and for the final overlapping read.
                let x = unsafe { load_unaligned(bytes.as_ptr().add(offset)) };
                let lo=tbl4(lanes(TABLE[0]),lanes(TABLE[1]),lanes(TABLE[2]),lanes(TABLE[3]),x);
                let class=tbx4(lo,lanes(TABLE[4]),lanes(TABLE[5]),lanes(TABLE[6]),lanes(TABLE[7]),v_xor(x,lanes(64*REP)));
                let names=test_bits(class,lanes(64*REP));
                let allowed=test_bits(class,lanes(128*REP));
                let blank=equals(class,lanes(32*REP));
                let repeat=v_and(precede(previous,names),names);
                let candidates=v_xor(v_or(blank,repeat),lanes(u128::MAX));
                let slow=compact(v_and(candidates,v_xor(allowed,lanes(u128::MAX)))) & active;
                if slow!=0 || active!=u64::MAX {
                    let first=slow & slow.wrapping_neg();
                    let keep=compact(candidates) & active & first.wrapping_sub(1);
                    count+=total(sum)+(keep.count_ones()>>2);
                    if slow==0 { return count as u64; }
                    let at=offset+(slow.trailing_zeros()>>2) as usize;
                    bytes=unsafe { bytes.get_unchecked(at..) };
                    break;
                }
                sum=accumulate(sum,v_and(candidates,lanes(REP)));
                previous=names;
                offset+=16;
                if offset==bytes.len() { return (count+total(sum)) as u64; }
                if bytes.len()-offset<16 {
                    active=u64::MAX<<((offset-(bytes.len()-16))*4);
                    offset=bytes.len()-16;
                }
            }
            if bytes.len() >= 33 && bytes[0] == b'{' {
                bytes = &bytes[1..];
                count += 1;
                let key = u64::from_le_bytes(bytes[..8].try_into().unwrap());
                if key == u64::from_le_bytes(*b"\"value\":") {
                    bytes = &bytes[8..];
                    count += 2;
                } else if key == u64::from_le_bytes(*b"\"mode\":\"") {
                    bytes = &bytes[7..];
                    count += 2;
                } else if key == u64::from_le_bytes(*b"\"functio")
                    && u32::from_le_bytes(bytes[8..12].try_into().unwrap()) == u32::from_le_bytes(*b"n\":\"") {
                    bytes = &bytes[11..];
                    count += 2;
                }
                continue;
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
