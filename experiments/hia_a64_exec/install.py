"""Stage two independently verified private installations. Never select a partial or altered file."""
from cli_seed import need,pin,canonical
import cli_flow as base

TRIALS = (("badseed",91),("badchild",92),("full",0),("interrupt",101),("premature",102),
          ("publish",0),("damage",103),("active",0),("restore",0),("replay",0))
BANKS = ("next","active","replay")
PREFIX = r'''set -eu
umask 077
export LC_ALL=C
check() {
    mark=$(sha256sum "$1") || exit 80
    got=$(printf '%s\n' "$mark" | cut -c1-64)
    [ "$got" = "$2" ] || exit "$3"
}
uid=$(id -u)
check_one() {
    test -f "$1" && test ! -L "$1" || exit "$3"
    test "$(stat -c '%a:%h:%u' "$1")" = "500:1:$uid" || exit "$3"
    check "$1" "$2" "$3"
}
put() {
    check_one "$1" "$3" 104
    if [ ! -e "next/$2" ]; then
        cp "$1" "next/$2"
        chmod 500 "next/$2"
    fi
    check_one "next/$2" "$3" 105
}
verify() {
    test -d "$1" && test ! -L "$1" || exit "$2"
    test "$(stat -c '%a:%u' "$1")" = "700:$uid" || exit "$2"
    test "$(ls -A "$1" | wc -l)" -eq 15 || exit "$2"
'''


def recipe(s):
    files,outputs = base.recipe(s)
    lines = files.pop("driver").decode().splitlines()
    mapping = {row[0]:"m"+str(i) for i,row in enumerate(s.rows) if row[0] in s.deploy}
    first = "./"+mapping[s.rows[s.cutoff][1]]
    boundary = next(i for i,v in enumerate(lines) if v.startswith("check "+first+" "))
    files["build"] = ("\n".join(lines[:boundary])+"\n").encode()
    runs = "\n".join(lines[boundary:])+"\n"
    verify,put = [],[]
    for label,source in mapping.items():
        digest = s.deploy[label][-1]
        verify.append(f'    check_one "$1/{label}" {digest} "$2"')
        put.append(f"put {source} {label} {digest}")
        runs = runs.replace("./"+source+" ",f'"./$bank/{label}" ')
    need("check ./m" not in runs and '2> side' in runs and len(mapping)==15,"installed paths")
    selected = next(iter(mapping))
    bad = "next/"+selected
    script = [PREFIX,*verify,"}",'case "$1" in',
              "interrupt)","    mkdir -m 700 next",*put[:7],
              '    test ! -e active && test ! -e replay || exit 109',"    exit 101","    ;;",
              "premature)",'    test ! -e active || exit 109',"    verify next 102","    exit 109","    ;;",
              "publish)","    test ! -e active || exit 109",*put,"    verify next 106",
              "    mv next active","    verify active 107","    exit 0","    ;;",
              "damage)","    verify active 107","    mkdir -m 700 next",*put,"    verify next 106",
              "    chmod 600 "+bad,"    printf X >> "+bad,"    chmod 500 "+bad,
              "    verify next 103","    exit 109","    ;;",
              "restore)","    verify active 107","    test ! -e replay || exit 109",
              "    rm "+bad,*put,"    verify next 106","    mv next replay","    verify replay 107",
              *[f"    cmp active/{k} replay/{k}" for k in mapping],
              "    exit 0","    ;;",
              'active|replay) bank="$1"; verify "$bank" 108; set -- full ;;',
              "*) exit 109 ;;","esac",runs,'verify "$bank" 108']
    files["install"] = ("\n".join(script)+"\n").encode()
    need(not any(b"\x7fELF" in f for f in files.values()),"no host binary input")
    return files,outputs


def inventory(s,files):
    return dict(roles=s.role_pin,subjects=pin(canonical(s.docs)),tasks=pin(canonical(s.rows)),
                objects={k:pin(raw) for k,raw in s.objects.items()},files=len(files),
                uploads=pin(canonical({k:pin(v) for k,v in files.items()})),
                upload_bytes=sum(map(len,files.values())),install=pin(files["install"]),build=pin(files["build"]),
                staged=s.cutoff,images=s.deploy,reference_steps=s.steps)


def decode(s,raw):
    need(sorted(raw)==["active","full","replay"],"physical outputs")
    from cli import bind
    parse = bind(base.verify,EXPORT=tuple(s.deploy))
    a,first = parse(s,raw["full"]+raw["active"])
    b,second = parse(s,raw["full"]+raw["replay"])
    need(a[:s.cutoff]==b[:s.cutoff] and first==second and
         all(first[k]==s.images[k][0] for k in s.deploy),"package readback")
    need(sum(x[0]!=y[0] for x,y in zip(a[s.cutoff:],b[s.cutoff:],strict=True))>=35,"fresh processes")
    cut = sum(7+24+2*len(s.images[row[1]][1])+row[7] for row in s.rows[:s.cutoff])
    need(cut==len(raw["full"]),"build/install boundary")
    return a+b[s.cutoff:]


def reconstruct(s,samples,stats):
    a = samples[:len(s.rows)]
    b = samples[:s.cutoff]+samples[len(s.rows):]
    cut = stats["full"]["bytes"]
    wire1 = base.rebuild(s,a,{})
    wire2 = base.rebuild(s,b,{})
    raw = dict(full=wire1[:cut],active=wire1[cut:],replay=wire2[cut:])
    for k,v in raw.items():
        need(len(v)==stats[k]["bytes"] and pin(v)==stats[k]["sha256"],"complete physical stream "+k)
    need(decode(s,raw)==samples,"independent execution records")
