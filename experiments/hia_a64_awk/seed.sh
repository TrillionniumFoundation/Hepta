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
check machine.awk 8767ee9e9b4eeaa8c4b4c0821d23ef052dd0e6a85a5c160d70be19ed7ddfbdda
check cold.hepta ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6
awk -f lower.awk cold.hepta > translated.awk
check translated.awk 8635c9939c0e406167c6268f7cec7b05f95de61a5acd4c74ed7578cbdd7a42a1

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
[ "$(awk -f machine.awk -f alignment.awk cold.hepta)" = A ] || exit 64

# An unrecognized operator, insufficient execution budget and invalid
# request mode must each fail before any HIA output can be accepted.
printf '%s\n' 'hia-asm.v1 hepta.hia.program.v9 bad' \
  'fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)' \
  'block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)' '  v3:u32 = unsupported(v1)' '  ret(v3)' end > invalid.hia
rc=0
awk -f lower.awk invalid.hia > invalid.awk || rc=$?
[ "$rc" = 61 ] || exit 67
rc=0
awk -v budget=1 -f machine.awk -f translated.awk cold.hepta > exhausted || rc=$?
[ "$rc" = 62 ] && [ ! -s exhausted ] || exit 68
rc=0
awk -v mode=4 -f machine.awk -f translated.awk cold.hepta > refused || rc=$?
[ "$rc" = 63 ] && [ ! -s refused ] || exit 69

# Pure-source first executable. No executable or pre-lowered input.
awk -v proof=steps -f machine.awk -f translated.awk cold.hepta > stage0
check steps cfeac3bb95c357fcfcfc5ac4f0ccbfc88e5e3b03082aa6a0d5fc8924eee1fdbb
image=4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f
body=168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5
wire=9d29e213ff081401f6d3385e92c5fea9fb977eabea36a96ee26fe58a3a4f3c85
check stage0 "$image"
chmod 500 stage0

# Construct the complete single-input observation request on Android.
awk -v bytes="$(wc -c < cold.hepta)" '
function little(x,n) {
    while (n-- > 0) {
        printf "%c",x%256
        x = int(x/256)
    }
}
BEGIN {
    little(1,4)
    little(40+bytes,4)
    little(1048576,4)
    little(1048576,4)
    little(0,8)
    printf "HIA64CF1"
    little(0,24)
    little(bytes,8)
}' > request
cat cold.hepta >> request
check request "$wire"
chmod 400 request
n=0
for gen in 1 2 3; do
    check "stage$n" "$image"
    "./stage$n" < request > "reply$gen"
    [ "$(wc -c < "reply$gen")" -eq 872520 ] || exit 70
    head -c 272408 "reply$gen" > "before$gen"
    tail -c 272408 "reply$gen" > "after$gen"
    check "before$gen" "$body"
    check "after$gen" "$body"
    tail -c +272433 "reply$gen" | head -c 327680 > "stage$gen"
    check "stage$gen" "$image"
    cmp stage0 "stage$gen"
    chmod 500 "stage$gen"
    n=$gen
done
check request "$wire"
cat steps
cat reply1 reply2 reply3
