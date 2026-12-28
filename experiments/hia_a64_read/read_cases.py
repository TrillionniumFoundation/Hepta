"""A fixed, read-only test catalog. Every artifact is a regular private file."""
from struct import pack
import cases
import live_cases
from live_cases import CATALOG,need,pin
from cases import canonical

DIGESTS = ("74bbcc3a6e0ac0962ec32017f4d8c971c91bca0f53c3de7846d65de6194ce4ae",live_cases.ORIGINAL)
LENGTHS = (1116,24442)
READS = {"sum":0,"long":1,"changed":0,"restored":0}
CORRUPT = "3130e1d9f4ab70c4c16f022aa1d204c7987acc0bfd2784ac7d5784fb0f7acbcc"
PINS = ("5ab9be9c718b5ab4a9051e3047148cedcb57f287b1c11df625a1c315bb09937e",
        "082f23084bf51bc499c4a7d501f6819173b189ae64f738c36eb42d73239b5053")
INPUTS = {**{k:PINS[i] for k,i in READS.items()}, **{k:v for k,v in live_cases.INPUTS.items() if "-" in k}}


def reference(which):
    digest = DIGESTS[which]
    return dict(id="a-"+digest,sha256=digest,uri="hia://artifacts/"+digest)


def arguments(which):
    return dict(catalog_sha256=CATALOG,artifact=reference(which))


def rid(which):
    return "r-"+pin(canonical(dict(arguments=arguments(which),tool="hia_read"))[:-1])


def files(root):
    out = {}
    for i,name in enumerate(("bytesum","sha256")):
        data = (root/"examples/hia_bootstrap"/(name+".hepta")).read_bytes()
        need(pin(data)==DIGESTS[i] and len(data)==LENGTHS[i] and data.isascii(),"original text")
        out["sample"+str(i)] = data
    out["changed"] = b"z"+out["sample0"][1:]
    need(pin(out["changed"])==CORRUPT and out["sample0"]!=out["changed"],"one byte differs")
    return out


def events(catalog):
    rows = []
    for label,which in READS.items():
        owner = "b" if label=="long" else "a"
        rows.append((label,owner,"hia_read",arguments(which)))
    for owner in ("a","b"):
        for method in ("request_history","request_archive","usage_stats"):
            rows.append((owner+"-"+method,owner,method,{} if method=="usage_stats" else dict(limit=8)))
    items = []
    for label,owner,name,args in rows:
        data = live_cases.tool(name,args)
        wire = pack("<4Q",len(catalog),len(data),0,0)+owner.encode()*64+catalog+data
        items.append((label,wire,name,args))
    need({k:pin(src) for k,src,_,_ in items}==INPUTS,"native wire identities")
    return items


def cases_for(root):
    return events(cases.Packets(root).catalog)


def select(samples,label):
    return dict(entry0=samples["changed" if label=="changed" else "sample0"],entry1=samples["sample1"])
