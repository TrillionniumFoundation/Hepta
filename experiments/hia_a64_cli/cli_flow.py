"""Generate the phone schedule and check every response before retaining inert products."""
from pathlib import Path
from struct import pack,unpack_from
from cli_seed import pin,canonical,need,IMAGE,TEXT

HEADER = r'''set -eu
umask 077
export LC_ALL=C
check() {
    mark=$(sha256sum "$1") || exit 80
    got=$(printf '%s\n' "$mark" | cut -c1-64)
    [ "$got" = "$2" ] || exit "$3"
}
case "$1" in
    badseed|badchild|full) ;;
    *) exit 81 ;;
esac
check ../source/stage3 @IMAGE@ 90
if [ "$1" = badseed ]; then
    check ../source/stage3 @ZERO@ 91
    exit 83
fi
'''
EXPORT = ("restored","selfhost","echo","partition","arm64_encoding","arm64_scalar_packet",
          "arm64_scalar_lowering","arm64_object_container","x86-m3","x86-partition","x86-cross")


def recipe(s):
    lines = [HEADER.replace("@IMAGE@",IMAGE).replace("@ZERO@","0"*64)]
    files = {}
    locations = {}
    outputs = {"response","side","normal","diagnostic","assembled"}

    def store(data):
        key = pin(data)
        if key not in locations:
            filename = "i"+str(len(locations))
            files[filename] = data
            locations[key] = filename
        return locations[key]

    seen = {"stage3":"../source/stage3"}
    for i,(label,key,n,identity,cap,status,rc,size,expected,plain) in enumerate(s.rows):
        flags,parts = s.trials[label]
        init = " ".join(flags)
        if parts:
            lines.append(": > assembled")
            for part in parts:
                if isinstance(part,bytes):
                    lines.append("cat "+store(part)+" >> assembled")
                else:
                    other,at,count = part
                    lines.append(f"tail -c +{at+1} {seen[other]} | head -c {count} >> assembled")
            wire = "assembled"
        elif label.startswith("plan-"):
            original = store(s.raw[label][1:])
            lines.extend([r"printf '\004' > assembled","cat "+original+" >> assembled"])
            wire = "assembled"
        else:
            wire = store(s.raw[label])
        exe = seen[key]
        if key!="stage3":
            exe = "./"+exe
        check = f"check {exe} "+pin(s.images[key][0])+" 84"
        wirecheck = f"check {wire} {identity} 85"
        lines.extend([check,wirecheck,"status=0",
                      f"{exe} --audit {init} < {wire} > response 2> side || status=$?",
                      'if [ "$1" = full ]; then printf "%04d%03d" '+str(i)+' "$status"; fi',
                      '[ "$status" = '+str(status)+' ] || exit 86',
                      "check response "+expected+" 87",
                      f'[ "$(wc -c < response)" -eq {size} ] || exit 88'])
        if i==0:
            lines.append('if [ "$1" = badchild ]; then')
            lines.extend(["    check response "+"0"*64+" 92","    exit 89","fi"])
        if plain:
            lines.extend([f"{exe} {init} < {wire} > normal 2> diagnostic",
                          "[ ! -s diagnostic ] && cmp response normal || exit 93"])
        lines.extend([check,wirecheck,"cat side response"])
        if label in s.saved or label in s.images:
            name = "m"+str(i)
            seen[label] = name
            lines.append("mv response "+name)
            outputs.add(name)
            if label in s.images:
                lines.append("chmod 500 "+name)
    files["driver"] = ("\n".join(lines)+"\n").encode()
    need(all(b"\x7fELF" not in part for part in files.values()),"text and input upload only")
    return files,outputs


def inventory(s,files):
    return dict(roles=s.role_pin,tasks=pin(canonical(s.rows)),subjects=pin(canonical(s.docs)),
                objects={k:pin(raw) for k,raw in s.objects.items()},
                uploads=pin(canonical({k:pin(v) for k,v in files.items()})),
                driver=pin(files["driver"]),files=len(files),upload_bytes=sum(map(len,files.values())))


def verify(s,raw):
    clocks = []
    pos = 0
    chosen = {}
    for i,(label,key,n,identity,cap,status,rc,size,expected,plain) in enumerate(s.rows):
        title = f"{i:04d}{status:03d}".encode()
        need(raw[pos:pos+7]==title,"process "+label+" at "+str(i))
        pos += 7
        text = s.images[key][1]
        ns,flag = 0,0
        if status!=69:
            need(raw[pos:pos+len(text)]==text,"loaded before "+label)
            pos += len(text)
            if status!=74:
                got,ns,flag = unpack_from("<3Q",raw,pos)
                pos += 24
                need(got==rc and 0<ns<20000000000 and flag in (0,1),"ABI "+label)
                need(raw[pos:pos+len(text)]==text,"loaded after "+label)
                pos += len(text)
        clocks.append([ns,flag])
        output = raw[pos:pos+size]
        pos += size
        need(len(output)==size and pin(output)==expected and
             (s.expected[label] is None or output==s.expected[label]),"exact response "+label)
        if label in EXPORT:
            chosen[label] = output
        if label.startswith("arm64_object_container-") and not status:
            name = label.removeprefix("arm64_object_container-")
            need(output[8:]==s.objects[name],"exact scalar object")
    need(pos==len(raw) and tuple(sorted(chosen))==tuple(sorted(EXPORT)),"all native outputs")
    return clocks,chosen


def report(s,files,clocks,chosen):
    return dict(plan=inventory(s,files),samples=clocks,
                exports={k:[len(v),pin(v)] for k,v in chosen.items()})


def rebuild(s,clocks,external):
    data = bytearray()
    for i,(event,pair) in enumerate(zip(s.rows,clocks,strict=True)):
        name,key,n,identity,cap,status,rc,size,expected,plain = event
        data.extend(f"{i:04d}{status:03d}".encode())
        if status!=69:
            text = s.images[key][1]
            data.extend(text)
            if status!=74:
                data.extend(pack("<3Q",rc,*pair))
                data.extend(text)
        output = s.expected[name]
        if output is None:
            output = external[name]
        data.extend(output)
    return data
