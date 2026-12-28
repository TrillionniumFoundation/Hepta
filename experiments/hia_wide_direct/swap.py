"""Change only the MCP service in an isolated HIA release and roll back."""
import json
import os
from pathlib import Path
import runpy
import stat
import sys

HERE = Path(__file__).resolve().parent
O = runpy.run_path(str(HERE/"observe.py"))
need, pin = O["need"], O["pin"]
MODULAR = "7e9676f92eb36f1671e75500e55175dac357a1bdc7693cfd6b5f95f5d6b5c0e6"
DIRECT = "5f41d2547479bed205590d1447eae0e10ac19796eea8b3f094e59d08a6f1a538"
HISTORY = "ecb18d94a12699d733e6441a4a2238c9b27a1fc92ae0d59a270e52f376f9af98"
OBSERVED = "bb03b3edb5b65d95aaf8f25e287d71eaa70b494cede9a1a5a10d6dae0cd81ac6"


def qualify(root, reference, controller, base, direct, work):
    os.umask(0o077)
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -IB")
    need(all(p.resolve() == p and p not in work.parents for p in (root, reference, controller, base, direct))
         and work.resolve() == work, "private paths")
    need(pin(reference/"qualify.py") == O["DRIVER"] and pin(reference/"report.json") == HISTORY,
         "reference profile")
    r = runpy.run_path(str(reference/"qualify.py"))
    need(pin(r["REFERENCE"]) == O["REFERENCE"] and pin(direct/"observation.json") == OBSERVED
         and pin(direct/"hia-mcp-service") == O["SERVICE"], "actual direct service")
    prior = json.loads(r["REFERENCE"].read_bytes())
    need(pin(r["DRIVER"]) == prior["driver"], "private configuration")
    fixture = runpy.run_path(str(r["DRIVER"]))
    manifest = controller/"hia-controller.json"
    child, sha, roles = r["child"], r["sha"], r["ROLES"]
    specs = json.loads((reference/"report.json").read_bytes())["members"][MODULAR]
    expected = {MODULAR:prior["service"], DIRECT:O["SERVICE"]}
    service_index = roles.index("hia-mcp-service")

    def checked():
        need(child(["git","--no-replace-objects","rev-parse","HEAD"],cwd=root).strip()
             == b"f94386a753e5812a18f73afab68d749010ac271d"
             and not child(["git","status","--porcelain"],cwd=root), "clean reference checkout")
        need(controller.name == fixture["PACKAGE"] and pin(manifest) == prior["controller_manifest"]
             and pin(controller/"HIA_AGENT_NATIVE_TOOL_CATALOG.json") == prior["catalog"], "catalog")
        files = json.loads(manifest.read_bytes())["files"]
        need(len(files) == 19 and all(pin(controller/k) == v for k,v in files.items()), "controller roles")
        need(base.name == MODULAR and len(specs) == len(roles) == 8
             and all(pin(base/name) == specs[name]["sha256"] for name in roles), "original release")
        need(pin(direct/"hia-mcp-service") == O["SERVICE"], "direct service changed")

    def package(writer, bodies, identity):
        sizes = "".join("%08d" % len(raw) for raw in bodies)
        output = bytearray()
        count = 0
        for i, raw in enumerate(bodies):
            for offset in range(0,len(raw),524288):
                data = ("%08d%08d" % (i,offset) + sizes).encode()+raw[offset:offset+524288]
                output.extend(child([writer/"hia-pack"],data))
                count += 1
        need(output == r["oracle"](bodies) and sha(output) == identity, "HIA release writer")
        return bytes(output), count

    checked()
    work.mkdir(mode=0o700)
    store = work/"releases"
    store.mkdir(mode=0o700)
    config = fixture["private_config"](root, work, controller)
    settings = (config, pin(config), manifest, prior["controller_manifest"])
    files = {identity:[(base/name).read_bytes() for name in roles] for identity in expected}
    files[DIRECT][service_index] = (direct/"hia-mcp-service").read_bytes()
    packs = {identity:package(base, bodies, identity)[0] for identity,bodies in files.items()}
    old, current, history = None, base, []
    child([base/"hia-release", "install", store, DIRECT], packs[MODULAR], 11)
    need(not list(store.iterdir()), "wrong package installed")
    for index,key in enumerate((MODULAR,DIRECT,MODULAR),1):
        change = "rollback" if index == 3 else "activate"
        image = packs[key]
        for mode in (("verify",) if index == 3 else ("install","verify")):
            receipt = json.loads(child([current/"hia-release", mode, store, key], image))
            need(receipt == dict(schema="hepta.hia.release-install.v1",sha256=key,files=8,
                                 bytes=len(image),published=mode=="install"), "release receipt")
        tool = current/"hia-select"
        if index == 3:
            child([tool,"activate",store,"1",MODULAR,DIRECT],packs[DIRECT],19)
            child([tool,"rollback",store,"2",DIRECT,MODULAR],packs[DIRECT],11)
            need(json.loads(child([tool,"verify",store,"2",DIRECT],packs[DIRECT])) ==
                 history[-1]["verified"], "refusal mutated selection")
        result = json.loads(child([tool,change,store,str(index-1),old or "-",key],image))
        need(result == dict(schema="hepta.hia.release-selection.v1",operation=change,sequence=index,
                            current=key,previous=old,release_verified=True), "selection receipt")
        current, old = store/key, key
        need({p.name for p in current.iterdir()} == set(roles), "inventory")
        for name,data in zip(roles,files[key],strict=True):
            p = current/name
            need(p.lstat().st_mode == stat.S_IFREG | 0o500 and p.read_bytes() == data, "changed "+name)
        rebuilt, count = package(current, [(current/name).read_bytes() for name in roles],key)
        need(image == rebuilt, "installed writer")
        verified = dict(result,operation="verify")
        need(json.loads(child([current/"hia-select","verify",store,str(index),key],image)) == verified,
             "before execution")
        replies = r["observe"](current/"hia-mcp-service",work/str(index),settings,
                               dict(prior, service=expected[key]),fixture["encode"])
        need(json.loads(child([current/"hia-select","verify",store,str(index),key],image)) == verified
             and pin(config) == settings[1], "after execution")
        history.append(dict(verified=verified, replay=replies, chunks=count, size=len(image), service=expected[key]))
        print(index, key, count, len(replies), flush=True)
    checked()
    need(all(h["replay"] == json.loads((direct/"observation.json").read_bytes())["cases"] for h in history),
         "case replay")
    out = work/"swap.json"
    out.write_text(json.dumps(dict(history=history, driver=pin(Path(__file__)), baseline=HISTORY,
        observation=OBSERVED, default_changed=False, worker_exercised=False, refusals=[11,19,11]),
        sort_keys=True,indent=2)+"\n")
    print("PRIVATE_SERVICE_ROLLBACK_PASS", pin(out))


if __name__ == "__main__":
    qualify(*map(Path,sys.argv[1:]))
