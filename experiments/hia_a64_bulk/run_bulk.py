"""Build and run the JSON-RPC read and persistence qualification on physical Android."""
import argparse
import json
import re
from pathlib import Path
import sys
import tempfile
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/"hia_a64_store"),str(HERE.parent/"hia_a64_read"),str(HERE.parent/"hia_a64_live"),str(HERE.parent/"hia_a64_rpc"),str(HERE.parent/"hia_a64_persistence"),str(HERE.parent/"hia_a64_service"),str(HERE.parent/"hia_a64_awk")]
import run_awk as boot
from run_awk import session, pin, need, canonical
import verify_store as prior

FILES = ("run_bulk.py","bulk_route.py","bulk_cases.py","bulk_plan.py","bulk_stream.py","bulk_owner.py","bulk_layout.py")


def sources():
    return {**{k:pin((HERE/k).read_bytes()) for k in FILES}, **{k:pin(v) for k,v in boot.sources().items()}}


def workload(tmp, replay, doc, invoke, target, remove, bind, raw):
    import bulk_cases as cases
    seed, doc["generations"] = boot.cold_stream(raw)
    need(seed == replay.programs["../source/stage3"][0], "exact Android-built seed")
    folder = tmp/"suite"
    folder.mkdir(mode=0o700)
    for k, data in replay.files.items():
        (folder/k).write_bytes(data)
    work = target+"/suite"
    stats = doc["suite"] = dict(controls={})

    def check():
        names = sorted(replay.files)
        lines = invoke("shell", "sha256sum", *[work+"/"+k for k in names]).splitlines()
        need([line.split()[0].decode() for line in lines] == [pin(replay.files[k]) for k in names],
             "source, case and driver custody")
        digest = invoke("shell", "sha256sum", target+"/source/stage3").split()[0].decode()
        need(digest == boot.IMAGE, "stage 3 custody")

    try:
        bind()
        begin = monotonic_ns()
        invoke("push", str(folder), target+"/", timeout=90)
        check()
        for label, status in (("badseed",91), ("badchild",92), ("full",0)):
            bind()
            data = invoke("shell", "-T", "cd", work, "&&", "sh", "driver", label, status=status, timeout=900)
            if status:
                need(not data, "no refused output")
                stats["controls"][label] = status
            else:
                stats.update(stream_bytes=len(data), stream_sha256=pin(data))
        check()
        stats["elapsed_ns"] = monotonic_ns()-begin
        doc["measured"] = replay.check(data,diagnostics=True)
    finally:
        bind()
        # Only remove names belonging to this qualification. Unrecognized
        # files leave a visible cleanup failure through rmdir.
        base = work+"/store"
        for actor in ("a","b"):
            store = base+"/"+actor
            for name in ("request-archive-v11","request-audit"):
                sub = store+"/"+name
                entries = invoke("shell","if","[","-d",sub,"];","then","ls","-A",sub,";","fi")
                names = {item for item in entries.decode().splitlines()
                         if re.fullmatch(r"(?:[0-9a-f]{64}\.json|\.[0-9a-f]{64}-[0-9a-f]{64}\.tmp)",item)}
                remove(sub,names)
            names = {".request-archive-v11-anchor.json"}
            entries = invoke("shell","if","[","-d",store,"];","then","ls","-A",store,";","fi")
            for item in entries.decode().splitlines():
                if re.fullmatch(r"\.archive-anchor-[0-9a-f]{64}\.tmp",item):
                    names.add(item)
            remove(store,names)
        names = set()
        for label,*_ in replay.events:
            names.update(cases.snapshots(label))
        names.update("stage-"+k[5:] for k in tuple(names) if k.startswith("page-"))
        remove(base,names)
        remove(work, set(replay.files) | replay.outputs)


def execute(root, manifest, output):
    need(not sys.flags.optimize and not output.exists() and not output.is_relative_to(root), "new private output")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from plan import r, scalar_q
    from bulk_plan import Replay
    m = manifest.read_bytes()
    config = {k:json.loads(m)[k] for k in ("adb","device")}
    profile = r.handoff.basis()
    tools = r.n.device_tools(config, profile)
    counts, git = r.n.process_audit(root, Path(tools["adb"]["resolved_binary"]))
    doc = dict(schema="hepta.hia.a64-bulk-store.v1", commit=profile["commit"], prior=prior.SECOND, device={},
               git_sha256=git, adb_sha256=tools["adb"]["sha256"], sources=sources())
    try:
        prior.retained()
        inputs = r.inputs(root)
        seed = r.reference(inputs[0])[0][0]
        replay = Replay(root, seed)
        doc["plan"] = replay.report
        print("verified inputs", pin(canonical(replay.report)), flush=True)
        with tempfile.TemporaryDirectory(dir=output) as work:
            tmp = Path(work)

            def follow(*args):
                workload(tmp, replay, doc, *args)

            batch = {k:v for k,v in boot.sources().items() if k in boot.BASE}
            raw = session(tools, config["device"], scalar_q.require_shell_v2_feature, tmp, batch, doc["device"], follow)
            need(boot.cold_stream(raw) == (seed, doc["generations"]), "cold response")
        need(doc["device"]["pin_rechecked"] and doc["device"]["cleanup_confirmed"] and
             inputs == r.inputs(root) and manifest.read_bytes() == m and sources() == doc["sources"] and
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
