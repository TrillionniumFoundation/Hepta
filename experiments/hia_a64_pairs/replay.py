"""Pair x86-64 and ARM64 execution of 22 previously unexercised HIA programs."""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import platform
import runpy
from struct import pack
import subprocess
from tempfile import TemporaryDirectory

LOCK = "489376b80779002d5b42a3d20cc21fb178197e4c6b765d129000c3051345c4c7"
EXECUTION = "5261a3d4257e4dfcca5d70a838a965dfb1bb3a065692db794b54bfffee1ca80d"
BORROWED = "a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb"
STATUS = "e59417af2455d5f5164eef1b4202a401eff5dae67e0289fd31504bf51505d466"
QEMU = "73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"
PART = "e185415ed5a4dfacecb6835e868d0a29412a486120fca6eebc52bd2d34084f31"
CAP = 1 << 20


def pin(data):
    return sha256(data).hexdigest()


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def checked(file, digest):
    data = file.read_bytes()
    need(pin(data) == digest, "identity "+file.name)
    return data


def record(data):
    return [len(data),pin(data)]


def words(*fields):
    return pack("<"+"Q"*len(fields), *fields)


def entry(data):
    first, rest = data.split(b"\n", 1)
    return first.rsplit(b" ", 1)[0]+b" selfhost_exec\n"+rest


def transport(data):
    return b"HIAFLT01"+words(len(data))+data


