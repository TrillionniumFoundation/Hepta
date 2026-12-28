#![no_std]
// Match the HIA borrowed-byte contract and row layout. Use the same Rust
// table counter as the preceding experiment in a separate object.
extern "C" {
    fn rust_table(p:*const u8,n:u64) -> u64;
}
const fn alphabet() -> [u8;256] {
    let mut a=[255;256];
    let mut i=0;
    while i<256 {
        let ch=i as u8;
        a[i]=match ch {
            b' ' | b'\t' | b'\r' | b'\n' => 0,
            b'A'..=b'Z' | b'a'..=b'z' | b'_' => 1,
            b'0'..=b'9' => 2,
            b'.' => 3,
            b'"' => 4,
            b'(' | b')' | b'{' | b'}' | b'[' | b']' |
            b',' | b':' | b'=' | b'-' | b'>' | b'*' => ch+128,
            _ => 255,
        };
        i+=1;
    }
    a
}
static TABLE:[u8;256]=alphabet();
fn guard(p:usize,n:usize) -> u64 {
    if n>1<<20 { return 1<<32; }
    if n==0 { return 0; }
    if p==0 { return 2<<32; }
    if p.checked_add(n).is_none() { return 3<<32; }
    0
}

/// The caller grants a live immutable source and disjoint exclusive target
/// for the duration of the call. Unaligned row stores use little endian.
#[no_mangle]
pub unsafe extern "C" fn rust_lex(p:*const u8,n:usize,out:*mut u8,cap:usize) -> u64 {
    let src=p as usize;
    let dst=out as usize;
    let first=guard(src,n);
    if first!=0 { return first; }
    let second=guard(dst,cap);
    if second!=0 { return second; }
    if n!=0 && cap!=0 && src+n>dst && dst+cap>src { return 4<<32; }
    let count=rust_table(p,n as u64);
    if count>n as u64 { return u32::MAX as u64; }
    if 12*count>cap as u64 { return (u32::MAX-1) as u64; }
    let mut cursor=0usize;
    for row in 0..count as usize {
        let (mut tag,start)=loop {
            if cursor>=n { return u32::MAX as u64; }
            let code=TABLE[*p.add(cursor) as usize];
            cursor+=1;
            if code!=0 { break (code,cursor-1); }
        };
        if tag==1 {
            while cursor<n && TABLE[*p.add(cursor) as usize].wrapping_sub(1)<3 { cursor+=1; }
        } else if tag==2 {
            while cursor<n && (*p.add(cursor)).is_ascii_digit() { cursor+=1; }
        } else if tag==4 {
            tag=3;
            loop {
                if cursor>=n { return u32::MAX as u64; }
                let c=*p.add(cursor);
                cursor+=1;
                if c==b'"' { break; }
                if c==b'\\' { cursor+=1; }
            }
        }
        let dst=out.add(row*12).cast::<u32>();
        dst.write_unaligned(tag as u32);
        dst.add(1).write_unaligned(start as u32);
        dst.add(2).write_unaligned(cursor as u32);
    }
    count
}
