"""Exact boundary data built in each private directory from a 64 KiB source-derived unit."""
from functools import lru_cache
from hashlib import sha256
from struct import pack
import store_cases as old
from store_cases import CATALOG,need,pin,wire,tool,cases

SIZES = dict(scan=4<<20,tiny=131072,over=(64<<20)+1,tail=1<<20,full=64<<20)
READS = {
    "stop": ("a","scan",0),
    "unpublished": ("a","scan",65536),
    "left": ("a","scan",0),
    "right": ("b","scan",0),
    "next": ("a","scan",65536),
    "binary": ("b","tiny",0),
    "corrupt": ("b","tail",0),
    "limit": ("b","over",0),
    "full": ("b","full",0),
}
ERRORS = {k:old.ERRORS[k] for k in ("unpublished","corrupt")}
ERRORS["limit"] = ("E_HIA_ARTIFACT_LIMIT","artifact exceeds the 64 MiB limit")
PAIRS = ("left","right")


@lru_cache(maxsize=1)
def unit():
    # The three-byte scalar crosses the first physical 65,535-byte read.
    return old.data()["history"][:65533]+"中".encode()


def files(root):
    old.files(root)
    return dict(unit=unit())


def blocks(key,actual=False):
    n = SIZES[key]
    for i in range(n//65536):
        block = unit()
        if i==n//65536-1:
            if key=="tiny":
                block = block[:-1]+b"\xff"
            if key=="tail" and actual:
                block = block[:-1]+b"z"
        yield block
    if n%65536:
        yield b"Y"


@lru_cache(maxsize=None)
def identity(key,actual=False):
    h = sha256()
    for part in blocks(key,actual):
        h.update(part)
    return h.hexdigest()


@lru_cache(maxsize=None)
def reference(key):
    return dict(id="a-"+pin(("id "+key).encode())[:32],sha256=identity(key),
                uri="hia://artifacts/"+pin(("uri "+key).encode())[:32])


def filename(key):
    ref = reference(key)
    return "blob-"+ref["id"][2:]+ref["uri"][16:]+ref["sha256"]


def cursor(key,n):
    return "page-"+pin(wire(dict(artifact=reference(key),offset=n)))


def args(label):
    owner,key,n = READS[label]
    spec = dict(catalog_sha256=CATALOG,artifact=reference(key))
    if n:
        spec["cursor"] = cursor(key,n)
    return spec


def rid(label):
    return "r-"+pin(wire(dict(arguments=args(label),tool="hia_read")))


@lru_cache(maxsize=None)
def page(label):
    _,key,n = READS[label]
    need(n%65536==0 and n+65536<=SIZES[key],"complete test page")
    encoding,content = "utf8",unit().decode()
    if key=="tiny":
        encoding,content = "base64",old.b64encode(unit()).decode()
    return dict(artifact=reference(key),encoding=encoding,content=content,next_cursor=cursor(key,n+65536)),n+65536


@lru_cache(maxsize=None)
def snapshots(label):
    entries = {filename(k):identity(k,True) for k in SIZES}
    entries["publication.lock"] = pin(b"")
    for k in READS:
        if k not in ERRORS:
            result,n = page(k)
            token = result["next_cursor"]
            tmp = "stage-"+token[5:]
            if k=="stop":
                entries[tmp] = pin(pack("<Q",n))
            else:
                entries.pop(tmp,None)
                entries[token] = pin(pack("<Q",n))
        if k==label:
            break
    return entries


INPUTS = {
    "stop":"12f3613c82a0e14125a03c8b141ff494c3e3b6dd5e30ff4bc8c85e5813f9bcf0",
    "unpublished":"e9b123eeefb352fce64657e2ca463a54c7310b71767ccb981fbe9dc44aa4fb57",
    "left":"3b26e18d9d7768c3822acccfaa5543503c5d4436215336f86ce14035709b2e90",
    "right":"e128760a9e5133c6cf163021996a07e7658d9e084b896d0d82507f0544050aaa",
    "next":"e9b123eeefb352fce64657e2ca463a54c7310b71767ccb981fbe9dc44aa4fb57",
    "binary":"7997f614d16347dd5de35fb87f28082c0e5388f01c9ef91ff5f7e907966f99e9",
    "corrupt":"43e77374322bffeab1215a9c40a5a28fbd5dee11af735b6d475f9bcbaa56b93c",
    "limit":"5b1a3a739da5d8a270434564697001f29b7a3e21296de16f9d84fa0bac3db33c",
    "full":"2f58363e5322b6390ba0d44ee714689558f41cdc21079620b7a1ac4b744bba0b",
    "a-request_history":"09c831015ee2a9981fbfce79f06de6f2ad6067032b88c7e896eec8d74f500445",
    "a-request_archive":"3080772a39e6423a9ec0c5865dfc08d5bc5d91aa33ccb39b91423076ec78f1a2",
    "a-usage_stats":"35998743ea35632f278ac08bfea6d2674043d15bcf7588349191ddedd71c7d77",
    "b-request_history":"9cf0b6e3c25225c963c09c91f376b03b550c10314a5939a1da66769006440ae4",
    "b-request_archive":"94b5eebf59fd1e0fc10db905f4817d567450d83d0e5163a15613c36aa35d628c",
    "b-usage_stats":"8d364dd2ff39785f0b13da382aa15101cbe9ad80569fcc32c9d30c4ea242e6f6",
}


def cases_for(root):
    catalog = cases.Packets(root).catalog
    items = []
    def add(label,owner,name,spec):
        payload = tool(name,spec)
        frame = pack("<4Q",len(catalog),len(payload),int(label=="stop"),0)+owner.encode()*64+catalog+payload
        items.append((label,frame,name,spec))
    for label,(owner,key,n) in READS.items():
        add(label,owner,"hia_read",args(label))
    for owner in ("a","b"):
        for method in ("request_history","request_archive","usage_stats"):
            add(owner+"-"+method,owner,method,{} if method=="usage_stats" else dict(limit=8))
    need({k:pin(wire) for k,wire,_,_ in items}==INPUTS,"bound service frames")
    return items
