"""Physical source cold start on Android and resident replay without any native upload."""
import argparse
import json
from pathlib import Path
from struct import unpack_from
import sys
import tempfile
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
RESIDENT = HERE.parent/"hia_a64_resident"
COLD = HERE.parent/"hia_a64_cold"
sys.path[:0] = [str(HERE), str(RESIDENT)]
from flow import canonical, need, pin, recipe
from phone import BASE, session

SOURCE = "ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6"
IMAGE = "4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f"
TEXT = "168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5"
DRIVER = "8d166da62464bec19f2c6edfe49957ea506c5fcb89f43c5a6f1834043b8f424b"
STEPS = "06e64a7e8c1d19649fd18d7f97e2e193058c28d7302fd42245ccdf85a0c703b4"
FILES = ("lower.awk", "machine.awk", "seed.sh", "run_awk.py", "phone.py", "schedule.py")
HEADER = b"224876 22651017 327680\n"


def sources():
    files = {k:(HERE/k).read_bytes() for k in FILES}
    raw = (COLD/"cold.hepta").read_bytes()
    need(pin(raw) == SOURCE, "frozen compiler source")
    return {**files, "cold.hepta":raw}


def cold_stream(raw):
    need(raw[:len(HEADER)] == HEADER and len(raw) == len(HEADER)+3*872520, "complete cold response")
    offset, generations, previous = len(HEADER), [], None
    for i in range(1, 4):
        part = raw[offset:offset+872520]
        offset += len(part)
        before, tail = part[:272408], part[-272408:]
        returned, ns, same = unpack_from("<3Q", part, len(before))
        out = part[len(before)+24:-len(tail)]
        need(returned == len(out) == 327680 and same == 0 and 0 < ns <= 20000000000 and
             before == tail == out[8192:280600] and pin(before) == TEXT and pin(out) == IMAGE and
             (previous is None or previous == out), "verified generation "+str(i))
        generations.append(dict(generation=i, elapsed_ns=ns, loaded_before=pin(before), loaded_after=pin(tail),
                                output_sha256=pin(out), response_sha256=pin(part)))
        previous = out
    return previous, generations


def test_files(schedule):
    driver, programs, wires = recipe(schedule.steps)
    need(pin(driver) == DRIVER and pin(canonical(schedule.steps)) == STEPS, "original resident schedule")
    files = {"driver":driver, **{name:schedule.wires[digest] for digest,name in wires.items()}}
    need(len(files) == 127 and all(b"\x7fELF" not in body for body in files.values()), "no uploaded ELF")
    return files, programs


def workload(tmp, schedule, doc, invoke, target, remove, bind, raw):
    seed, doc["generations"] = cold_stream(raw)
    schedule.prepare(seed)
    doc["plan"] = schedule.observations()
    extra, programs = test_files(schedule)
    folder = tmp/"suite"
    folder.mkdir(mode=0o700)
    for name, body in extra.items():
        (folder/name).write_bytes(body)
    working = target+"/suite"
    uploaded = {name:pin(v) for name,v in extra.items()}
    stats = doc["suite"] = dict(controls={}, files=len(extra), upload_bytes=sum(map(len, extra.values())),
                                uploaded=pin(canonical(uploaded)), driver_sha256=pin(extra["driver"]))

    def check():
        names = sorted(uploaded)
        for i in range(0, len(names), 24):
            group = names[i:i+24]
            lines = invoke("shell", "sha256sum", *[working+"/"+k for k in group]).splitlines()
            need([line.split()[0].decode() for line in lines] == [uploaded[k] for k in group], "suite custody")

    try:
        bind()
        begin = monotonic_ns()
        invoke("push", str(folder), target+"/", timeout=90)
        check()
        # The compiled stage already exists in the private source directory.
        # No host-returned version is staged as a new executable.
        invoke("shell", "mv", target+"/source/stage3", working+"/m000")
        need(invoke("shell", "sha256sum", working+"/m000").split()[0].decode() == IMAGE, "local stage 3")
        for label, status in (("badseed", 91), ("badchild", 92), ("full", 0)):
            bind()
            data = invoke("shell", "-T", "cd", working, "&&", "sh", "driver", label, status=status, timeout=180)
            if status:
                need(not data, "no refused publication")
                stats["controls"][label] = status
            else:
                need(len(data) == sum(s["response_bytes"] for s in schedule.steps), "all resident results")
                stats.update(stream_sha256=pin(data), stream_bytes=len(data))
        check()
        stats["elapsed_ns"] = monotonic_ns()-begin
        doc["measured"] = schedule.check(data)
    finally:
        bind()
        known = set(uploaded) | set(programs.values()) | {"response", "assembled"} | {
            f"r{j:03d}" for s in schedule.steps for j, _, _ in s["segments"] if j >= 0}
        remove(working, known)


def execute(root, manifest, output):
    need(not sys.flags.optimize and not output.exists() and not output.is_relative_to(root), "new private output")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from schedule import OnDevice, r
    from plan import scalar_q, audit
    m = manifest.read_bytes()
    config = {k:json.loads(m)[k] for k in ("adb", "device")}
    profile = r.handoff.basis()
    tools = r.n.device_tools(config, profile)
    counts, git = r.n.process_audit(root, Path(tools["adb"]["resolved_binary"]))

    def no_host_interpreter(event, args):
        if event == "exec" and args[0].co_filename == "<checked HIA basic blocks>":
            raise ValueError("host interpreter forbidden")

    sys.addaudithook(no_host_interpreter)
    files = sources()
    doc = dict(schema="hepta.hia.a64-awk.v1", prior=audit.FIRST, commit=profile["commit"], device={},
               git_sha256=git, adb_sha256=tools["adb"]["sha256"], sources={k:pin(v) for k,v in files.items()})
    try:
        schedule = OnDevice(root)
        with tempfile.TemporaryDirectory(dir=output) as work:
            tmp = Path(work)

            def follow(*args):
                workload(tmp, schedule, doc, *args)

            batch = {k:files[k] for k in BASE}
            raw = session(tools, config["device"], scalar_q.require_shell_v2_feature, tmp, batch, doc["device"], follow)
            need(cold_stream(raw)[1] == doc["generations"], "full response comparison")
        need(doc["device"]["pin_rechecked"] and doc["device"]["cleanup_confirmed"] and
             schedule.sources == r.inputs(root) and manifest.read_bytes() == m and sources() == files and
             tools == r.n.device_tools(config, profile), "final custody")
    except Exception as exc:
        doc["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_bytes(canonical(doc))
        raise
    doc["host_process_requests"] = dict(counts)
    data = canonical(doc)
    (output/"results.json").write_bytes(data)
    print("verified", len(data), pin(data), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "manifest", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    execute(*(p.resolve() for p in vars(parser.parse_args()).values()))
