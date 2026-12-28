"""Original service entries evaluated independently of the physical deployment."""
from pathlib import Path
import json
from mmap import mmap
import sys
from struct import unpack
from cli_seed import need,pin
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"hia_a64_service"))
import service_reference as ref

ROLES = {
    "mcp_catalog_wire": (8389120,33554432),
    "mcp_canonical": (8388608,23085120),
    "mcp_sdk_request": (160,32768),
    "mcp_service_reply": (8389120,28311616),
}


def wire(x):
    return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()


def evaluate(root,corpus,verbose=False):
    owners = {role:ref.unit(corpus[role]) for role in ROLES}
    rows = []

    def step(label,role,src,parts=None):
        out,work = ROLES[role]
        fn = owners[role]
        before = fn["budget"]
        with mmap(-1,out) as o,mmap(-1,work) as w:
            n = fn["fn0"](src,o,w)
            result = o[:n] if n<=out else b""
        need(n>out or n<=1048576,"outer output")
        rows.append((label,role,src,result,n,parts,before-fn["budget"]))
        if verbose:
            print(label,n,result[:118] if role!="mcp_sdk_request" else unpack("<20Q",result) if len(result)==160 else result,flush=True)
        return result

    catalog = (root/"docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
    need(pin(catalog)==ref.CATALOG,"public catalog")
    a,b,c,d = ROLES
    initial = step("catalog",a,catalog)
    body = step("canonical-catalog",b,initial,[("catalog",0,len(initial))])
    for name,src in (("canonical",b'{"b":[1.5,true,false,null],"\\u0061":4,"a":9}'),
                     ("numbers",b'[0.0,-0.0,18446744073709551615,-9223372036854775808,1.5,1e20]'),
                     ("utf8",wire({"中":"测\n试","A":"\\\""})),
                     ("invalid",b'{bad}'),("broken-utf",b'"\xff"')):
        step(name,b,src)
    for i,src in enumerate(ref.requests().splitlines()):
        step("sdk-"+str(i),c,src)
    for label,kind,payload,modern in (("result",1,{"response":"ready"},False),
                                      ("tool",2,{"status":"completed","result":{"rows":42}},False),
                                      ("modern",1,{"response":"ready"},True),
                                      ("error",3,{"code":-32602,"message":"invalid parameters"},False),
                                      ("bad-tool",2,{"wrong":"format"},False)):
        step("reply-"+label,d,wire(dict(id=27,kind=kind,modern=modern,payload=payload,uri=None)))
    head,tail = b'{"id":4,"kind":1,"modern":false,"payload":',b',"uri":null}'
    step("reply-catalog",d,head+body+tail,[head,("canonical-catalog",0,len(body)),tail])
    semantics(rows)
    return rows


def semantics(rows):
    data = {r[0]:r for r in rows}
    name_set = ref.PUBLIC+ref.PRIVATE
    a = json.loads(data["catalog"][3])
    canonical = data["canonical-catalog"][3]
    # The catalog owner exports the 12 public entries. The SDK decoder
    # separately recognizes the three local tools added by the dispatcher.
    need([item["name"] for item in a["tools"]]==ref.PUBLIC and json.loads(canonical)==a,"original public catalog")
    need(pin(data["catalog"][3])=="9ab9cf4ca28db137b73d25375f42275206dd59847744488a6cd78e0243f1d1e1" and
         pin(canonical)=="a72ee87c0d9b815a3ccd9c3eab30d965343af1397bcfbc1a6c0f2cd79cb9589a","catalog byte identity")
    need(json.loads(data["reply-catalog"][3])==dict(jsonrpc="2.0",id=4,result=a),"entire catalog reply")
    need(data["canonical"][3]==b'{"a":9,"b":[1.5,true,false,null]}' and
         data["numbers"][3]==b'[0.0,-0.0,18446744073709551615,-9223372036854775808,1.5,1e+20]' and
         data["utf8"][3]==wire({"A":"\\\"","中":"测\n试"}),"integer, decimal, key order and strings")
    for label,rc in (("invalid",0xffffffff),("broken-utf",0xffffffff),("reply-bad-tool",0xfffffff0)):
        need(data[label][4]==rc and not data[label][3],"original service refusal")
    kinds = ["initialize","notifications/initialized","ping","tools/list","tools/call",
             "resources/list","resources/templates/list"]
    for i in range(16):
        row = data["sdk-"+str(i)]
        query = json.loads(row[2])
        fields = unpack("<20Q",row[3])
        need(fields[2]==1+kinds.index(query["method"]) and fields[1]==(1 if "id" in query else 2),
             "typed SDK request and notification")
        if isinstance(query.get("id"),int):
            need(fields[8:10]==(1,query["id"]),"typed integer id")
        if query["method"]=="tools/call":
            name = query["params"]["name"]
            need(fields[7]==(name_set.index(name) if name in name_set else 0),"tool ordinal")
    for label in ("result","modern","tool","error"):
        _,_,src,result,rc,_,_ = data["reply-"+label]
        body = json.loads(src)["payload"]
        actual = json.loads(result)
        need(actual["id"]==27 and actual["jsonrpc"]=="2.0" and result[-1:]==b"\n","reply envelope")
        if label=="modern":
            detail = actual["result"]
            need(detail["cacheScope"]=="private" and detail["ttlMs"]==0 and detail["resultType"]=="complete"
                 and detail["response"]==body["response"] and "_meta" in detail,"modern metadata")
        elif label=="tool":
            detail = actual["result"]
            need(detail["isError"] is False and detail["structuredContent"]==body and
                 json.loads(detail["content"][0]["text"])==body,"structured and textual tool response")
        else:
            need(actual[label]==body,"result or error")
