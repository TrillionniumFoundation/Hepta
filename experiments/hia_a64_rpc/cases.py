"""Private protocol cases and expected byte-level JSON-RPC replies."""
import json
from struct import pack
import fixtures_local as f
from flow import canonical, need, pin
import model

CATALOG = "e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9"
NAMES = {3:"request_history",4:"request_archive",5:"usage_stats"}
REJECT = {3:"request history unavailable to this session or private metadata refused",
          4:"archive index preparing or validation unavailable; repeat only this metadata query"}


def encode(x):
    return json.dumps(x,separators=(",",":")).encode()


def records():
    drafts = {k:(k,src,expected,status) for k,src,expected,status in f.cases()}
    cases = [drafts["publish"+str(i)] for i in range(1,5)]

    def query(label,op,owner="a",limit=2,after="",error=0,changed=False):
        params = {} if op == 5 else dict(limit=limit)
        if after:
            params.update(after_id=after*64)
        cases.append((label,None,dict(op=op,owner=owner,params=params,changed=changed),error))

    query("history",3)
    query("history-next",3,after="3")
    query("history-foreign",3,after="2",error=33)
    query("archive",4)
    query("archive-next",4,after="3")
    query("archive-foreign",4,after="2",error=38)
    query("other-history",3,owner="b")
    query("other-archive",4,owner="b")
    query("usage",5)
    query("other-usage",5,owner="b")
    cases.extend(drafts[k] for k in ("complete","reject-terminal","reject-owner","read-after-errors"))
    for op,k in ((3,"history-final"),(4,"archive-final"),(5,"after")):
        query(k,op,limit=3,changed=True)
    return cases


def request(spec):
    init = dict(jsonrpc="2.0",id=1,method="initialize",params=dict(protocolVersion="2025-06-18",
                capabilities={},clientInfo=dict(name="phone-local",version="1")))
    note = dict(jsonrpc="2.0",method="notifications/initialized",params={})
    tool = dict(jsonrpc="2.0",id=2,method="tools/call",
                params=dict(name=NAMES[spec["op"]],arguments=spec["params"]))
    ping = dict(jsonrpc="2.0",id=3,method="ping",params={})
    return b"\r\n".join(map(encode,(init,note,tool,ping)))+b"\n"


def wire(catalog,spec):
    lines = request(spec)
    return pack("<4Q",len(catalog),len(lines),0,0)+spec["owner"].encode()*64+catalog+lines


class Packets:
    def __init__(self,root):
        self.catalog = (root/"docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
        need(pin(self.catalog) == CATALOG,"original catalog")

    def cases(self):
        return [(name,src if src else wire(self.catalog,data),data,status) for name,src,data,status in records()]


def value(spec,status):
    op,owner = spec["op"],spec["owner"]
    if status:
        return REJECT[op]
    params = spec["params"]
    expected = dict(owner=owner,changed=spec["changed"])
    if op in (3,4):
        ids = [i for i in range(1,5) if f.OWNERS[i-1] == owner]
        if "after_id" in params:
            ids = ids[ids.index(int(params["after_id"][0]))+1:]
        limit = params["limit"]
        expected.update(more=len(ids)>limit,ids=ids[:limit])
    doc = json.loads(model.payload(expected))
    if op == 3:
        for key in ("archive_retention","contains_parameters_or_output","coverage","total"):
            del doc[key]
        doc.update(cross_session_resume=False,retention={"global":512,"per_session":128},
                   session_scope="native_mcp_session_only",
                   status_semantics="native_request_dispatch_observation_not_side_effect_delivery_or_business_success")
    return canonical(doc)[:-1].decode()


def reply(spec,status):
    init = dict(jsonrpc="2.0",id=1,result=dict(protocolVersion="2025-06-18",
                capabilities=dict(tools={},resources={}),serverInfo=dict(name="hepta-hia",version="1")))
    item = dict(type="text",text=value(spec,status))
    tool = dict(jsonrpc="2.0",id=2,result=dict(content=[item],isError=bool(status)))
    ping = dict(jsonrpc="2.0",id=3,result={})
    return b"\n".join(map(encode,(init,tool,ping)))+b"\n"
