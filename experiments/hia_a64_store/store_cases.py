"""Public reads, an interrupted publish, and an independent paging and filesystem oracle."""
from base64 import b64encode,b64decode
from functools import lru_cache
from pathlib import Path
from struct import pack
import json
import zlib
from live_cases import tool,CATALOG,pin,need
import cases

HERE = Path(__file__).resolve().parent
HISTORY = "b984621368d1c5bcdd9fd0dc1cb4c008d16ecdec5543e0609cd40c5b05c727d9"
ISSUED = ("history","utf","binary","controls","empty","corrupt")
ERRORS = {
    "missing":("E_HIA_ARTIFACT_IDENTITY","artifact reference was not issued in this runtime namespace"),
    "corrupt":("E_HIA_ARTIFACT_CORRUPT","artifact bytes no longer match their recorded digest"),
    "unpublished":("E_HIA_CURSOR","cursor is not bound to this exact artifact"),
}
ERRORS["cross"] = ERRORS["unpublished"]
# Scope, private artifact, page offset, optional request byte limit.
READS = {
    "stop": ("a","history",0,None),
    "unpublished": ("a","history",65536,None),
    "recover": ("a","history",0,None),
    "last": ("a","history",65536,None),
    "cross": ("b","binary",65536,None),
    "missing": ("a","unknown",0,None),
    "wide": ("b","utf",0,512),
    "wide-end": ("b","utf",511,None),
    "raw": ("b","binary",0,512),
    "raw-end": ("b","binary",512,None),
    "shorten": ("b","controls",0,None),
    "short-end": ("b","controls",9000,None),
    "empty": ("b","empty",0,None),
    "corrupt": ("a","corrupt",0,None),
    "reissue": ("a","history",0,None),
}


