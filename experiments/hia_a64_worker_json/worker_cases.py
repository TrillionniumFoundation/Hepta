"""Public controller manifest and isolated worker configuration cases for all eight modes."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack,unpack_from
from author_worker import check,sha

CONTROLLER="452268d1bd999e8f9105070f3c776613a4ad8815b02fa466b3a43618de6b178e"
MANIFEST="b0d17b125aa3a97e6439e3ea994d52fc2ceb5a55263ff58353e335726423be7f"
ROLE="hepta.hia.mcp.controller.v26"
FROZEN="docs/evidence/hia-native-f94386a/controller.json"
PIN_KEYS=("worker_sha256","backend_sha256","catalog_sha256","native_helpers_sha256")


def compact(d):
    return (json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()


def vector(items):
    return pack("<Q",len(items))+b"".join(pack("<Q",len(b))+b for b in items)


def values(xs):
    return b"".join(bytes.fromhex(x) for x in xs)


def u64(b,k):
    return unpack_from("<Q",b,k)[0]


def runtime(raw,result,roots):
    check(result[:8]==b"HIAWCM01" and u64(result,8)==2 and u64(result,80)==len(raw),"runtime version")
    obj=json.loads(raw)
    worker=obj["hia_worker"]
    selected=obj["hosts"][worker["host"]]
    for lo,body in ((32,worker),(320,selected)):
        part=raw[u64(result,lo):u64(result,lo+8)]
        check(json.loads(part)==body and u64(result,lo+16)==len(body),"worker and selected host")
    check(json.loads(raw[u64(result,344):u64(result,352)])==selected["native_jobs"],"job metadata")
    check(u64(result,16)==len(roots) and u64(result,24)==len(roots_data:=vector(roots))
          and result[512:]==roots_data,"normalized roots")
    fields=(*PIN_KEYS,"python_executable","native_helpers_manifest")
    check(u64(result,56)==63,"six fields")
    for i,name in enumerate(fields):
        start,end,idx=unpack_from("<3Q",result,128+i*24)
        check(idx==i and json.loads(raw[start:end])==worker[name],"configuration field "+name)


def sizes(msg):
    def walk(item):
        if type(item) not in (dict,list):
            return 0,0
        parts=[walk(x) for x in (item.values() if type(item)==dict else item)]
        return (len(item) if type(item)==dict else 0)+sum(x for x,_ in parts),1+max((n for _,n in parts),default=0)
    return walk(json.loads(msg))


def cases(root,record):
    from tools.generate_hia_worker_config_json import CONTROLLER_FILES
    src=(root/FROZEN).read_bytes()
    check(sha(src)==CONTROLLER and len(CONTROLLER_FILES)==19,"public controller receipt")
    previous=json.loads(src)
    files={key:previous["inputs"][key] for key in CONTROLLER_FILES}
    manifest=compact(dict(schema=ROLE,files=files))
    check(sha(manifest)==MANIFEST==previous["manifest_sha256"] and len(manifest)==1777,"controller identity")
    expected=b"HIAWCJ01"+pack("<Q",19)+values(files.values())
    for label,enc,bom in (("utf8","utf-8",b""),("bom","utf-8",b"\xef\xbb\xbf"),
                          ("le16","utf-16-le",b"\xff\xfe"),("be16","utf-16-be",b"\xfe\xff"),
                          ("le32","utf-32-le",b"\xff\xfe\0\0"),("be32","utf-32-be",b"\0\0\xfe\xff")):
        wire=bom+manifest.decode().encode(enc)
        source="decode-"+label
        got=record(source,"decode",wire)
        check(got==manifest,"normalized controller "+label)
        measured=record("measure-"+label,"measure",got,part=(source,0))
        check(measured[:8]==b"HIAWCQ01" and unpack_from("<2Q",measured,8)==sizes(got),"controller counts")
        result=record("read-"+label,"controller",got,part=(source,0))
        check(result==expected,"all 19 controller digests")
    names=("hia-worker-prepare","hia-job-entry","HIA_AGENT_NATIVE_TOOL_CATALOG.json","hia-job-supervisor")
    pins=dict(zip(PIN_KEYS,[files[k] for k in names],strict=True))
    packet=record("read-pins","pins",compact(pins))
    check(packet==b"HIAWCP01"+pack("<Q",4)+values(pins.values()),"four synthetic worker pins")
    capsule={"capsule":"evaluate-full-worker-capsule.bin","capsule_sha256":previous["package_sha256"]}
    packet=record("capsule","descriptor",compact(capsule))
    check(packet==b"HIAWCD01"+bytes.fromhex(capsule["capsule_sha256"]),"descriptor bytes")
    obj={"native_jobs":{"directory":"/fixture/jobs","enabled":True},"disabled":False}
    examples=[]
    for label,selector,hosts in (("map","fixture",{"fixture":obj}),("index",1,[{},obj]),("last",-1,[{},obj])):
        for count in (0,1,4,32):
            names=["/fixture//run/./%d/测试/"%i for i in range(count)]
            expected_roots=[("/fixture/run/%d/测试"%i).encode() for i in range(count)]
            worker=dict(pins,host=selector,artifact_roots=names,python_executable="/fixture/python",
                        native_helpers_manifest="/fixture/helpers.json")
            config=dict(hia_worker=worker,hosts=hosts)
            key=label+str(count)
            examples.append(config)
            raw=compact(config)
            src="config-"+key
            actual=record(src,"decode",b"\xff\xfe"+raw.decode().encode("utf-16-le"))
            check(actual==raw,"worker UTF-16LE")
            measured=record("sizing-"+key,"measure",actual,part=(src,0))
            check(measured[:8]==b"HIAWCQ01" and unpack_from("<2Q",measured,8)==sizes(actual),"worker sizing")
            for mode in ("runtime","native"):
                output=record(mode+"-"+key,mode,actual,part=(src,0))
                runtime(raw,output,expected_roots)
            root_data=record("roots-"+key,"roots",output[512:],part=("native-"+key,512))
            check(root_data==vector(expected_roots),"root handoff")
    def refuse(key,mode,raw):
        record("reject-"+key,mode,raw,fail=True)
    for i,raw in enumerate((b"\xff\xfeQ",b"\0\0\xfe\xff\0\x11\0\0",b"\xf5\x80\x80\x80")):
        refuse("encoding"+str(i),"decode",raw)
    for i,raw in enumerate((b'{"x":',b'{"key":1}}',b'["abc]')):
        refuse("depth"+str(i),"measure",raw)
    for i,raw in enumerate((manifest[:-3],manifest.replace(b"v26",b"v25"),
                            manifest.replace(next(iter(files.values())).encode(),b"F"*64),
                            compact(dict(schema=ROLE,files=dict(files,unknown="e"*64))),
                            b'{"schema":0,'+manifest[1:])):
        refuse("manifest"+str(i),"controller",raw)
    refuse("pins","pins",compact(dict(pins,worker_sha256="a"*63)))
    refuse("descriptor","descriptor",compact(dict(capsule,capsule="other")))
    for i,raw in enumerate((pack("<Q",33),vector([b"abc"])[:-1],vector([])+b"x")):
        refuse("roots"+str(i),"roots",raw)
    config=examples[1]
    worker=config["hia_worker"]
    bad=[compact(dict(config,hia_worker=dict(worker,**change))) for change in
         (dict(host="unknown"),dict(artifact_roots=["relative"]),
          dict(artifact_roots=["/fixture"]*33),dict(artifact_roots=[None]))]
    bad.extend([b'{"hia_worker":{},'+compact(config)[1:],
                b'{"hi\\u0061_worker":{},'+compact(config)[1:],
                compact(dict(config,hosts=False)),b"{}"])
    for mode in ("runtime","native"):
        for i,raw in enumerate(bad):
            refuse(mode+str(i),mode,raw)
