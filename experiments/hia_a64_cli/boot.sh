#!/system/bin/sh
# Run from an empty, private directory containing these three sources
# and the retained numbered HIA source. All writes use fresh names.
set -eu
set -C
umask 077
export LC_ALL=C

check() {
    mark=$(sha256sum "$1") || exit 65
    got=$(printf '%s\n' "$mark" | cut -c1-64)
    [ "$got" = "$2" ] || exit 66
}

check lower.awk ecd181601ae90e4338e1ebfdd83bba68fe274eee7e750db06217a5448e587f3e
check machine.awk 03485d119234f1474c5e19eb923df12671ff38120857e780f3d11a5fead67a22
check cli.hepta 83052f5315fb1c6b15fb8394a67bce5f743b729db273d7f1139ec948b7611e6d
awk -f lower.awk cli.hepta > translated.awk
check translated.awk 0d6e25b3ca6ddbfa589b19f922e58710e5141eb0c9ccfea91b894664ee4e158f

# Exercise every unaligned start with all neighbouring bytes initialized.
cat > alignment.awk <<'AWK'
function F0(pos,j) {
    for (pos=16;pos<24;pos++) {
        fillbytes(3,0,0,48,0,165)
        writeword(3,pos,0,2309737967,19088743)
        readword(3,pos,0)
        if (lo!=2309737967 || hi!=19088743) stop()
        for (j=0;j<48;j++) {
            if ((j<pos || j>=pos+8) && readbyte(3,j,0)!=165) stop()
        }
    }
    product(4294967295,4294967295,4294967295,4294967295)
    if (lo!=1 || hi!=0) stop()
    left64(1,0,63,0)
    if (lo!=0 || hi!=2147483648) stop()
    writebyte(2,0,0,65)
    lo = 1
    hi = 0
}
AWK
[ "$(awk -f machine.awk -f alignment.awk cli.hepta)" = A ] || exit 64

# Translation, interpreter budget and invalid assembly refusals.
printf '%s\n' 'hia-asm.v1 hepta.hia.program.v9 bad' \
  'fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)' \
  'block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)' '  v3:u32 = unsupported(v1)' '  ret(v3)' end > invalid.hia
rc=0
awk -f lower.awk invalid.hia > invalid.awk || rc=$?
[ "$rc" = 61 ] || exit 67
rc=0
awk -v budget=1 -f machine.awk -f translated.awk cli.hepta > exhausted || rc=$?
[ "$rc" = 62 ] && [ ! -s exhausted ] || exit 68
rc=0
awk -f machine.awk -f translated.awk invalid.hia > refused || rc=$?
[ "$rc" = 63 ] && [ ! -s refused ] || exit 69

awk -v proof=steps -f machine.awk -f translated.awk cli.hepta > stage0
check steps a60dd9f462aa2f1f0c276c073924feb11ad1b09c3b0e3c0faf961aa9d049923b
image=eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f
body=7d6a2d479ebab2b82b749d86b6f1df8a1e06b2757d795128e4ad31f25ad9e4fd
check stage0 "$image"
chmod 500 stage0
n=0
for gen in 1 2 3; do
    check "stage$n" "$image"
    "./stage$n" --audit < cli.hepta > "stage$gen" 2> "log$gen"
    check "stage$gen" "$image"
    [ "$(wc -c < "log$gen")" -eq 545800 ] || exit 70
    head -c 272888 "log$gen" > "before$gen"
    tail -c 272888 "log$gen" > "after$gen"
    check "before$gen" "$body"
    check "after$gen" "$body"
    cmp stage0 "stage$gen"
    chmod 500 "stage$gen"
    n=$gen
done
# No framing and no readback bytes in the result. Verify plain mode too.
./stage3 < cli.hepta > plain 2> diag
[ ! -s diag ] || exit 71
cmp stage0 plain
check stage3 "$image"
cat steps log1 stage1 log2 stage2 log3 stage3 plain
