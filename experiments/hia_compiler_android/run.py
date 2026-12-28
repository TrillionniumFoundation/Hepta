"""Qualify the HIA cross compiler and Agent construction on physical arm64 Android."""
import argparse
import json
from pathlib import Path
import platform
from struct import pack
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import produce as p
from produce import need, pin, LIMIT
from pins import PINS, MUTATION, AGENT
from mobile import Request as R, session
from qualify import cases
import routes


def stages(root, q, batch):
    sources = {k: (root / v).read_bytes() for k, v in p.PROGRAMS.items()}
    compiler = sources["compiler"]
    packer = sources["packer"]
    changed = q.mutate_compiler(compiler)
    outputs, calls = {}, []

    def stage(key, requests):
        for r in requests:
            need(r.key not in outputs, "duplicate stage key")
            calls.append((key, r))
        outputs.update(batch(key, requests))
        for r in requests:
            if r.key in PINS:
                need(pin(outputs[r.key]) == PINS[r.key], "known image "+r.key)

    stage("frame", [R("compiler-source", b"S"+compiler), R("packer-source", b"P"+packer),
                    R("bad-frame", b"Sbad\n", error=q.INVALID)])
    need(outputs["compiler-source"] == q.profile_source(compiler, "selfhost_exec") and
         outputs["packer-source"] == q.profile_source(packer, "selfhost_exec"), "HIA profile rewrite")
    stage("compiler", [R("selfhost", compiler), R("compiler", outputs["compiler-source"]),
                       R("object", q.profile_source(compiler, "selfhost_elf")),
                       R("edited", changed), R("frame", sources["frame"]), R("packer", outputs["packer-source"]),
                       R("partition", (p.PART / "partition.hepta").read_bytes())])
    stage("compiler", [R(k, (root / (p.SRC+k+".hepta")).read_bytes()) for k in p.PARTS[:-1]]
          + [R("selfhost-restart", compiler, fill=0xa5)])
    need(outputs["selfhost-restart"] == outputs["selfhost"], "compiler repeat")
    sample = q.SAMPLE.read_bytes()
    stage("compiler", [R("reject-"+name, src, error=q.INVALID) for name, src in q.invalid_sources(sample).items()]
          + [R("short-workspace", sample, size=LIMIT-1, error=q.NO_SPACE),
             R("short-output", sample, cap=16, error=q.NO_SPACE), R("bytesum", sample)])
    stage("frame", [R(k+".record", b"L"+outputs[k]) for k in p.PARTS])
    pieces = [outputs[k] for k in p.PARTS]
    for k, data in zip(p.PARTS, pieces):
        need(outputs[k+".record"] == pack("<Q", len(data))+data, "length framing "+k)
    records = b"".join(outputs[k+".record"] for k in p.PARTS)
    profiles = ("flat", "elf", "exec")
    stage("frame", [R(k+".request", str(i).encode()+records) for i, k in enumerate(profiles)]
          + [R("bad-record", b"2"+records[:-1], error=q.INVALID)])
    for i, key in enumerate(profiles):
        expected = b"HIAAGNT2"+pack("<5Q", *map(len, pieces), i)+b"".join(pieces)
        need(outputs[key+".request"] == expected, "exact packer envelope "+key)
    stage("packer", [R(k, outputs[k+".request"]) for k in profiles]
          + [R("bad-packet", b"X"+outputs["exec.request"][1:], error=q.INVALID)])
    routes.frontends(root, q, stage, outputs)
    return outputs, calls


