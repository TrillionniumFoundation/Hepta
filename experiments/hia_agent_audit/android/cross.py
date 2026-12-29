"""Submit only the original three compiler request batches. Compare all B3 payload bytes."""
from pathlib import Path
import json
from struct import pack
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from smoke import checkout, HEAD, TREE, APP, pin, need

IMAGE = "255bf46c353abf094175a6072e3abd12cc63a208cb1280294fa8eb871b9fb59b"
CODE = "e3eacd46a78d51582c304bec62cc43c4629e357734114489e1d224ae2acc607b"
WORKLOAD = "485281264696b2f76b005af51063fd9ec00f8d45ce7fed469436bbd1206f426f"
LIMIT = 1048576


def reference(root, chain):
    checkout(root)
    raw = (root / "experiments/hia_a64_cold/workloads.json").read_bytes()
    need(pin(raw) == WORKLOAD, "frozen workload")
    runs = json.loads(raw)[1:4]
    sys.path[:0] = [str(root / "experiments/hia_v9_arm64"), str(root)]
    import qualify
    need(Path(qualify.__file__).resolve().parent == root / "experiments/hia_v9_arm64", "module identity")
    sys.path.insert(0, str(root / "experiments/hia_a64_cold"))
    import run_cold as driver
    from tools import qualify_hia_selfhost as q
    from pins import PINS
    programs = driver.n.cycle.link.prior.PROGRAMS
    sources = {k: (root / path).read_bytes() for k, path in programs.items()}
    compiler = sources["compiler"]
    need(pin(compiler) == APP, "x86 compiler input")
    products, meta = driver.reference(compiler)
    need(pin(products[0]) == IMAGE and pin(products[2]) == CODE, "approved Android image")
    cold_bytes = (chain / "cold.json").read_bytes()
    cold = json.loads(cold_bytes)
    need(cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and cold["wall_elapsed_ns"] < 180_000_000_000
         and cold["generation_sha256"] == [PINS["selfhost"]] * 3, "accepted cold replay")
    evidence = chain / "cold.cold/qualification.evidence"
    b3 = (evidence / "B3.image.bin").read_bytes()
    need(len(b3) == 628108 and pin(b3) == PINS["selfhost"], "reviewed x86 B3")
    for key in ("B1", "B2", "B3"):
        need((evidence / (key + ".input.bin")).read_bytes() == compiler
             and (evidence / (key + ".image.bin")).read_bytes() == b3
             and (evidence / (key + ".output.bin")).read_bytes()[:len(b3)] == b3, "x86 generation " + key)
    edited = q.mutate_compiler(compiler)
    need((evidence / "M1.input.bin").read_bytes() == edited, "same source edit")
    m1 = (evidence / "M1.output.bin").read_bytes()[:len(b3)]
    need(pin(m1) == PINS["edited"] and m1 != b3, "first edited generation")
    sample = q.SAMPLE.read_bytes()
    requests = {
        "selfhost": compiler, "compiler": q.profile_source(compiler, "selfhost_exec"),
        "object": q.profile_source(compiler, "selfhost_elf"), "edited": edited,
        "frame": sources["frame"], "packer": q.profile_source(sources["packer"], "selfhost_exec"),
        "partition": (root / "experiments/hia_native_partition/partition.hepta").read_bytes(),
        "selfhost-restart": compiler, "short-workspace": sample, "short-output": sample, "bytesum": sample,
    }
    for part in driver.n.cycle.link.prior.PARTS[:-1]:
        requests[part] = (root / ("examples/hia_bootstrap/" + part + ".hepta")).read_bytes()
    requests.update({"reject-" + name: data for name, data in q.invalid_sources(sample).items()})
    need(len(requests) == 51, "three original compiler batches")
    batches = []
    for prior in runs:
        need(prior["key"] == "app-compiler" and prior["loaded_before"] == prior["loaded_after"] == CODE,
             "historical Android compiler identity")
        rows = []
        for r in prior["rows"]:
            key = r["name"]
            payload = requests.pop(key)
            need(pin(payload) == r["input_sha256"] and len(payload) == r["input_bytes"], "request " + key)
            rows.append(driver.Case(key, payload, cap=r["cap"], area=r["area"], fill=r["fill"], rc=r["rc"],
                                    digest=r["output_sha256"] if r["output_bytes"] else ""))
        frame = pack("<I", len(rows)) + b"".join(c.wire() for c in rows)
        need(prior["wire_bytes"] == len(frame) and prior["wire_sha256"] == pin(frame), "exact input stream")
        batches.append(rows)
    need(not requests, "all requests retained")
    return driver, products, meta, batches, b3, m1, runs, cold_bytes, evidence


