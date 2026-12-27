"""Offline cross-check against the retained target inventory and explicit refusals."""
import copy
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import agent_contract as a

WEIGHTED = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
SIX = "5d38fa7b78fbbb9869ac4035d3773f6045b96738b8c583f8b3ba492aa45c09a4"
ANDROID = "android-arm64-scalar-object-hosted"
MAC = "macos-arm64-scalar-object-hosted"


def audit(event,args):
    if event == "open":
        if args[2] is not None and args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            raise AssertionError("unexpected writable open")
    if event in ("subprocess.Popen","os.system","os.exec","os.remove","os.rename","os.mkdir",
                 "os.rmdir","socket.connect","socket.bind","ctypes.dlopen"):
        raise AssertionError("unexpected side effect: "+event)


def replay(tool,root):
    raw = (HERE/"weighted.hepta").read_bytes()
    folder = HERE.parent/"six-targets"
    if not folder.is_dir():
        folder = HERE.parent/"release-evidence"/"six-targets"
    prior = (folder/"six.json").read_bytes()
    assert a.digest(raw) == WEIGHTED and a.digest(prior) == SIX
    baseline = json.loads(prior)
    assert baseline["core_sha256"] == CORE
    inputs = {name:a.parse_request((HERE/(name+".request.json")).read_bytes())
              for name in ("catalog","inspect","repair","apply","package","validate_package")}
    src = raw.decode()
    inspect = inputs["inspect"]
    assert inspect["source"] == src
    tests = {}
    def call(req):
        output = tool.answer(a.parse_request(a.wire(req)))
        assert not output["executed"] and not output["published"] and not output["deployment_authority"]
        return output
    def good(req):
        r = call(req)
        assert r["ok"],r
        return r["result"]
    def bad(label,req,code):
        r = call(req)
        assert not r["ok"] and "result" not in r and r["diagnostic"]["code"] == code, (label,r)
        tests[label] = code
        return r["diagnostic"]
    cat = good(inputs["catalog"])
    assert len(cat["profiles"]) == 6 and len(tool.emitters) == 4
    assert sum(r["opcode_declared"] is True for r in cat["profiles"].values()) == 4
    assert cat["profiles"]["selfhost"]["opcode_declared"] is None
    assert not good(dict(action="catalog",backend=ANDROID,opcode="bit.xor"))["profiles"][ANDROID]["opcode_declared"]
    control = {}
    for k in tool.emitters:
        target = tool.profiles[k]["target"]
        r = good(dict(inspect,backend=k,target=target))
        row = r["subject"]
        assert row["object_sha256"] == baseline["targets"][target]["sha256"]
        assert row["core_sha256"] == CORE and r["location"]["source_span"]["line"] == 5
        assert (r["location"]["object_location"] is not None) == (k=="native")
        control[k] = row
    # A real upstream example distinguishes Core acceptance from target coverage.
    example_path = "examples/hia_ndu_root_coin/root_coin.hepta"
    example = (root/example_path).read_bytes()
    assert a.digest(example) == "e5db48b26e8c93caa236b851ca00ccf878b41d670c414904e84c76c303d2b841"
    upstream = example.decode()
    known = "58671366a81b15a7328a75c95561a92651803916221b77f6aa8e823a9d86d155"
    upstream_record = dict(path=example_path,admitted={},rejected={})
    for k in tool.emitters:
        req = dict(action="inspect",backend=k,target=tool.profiles[k]["target"],source=upstream)
        if k in (ANDROID,MAC):
            fail = bad("upstream unsupported "+k,req,"E_BACKEND")
            assert fail["core_sha256"] == known and fail["core_accepted"]
            assert [(w["opcode"],w["span"]["line"]) for w in fail["unsupported"]] == [
                ("compare.lt",4),("select",7)]
            upstream_record["rejected"][k] = fail
        else:
            admitted = good(req)["subject"]
            assert admitted["core_sha256"] == known
            damaged = dict(req,action="repair",source=upstream.replace("compare.lt","copmare.lt"),
                           expected_core_sha256=known)
            plan = good(damaged)["proposal"]
            assert plan["candidate"] == admitted
            assert good(dict(damaged,action="apply",proposal=plan))["candidate_source"] == upstream
            upstream_record["admitted"][k] = admitted
    upstream_package = dict(inputs["package"],source=upstream,exports=["root_action"])
    upstream_bundle = good(upstream_package)["bundle"]
    assert good(dict(upstream_package,action="validate_package",bundle=upstream_bundle))["interface_checked"]
    assert upstream_bundle["core_sha256"] == known
    upstream_record["interface_sha256"] = upstream_bundle["interface_sha256"]
    inspect_result = good(inspect)
    item, = inspect_result["location"]["object_location"]["node"]["locations"]
    assert (item["section_offset_start"],item["section_offset_end"]) == (112,136)
    assert (item["object_file_offset_start"],item["object_file_offset_end"]) == (176,200)
    repair = inputs["repair"]
    repaired = good(repair)
    patch = repaired["proposal"]
    wrapped = dict(repair,action="apply",proposal=patch)
    assert wrapped == inputs["apply"]
    assert patch["kind"]=="opcode" and good(wrapped)["candidate_source"] == src
    assert patch["candidate"] == control["native"]
    assert not repaired["original_accepted"] and not repaired["official"]["accepted"]
    # A separate source preserves Unicode comment bytes and CRLF through the edit.
    decorated = "# 测试\r\n"+src.replace("\n","\r\n")
    ssa = dict(repair,reference=src,source=decorated.replace("product,bias","prdouct,bias"))
    proposal = good(ssa)["proposal"]
    assert proposal["kind"] == "value_use" and proposal["line"] == 6
    assert ssa["source"].encode()[proposal["byte_start"]:proposal["byte_end"]] == b"prdouct"
    fixed = good(dict(ssa,action="apply",proposal=proposal))
    assert fixed["candidate_source"].encode() == decorated.encode()
    assert fixed["proposal"]["candidate"]["core_sha256"] == CORE
    for k in ("aarch64-direct",ANDROID,MAC):
        candidate = good(dict(repair,backend=k,target=tool.profiles[k]["target"]))["proposal"]["candidate"]
        assert candidate == control[k]
    pkg = inputs["package"]
    built = good(pkg)
    bundle = built["bundle"]
    validated = dict(pkg,action="validate_package",bundle=bundle)
    assert validated == inputs["validate_package"]
    assert good(validated) == built and built["interface_checked"] and not built["graph_linked"]
    assert bundle["core_sha256"] == CORE
    bad("unknown action",{"action":"run"},"E_ACTION")
    bad("file input",dict(inspect,path="source.hepta"),"E_FIELDS")
    bad("oversized",dict(inspect,source="x"*(a.SOURCE_LIMIT+1)),"E_SOURCE_SIZE")
    bad("target alone",dict(inspect,backend=""),"E_TARGET_PAIR")
    bad("wrong ABI pair",dict(inspect,backend=ANDROID),"E_TARGET_PAIR")
    bad("unregistered target",dict(action="catalog",target="arm64-apple-ios16"),"E_TARGET_PAIR")
    bad("selfhost lacks pinned manifest",dict(inspect,backend="selfhost"),"E_PINNED_MANIFEST_REQUIRED")
    bad("bad source path",dict(inspect,core_path="/functions/6"),"E_CORE_PATH")
    bad("wrong Core pin",dict(repair,expected_core_sha256="0"*64),"E_REFERENCE")
    bad("valid altered source",dict(repair,source=src.replace("int.add.wrap","int.sub.wrap")),"E_ALREADY_VALID")
    bad("nonadjacent edit",dict(repair,source=src.replace("int.add.wrap","int.add.wrop")),"E_NO_EXACT_REPAIR")
    bad("missing reference for SSA",dict(repair,source=ssa["source"]),"E_NO_EXACT_REPAIR")
    bad("changed semantics",dict(ssa,source=ssa["source"].replace("int.mul.wrap","int.add.wrap")),"E_NO_EXACT_REPAIR")
    bad("stale input",dict(wrapped,source="# stale\n"+repair["source"]),"E_STALE_EDIT")
    bad("forged opcode",dict(wrapped,proposal=dict(patch,after="int.sub.wrap")),"E_STALE_EDIT")
    bad("forged offset",dict(wrapped,proposal=dict(patch,byte_start=0)),"E_STALE_EDIT")
    bad("forged object",dict(wrapped,proposal=dict(patch,candidate=dict(patch["candidate"],
        object_sha256="0"*64))),"E_STALE_EDIT")
    bad("interface excluded target",dict(pkg,backend=ANDROID,target=tool.profiles[ANDROID]["target"]),
        "E_MODULE_TARGET")
    for label in ("symbol","params","effects","return_loans"):
        changed = copy.deepcopy(validated)
        changed["bundle"]["manifest"]["modules"][0]["interface"]["exports"][0][label] = {"symbol":"other","params":["u8"],"effects":["trap"],"return_loans":[0]}[label]
        failure = bad("changed "+label,changed,"E_MODULE_INTERFACE")
        assert failure["core_sha256"] == CORE and "E_HIA_MODULE" in failure["official_message"]
    bad("missing export",dict(pkg,exports=["absent"]),"E_MODULE_INTERFACE")
    bad("duplicate export",dict(pkg,exports=["weighted","weighted"]),"E_MODULE_INTERFACE")
    forged = copy.deepcopy(validated)
    forged["bundle"]["manifest"]["modules"][0]["path"] = "../another.hepta"
    bad("changed module path",forged,"E_PACKAGE_CHANGED")
    bad("source drift",dict(validated,source=decorated),"E_PACKAGE_CHANGED")
    bad("open calls",dict(pkg,source=src.replace("int.add.wrap(product,bias)","call absent(product,bias)")),
        "E_ASSEMBLY")
    unsupported = bad("valid Core unsupported by Android",dict(inspect,backend=ANDROID,
        target=tool.profiles[ANDROID]["target"],source=src.replace("int.add.wrap","bit.xor")),"E_BACKEND")
    assert unsupported["core_accepted"] and unsupported["unsupported"][0]["span"]["line"]==5
    effect = bad("missing trap effect",dict(inspect,source=src.replace("int.add.wrap","int.add.checked")),
                 "E_ASSEMBLY")
    assert effect["official"]["diagnostic"]["code"]=="E_HIA_EFFECT"
    try:
        a.parse_request(b'{"action":"inspect","action":"catalog"}')
    except a.Refused as e:
        tests["duplicate JSON"] = e.record["code"]
    assert tests["duplicate JSON"] == "E_DUPLICATE"
    return dict(schema=a.SCHEMA,hepta=a.HEAD,tree=a.TREE,checked_files=4555,
                file_inventory_sha256=a.INVENTORY,prior_six_sha256=SIX,
                catalog_sha256=a.digest(a.wire(cat)),catalog_profiles=len(cat["profiles"]),
                reproduced=control,upstream_example=upstream_record,object_location=inspect_result["location"],opcode_recovery=repaired,
                ssa_recovery=proposal,package=built,backend_refusal=unsupported,negative_count=len(tests),
                negative=tests,native_execution=False,graph_execution=False,adopted=False)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    verify = a.guard(root)
    svc = a.Service()
    # Activate auditing after importing the frozen dependencies, prior to all requests.
    checking = [True]
    sys.addaudithook(lambda event,args: audit(event,args) if checking[0] else None)
    answer = replay(svc,root)
    checking[0] = False
    verify()
    print(json.dumps(answer,indent=2,sort_keys=True))
