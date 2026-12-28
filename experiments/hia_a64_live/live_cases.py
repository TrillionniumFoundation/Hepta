"""Synthetic owner scopes. The caller sends only catalog and JSON-RPC parameters, never audit records."""
import json
from struct import pack
import cases
from cases import pin,need,encode,CATALOG


def tool(name,args):
    parts = cases.request(dict(op=5,params={})).splitlines()
    parts[2] = encode(dict(jsonrpc="2.0",id=2,method="tools/call",params=dict(name=name,arguments=args)))
    return b"\r\n".join(parts)+b"\n"


def cases_for(root):
    catalog = cases.Packets(root).catalog
    part = (root/"examples/hia_bootstrap/sha256.hepta").read_text()
    need(len(part) == 24442 and pin(part.encode())==ORIGINAL,"real UTF-8 source")
    program = dict(kind="utf8",text=part)
    profile = dict(id="synthetic",sha256="4"*64)
    params = dict(source=program,request_key="mobile:archive",artifact_profile=profile,catalog_sha256="0"*64)
    need(pin(cases.canonical(dict(arguments=params,tool="hia_artifact"))[:-1])==ADMISSION,"canonical request digest")
    rows = []

    def add(label,name,args,owner="a",stop=0):
        request = tool(name,args)
        row = pack("<4Q",len(catalog),len(request),stop,0)+owner.encode()*64+catalog+request
        need(len(request)<=65536,"service frame")
        rows.append((label,row,name,args))

    add("describe","hia_describe",{"nonexistent":42})
    add("read","hia_read",{"cursor":-1})
    add("artifact","hia_artifact",params)
    add("interrupted","hia_describe",{"section":"manifest"},"b",1)
    for owner in ("a","b"):
        for name in ("request_history","request_archive","usage_stats"):
            add(owner+"-"+name,name,{} if name=="usage_stats" else {"limit":8},owner)
    need({k:pin(src) for k,src,_,_ in rows}==INPUTS,"pinned request frames")
    return rows

INPUTS = {
    "describe":"a10e83ce6f14961467532cd4441349d3138a3f32e632f8eabc7ad5f223f3cc5e",
    "read":"b2594ec4eeab4445a7995333078e14caf4bdfdd7f1876433364611bbe6c108d3",
    "artifact":"df124b12c9a1d283044467f0d14bb4ad80af239900fd8d4cc0950afed8466b1c",
    "interrupted":"f02b365ea00ed37ee480fb5f858b5d31ff034d662b8781a8947e05f3c6a41a0d",
    "a-request_history":"09c831015ee2a9981fbfce79f06de6f2ad6067032b88c7e896eec8d74f500445",
    "a-request_archive":"3080772a39e6423a9ec0c5865dfc08d5bc5d91aa33ccb39b91423076ec78f1a2",
    "a-usage_stats":"35998743ea35632f278ac08bfea6d2674043d15bcf7588349191ddedd71c7d77",
    "b-request_history":"9cf0b6e3c25225c963c09c91f376b03b550c10314a5939a1da66769006440ae4",
    "b-request_archive":"94b5eebf59fd1e0fc10db905f4817d567450d83d0e5163a15613c36aa35d628c",
    "b-usage_stats":"8d364dd2ff39785f0b13da382aa15101cbe9ad80569fcc32c9d30c4ea242e6f6",
}
ADMISSION = "ce881b6f5709080129fa629bd4b2d407f4494e57efaeba762232a36be5a10181"
ORIGINAL = "93e97ac37f91fea4e0fa927f1af3b197bff31fb5f8edd2bfd4e70566fdc23c80"