def compare(root, q, work, outputs, calls, report):
    """All host execution starts *after* the device directory has been removed."""
    for key, digest in PINS.items():
        need(pin(outputs[key]) == digest, "reviewed host input "+key)
    obj = outputs["object"]
    inventory = q.inspect_selfhost_object(obj)
    need(inventory["machine"] == "EM_X86_64" and inventory["entry_wrapper_bytes"] == 78 and
         inventory["text_sha256"] == PINS["selfhost"] and inventory["text_bytes"] == 628108 and
         obj[64:64+628108] == outputs["selfhost"], "entire compiler inside ELF64 ET_REL")
    host = dict(compiler_object=inventory, producer="Android arm64-v8a", target="Linux x86-64")
    from tools.qualify_hia_selfhost_cli import inspect_executable
    host["executables"] = {k: inspect_executable(outputs[k]) for k in (*AGENT, "partition")}
    seen = {r["key"]: r for batch in report["runs"] for r in batch["rows"]}
    need(len(seen) == len(calls), "call count")
    for key in ("selfhost", "edited", "partition", "compiler", "frame", "packer", "exec"):
        path = work/key
        path.write_bytes(outputs[key])
        path.chmod(0o500 if key not in ("selfhost", "edited") else 0o400)
    seed = work/"selfhost"
    checked = []
    env = {"PATH": "", "LC_ALL": "C", "HOME": str(work)}
    for tool, r in calls:
        if tool not in ("compiler", "packer", "frame"):
            continue
        data = outputs[r.key]
        if tool == "compiler":
            with tempfile.TemporaryDirectory(dir=work) as temp:
                receipt, buf = q.invoke(Path(temp), "confirm", seed, r.src, capacity=r.cap,
                                        workspace_size=r.size, workspace_fill=r.fill)
            need(receipt["status"] == "returned" and type(receipt["abi_status"]) is int and
                 receipt["abi_status"] == 0 and type(receipt["core_u32"]) is int and
                 receipt["core_u32"] == seen[r.key]["return_u64"] and receipt["source_unchanged"] is True and
                 receipt["output_unchanged"] is seen[r.key]["output_unchanged"] and
                 receipt["forbidden_compiler_modules_loaded"] == [] and buf[:len(data)] == data and
                 receipt["artifact_sha256"] == PINS["selfhost"] and receipt["input_sha256"] == pin(r.src),
                 "flat child differential "+r.key)
        if r.error != q.NO_SPACE:
            path = work/tool
            need(pin(path.read_bytes()) == PINS[tool], "pinned executable")
            result = subprocess.run([path], input=r.src, env=env, cwd=work, capture_output=True, timeout=20)
            need(result.returncode == (2 if r.error else 0) and not result.stderr and result.stdout == data and
                 pin(path.read_bytes()) == PINS[tool], "executable differential "+r.key)
        checked.append(r.key)
    host["compared"] = checked
    host["cli"] = routes.compare(work, calls, outputs, env)
    print("checked executable and flat differentials", len(checked), flush=True)

    for name, expected in (("selfhost", [PINS["selfhost"]]*3), ("edited", MUTATION)):
        source = next(r.src for _, r in calls if r.key == name)
        previous = work/name
        chain = [pin(previous.read_bytes())]
        for n in range(1, 3):
            need(pin(previous.read_bytes()) == expected[n-1], "pinned compiler successor")
            previous, receipt = q.compile_stage(work, name+str(n), previous, source)
            need(pin(previous.read_bytes()) == receipt["produced_sha256"] == expected[n], "fixed point "+name)
            chain.append(expected[n])
        host[name+"_chain"] = chain
    rows = cases(root, work/"partition")
    host["partition"] = {"successes": sum(r[2] is not None for r in rows),
                         "refused": sum(r[2] is None for r in rows),
                         "roster_sha256": pin(json.dumps([(k, pin(src), pin(data or b"")) for k, src, data in rows],
                                                        separators=(",", ":")).encode())}
    print("checked both successor chains and planner", len(rows), flush=True)
    stage = work/"rebuild"
    result = subprocess.run(["/bin/bash", root/p.AGENT/"rebuild.sh", root, work/"exec", stage],
                            env={**env, "PATH": "/usr/bin:/bin"}, cwd=work, capture_output=True, timeout=180)
    need(not result.returncode and result.stdout.endswith(b"NATIVE_AGENT_STDIO_REPLAY_PASS\n") and
         not result.stderr, f"reviewed Agent rebuild {result.returncode}")
    runs = []
    for n in range(1, 4):
        folder = stage/("g"+str(n))
        files = {}
        for k in (*AGENT, *(n+".record" for n in p.PARTS)):
            raw = (folder/k).read_bytes()
            need(raw == outputs[k], "Agent generation "+k)
            files[k] = pin(raw)
        caps = (folder/"capabilities.json").read_bytes()
        need(json.loads(caps), "Agent capabilities")
        files["capabilities.json"] = pin(caps)
        runs.append(files)
    need(runs[0] == runs[1] == runs[2], "generation identity")
    host["rebuild"] = runs
    print("checked three Agent generations", flush=True)
    return host


def qualify(root, manifest, output):
    need(sys.flags.optimize == 0 and sys.platform == "linux" and platform.machine() == "x86_64",
         "Linux x86-64 with assertions")
    need(not output.exists() and not output.is_relative_to(root), "fresh private output directory")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    sources = p.source_check(root)
    from tools import qualify_hia_selfhost as q
    from tools.qualify_hia_android_arm64_scalar import elf_function, pinned_tools, require_shell_v2_feature
    raw = manifest.read_bytes()
    config = json.loads(raw)
    tools = pinned_tools(config)
    report = {}
    try:
        with tempfile.TemporaryDirectory(dir=output) as temp:
            work = Path(temp)
            folder = work/"build"
            codes, receipt = p.make(root, folder, tools, elf_function)
            print("verified six native tools", flush=True)
            with session(tools, config["device"], require_shell_v2_feature, folder, codes, receipt, report) as run:
                outputs, calls = stages(root, q, run)
            need(report["cleanup_confirmed"] and report["pin_rechecked"], "device cleanup")
            need(sources == p.source_check(root), "reviewed sources before host execution")
            host = compare(root, q, work, outputs, calls, report)
            need(all(pin((folder / name).read_bytes()) == digest for name, digest in receipt["files"].items()),
                 "post-run artifact identity")
            need(p.make(root, work/"replay", tools, elf_function) == (codes, receipt), "full rebuild")
        need(manifest.read_bytes() == raw and tools == pinned_tools(config) and sources == p.source_check(root),
             "final tools and inputs")
    except Exception as exc:
        (output/"incomplete.json").write_text(json.dumps(dict(error=type(exc).__name__, observations=report)))
        raise
    doc = dict(schema="hepta.hia.cross-compiler.android-arm64-to-linux-x86-64.v1",
               commit=p.COMMIT, tree=p.TREE, reference=p.BASELINE, sources=sources,
               tools={k: v["sha256"] for k, v in tools.items()}, build=receipt, replay_verified=True,
               android=report, verification=host)
    data = (json.dumps(doc, sort_keys=True, separators=(",", ":"))+"\n").encode()
    (output/"results.json").write_bytes(data)
    print("verified results.json", len(data), pin(data), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "manifest", "output"):
        parser.add_argument("--"+name, required=True, type=Path)
    args = parser.parse_args()
    qualify(*(f.resolve() for f in (args.root, args.manifest, args.output)))
