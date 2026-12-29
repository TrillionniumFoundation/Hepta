"""Exercise explicit u32le and unmodified byte-count entries on the same boot and selectors."""
from pathlib import Path
from struct import pack
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from scalar_adapter import RECOVERY,adapt,render,UNSIGNED,BUFFER,need,pin
import recovery_flow as previous
from recovery_plan import canonical,cold,flow,scalar

BASE="26b88cce87b91ae8349b10e883d4b5583a43ee84fe339b691717a9dcedf596af"
WORDS=(0,1,65535,1048576,1048577,2147483648,4294967294,4294967295)
RUN=r'''call_entry() {
    app=$1
    identity=$2
    input=$3
    shift 3
    [ "$(digest "$app")" = "$identity" ] || exit 170
    checked=0
    plain=0
    "./$app" --audit "$@" < "$input" > u32.audit.out 2> u32.audit || checked=$?
    "./$app" "$@" < "$input" > u32.plain.out 2> u32.err || plain=$?
    [ ! -s u32.err ] && [ "$plain" = "$checked" ] || exit 171
    cmp u32.audit.out u32.plain.out || exit 172
    [ "$(digest "$app")" = "$identity" ] || exit 173
    printf '%03d%03d' "$checked" "$plain" >> u32.stream
    cat u32.audit u32.audit.out u32.plain.out >> u32.stream
}
'''


def make(root):
    s,legacy=previous.make(root)
    need(pin(canonical(legacy))==BASE,"original delivery and recovery")
    import cli
    stage=s.stage
    sources={"A":stage.src["A"],"B":stage.src["B"],"W":render(UNSIGNED),"E":render(BUFFER)}
    need(all(adapt(source)==source for source in sources.values()),"byte count profile is unchanged")
    selected={key:adapt(source,result="bytes" if key=="E" else "u32le") for key,source in sources.items()}
    images={key:cli.product(source) for key,source in selected.items()}
    files,outputs=s.package
    original=files["driver"]
    need(original.endswith(stage.driver),"original state machine")
    boot=[": > u32.stream"]
    for key,source in selected.items():
        path="entry-"+key
        files[path+".hepta"]=source
        outputs.add(path)
        boot.extend([f"check {path}.hepta {pin(source)} 174",f"check ../source/stage3 {cold.IMAGE} 175",
                     f"../source/stage3 --audit < {path}.hepta > {path} 2> u32.audit",
                     f"check {path} {pin(images[key][0])} 176","chmod 500 "+path,
                     "cat u32.audit "+path+" >> u32.stream"])
    outputs.update(("u32.stream","u32.audit","u32.audit.out","u32.plain.out","u32.err","u32.over"))
    # The HIA selector still chooses A/B. Exercise both the existing scalar ABI
    # and the matching byte-count entry using the same file in that process.
    marker=b'        cat scalar.audit scalar.out\n'
    need(files["slot.sh"].count(marker)==1,"raw scalar observations preserved")
    step=f'''        case "$action" in
            XA) call_entry entry-A {pin(images["A"][0])} "$2" ;;
            XB) call_entry entry-B {pin(images["B"][0])} "$2" ;;
        esac
'''
    files["slot.sh"]=RUN.encode()+files["slot.sh"].replace(marker,marker+step.encode())
    # Keep an independent plain byte echo and its documented cursor variant.
    post=[RUN,"digest() { mark=$(sha256sum \"$1\"); printf '%.64s' \"$mark\"; }"]
    tests=[]
    def add(name,key,raw,body,rc,flag=0,status=0,option="",sample=None):
        tests.append((name,key,raw,body,rc,flag,status,option))
        if sample is not None:
            return
        if status==74:
            path="u32.over"
            need(raw==stage.samples["capacity"]+stage.samples["one"],"over-capacity input")
            post.append("cat data-capacity data-one > u32.over")
        else:
            path="probe-"+name
            files[path]=raw
        post.append(f"call_entry entry-{key} {pin(images[key][0])} {path} {option}".rstrip())
    for name,frame,action,status,sample,value in stage.rows:
        if value is None:
            continue
        key=action[1]
        raw=stage.samples[sample]
        need(scalar(raw,key)==value,"same scalar "+name)
        add(name,key,raw,pack("<I",value),4,sample=sample)
    need(len(tests)==22,"all raw returns")
    for i,value in enumerate(WORDS):
        raw=pack("<I",value)
        add("word-"+str(i),"W",raw,raw,4)
    echo=bytes(range(65))+b"\0\xff"
    add("ordinary","E",echo,echo,len(echo))
    add("cursor","E",echo,echo,0,option="--cursor=67")
    add("short-buffer","E",echo,b"",4294967294,flag=1,status=75,option="--cursor=66")
    add("short-scalar","A",echo,b"",4294967294,flag=1,status=75,option="--cursor=3")
    add("invalid-arg","B",echo,b"",None,flag=None,status=69,option="--scalar")
    add("oversize","A",stage.samples["capacity"]+b"\0",b"",None,flag=None,status=74)
    post.append("cat u32.stream")
    files["driver"]=(original[:-len(stage.driver)]+("\n".join(boot)+"\n").encode()
                     +stage.driver+("\n".join(post)+"\n").encode())
    need(all(b"\x7fELF" not in data for data in files.values()),"no executable inputs on phone")
    s.typed=SimpleNamespace(tests=tests,images=images,sources=selected)
    rows=[[name,key,len(raw),pin(raw),body.hex(),rc,flag,status,opt]
          for name,key,raw,body,rc,flag,status,opt in tests]
    return s,dict(schema="hepta.hia.scalar-cli-plan.v1",recovery=BASE,tests=rows,
                  programs={k:[pin(sources[k]),len(src),pin(src),len(images[k][1]),pin(images[k][1]),
                               len(images[k][0]),pin(images[k][0])] for k,src in selected.items()},
                  inventory=flow.inventory(s,files),slot=pin(files["slot.sh"]))


if __name__=="__main__":
    s,meta=make(Path(sys.argv[1]).resolve())
    print("PLAN",pin(canonical(meta)),meta["inventory"]["driver"],len(s.typed.tests))
    print(meta["programs"])