def wire(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()


@lru_cache(maxsize=1)
def data():
    text = (HERE/"history.b64").read_bytes()
    need(pin(text)=="00ef07c4cc4c6c644ce9b27d23503c6149b41e819f3d1f7930b3e0466104222f","source copy")
    history = zlib.decompress(b64decode(text))
    need(len(history)==72720 and pin(history)==HISTORY,"historical HIA input")
    # Keep the cross-artifact cursor offset in range. Reject it by
    # rehashing the reference and offset, even though the file is long enough.
    return dict(history=history,utf=b"u"*511+"🚲中文é\n".encode(),binary=b"a"*512+bytes(range(256))+b"x"*64769,
                controls=b"\x01"*18000,empty=b"",corrupt=b"issued",unknown=b"")


def files(root):
    result = data()
    need(result["history"]==(root/"examples/hia_bootstrap/mcp_request_audit_history.hepta").read_bytes(),
         "clean historical checkout")
    return {k:result[k] if k!="corrupt" else b"issueD" for k in ISSUED}


def reference(name):
    # Independent labels for test IDs and URIs. The private namespace
    # registers complete triples without any public server identities.
    return dict(id="a-"+pin(("id "+name).encode())[:32],sha256=pin(data()[name]),
                uri="hia://artifacts/"+pin(("uri "+name).encode())[:32])


def filename(name):
    ref = reference(name)
    return "blob-"+ref["id"][2:]+ref["uri"][16:]+ref["sha256"]


def cursor(name,n):
    return "page-"+pin(wire(dict(artifact=reference(name),offset=n)))


def args(label):
    owner,name,n,limit = READS[label]
    spec = dict(catalog_sha256=CATALOG,artifact=reference(name))
    if n:
        spec["cursor"] = cursor("history" if label=="cross" else name,n)
    if limit:
        spec["max_bytes"] = limit
    return spec


def rid(label):
    return "r-"+pin(wire(dict(arguments=args(label),tool="hia_read")))


@lru_cache(maxsize=None)
def page(label):
    _,name,n,limit = READS[label]
    raw = data()[name]
    try:
        raw.decode()
        encoding = "utf8"
    except UnicodeDecodeError:
        encoding = "base64"
    chunk = raw[n:n+(limit or 65536)]
    while True:
        if encoding=="utf8":
            try:
                content = chunk.decode()
            except UnicodeDecodeError as exc:
                need(exc.end==len(chunk) and exc.start>0,"trim only the final scalar")
                chunk = chunk[:exc.start]
                continue
        else:
            content = b64encode(chunk).decode()
        if len(wire(content))+len(wire(wire(content).decode()))<=230000:
            break
        chunk = chunk[:max(1,len(chunk)//2)]
    offset = n+len(chunk)
    token = cursor(name,offset) if offset<len(raw) else None
    result = dict(artifact=reference(name),content=content,encoding=encoding,next_cursor=token)
    return result,offset


@lru_cache(maxsize=None)
def snapshots(label):
    entries = {filename(k):pin(data()[k] if k!="corrupt" else b"issueD") for k in ISSUED}
    for k in READS:
        if k not in ERRORS:
            result,n = page(k)
            token = result["next_cursor"]
            if token:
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
    "stop":"2aed5045a32e8ed39cd5a60e8a3247e6cfcbb0234e705e0a43d364fec73cb4a9",
    "unpublished":"54939c809f5ff58d05799ed2134118da762640c984085326020386c96b810d1c",
    "recover":"191a5efe3748ef251589dec4407e0b1a772377a28191763da99e27d73213927e",
    "last":"54939c809f5ff58d05799ed2134118da762640c984085326020386c96b810d1c",
    "cross":"4ed51eee4bb904b96342c78fd8f4bbbf9ce97078ccdb1add975085130d5c8a00",
    "missing":"7319289a4643c5b767931552302c96a19a431158f01641a93a8736a16454e349",
    "wide":"95419d8acbd080b49a46deccfb33d198d8b67d33d7f0f579ce383e12a7db29dc",
    "wide-end":"0421d70adc6f9d45546af05b6fc15820291a58ec8530e1609d969444cdd632d6",
    "raw":"4c251fb7a2d589b823c4ae9b9abff64eb6fb4315a86ea57a64dad567246698e2",
    "raw-end":"27ee52fabee851470eb9f36aad09c3bd724d8c39d6b3bf1df019bde98cd416e1",
    "shorten":"5c5dc37b1fb625c9ce93a1c7e0c7e77ccae153ed28907e94d9c2069398e6e800",
    "short-end":"96126bad3d9142cca5b2c21240fc2e1f8c93ca1ec665e9abc964c4bfbe6c1ca9",
    "empty":"915382c3b4834a9f431ac70aab77c67e1980cac5437654103868cb65ef2cd253",
    "corrupt":"e8c29f82348d652c37e715b9c437610e772007f04f0e3e3a598685da417a3ae7",
    "reissue":"191a5efe3748ef251589dec4407e0b1a772377a28191763da99e27d73213927e",
    "a-request_history":"09c831015ee2a9981fbfce79f06de6f2ad6067032b88c7e896eec8d74f500445",
    "a-request_archive":"3080772a39e6423a9ec0c5865dfc08d5bc5d91aa33ccb39b91423076ec78f1a2",
    "a-usage_stats":"35998743ea35632f278ac08bfea6d2674043d15bcf7588349191ddedd71c7d77",
    "b-request_history":"9cf0b6e3c25225c963c09c91f376b03b550c10314a5939a1da66769006440ae4",
    "b-request_archive":"94b5eebf59fd1e0fc10db905f4817d567450d83d0e5163a15613c36aa35d628c",
    "b-usage_stats":"8d364dd2ff39785f0b13da382aa15101cbe9ad80569fcc32c9d30c4ea242e6f6",
}


def events(catalog):
    items = []
    def add(label,owner,name,spec):
        payload = tool(name,spec)
        wire = pack("<4Q",len(catalog),len(payload),int(label=="stop"),0)+owner.encode()*64+catalog+payload
        items.append((label,wire,name,spec))
    for label,(owner,*_) in READS.items():
        add(label,owner,"hia_read",args(label))
    for owner in ("a","b"):
        for method in ("request_history","request_archive","usage_stats"):
            add(owner+"-"+method,owner,method,{} if method=="usage_stats" else dict(limit=8))
    need({k:pin(src) for k,src,_,_ in items}==INPUTS,"pinned wires")
    return items


def cases_for(root):
    return events(cases.Packets(root).catalog)


def compare_reference():
    # Exercise the historical page logic with a private in-memory cursor
    # table. File loading is deliberately replaced with the fixture bytes.
    from hepta.hia_agent_service import HIAAgentService
    from hepta.hia_agent_store import AgentRejected
    import sqlite3
    from types import SimpleNamespace
    db = sqlite3.connect(":memory:")
    try:
        db.row_factory = sqlite3.Row
        db.execute("CREATE TABLE cursors(id TEXT PRIMARY KEY,artifact_id TEXT,sha256 TEXT,offset INTEGER)")
        samples = {wire(reference(k)):data()[k] for k in ISSUED}
        agent = SimpleNamespace(store=SimpleNamespace(db=db,get=lambda ref:(samples[wire(ref)],{})))
        checked = []
        for k in READS:
            if k in ("stop","missing","corrupt"):
                continue
            try:
                result = HIAAgentService._hia_read(agent,args(k))
            except AgentRejected as exc:
                need(k in ("unpublished","cross") and (exc.code,str(exc))==ERRORS[k] and
                     exc.retry_action=="correct_input", "reference cursor refusal")
            else:
                need(k not in ERRORS and result==page(k)[0],"historical service page "+k)
            checked.append(k)
        need(len(checked)==12 and db.execute("SELECT count(*) FROM cursors").fetchone()[0]==4,
             "idempotent reference cursors")
        print("PASS historical HIA service",len(checked),"paging checks")
    finally:
        db.close()
