"""A fixed fault schedule and a fresh supervisor process per transition."""
from pathlib import Path
from types import SimpleNamespace
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from install_author import need,pin,old,inventory

EMPTY="-"*64


def adapter(state,native=None):
    source=(HERE/"activate.sh").read_text()
    return (source.replace("@NAMES@"," ".join(state.slots["A"]))
            .replace("@POLICY@",native if native else pin(state.image[0]))
            .replace("@AUDIT@","" if native else "--audit")
            .replace("@MISSING@",EMPTY).encode())


def scenario(state):
    lines=["set -eu","export LC_ALL=C","umask 077"]
    catalog=state.slots
    names=list(catalog["A"])
    values={version:{k:EMPTY for k in names} for version in catalog}
    events=[]
    writes=[]
    def install(version,key,replacement=None):
        src,(image,text)=catalog[version][key]
        identity=pin(image)
        if replacement:
            src,identity=replacement
        path=version+"."+key
        lines.extend([f"cp {src} i-stage","chmod 500 i-stage",f"mv i-stage {path}"])
        values[version][key]=identity
        writes.append([len(events),path,src,identity])
    def copy_all(version):
        for name in names:
            install(version,name)
    def damage(version,key,mode):
        path=version+"."+key
        if mode=="replace":
            install(version,key,("A."+key,values["A"][key]))
            return
        if mode=="missing":
            lines.append("rm "+path)
        elif mode=="mode":
            lines.append("chmod 400 "+path)
        elif mode=="corrupt":
            install(version,key,("tiny.cases",state.tiny))
            return
        else:
            raise ValueError(mode)
        values[version][key]=EMPTY
        writes.append([len(events),path,mode,EMPTY])

    active=pending="-"
    def step(tag,verb,action,mode="normal"):
        nonlocal active,pending
        snapshot=["".join(row.values()) for row in values.values()]
        frame=(verb+active+pending+"".join(snapshot)).encode()
        status=48 if action=="!" else {"before":49,"after":50}.get(mode,0)
        n=len(events)
        lines.extend(["status=0",f"sh i-activate {verb} {mode} || status=$?",
                      f'[ "$status" = {status} ] || exit {100+n}',"printf '%03d' \"$status\""])
        if action=="PB":
            pending="B"
        if action.startswith("W"):
            if mode!="before":
                active=action[1]
            if mode=="normal":
                pending="-"
        if action=="UU":
            active=pending="-"
            for row in values.values():
                row.update(dict.fromkeys(names,EMPTY))
        for marker,expected in (("i-active",active),("i-pending",pending)):
            if expected=="-":
                lines.append(f"[ ! -e {marker} ] || exit 181")
            elif expected!="?":
                lines.append(f'[ "$(cat {marker})" = {expected} ] || exit 182')
        if mode=="before":
            lines.append('[ "$(cat i-next)" = B ] || exit 183')
        events.append((tag,frame,action,mode,status,active,pending))
    step("not-installed","S","!")
    step("empty-restart","R","!")
    copy_all("A")
    damage("A","compiler","missing")
    step("incomplete-install","I","!")
    install("A","compiler")
    step("initial-install","I","WA")
    step("restart-A","R","KA")
    step("duplicate-install","I","!")
    step("run-A","S","XA","full")
    step("empty-upgrade","P","!")
    copy_all("B")
    damage("B","tool-a","mode")
    step("non-executable-helper","P","!")
    install("B","tool-a")
    damage("B","scalar-c","replace")
    step("mixed-releases","P","!")
    install("B","scalar-c")
    step("unprepared-commit","C","!")
    for where in ("before","after"):
        step("prepare-"+where,"P","PB")
        step("cut-"+where,"C","WB",where)
        step("pending-"+where,"S","!")
        step("recover-"+where,"R","WA")
        step("restart-"+where,"S","XA","smoke")
    step("prepare-B","P","PB")
    damage("B","linker","corrupt")
    step("changed-between-decisions","C","!")
    step("abort-stale-B","R","WA")
    install("B","linker")
    step("stage-B","P","PB")
    step("activate-B","C","WB")
    step("restart-B","R","KB")
    step("run-B","S","XB","full")
    damage("B","tool-d","missing")
    step("missing-active-helper","S","!")
    damage("A","scalar-j","corrupt")
    step("neither-usable","R","!")
    step("rollback-unavailable","K","!")
    step("still-unavailable","S","!")
    install("A","scalar-j")
    step("repair-baseline","R","WA")
    step("after-repair","S","XA","smoke")
    install("B","tool-d")
    step("prepare-restored-B","P","PB")
    step("republish-B","C","WB")
    step("confirm-repaired-B","S","XB","smoke")
    step("explicit-rollback","K","WA")
    step("restart-rollback","R","KA")
    step("run-restored","S","XA","full")
    lines.append("printf AB > i-active")
    active="?"
    step("too-long-marker","S","!")
    step("rebuild-marker","R","WA")
    step("uninstall","U","UU")
    step("no-restart-after-removal","R","!")
    step("no-run-after-removal","S","!")
    for k in names:
        lines.append(f"[ ! -e A.{k} ] && [ ! -e B.{k} ] || exit 184")
    lines.append("[ ! -e i-next ] || exit 185")
    return ("\n".join(lines)+"\n").encode(),events,writes


def lines(state):
    result=[]
    for tag,frame,action,mode,status,active,pending in state.events:
        line=[tag,frame[:3].decode(),pin(frame),pin(frame[3:1155]),pin(frame[1155:]),action,mode,status,active+pending]
        result.append(line)
    return result