def main(root, chain, measure=None, tools_path=None, output=None):
    driver, products, meta, batches, b3, m1, runs, cold_bytes, evidence = reference(root, chain)
    print("Historical ARM ELF, x86 B3, M1 and 51 original requests verified", flush=True)
    if measure is None:
        return
    from tools.qualify_hia_android_arm64_scalar import pinned_tools, require_shell_v2_feature
    from tools.qualify_hia_selfhost import inspect_selfhost_object
    smoke_raw = (measure / "observed.json").read_bytes()
    smoke = json.loads(smoke_raw)
    need(smoke["head"] == HEAD and smoke["tree"] == TREE and smoke["status"] == "PASS"
         and smoke["compiler_build"]["executable_sha256"] == IMAGE
         and smoke["device"]["cleanup_confirmed"], "completed device self-generation")
    app = measure / "app-compiler"
    need(app.read_bytes() == products[0] and not app.is_symlink(), "actual device ELF equals reference")
    image = (app, products[2], dict(meta, key="app-compiler"))
    raw_tools = tools_path.read_bytes()
    config = json.loads(raw_tools)
    tools = pinned_tools(config)
    adb = tools["adb"]["invocation_path"]
    lines = subprocess.check_output([adb, "devices", "-l"], text=True, timeout=10).splitlines()
    online = [s.split() for s in lines if len(s.split()) > 1 and s.split()[1] == "device"]
    need(len(online) == 1 and any(x.startswith("usb:") for x in online[0]), "previously bound USB device")
    need(not output.exists() and not output.is_relative_to(root), "fresh external output")
    output.mkdir(mode=0o700)
    device, observed = {}, {}
    with driver.n.session(tools, config["device"], require_shell_v2_feature, output, device) as batch:
        for request in batches:
            observed.update(batch(image, request))
    need(device["cleanup_confirmed"] and device["pin_rechecked"], "bound cleanup")
    for now, prior in zip(device["runs"], runs, strict=True):
        need(now["wire_sha256"] == prior["wire_sha256"] and now["status"] == 0
             and now["loaded_before"] == now["loaded_after"] == CODE, "unchanged device compiler")
        for item, old in zip(now["rows"], prior["rows"], strict=True):
            need(all(key == "elapsed_ns" or value == old[key] for key, value in item.items()),
                 "retained case " + item["name"])
    inventory = inspect_selfhost_object(observed["object"])
    need(observed["selfhost"] == observed["selfhost-restart"] == b3 == observed["object"][64:64+len(b3)]
         and inventory["text_sha256"] == pin(b3) and inventory["text_bytes"] == len(b3), "entire x86 compiler")
    need(observed["edited"] == m1, "entire edited compiler")
    need((evidence / "original-bytesum.output.bin").read_bytes()[:len(observed["bytesum"])]
         == observed["bytesum"], "sample bytes")
    need((chain / "cold.json").read_bytes() == cold_bytes and (evidence / "B3.image.bin").read_bytes() == b3
         and app.read_bytes() == products[0] and tools_path.read_bytes() == raw_tools
         and pinned_tools(config) == tools, "source inputs unchanged")
    checkout(root)
    for name in ("selfhost", "selfhost-restart", "edited", "object"):
        (output / (name + ".bin")).write_bytes(observed[name])
    report = dict(schema="hepta.hia.a64-cold-cross.v1", head=HEAD, tree=TREE, driver_sha256=pin(Path(__file__).read_bytes()),
                  smoke_sha256=pin(smoke_raw), arm64_elf_sha256=IMAGE, arm64_text_sha256=CODE, adb_sha256=tools["adb"]["sha256"],
                  cold_sha256=pin(cold_bytes), x86_b3_sha256=pin(b3), comparison_bytes=len(b3), b3_equal=True,
                  restarted_equal=True, object_text_equal=True, edited_equal=True, edited_sha256=pin(m1),
                  bytesum_equal=True, x86_outputs_executed=False, historical_workload_sha256=WORKLOAD,
                  products={k:pin(v) for k,v in observed.items() if v}, object=inventory, device=device,
                  valid=sum(bool(v) for v in observed.values()), refused=sum(not v for v in observed.values()), status="PASS")
    raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    need(all(v not in raw for v in (b"/home/", b"/tmp/", b"/workspace/", b"binding_sha256", b"transport_id")), "private")
    (output / "cross.json").write_bytes(raw)
    print("SHA256", pin(raw), flush=True)


if __name__ == "__main__":
    main(*[Path(arg).resolve() for arg in sys.argv[1:]])
