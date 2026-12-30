"""Run the frozen short-input comparison in a private scratch directory."""
import ctypes as ct
import gc
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns as now

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(HERE), str(ROOT)]
from design import ARMS, ROUNDS, FLAGS, cases, schedule
import lower
import controls_short
from experiments.hia_leaf_pairs import paired, controls
from experiments.hia_leaf_store16 import store16
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_leaf_stream import emit_stream, FLAGS as LINK


def require(cond, message):
    if not cond:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def frozen():
    manifest = (HERE/"frozen.sha256").read_bytes()
    for line in manifest.decode().splitlines():
        sha, name = line.split("  ")
        file = (ROOT if "/" in name else HERE) / name
        require(digest(file.read_bytes()) == sha, ("source changed", name))
    return digest(manifest)


def run(work, cmd):
    subprocess.run(cmd, cwd=work, timeout=100, check=True,
                   env=dict(os.environ, LC_ALL="C", TMPDIR=str(work)))


def build(work):
    raw = (ROOT/"experiments/hia_state_workloads/tasks.hepta").read_bytes()
    paths = {arm: work/(arm+".so") for arm in ARMS}
    images, costs, objects = {}, {}, {}
    for arm in ARMS[:4]:
        begin = now()
        core = assemble_program(raw, source_name="tasks.hepta")
        require(core.sha256 == lower.CORE, "same core")
        if arm == "hia_table":
            obj = emit_stream(core, foreign_buffer_exports=lower.EXPORTS, mode="tables").object_bytes
        elif arm == "hia_pair":
            obj, _ = paired.emit(core, lower.EXPORTS)
        elif arm == "hia_store16":
            obj, old = store16.emit(core, lower.EXPORTS)
        else:
            obj, candidate = lower.emit(core)
        objects[arm] = digest(obj)
        (work/"image.o").write_bytes(obj)
        run(work, ["cc", *LINK, "image.o", "-o", paths[arm].name])
        costs[arm] = now() - begin
        lower.native.inspect_owned_shared_elf(paths[arm].read_bytes(), ("histogram", "json_marks"))
    require(obj == lower.emit(core)[0], "nondeterministic image")
    require(objects["hia_store16"] == "d1bd2de12fef67b576b6558dd627f1939bf96858afc9f367302fc56b07ad600b",
            "original store16 drift")
    tables = candidate["tables"]["json_marks"]
    require([t["sha256"] for t in tables] == [t["sha256"] for t in old["tables"]["json_marks"]],
            "changed transition data")
    start = now()
    for ext in ("rs", "cpp"):
        name = "matched." + ext
        (work/name).write_bytes((ROOT/"experiments/hia_leaf_matched"/name).read_bytes())
    controls_short.generate(work, tables)
    costs["control_generation"] = now()-start
    sources = {}
    for arm in ARMS[4:]:
        lang, kind = arm.split("_")
        file = ("matched" if kind == "table" else kind) + (".rs" if lang == "rust" else ".cpp")
        sources[arm] = digest((work/file).read_bytes())
        start = now()
        run(work, [*FLAGS[lang], file, "-o", paths[arm].name])
        costs[arm] = now()-start
    run(work, ["cc", "-O3", "-Wall", "-Werror", "-std=c11", "-shared", "-fPIC",
               str(HERE/"batch.c"), "-o", "batch.so"])
    batch = ct.CDLL(str(work/"batch.so"))
    v, u, z = ct.c_void_p, ct.c_uint32, ct.c_size_t
    batch.batch.argtypes = (v, v, z, v, z, z, u)
    batch.validate.argtypes = (v,)
    libs, tests, loads = [], {}, {}
    for arm in ARMS:
        images[arm] = digest(paths[arm].read_bytes())
        start = now()
        lib = ct.CDLL(str(paths[arm]))
        fn = ct.cast(lib.json_marks, v)
        loads[arm] = now()-start
        tests[arm] = batch.validate(fn)
        require(tests[arm] == 3*(65536+65*256)+80, (arm, tests[arm]))
        libs.append((lib,fn))
    return batch, libs, dict(candidate=candidate, objects=objects, images=images, compile_link_ns=costs,
                             loads_ns=loads, preflight_calls=tests, generated_controls=sources,
                             batch_sha256=digest((work/"batch.so").read_bytes()))


