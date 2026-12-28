"""Check retained identities, limits and complete direct outcomes without native execution."""
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE/"qualify.py"))
need = Q["require"]
DIGESTS = {
    "package.json": "bdb1ed8b5c4cadd150f18b0042a92d84febd65f144c649a6ef831f68f078129b",
    "lineage.json": "57e7393d379c8c3536f9004fed24bf17a86cb69758dbd6ddc7af95333b858ac6",
    "observation.json": "bb03b3edb5b65d95aaf8f25e287d71eaa70b494cede9a1a5a10d6dae0cd81ac6",
    "swap.json": "2a58ef193d92a88edc633cd3ab3fbab18bdf79627898b9c0b47cd9ecbbf53998",
    "../../docs/evidence/hia-native-f94386a/discovery.json": "fbbb0d446dd19f284f246890a066c156c46075750967689c38c5c34f0db886e9",
    "direct.json": "601afce38298935703ccd106b15d373ad567174cf9310ed5385c779b7117ed3e",
    "behavior.json": "dd8c3ea734911cf4de9a65da75f3805635cbbf051b0e726669f1c68e4518c60a",
    "controls.json": "5b42174374c6c4841eb5a9c9b2fbef1b94abfc57103ee136584c0aad6209218e",
    "../hia_partition_qualify/owners.json": Q["REFERENCE"],
}


def pin(name):
    return sha256((HERE/name).read_bytes()).hexdigest()


def read(name):
    need(pin(name) == DIGESTS[name], "changed "+name)
    return json.loads((HERE/name).read_bytes())


def audit():
    data = read("direct.json")
    rows = data["products"]
    base = read("../hia_partition_qualify/owners.json")["products"]
    need(all(pin(k) == v for k,v in data["scripts"].items()) and data["seed"] == Q["SEED"]
         and data["execute_service"] is False and data["production_activated"] is False, "build scope")
    roster = "".join(" ".join((k, row["profile"], row["source"], row["flat_sha256"], row["object_sha256"]))+"\n"
                     for k, row in sorted(rows.items()))
    need((HERE/"native.list").read_bytes() == roster.encode("ascii")
         and pin("native.sh") == "49874db8e4c7dd242075e0eca992a3147d10f8156400e0a27935af82be23805e"
         and pin("selector.py") == "6585f17e7bc9583b71f89d060fe5e4e922aa0a69692908b604a853f5b48a69e4"
         and pin("selector.hepta") == "31c073f9dbf2cfeca72b3468debeb08fceedfc7a5851e5184e305255675929b8",
         "native build inputs")
    for key, expected in Q["IMAGES"].items():
        link = data["chain"][key]
        need(pin(key+".hepta") == link["source"] and link["generations"] == [expected]*(1 if key == "shim" else 3)
             and link["flat"] == Q["ORIGINAL"], "bootstrap "+key)
    need(len(rows) == len(base) == 62 and set(rows) == {x["name"] for x in base}
         and sum(x["roles"] for x in rows.values()) == 64 and sum(x["functions"] for x in rows.values()) == 2112,
         "source inventory")
    for ref in base:
        key = ref["name"]
        item = rows[key]
        need(ref["source_sha256"] == item["source"] and ref["roles"] == item["roles"]
             and item["profile"] == ("HBR1" if key in Q["BOUNDED"] else "ordinary")
             and item["admitted"] is True and item["object_bytes"] > item["flat_bytes"] > 0,
             "direct product "+key)
        need(ref["stock"]["admitted"] == (key not in Q["ADDED"]), "baseline "+key)
        if ref["stock"]["admitted"]:
            need(all(item[k] == v for k,v in ref["stock"].items()), "changed stock output "+key)
    need(sum(x["flat_bytes"] for x in rows.values()) == 9339872
         and sum(x["object_bytes"] for x in rows.values()) == 9375768, "total bytes")
    c = read("controls.json")
    b = read("behavior.json")
    need(pin("controls.py") == c["script"] and pin("behavior.py") == b["script"]
         and b["compiler"] == c["compiler"] == Q["IMAGES"]["bounded"], "test identity")
    controls = runpy.run_path(str(HERE/"controls.py"))
    actual = {key:(sha256(raw).hexdigest(), rc) for key,raw,rc in controls["matrix"]()}
    need(len(actual) == 28 and actual == {k:(v["input"],v["status"]) for k,v in c["cases"].items()}
         and all((v["size"] > 0) == bool(v["output"]) == (v["status"] == 0) for v in c["cases"].values()),
         "boundary inventory")
    z = c["boundary"]
    last = (4*2**20-96-z["outer"])//z["inner"]-1
    need(last == z["last_success"] == 5459 and z["probes"] == {
         str(n):["returned" if n <= last else "SIGILL"]*2
         for n in (0,1,last-1,last,last+1,last+2,2**64-1)}, "exact stack limit")
    normal, trap = 0, 0
    need(set(b["cases"]) == {f"{x}-{y}" for x in ("mutual","self") for y in ("u32","u64","bool")}
         and b["forms"] == ["flat-x86-64","linked-selfhost"], "recursion suite")
    for key, entry in b["cases"].items():
        values = entry["results"]
        need(len(values) == len({v["input"] for v in values}) == 26, "input count "+key)
        for item in values[:-1]:
            need(len(bytes.fromhex(item["output"])) == len(bytes.fromhex(item["workspace"])) == 32
                 and 0 <= item["code"] < 2**32 and "signal" not in item, "return "+key)
            normal += 2
        need(values[-1]["signal"] == "SIGILL" and bytes.fromhex(values[-1]["output"]) == b"\xa5"*32, "trap")
        trap += 2
    need(normal == b["returned"] == 300 and trap == b["trapped"] == 12, "entry count")
    print("Verified 62 linked programs, 28 admission cases, 14 depth observations and 312 recursive calls.")


