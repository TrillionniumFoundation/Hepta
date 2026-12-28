"""Private two-profile release replay on Linux x86-64. No default installation."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import stat
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
DRIVER = HERE.parent / "hia_mcp_native_rebuild/discovery.py"
REFERENCE = HERE.parents[1] / "docs/evidence/hia-native-f94386a/discovery.json"
A = "063a2d4156ecf473c1458ece9f5148951b90135c699c63598973af923299a656"
B = "7e9676f92eb36f1671e75500e55175dac357a1bdc7693cfd6b5f95f5d6b5c0e6"
ROLES = ("hia-compiler", "hia-mcp-service", "hia-native", "hia-pack", "hia-planner",
         "hia-release", "hia-select", "hia-writer")
SOURCES = {"hia-pack": HERE / "pack.hepta",
           "hia-planner": HERE.parent / "hia_native_partition/partition.hepta",
           "hia-writer": HERE.parent / "hia_workspace_writer/writer.hepta"}
PINS = ("cffe8e4f5da1d68b7f53e9420fc37dacc0c22fbab59c0e24c80b7b63e2f25587",
        "6043d84a68df495c0bbdcc1fbead863460708230054c4161e2fe0ac247d060a8",
        "58b65a2ff34eeb7bfc7986fc0d731c3c004a9d4e09dc70e91577f36bbb64289c")


def need(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return sha256(data).hexdigest()


def digest(path):
    return sha(path.read_bytes())


def child(cmd, data=b"", code=0, **kwargs):
    res = subprocess.run(cmd, input=data, capture_output=True, timeout=55, **kwargs)
    need(res.returncode == code and not res.stderr and (code == 0 or not res.stdout),
         (Path(cmd[0]).name, code, res.returncode, len(res.stdout), len(res.stderr)))
    return res.stdout


def oracle(files):
    return b"HIAREL01" + struct.pack("<QQ", 8, 0) + b"".join(
        struct.pack("<QQQ", len(name), 0o500, len(raw)) + name.encode() + raw
        for name, raw in zip(ROLES, files, strict=True))


def observe(service, work, settings, prior, encode):
    def req(method, index=None, **params):
        msg = dict(method=method, params=params, jsonrpc="2.0")
        if index is not None:
            msg["id"] = index
        return encode(msg)

    config, pin, manifest, expected = settings
    init = (req("initialize", 1, protocolVersion=prior["version"], capabilities={},
                clientInfo={"name": "private-check", "version": "1"})
            + req("notifications/initialized") + req("ping", 2)
            + req("tools/list", 3) + req("resources/list", 4))
    local = init + b"".join(req("tools/call", i, name=name, arguments={})
                            for i, name in enumerate(prior["tools"][-3:], 5))
    exceptions = {"no-args": [], "config-pin": [config, "0"*64, manifest, expected],
                  "manifest-pin": [config, pin, manifest, "0"*64]}
    result = []
    work.mkdir(mode=0o700)
    for row in prior["observations"]:
        label = row["case"]
        data = local if label in ("readbacks", "reopen") else init
        trace = work / (label + ".trace")
        need(sha(data) == row["request_sha256"] and digest(config) == pin
             and digest(manifest) == expected and digest(service) == prior["service"], label)
        raw = child([shutil.which("strace"), "-f", "-qq", "-s", "256", "-o", trace,
                     "-e", "trace=execve,execveat,connect", service, *exceptions.get(label, settings)],
                    data, row["returncode"], cwd=work, env={"HOME": str(work), "TMPDIR": str(work)})
        text = trace.read_text()
        launches = [ln for ln in text.splitlines() if "execveat(" in ln]
        need(len(raw) == row["bytes"] and sha(raw) == row["sha256"] and not text.count("connect(")
             and text.count("execve(") == 1 and ('execve("' + str(service) + '",') in text
             and len(launches) == row["native_audit"] == int(label not in exceptions)
             and all(re.search(r'execveat\([0-9]+, "", \["hia-mcp-request-audit"\], .*AT_EMPTY_PATH\)\s*= 0$',
                               line) for line in launches), "observation " + label)
        result.append(dict(case=label, response=sha(raw), audit=len(launches),
                           connects=0, code=row["returncode"]))
    return result


def qualify(a):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python3 -IB")
    os.umask(0o077)
    out = a.output
    need(all(p.is_absolute() and p.resolve() == p for p in vars(a).values())
         and not any(p in out.parents for p in (a.root, a.generation, a.controller, HERE.parents[1])),
         "canonical, separate paths")
    need(digest(REFERENCE) == "fbbb0d446dd19f284f246890a066c156c46075750967689c38c5c34f0db886e9",
         "discovery observation")
    prior = json.loads(REFERENCE.read_bytes())
    need(digest(DRIVER) == prior["driver"], "configuration driver")
    driver = runpy.run_path(str(DRIVER))
    manifest = a.controller / "hia-controller.json"

    def inputs():
        need(child(["git", "--no-replace-objects", "rev-parse", "HEAD"], cwd=a.root).strip() ==
             b"f94386a753e5812a18f73afab68d749010ac271d" and
             not child(["git", "status", "--porcelain"], cwd=a.root), "clean configuration source")
        need(a.controller.name == driver["PACKAGE"] and digest(manifest) == prior["controller_manifest"]
             and digest(a.controller / "HIA_AGENT_NATIVE_TOOL_CATALOG.json") == prior["catalog"]
             and digest(a.service) == prior["service"], "service or controller")
        pins = json.loads(manifest.read_bytes())["files"]
        need(len(pins) == 19 and all(digest(a.controller / k) == v for k, v in pins.items()), "roles")
        need(tuple(map(digest, SOURCES.values())) == PINS, "assembly")

    inputs()
    out.mkdir(mode=0o700)
    bundle, store = out / "bundle", out / "releases"
    store.mkdir(mode=0o700)
    g = a.generation
    child(["/bin/bash", HERE / "produce.sh", g, a.service, a.planner, a.writer, bundle])
    bodies, images = {}, {}
    for name, pin in (("flat", A), ("exec", B)):
        files = [g/"compiler", a.service, g/name, bundle/"pack", a.planner, g/"hia-release", g/"hia-select", a.writer]
        bodies[pin] = [f.read_bytes() for f in files]
        images[pin] = (bundle / (name+".pack")).read_bytes()
        need(sha(images[pin]) == pin and images[pin] == oracle(bodies[pin]), "independent package")
    print("packages", A, B, flush=True)
    config = driver["private_config"](a.root, out, a.controller)
    settings = (config, digest(config), manifest, prior["controller_manifest"])
    refusals = []

    def release(owner, op, pin, publish):
        receipt = json.loads(child([owner / "hia-release", op, store, pin], images[pin]))
        need(receipt == dict(schema="hepta.hia.release-install.v1", sha256=pin, files=8,
                             bytes=len(images[pin]), published=publish), "installation receipt")

    def reject(name, owner, tool, args, data, code):
        child([owner / tool, args[0], store, *args[1:]], data, code)
        refusals.append([name, code])

    reject("package", g, "hia-release", ["install", B], images[A], 11)
    need(not list(store.iterdir()), "refused release published")
    history = []
    current = g
    last = None
    for i, pin in enumerate((A, B, A), 1):
        folder = store / pin
        if i < 3:
            release(current, "install", pin, True)
        release(current, "verify", pin, False)
        op = "activate" if i < 3 else "rollback"
        select = current / "hia-select"
        if i == 3:
            reject("stale", current, "hia-select", ["activate", "1", A, B], images[B], 19)
            reject("wrong-rollback", current, "hia-select", ["rollback", "2", B, A], images[B], 11)
            need(json.loads(child([select, "verify", store, "2", B], images[B])) == history[-1]["verified"],
                 "rollback refusal changed selection")
        change = json.loads(child([select, op, store, str(i-1), last or "-", pin], images[pin]))
        need(change == dict(schema="hepta.hia.release-selection.v1", operation=op, sequence=i, current=pin,
                            previous=last, release_verified=True), "selection")
        need({p.name for p in folder.iterdir()} == set(ROLES), "inventory")
        for name, data in zip(ROLES, bodies[pin], strict=True):
            p = folder / name
            need(p.lstat().st_mode == stat.S_IFREG | 0o500 and p.read_bytes() == data, "member " + name)
        current = folder
        select = current / "hia-select"
        status = json.loads(child([select, "status", store]))
        checked = json.loads(child([select, "verify", store, str(i), pin], images[pin]))
        need(status == dict(change, operation="status", release_verified=False) and
             checked == dict(change, operation="verify"), "selected readback")
        agent = current / "hia-native"
        caps = child([agent, "capabilities"])
        need(json.loads(caps)["build_profile"] == int(pin == B)*2, "agent profile")
        compiled = {}
        for role, source in SOURCES.items():
            raw, image = source.read_bytes(), (current / role).read_bytes()
            front, sep, remainder = raw.partition(b"\n")
            need(front.endswith(b" selfhost_exec") and sep, "executable profile")
            flat = front.removesuffix(b"_exec") + sep + remainder
            compiler = current / "hia-compiler"
            need(child([compiler], raw) == image and child([compiler], flat) == image[542:],
                 "compiler rebuild " + role)
            if pin == A:
                denied = subprocess.run([agent, "assemble"], input=raw, capture_output=True, timeout=20)
                need(denied.returncode == 2 and not denied.stdout and json.loads(denied.stderr) ==
                     dict(schema="hepta.hia.agent-stdio.v1", status="rejected", category="input_or_semantic"),
                     "flat agent accepted executable assembly")
            assembled = child([agent, "assemble"], flat if pin == A else raw)
            need(assembled == (image[542:] if pin == A else image), "agent rebuild " + role)
            compiled[role] = dict(profile="flat" if pin == A else "exec", sha256=sha(assembled),
                                  refused_exec=pin == A, bytes=len(assembled))
        rebuilt = bytearray()
        sizes = "".join("%08d" % len(data) for data in bodies[pin])
        chunks = 0
        for k, name in enumerate(ROLES):
            member = (current / name).read_bytes()
            for start in range(0, len(member), 524288):
                envelope = ("%08d%08d" % (k, start) + sizes).encode()
                rebuilt.extend(child([current / "hia-pack"], envelope + member[start:start+524288]))
                chunks += 1
        need(rebuilt == images[pin], "installed writer round trip")
        replies = observe(current/"hia-mcp-service", out / str(i), settings, prior, driver["encode"])
        need(json.loads(child([select, "verify", store, str(i), pin], images[pin])) == checked,
             "state after execution")
        history.append(dict(verified=checked, capabilities=sha(caps), chunks=chunks, assembled=compiled, replay=replies))
        last = pin
        print("qualified selection", i, pin, flush=True)
    inputs()
    need(history[0]["capabilities"] == history[2]["capabilities"] != history[1]["capabilities"]
         and history[0]["replay"] == history[1]["replay"] == history[2]["replay"]
         and digest(config) == settings[1], "restart or rollback")
    result = dict(schema="hepta.hia.mcp-private-release.v1", history=history, refusals=refusals,
                  reference=digest(REFERENCE), installed_service=prior["service"],
                  members={pin: {k: dict(sha256=sha(v), size=len(v))
                                 for k, v in zip(ROLES, vs, strict=True)} for pin, vs in bodies.items()},
                  scripts={f: digest(HERE/f) for f in ("pack.hepta", "generate.py", "produce.sh", "qualify.py")},
                  default_changed=False, worker_exercised=False)
    report = out / "report.json"
    report.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print("PRIVATE_RELEASE_PASS", digest(report), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "generation", "service", "planner", "writer", "controller", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    qualify(parser.parse_args())
