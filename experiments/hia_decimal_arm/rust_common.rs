#[inline(always)]
fn guard(p:*const u8,n:usize) -> u64 {
    if n>1<<20 { 1 } else if n==0 { 0 } else if p.is_null() { 2 }
    else if (p as usize).checked_add(n).is_none() { 3 } else { 0 }
}
#[inline(always)]
fn overlap(p:*const u8,n:usize,q:*mut u8,cap:usize) -> bool {
    n!=0 && cap!=0 && (p as usize)<q as usize+cap && (q as usize)<p as usize+n
}
#[inline(always)]
unsafe fn digit(p:*const u8,i:usize) -> Option<u64> {
    let d=(*p.add(i)).wrapping_sub(b'0');
    if d>9 { None } else { Some(d as u64) }
}
#[inline(always)]
fn checked(v:u64,d:u64) -> Option<u64> {
    const Q:u64=u64::MAX/10;
    if v>Q || (v==Q && d>5) { None } else { Some(v*10+d) }
}

#[inline(always)]
unsafe fn parse<const CHECKED:bool>(p:*const u8,n:usize,mut a:usize,b:usize) -> Option<u64> {
    if b>n { return None }
    if CHECKED {
        if a>=b || (b-a>1 && *p.add(a)==b'0') { return None }
        let mut value=0;
        while a<b {
            value=checked(value,digit(p,a)?)?;
            a+=1;
        }
        return Some(value)
    }
    let mut left=b.wrapping_sub(a).wrapping_sub(1);
    if left>19 { return None }
    let mut value=digit(p,a)?;
    if left==0 { return Some(value) }
    if value==0 { return None }
    if left==19 {
        for _ in 0..18 {
            a+=1;
            value=value*10+digit(p,a)?;
        }
        return checked(value,digit(p,a+1)?)
    }
    while left!=0 {
        a+=1;
        value=value*10+digit(p,a)?;
        left-=1;
    }
    Some(value)
}

#[inline(always)]
unsafe fn convert<const CHECKED:bool>(p:*const u8,n:usize,s:*const u8,size:usize,d:*mut u8,cap:usize) -> u64 {
    let k=guard(p,n); if k!=0 { return k<<32 }
    let k=guard(s,size); if k!=0 { return k<<32 }
    let k=guard(d,cap); if k!=0 { return k<<32 }
    if overlap(p,n,d,cap) || overlap(s,size,d,cap) { return 4<<32 }
    if size%8!=0 { return u32::MAX as u64 }
    let count=size/8;
    if count*12>cap { return (u32::MAX-1) as u64 }
    for i in 0..count {
        let a=s.add(i*8).cast::<u32>().read_unaligned();
        let b=s.add(i*8+4).cast::<u32>().read_unaligned();
        let value=parse::<CHECKED>(p,n,a as usize,b as usize);
        d.add(i*12).cast::<u32>().write_unaligned(value.is_some() as u32);
        d.add(i*12+4).cast::<u64>().write_unaligned(value.unwrap_or(0));
    }
    count as u64
}