def packages():
    """Original controls.py input order and independent binary oracle."""
    chunk, maximum = 1<<19, 1<<26
    names = b"hia-compiler hia-mcp-service hia-native hia-pack hia-planner hia-release hia-select hia-writer".split()
    header = b"HIAREL01"+words(8,0)
    overhead = len(header)+sum(24+len(name) for name in names)
    prefix = b"\x7fELF\x02\x01\x01"
    sizes0 = [64]*8

    def frame(i=0, off=0, sizes=sizes0, data=prefix+bytes(57)):
        return "".join(f"{k:08d}" for k in [i,off,*sizes]).encode()+data

    for i,name in enumerate(names):
        for n in (64,65,71,72,chunk-1,chunk,chunk+1,chunk+7,2*chunk):
            sizes = sizes0.copy()
            sizes[i] = n
            data = (prefix+bytes(range(256))*(n//256+1))[:n]
            for off in range(0,n,chunk):
                payload = data[off:off+chunk]
                lead = header if not i and not off else b""
                member = b"" if off else words(len(name),0o500,n)+name
                yield f"{i}-{n}-{off}", frame(i,off,sizes,payload), lead+member+payload
    end = maximum-overhead-7*64
    yield "limit",frame(sizes=[64,end]+[64]*6),header+words(len(names[0]),0o500,64)+names[0]+frame()[80:]
    bad = {"empty":b"", "short":frame()[:80], "prefix":frame()[:79], "role":frame(8), "negative":frame(-1),
           "end":frame(0,chunk), "unaligned":frame(0,1,[65]+[64]*7), "large":frame(0,99999999),
           "missing":frame()[:-1], "extra":frame()+b"0", "magic":frame(data=bytes(64)),
           "class":frame(data=prefix[:4]+b"\x01"+prefix[5:]+bytes(57)),
           "capacity":frame(sizes=[64,end+1]+[64]*6), "oversize":frame(data=prefix+bytes(chunk-6)),
           "short-body":frame(sizes=[chunk+1]+[64]*7), "short-tail":frame(0,chunk,[chunk+65]+[64]*7),
           "long-tail":frame(0,chunk,[chunk+63]+[64]*7)}
    for i in range(10):
        at = i*8+7
        bad["digit-"+str(i)] = frame()[:at]+b":"+frame()[at+1:]
    for i in range(8):
        for size in (0,63,maximum+1):
            sizes = sizes0.copy()
            sizes[i] = size
            bad[f"size-{i}-{size}"] = frame(sizes=sizes)
    for name,data in bad.items():
        yield name,data,b""


def replay(args, tmp):
    root = args.root.resolve(strict=True)
    ex = root/"experiments"
    base = root/"examples/hia_bootstrap"
    driver = ex/"hia_a64_driver"
    docs = json.loads(checked(driver/"explicit.json",LOCK))
    previous = json.loads(checked(driver/"execution.json",EXECUTION))
    prefixes = ("hia_direct", "hia_mcp_release/", "hia_agent_rebuild/", "hia_store_current/",
                "hia_partition", "hia_native_partition/")
    wanted = {s for s in previous["remaining"] if s.removeprefix("experiments/").startswith(prefixes)}
    need(len(wanted) == 22 and len(previous["remaining"]) == 61,"baseline")
    qemu = args.qemu.resolve(strict=True)
    checked(qemu, QEMU)
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "x86-64 Linux")
    traces, ids, compiled, selected = [], {}, [], {}

    def install(name, data, digest):
        need(pin(data) == digest,"install only fixed images")
        path = tmp/name
        with path.open("xb") as stream:
            stream.write(data)
        path.chmod(0o500)
        ids[path] = digest
        return path

    def go(tool, data, arm=False):
        checked(tool, ids[tool])
        p = subprocess.run([qemu,tool] if arm else [tool], cwd=tmp, env={"PATH":""}, input=data,
                           capture_output=True, timeout=60)
        need(not p.stderr and 0 <= p.returncode <= 255 and len(p.stdout) <= CAP, "invocation "+tool.name)
        return p.returncode, p.stdout

    borrowed = install("borrowed",args.borrowed.read_bytes(), BORROWED)
    assembler = install("status", args.status.read_bytes(), STATUS)
    support = {"experiments/hia_direct_bundle/transport.hepta"}
    for i,r in enumerate(docs["rows"]):
        path = r["path"]
        if path not in wanted | support:
            continue
        data = checked(root/path,r["sha256"])
        paths = []
        for arch in ("x86","arm"):
            meta = r[arch]
            need(meta["file"] == f"{i}-{arch}", "file names")
            image = checked(args.images/meta["file"],meta["sha256"])
            paths.append(install(meta["file"], image, meta["sha256"]))
        status, candidate = go(assembler,data,True)
        need(status == 0 and candidate == image[:240]+assembler.read_bytes()[240:704]+image[704:],
             "only the reviewed ARM startup segment may change "+path)
        paths.append(install(str(i)+"-status",candidate,pin(candidate)))
        selected[path.removeprefix("experiments/").removesuffix(".hepta")] = (path,paths)
    need(len(selected) == 23, "all selected images")

    def pair(program,label,data,expected,status=0):
        path, (x,old,new) = selected[program]
        code, output = go(x,data)
        a, prior = go(old,data,True)
        b, actual = go(new,data,True)
        need(code == b == status and a == (2 if status == 3 else status)
             and prior == output == actual and (output == expected if isinstance(expected,bytes) else pin(output) == expected),
             str((path,label,status,code,a,b,pin(output))))
        need((code==0) == bool(output), "nonempty positive or empty refusal")
        traces.append(dict(path=path, label=label, input=record(data), output=record(output),
                           x86=code, original_arm=a, status_arm=b))
        return output

    def compile_input(label,compiler,source,digest=None):
        code, output = go(compiler,source)
        need(code == 0 and output and (digest is None or pin(output) == digest),"input generation "+label)
        compiled.append(dict(name=label, tool=ids[compiler], input=record(source), output=record(output)))
        return output

    # The historical v95 outputs in hia_direct_store/build.sh differ from
    # ordinary compiler output. Repeat the source bootstrap and check G0-G3.
    v95 = checked(base/"agent_store_compiler_v95.hepta","4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359")
    wire = pair("hia_direct_controller/frame","v95", b"P"+v95,entry(v95))
    need(pin(wire) == "a738e64f67ed0b561f3d0dbd1157e9e7827ed4d6fa514936aa957911f59caad5", "v95 entry")
    old = borrowed
    for i in range(4):
        expected = ("f673555037c17601fa7c5e8e13829271c55580cfbcd782a2decfe3dd1767166e" if i == 0 else
                    "e302968ba573e5f4e7e04a18e90881b0af0dcb40076f5300f131dc676db63255")
        key = "g"+str(i)
        old = install(key,compile_input(key,old,wire,expected),expected)

    # Original role inputs and manifest digests.
    for role in range(4):
        name = "hia_direct_companions/companion" if role < 2 else "hia_direct_artifacts/artifact_frame"
        pair(name,str(role),str(role).encode(),words(role))
    first = "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"
    manifests = [
        ("hia_direct_artifacts/helper","79cae843c3fa7080805b283be88eacaa9ef3cd735614aaa5cbfc6b31a9ec3997",
         "e418b275005ab2a48a582c1ef3d67d31cefad32d41317ba0e675923442482af4",
         "4a2b53cad3ad43ddc5c28b34bb7e93099b291dc52da2ca84ba7140ff411ecd28"),
        ("hia_store_current/codec","0ce9b620ae71bc0771323b6f17de7fa59e65885538a6b6d65980f307506375e7",
         "141e8714639e7f20fcad2a4247012e819eede4703dbe33a24a827efe19139877",
         "3c052b120961811479859ff54ef1424291266ed038cce217f343a3170af026e5"),
    ]
    for name,d1,d2,digest in manifests:
        data = bytes.fromhex(first+d1+d2)
        pair(name,"manifest",data,digest)
        pair(name,"short",data[:-1],b"",2)
    controller = ex/"hia_direct_controller"
    prior = json.loads((controller/"original.json").read_bytes())["files"]
    current = json.loads((controller/"products.json").read_bytes())["products"]
    pins = {k:current[k]["sha256"] if k in current else prior[k] for k in sorted(prior)}
    data = bytes.fromhex("".join(pins.values()))
    need(pin(data) == "70a47a18487a0faba36037d36305f2bedf51716f8b7b7d20ef649d5d58c4cb6a","controller pins")
    pair("hia_direct_controller/manifest", "19 members", data,
         "9a9e77ad95c8ef1211b41888d9b16630ea3099d20ea0eba6f426149172c7cf7e")
    names = checked(controller/"packers.list","511a07ad38e08d83ffd6c2af4de7fa826dc6e5cd52bda37fcac53a0ff192f613")
    for line in names.decode().splitlines():
        name,source,_ = line.split()
        pair("hia_direct_controller/frame",name,b"P"+(base/(name+".hepta")).read_bytes(),source)

    # Original transport framing and historical application pin lists.
    def wrapped(name,label,raw,digest):
        data = pair("hia_direct_bundle/transport",label,raw,transport(raw))
        pair(name,label,data,digest)

    bundle = ex/"hia_direct_bundle"
    built = checked(bundle/"built.sha256","6d3d6edb0f0e9e9a250b893565b2242bf0e31e1cd74d93eabc601fcb2b5e08ae")
    table = {k:h for h,k in (line.split() for line in built.decode().splitlines())}
    for key,name in [("audit","mcp_request_audit_packer"),("bridge","mcp_job_bridge_packer"),
                     ("framer","framer"),("hash","sha256"),("service","mcp_service_packer")]:
        program = (bundle if key=="framer" else base)/(name+".hepta")
        raw = compile_input(name,borrowed,program.read_bytes())
        need(pin(transport(raw)) == table[key+".frame"],"original transport payload")
        wrapped("hia_direct_bundle/"+key+"_filter",name,raw,table[key+".cmd"])
    units = checked(ex/"hia_direct_companions/units.list","5b1b18ac6dd18b63981c8b9c5ebca8c40c6537680de06cbb5e7a1461baa82c8d")
    companions = {
        "adapters":("adapter","f01d3e8f5afde1098ac772921da95c4fa702b095096f4e9823579e0f18eea4d9"),
        "link":("link","5e3e4ca1cef66d53d4319e5ebe317d040cb9580841e662aafe08f8325fac5c5a"),
        "embed":("packer","637863ab8a426cd91421ece7a979b90e2b30b6d6d5e168ad4a4e885046d3b4e1"),
        "batch":("packer","8ea2cc5e981bb704a5c31c9086156c7d95ce1764e39e3ae3235464ad8f469cf6"),
        "init":("packer","54172dae9dfa1f3bd797fbdeaaf13a3e78404f5b2207d117c1ec7ef50fc58bc5"),
    }
    for line in units.decode().splitlines():
        key,file,size,digest = line.split()
        if key in companions or key == "namespace":
            raw = compile_input(key,borrowed,(base/file).read_bytes(),digest)
            need(len(raw) == int(size),"companion input extent")
            if key == "namespace":
                pair("hia_direct_companions/companion","init",b"I"+raw,
                     "e653ac40b2ef22c184cae7a5e1b517a7866059bcf38e0ff0a0506616416d8e2e")
            else:
                role,expected = companions[key]
                wrapped("hia_direct_companions/"+role+"_filter",key,raw,expected)
    units = checked(ex/"hia_direct_store/units.list","8e9325b6cdf5ece01d9d32966fb9477d1bcd6806ea0c8f5292b576022ed94535")
    for line in units.decode().splitlines():
        tag,key,file,digest,packet,_ = line.split()
        raw = compile_input(key,old,(base/"agent_store"/file).read_bytes(),digest)
        pair("hia_direct_store/store_frame",key,tag.encode()+raw,packet)
    word = compile_input("word_filter",old,(base/"agent_store/word_filter.hepta").read_bytes(),
                         "76246c0965ad1bdf58e94b598f187a9b969405f1cf1788e297ed2067856197e5")
    wrapped("hia_direct_store/store_filter","word_filter",word,
            "b0b43893fe98aeee0eec6bedb7d08a8519bd322367513f9eac9266fba571dfb4")
    rebuild = "hia_agent_rebuild/agent_rebuild"
    for key,prefix in (("selfhost",b"S"),("agent_stdio_packer",b"P")):
        data = (base/(key+".hepta")).read_bytes()
        pair(rebuild,key,prefix+data,entry(data))
    items = [b"one", b"two", b"\0", b"x"*64]
    joined = b"".join(pair(rebuild,"record"+str(i),b"L"+d,words(len(d))+d) for i,d in enumerate(items))
    for profile in range(3):
        pair(rebuild,"profile"+str(profile),str(profile).encode()+joined,
             b"HIAAGNT2"+words(*map(len,items),profile)+b"".join(items))
    for tag,magic,num in ((b"R",b"HIAINS01",2),(b"T",b"HIASPK01",3)):
        pieces = [b"a",b"\x01\x00\xff",bytes(range(32))][:num]
        pair("hia_agent_rebuild/release_rebuild",tag.decode(),
             tag+b"".join(words(len(p))+p for p in pieces), magic+words(*map(len,pieces))+b"".join(pieces))
    pair(rebuild,"exact capacity",b"L"+bytes(CAP-8),words(CAP-8)+bytes(CAP-8))
    pair(rebuild,"capacity+1",b"L"+bytes(CAP-7),b"",3)
    pair("hia_direct_bundle/transport","exact capacity",bytes(CAP-16),transport(bytes(CAP-16)))
    pair("hia_direct_bundle/transport","capacity+1",bytes(CAP-15),b"",2)
    pair("hia_direct_bundle/hash_filter","capacity+1",transport(bytes(CAP-488)),b"",3)

    # All 97 accepted requests and 51 refusals from the original release suite.
    digest = sha256()
    for label,data,expected in packages():
        result = pair("hia_mcp_release/pack",label,data,expected,0 if expected else 2)
        digest.update(label.encode()+bytes([0 if expected else 2])+sha256(data).digest()+sha256(result).digest())
    need(digest.hexdigest() == "986cf9d10164a73c9ef86863cc32733acb63781fc1067707df1c47f7091116c3",
         "original package controls transcript")

    ref = ex/"hia_partition_compare/reference.py"
    checked(ref,PART)
    corpus = runpy.run_path(str(ref))["corpus"](root)

    def partition(key):
        for name,data,oracle,_ in corpus:
            pair(key,name,data,oracle)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(partition,("hia_native_partition/partition","hia_partition_fast/partition",
                                 "hia_partition_next/fused")))
    for file,identity in ids.items():
        checked(file,identity)
    checked(qemu,QEMU)
    need(set(tmp.iterdir()) == set(ids),"unexpected child files")
    passed = {row["path"] for row in traces if row["output"][0] and row["x86"] == 0}
    need(passed == wanted | support,"all 22 programs produced bytes")
    return dict(schema="hia.experimental.a64-pairs.v1",status="PASS",execution="Linux x86-64 and QEMU AArch64",
                head=docs["head"],images_sha256=LOCK,baseline_sha256=EXECUTION,
                successful_programs=sorted(passed-support), support=sorted(support), old_arm_capacity_status_differences=2,
                corrected_differences=0, paired_cases=len(traces), statuses=dict(Counter(r["x86"] for r in traces)),
                mcp_release_transcript=digest.hexdigest(), original_partition_oracle=PART, generations=compiled,
                trials=sorted(traces,key=lambda row:(row["path"],row["label"])),
                tool_sha256={file.name:h for file,h in ids.items()}, qemu=QEMU,
                public_cli_changed=False,service_started=False,device_execution=False,
                checker=pin(Path(__file__).read_bytes()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("root","qemu","borrowed","status","images","report"):
        cli.add_argument(field,type=Path)
    cli.add_argument("--jobs",type=int,choices=(1,2,3),default=1)
    args = cli.parse_args()
    with TemporaryDirectory(prefix="hia-pairs-") as folder:
        info = replay(args,Path(folder))
    report = json.dumps(info,sort_keys=True,indent=2).encode()+b"\n"
    with args.report.open("xb") as output:
        output.write(report)
    print(pin(report),len(info["successful_programs"]),info["paired_cases"],info["statuses"])
