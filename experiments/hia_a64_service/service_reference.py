"""Execute verified programs as typed Python basic blocks on one isolated memory arena."""
from mmap import mmap
from struct import pack, pack_into, unpack_from
from types import FunctionType
import json
import run_cold as r
from run_cold import pin, need
import controller as c

CATALOG = "e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9"
PUBLIC = ["hia_describe", "hia_artifact", "hia_read", "hia_context", "hia_inspect", "hia_candidate",
          "hia_verify", "hia_emit", "hia_evaluate", "hia_adopt", "hia_rollback", "hia_slot_status"]
PRIVATE = ["request_history", "request_archive", "usage_stats"]
RECORDS = [("1", "a", "hia_describe", 1), ("2", "b", "hia_read", 2), ("3", "a", "hia_context", 0),
           ("4", "a", "hia_verify", 2)]


def encode(value):
    return json.dumps(value, separators=(",", ":")).encode()


def requests(variant="alpha"):
    rows = []

    def request(index, method, **params):
        envelope = {"jsonrpc":"2.0", "method":method, "params":params}
        if index is not None:
            envelope["id"] = index
        rows.append(encode(envelope))

    def tool(index, name, **arguments):
        request(index, "tools/call", name=name, arguments=arguments)

    request(1, "initialize", protocolVersion="2025-06-18", capabilities={},
            clientInfo={"name":"android-memory", "version":"1"})
    request(None, "notifications/initialized")
    request("alive", "ping")
    request(3, "tools/list")
    request(4, "resources/list")
    request(5, "resources/templates/list")
    if variant == "blocked":
        tool(6, "hia_describe")
        return b"\r\n".join(rows)+b"\n"
    tool(6, "request_history", limit=2)
    tool(7, "request_history", after_id=("2" if variant == "beta" else "3")*64, limit=2)
    tool(8, "request_archive", limit=1)
    tool(9, "usage_stats")
    tool(10, "request_history", limit=0)
    tool(11, "request_history", after_id=("3" if variant == "beta" else "2")*64, limit=1)
    tool(12, "unknown_tool")
    tool(13, "usage_stats", invalid=True)
    tool(14, "request_history", limit=3)
    request(15, "ping")
    return b"\r\n".join(rows)+b"\n"


def fixture(root, variant="alpha"):
    catalog = (root/"docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
    need(pin(catalog) == CATALOG, "historical service catalog")
    records = []
    for i, (key, owner, name, state) in enumerate(RECORDS):
        record = bytearray(256)
        record[:128] = (key*64+owner*64).encode()
        record[128:128+len(name)] = name.encode()
        pack_into("<6Q", record, 192, len(name), state, 1700000000000+i*10, 0, int(state != 0), 3+i if state else 0)
        records.append(record)
    wire = requests(variant)
    owner = b"b" if variant == "beta" else b"a"
    return pack("<4Q", len(catalog), len(wire), 0, 0)+owner*64+b"".join(records)+catalog+wire


def programs(root):
    corpus, digest = r.resume.roster(root)
    selected = {n:corpus[name] for n,name in c.ROLES.items() if name != "projection"}
    selected[11] = c.projection(corpus["mcp_request_audit_archive_query"])
    return {0:c.source(), **selected}


def unit(raw):
    checked = r.wide.admit(raw)
    ev = r.interpreter
    operators = {**ev.BINARY, "int.div.checked":"//", "int.rem.checked":"%"}
    render = FunctionType(ev.render.__code__, dict(vars(ev), BINARY=operators))
    text = render(checked)
    namespace = dict(__builtins__={}, budget=2000000000, exhausted=ev.exhausted, len=len, word=ev.word,
                     store=ev.store, write=ev.write, fill=ev.fill, left=ev.left, right=ev.right)
    exec(compile(text, "<service reference>", "exec", dont_inherit=True), namespace)
    return namespace


def ranges(invocation):
    for i in (0, 2, 4):
        a, n = invocation[i:i+2]
        need(a <= c.MEM and n <= c.MEM-a, "bounded service slice")
        for j in range(0, i, 2):
            b, m = invocation[j:j+2]
            need(not m or not n or a+n <= b or b+m <= a, "disjoint service views")


def execute(subjects, payload, verbose=False, rejected=False):
    refs = {k:unit(v) for k,v in subjects.items()}
    output = bytearray(b"\xa5"*(1 << 20))
    timeline = []
    with mmap(-1, c.MEM) as memory:
        for i in range(497):
            result = refs[0]["fn0"](payload, output, memory)
            if result != 1:
                need(result == 0 if rejected else c.TRACE <= result <= len(output),
                     "memory controller stopped at "+str(i))
                break
            role, _, *args = unpack_from("<8Q", output)
            need(role in c.ROLES, "selected reviewed service role")
            ranges(args)
            a, b, d, e, f, g = args
            with memoryview(memory) as view:
                status = refs[role]["fn0"](bytes(view[a:a+b]), view[d:d+e], view[f:f+g])
            pack_into("<Q", output, 8, status)
            module, phase, tool = (unpack_from("<Q", memory, k)[0] for k in (16, 0, 264))
            timeline.append((role, status, module, phase, tool))
            if verbose:
                print(i, role, status, module, phase, tool, flush=True)
        else:
            raise ValueError("service budget")
    return bytes(output[:result]), timeline, {k:2000000000-ns["budget"] for k,ns in refs.items()}