def service():
    package = read("package.json")
    lineage = read("lineage.json")
    direct = read("direct.json")["products"]
    need(package["direct"] == lineage["products"] == pin("direct.json")
         and package["lineage"] == pin("lineage.json") and package["source"] == lineage["checkout"]
         and lineage["driver"] == package["driver"] == pin("pack.py")
         and package["production_activated"] is False and package["service_executed"] is False, "packer lineage")
    need(len(lineage["roles"]) == 64 and len(lineage["bodies"]) == 62
         and set(lineage["roles"].values()) == set(lineage["bodies"])
         and {Path(p).stem:v for p,v in lineage["bodies"].items()} == {
             k:v["flat_sha256"] for k,v in direct.items()}, "direct role map")
    for key, n in (("audit",27),("bridge",4),("service",4)):
        row = package["products"][key]
        need(len(row["cases"]) == n and "complete" in row["cases"]
             and lineage["bodies"][lineage["roles"][key+":packer"]] == row["packer"], key)
    observed = read("observation.json")
    prior = read("../../docs/evidence/hia-native-f94386a/discovery.json")
    need(pin("observe.py") == observed["script"] and pin("package.json") == observed["package"]
         and observed["service"] == package["products"]["service"]["product"]
         and observed["controller"] == prior["controller_manifest"]
         and len(observed["cases"]) == 7 and observed["cases"] == [
             dict(audit=x["native_audit"], case=x["case"], code=x["returncode"], connects=0,
                  response=x["sha256"]) for x in prior["observations"]], "actual protocol replies")
    swap = read("swap.json")
    need(swap["driver"] == pin("swap.py") and swap["observation"] == pin("observation.json")
         and swap["baseline"] == pin("../hia_mcp_release/report.json")
         and swap["refusals"] == [11,19,11] and swap["default_changed"] is False
         and swap["worker_exercised"] is False and len(swap["history"]) == 3, "private transitions")
    flow = runpy.run_path(str(HERE/"swap.py"))
    old = None
    for i,item in enumerate(swap["history"],1):
        key = flow["DIRECT" if i == 2 else "MODULAR"]
        need(item["verified"] == dict(schema="hepta.hia.release-selection.v1",sequence=i,current=key,
             previous=old,operation="verify",release_verified=True) and item["replay"] == observed["cases"]
             and item["service"] == (observed if i==2 else prior)["service"]
             and item["size"] == (11803057 if i == 2 else 12873038)
             and item["chunks"] == (28 if i == 2 else 30), "installation "+str(i))
        old = key
    print("Verified direct service lineage, 35 packer calls, seven replies and 21 installation launches.")


if __name__ == "__main__":
    audit()
    service()
