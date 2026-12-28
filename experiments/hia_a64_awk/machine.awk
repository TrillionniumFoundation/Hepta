# Fixed arithmetic and buffers for the verified cold compiler vocabulary.
# Each u64 uses two exact unsigned 32-bit words. Arithmetic products use
# four 16-bit limbs so that intermediate sums fit binary64 mantissas.
function stop() {
    failed = 1
    exit 62
}
function both(a,b,    t, z, f) {
    if (!a || !b) return 0
    if (a == b || b == base-1) return a
    if (a == base-1) return b
    if (a < b) { t = a; a = b; b = t }
    if (b in masks) return a%(b+1)
    z = 0
    f = 1
    while (a && b) {
        z += f*bits[(a%16)*16+b%16]
        a = int(a/16)
        b = int(b/16)
        f *= 16
    }
    return z
}
function product(a,b,c,d,    a0,a1,a2,a3,c0,c1,c2,c3,t) {
    if (!b && !d && a < 67108864 && c < 67108864) {
        t = a*c
        lo = t%base
        hi = int(t/base)
        return
    }
    a0 = a%limb; a1 = int(a/limb); a2 = b%limb; a3 = int(b/limb)
    c0 = c%limb; c1 = int(c/limb); c2 = d%limb; c3 = int(d/limb)
    t = a0*c0
    lo = t%limb
    t = int(t/limb)+a1*c0+a0*c1
    lo += limb*(t%limb)
    t = int(t/limb)+a2*c0+a1*c1+a0*c2
    hi = t%limb
    t = int(t/limb)+a3*c0+a2*c1+a1*c2+a0*c3
    hi += limb*(t%limb)
}
function left64(a,b,c,d) {
    if (d || c >= 64) stop()
    if (c >= 32) {
        lo = 0
        hi = (a*p2[c-32])%base
    } else {
        lo = (a*p2[c])%base
        hi = (b*p2[c])%base+int(a/p2[32-c])
    }
}
function right64(a,b,c,d) {
    if (d || c >= 64) stop()
    if (c >= 32) {
        lo = int(b/p2[c-32])
        hi = 0
    } else {
        lo = int(a/p2[c])+(b%p2[c])*p2[32-c]
        hi = int(b/p2[c])
    }
}
function readbyte(buf,n,h,    q) {
    if (h || n >= extent[buf]) stop()
    q = mem[start[buf]+int(n/4)]
    return int(q/p2[8*(n%4)])%256
}
function readword(buf,n,h,    j,s,r) {
    if (h || n+8 > extent[buf]) stop()
    j = start[buf]+int(n/4)
    if (n%4) {
        s = p2[8*(n%4)]
        r = base/s
        lo = int(mem[j]/s)+(mem[j+1]%s)*r
        hi = int(mem[j+1]/s)+(mem[j+2]%s)*r
    } else {
        lo = mem[j]+0
        hi = mem[j+1]+0
    }
}
function writebyte(buf,n,h,a,    j,s) {
    if (buf == 1 || h || n >= extent[buf] || a >= 256) stop()
    j = start[buf]+int(n/4)
    s = p2[8*(n%4)]
    mem[j] += s*(a-int(mem[j]/s)%256)
}
function writeword(buf,n,h,a,b,    j,s,r) {
    if (buf == 1 || h || n+8 > extent[buf]) stop()
    j = start[buf]+int(n/4)
    if (n%4) {
        s = p2[8*(n%4)]
        r = base/s
        mem[j] = mem[j]%s+(a%r)*s
        mem[j+1] = int(a/r)+(b%r)*s
        mem[j+2] = int(b/r)+s*int(mem[j+2]/s)
    } else {
        mem[j] = a
        mem[j+1] = b
    }
}
function fillbytes(buf,n,h,count,top,a,    q,j) {
    if (buf == 1 || h || top || n+count > extent[buf] || a >= 256) stop()
    while (count && n%4) {
        writebyte(buf,n++,0,a)
        --count
    }
    j = start[buf]+int(n/4)
    q = 16843009*a
    while (count >= 4) {
        mem[j++] = q
        count -= 4
        n += 4
    }
    while (count) {
        writebyte(buf,n++,0,a)
        --count
    }
}
BEGIN {
    base = 4294967296
    limb = 65536
    if (!budget) budget = 50000000
    p2[0] = 1
    for (i=1;i<=32;++i) {
        p2[i] = 2*p2[i-1]
        masks[p2[i]-1] = 1
    }
    for (i=0;i<256;++i) {
        bits[i] = 0
        for (j=1;j<16;j*=2) bits[i] += j*(int(i/j)%2)*(int(i/(16*j))%2)
    }
    for (i=1;i<128;++i) ascii[sprintf("%c",i)] = i
    start[1] = 0
    start[2] = 262144
    start[3] = 524288
    extent[2] = extent[3] = 1048576
    fillbytes(2,0,0,1048576,0,165)
    header = "HIA64CF1"
    for (i=0;i<8;++i) mem[int(i/4)] += p2[8*(i%4)]*ascii[substr(header,i+1,1)]
    mem[2] = mode+0
    n = 40
}
{
    source = $0 "\n"
    for (i=1;i<=length(source);++i) {
        ch = substr(source,i,1)
        if (!(ch in ascii) || n >= 1048576) stop()
        mem[int(n/4)] += p2[8*(n%4)]*ascii[ch]
        ++n
    }
}
END {
    if (failed || n <= 40) exit 62
    extent[1] = n
    mem[8] = n-40
    v0_0 = 1
    v0_1 = 2
    v0_2 = 3
    z0_0 = z0_1 = z0_2 = 0
    F0()
    if (hi || lo < 1 || lo > 1048576) exit 63
    size = lo
    if (proof != "") printf "%.0f %.0f %.0f\n", extent[1]-40,steps,size > proof
    for (i=0;i<size;++i) printf "%c",int(mem[start[2]+int(i/4)]/p2[8*(i%4)])%256
}
