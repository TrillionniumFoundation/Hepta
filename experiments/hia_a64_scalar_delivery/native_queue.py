"""Run the admission, HIA entry rewrite, compiler, publication and recovery as Linux processes."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from time import monotonic_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from profile_flow import make,blocks,metrics,need,pin,canonical,cold
from profile_plan import queue,events,selection


def replay_queue(s,work,stored=None):
    from cli_cases import profile
    from cross_cli import M3,CROSS
    from tools.qualify_hia_selfhost_cli import inspect_executable
    directory=work/"profile-replay"
    directory.mkdir(mode=0o700)
    pins={}
    builds=[]
    def image(name,raw):
        obj=inspect_executable(raw)
        need(obj["machine"]=="EM_X86_64" and obj["interpreter"] is None and not obj["dynamic_loader"]
             and obj["program_headers"]==["PT_LOAD_RX","PT_GNU_STACK_RW"],"standalone image")
        path=directory/name
        with path.open("xb") as f:
            f.write(raw)
        path.chmod(0o500)
        pins[name]=pin(raw)
    def build(tool,key,raw):
        path=work/tool
        identity=CROSS if tool=="x86-cross" else M3
        need(pin(path.read_bytes())==identity,"known compiler")
        p=subprocess.run([path],cwd=directory,input=raw,capture_output=True,timeout=30,env={"PATH":"","LANG":"C"})
        need(not p.stderr and not p.returncode and pin(path.read_bytes())==identity,"local build "+key)
        builds.append([tool,key,len(raw),pin(raw),len(p.stdout),pin(p.stdout)])
        return p.stdout
    image("x86-cross",(work/"x86-cross").read_bytes())
    need(pins["x86-cross"]==CROSS,"fixed ARM64 generator")
    for key,name in (("config","m0"),("terminal","m2"),("q-gate","q-gate"),("q-control","q-control")):
        src=s.q.sources[key] if key.startswith("q-") else s.subjects[key]
        arm=s.q.images[key][0] if key.startswith("q-") else s.images[key][0]
        native=build("x86-m3",key,profile(src))
        need(native==build("host",key,profile(src)) and arm==build("x86-cross",key,src),"same targets "+key)
        image(name,native)
    host=dict(config=pins["m0"],terminal=pins["m2"],gate=pins["q-gate"],control=pins["q-control"],
              compiler="./x86-cross",builder=CROSS,audit="")
    files,outputs,steps,operations=queue(s,s.q,host)
    slots=selection(s,s.q)
    need(steps+slots==s.q.steps[2:],"identical transitions after controller builds")
    for name,data in files.items():
        with (directory/name).open("xb") as stream:
            stream.write(data)
    shell=Path("/bin/sh").resolve(strict=True)
    env={"PATH":"/usr/bin:/bin","LANG":"C"}
    p=subprocess.run([shell,"q-driver"],cwd=directory,capture_output=True,stdin=subprocess.DEVNULL,timeout=120,env=env)
    body=(directory/"profile.stream").read_bytes()
    if p.returncode or p.stderr or p.stdout:
        expected=b"".join(x for _,x,_ in blocks(s,host=True,steps=steps))
        n=next((i for i,(x,y) in enumerate(zip(body,expected)) if x!=y),len(body))
        raise ValueError(("native queue",p.returncode,p.stderr[:64],len(body),n,body[n:n+32],expected[n:n+32]))
    metrics(blocks(s,host=True,steps=steps),body)
    def products():
        actual={}
        for label,(_,_,_,expected) in s.q.rows.items():
            data=(directory/(label+".artifact")).read_bytes()
            need(data==expected==(directory/(label+".out")).read_bytes(),"same publication "+label)
            if stored is not None:
                path=stored/("delivery-"+label+"-arm64")
                need(path.stat().st_mode & 0o777==0o400 and path.read_bytes()==data,
                     "inert original phone artifact "+label)
            actual[label]=[len(data),pin(data)]
        return actual
    delivered=products()
    candidate=directory/"d.artifact"
    backup=directory/"d.stashed"
    for tag,tool,frame,answer in slots:
        if frame[-64:]==pin(b"x").encode() and not backup.exists():
            candidate.rename(backup)
            candidate.write_bytes(b"x")
        elif frame[-64:]!=pin(b"x").encode() and backup.exists():
            backup.replace(candidate)
        p=subprocess.run([shell,"q-worker","verify"],cwd=directory,capture_output=True,timeout=30,
                         stdin=subprocess.DEVNULL,env=env)
        need(p.returncode==0 and not p.stderr and p.stdout==answer,"same candidate pairing "+tag)
    stream=(directory/"profile.stream").read_bytes()
    metrics(blocks(s,host=True,steps=steps+slots),stream)
    need(products()==delivered and all(pin((directory/k).read_bytes())==v for k,v in pins.items()) and
         all((directory/k).read_bytes()==v for k,v in files.items()),"unchanged programs and products")
    return dict(images=pins,builds=builds,delivered=delivered,shell=pin(shell.read_bytes()),events=events(steps+slots),
                adapter=pin(files["q-worker"]),driver=pin(files["q-driver"]),operations=operations,
                stream=[len(stream),pin(stream)])


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    compiler=Path(sys.argv[2]).resolve()
    os.umask(0o077)
    s,meta=make(root)
    print("plan",pin(canonical(meta)),meta["inventory"]["driver"],len(meta["events"]),flush=True)
    from cli_cases import profile
    from cross_cli import M3,CROSS
    need(pin(compiler.read_bytes())==M3,"known compiler")
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        for name,source in (("host",None),("x86-m3",(root/"examples/hia_bootstrap/selfhost.hepta").read_bytes()),
                            ("x86-cross",cold.files()["cli.hepta"])):
            raw=compiler.read_bytes() if source is None else subprocess.run([compiler],input=profile(source),
                    capture_output=True,cwd=work,check=True,timeout=30,env={"PATH":"","LANG":"C"}).stdout
            need(pin(raw)==(CROSS if name=="x86-cross" else M3),"verified bootstrap")
            (work/name).write_bytes(raw)
            (work/name).chmod(0o500)
        print(replay_queue(s,work)["stream"])