class Batch:
    def __init__(self, name, group, width, seed, raw):
        self.name = name
        self.width = width
        n = len(raw)
        chunks = (n+width-1)//width
        output = bytearray(n + 8*chunks)
        state, counts = seed, [0,0,0]
        for i in range(chunks):
            counts[state] += 1
            for p in range(i*width, min(n, (i+1)*width)):
                output[p], state = controls.transition(raw[p], state)
            output[n+8*i] = state
        require(state == 0, "incomplete document")
        self.input = ct.create_string_buffer(raw, n)
        self.expected = b"\xa5"*64 + bytes(output) + b"\xa5"*64
        self.storage = ct.create_string_buffer(len(self.expected))
        self.args = (self.input, n, ct.addressof(self.storage)+64, len(output), width, seed)
        self.info = dict(group=group, width=width, seed=seed, bytes=n, chunks=chunks, states=counts,
                         source=digest(raw), reference=digest(output))

    def run(self, batch, call):
        ct.memset(self.storage, 0xa5, len(self.expected))
        start = now()
        result = batch(call, *self.args)
        elapsed = now()-start
        require(result == 0 and self.storage.raw == self.expected, (self.name, "wrong return/marks/canary"))
        return elapsed


def machine():
    cpu = sorted(os.sched_getaffinity(0))
    require(platform.system() == "Linux" and platform.machine() == "x86_64" and len(cpu) == 1,
            "Linux x86-64, pin one logical CPU")
    model = next(line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                 if line.startswith("model name"))
    return dict(affinity=cpu, model=model, shared_host=True, kernel=platform.release(),
                tools={t: subprocess.check_output([t,"--version"],text=True).splitlines()[0]
                       for t in ("cc","g++","rustc","ld")})


def main():
    pin, host = frozen(), machine()
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        batch, libs, build_info = build(work)
        data = [Batch(*args) for args in cases()]
        require(len(set(t.info["source"] for t in data)) == len(data) == 20, "coverage")
        print("Verified all ABI checks. Beginning warmup.", file=sys.stderr, flush=True)
        for group in data:
            for _, fn in libs:
                group.run(batch.batch, fn)
                group.run(batch.batch, fn)
        timings = [[[0]*len(ARMS) for _ in data] for _ in range(ROUNDS)]
        gc.collect()
        gc.disable()
        events = []
        for r, pos, order in schedule(range(len(data))):
            for i in order:
                before = resource.getrusage(resource.RUSAGE_SELF)
                timings[r][pos][i] = data[pos].run(batch.batch, libs[i][1])
                after = resource.getrusage(resource.RUSAGE_SELF)
                delta = [getattr(after,k)-getattr(before,k) for k in
                         ("ru_nivcsw","ru_nvcsw","ru_minflt","ru_majflt")]
                if any(delta):
                    events.append([r,pos,i,*delta])
        gc.enable()
        require(all(ns > 0 for row in timings for task in row for ns in task), "missing sample")
        require(all(digest(t.input.raw) == t.info["source"] for t in data), "input changed")
        require(all(digest((work/(arm+".so")).read_bytes()) == build_info["images"][arm]
                    for arm in ARMS), "image changed")
        require(pin == frozen(), "frozen design changed")
        report = dict(schema="hepta.hia.experiment.short-json.v1", frozen_sha256=pin, host=host, flags=FLAGS,
                      arms=ARMS, cases=[dict(t.info, name=t.name) for t in data], build=build_info,
                      rounds=ROUNDS, warmups_per_arm_and_case=2, elapsed_ns=timings, events=events,
                      event_fields=["round","case","arm","involuntary","voluntary","minor","major"],
                      verified=True, production_qualified=False, formal_proof=False)
        print(json.dumps(report, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
