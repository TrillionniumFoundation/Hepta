"""Build the resident schedule from the verified cold profile and prior request identities."""
from pathlib import Path
from struct import pack, unpack_from
import sys

HERE = Path(__file__).resolve().parent
COLD = HERE.parent/"hia_a64_cold"
sys.path[:0] = [str(COLD), str(HERE)]
import audit
import run_cold as r
from run_cold import Case, need, pin, canonical
from device import observe
from tools import qualify_hia_android_arm64_scalar as scalar_q
from tools import qualify_hia_selfhost as self_q
import flow


def length(parts):
    return sum(len(v) if isinstance(v, bytes) else v[2] for v in parts)


def byte_stream(parts):
    chunks, segments = [], []
    offset = 0
    for v in parts:
        if not isinstance(v, bytes):
            segments.append(v)
            continue
        if not v:
            continue
        if segments and segments[-1][0] == -1:
            _, start, n = segments.pop()
            segments.append((-1, start, n+len(v)))
        else:
            segments.append((-1, offset, len(v)))
        offset += len(v)
        chunks.append(v)
    return b"".join(chunks), [] if len(segments) == 1 and segments[0][0] == -1 else segments


def requests(rows, payloads):
    parts = [pack("<I", len(rows))]
    for row, src in zip(rows, payloads, strict=True):
        pieces = [src] if isinstance(src, bytes) else src
        n = length(pieces)
        need(n == row["input_bytes"], "complete request "+row["name"])
        parts.extend([pack("<5I", n, row["cap"], row["area"], row["fill"], int(row["full"])), *pieces])
    return byte_stream(parts)


class Schedule:
    def __init__(self, root):
        self.root = root
        self.prior, _ = audit.retained()
        self.sources = r.inputs(root)
        self.images = self.prior["images"]
        self.runs = self.prior["device"]["runs"]
        self.steps, self.controls, self.wires, self.locations = [], [], {}, {}
        self.bodies = {}
        self.results = {}

    def add(self, ix, wire, segments=None, child=None, cases=None):
        prior = self.runs[ix]
        tool = prior["key"]
        program = self.images[tool]
        text = self.bodies[tool]
        if child:
            rows = [next(z for z in prior["rows"] if z["name"] == child)]
            status = 0
            request = pin(wire)
            file = self.images[child]["executable_sha256"]
            size = self.images[child]["file_bytes"]
            response = 2*len(text)+24+size
        else:
            rows = prior["rows"]
            status = prior["status"]
            request = prior["wire_sha256"]
            file, size, response = "", 0, prior["stdout_bytes"]
        need(pin(text) == program["text_sha256"] and (segments or request == pin(wire)), "verified request")
        if not status:
            pos = len(text)
            for row in rows:
                n = row["output_bytes"]
                self.locations[ix, row["name"]] = (len(self.steps), pos+24, n)
                pos += 24+n
            need(pos+len(text) == response, "stream extent")
        digest = pin(wire)
        self.wires[digest] = wire
        self.steps.append(dict(program=tool, program_sha256=program["executable_sha256"], text_bytes=len(text),
                               static_bytes=len(wire), static_sha256=digest, wire_sha256=request,
                               segments=segments or [], status=status, calls=[x["name"] for x in rows],
                               response_bytes=response, output=child, output_sha256=file, output_bytes=size))
        self.controls.append((ix, rows, cases))

    def cases(self, ix, tool, cases, payloads=None):
        held = self.runs[ix]
        wire = pack("<I", len(cases))+b"".join(c.wire() for c in cases)
        need(held["key"] == tool and pin(wire) == held["wire_sha256"], "retained batch "+str(ix))
        if payloads is None:
            self.add(ix, wire, cases=cases)
        else:
            self.add(ix, *requests(held["rows"], payloads), cases=cases)
        return {c.name:c.expected for c in cases}

    def part(self, index, name, skip=0, count=None):
        step, pos, n = self.locations[index, name]
        if count is None:
            count = n-skip
        need(0 <= skip and 0 < count <= n-skip, "slice only returned bytes")
        return step, pos+skip, count

    def agent(self):
        # Reuse the historical request shapes. Insert marked response
        # slices on-device wherever a request depends on an earlier HIA call.
        mod, _ = r.workload.predecessor()
        p = mod.p
        q = self_q
        sources = {k:(self.root/v).read_bytes() for k, v in p.PROGRAMS.items()}
        compiler = sources["compiler"]

        def group(ix, rows):
            self.add(ix, *requests(self.runs[ix]["rows"], rows))

        take = self.part
        group(10, [b"S"+compiler, b"P"+sources["packer"], b"Sbad\n"])
        group(11, [compiler, [take(10, "compiler-source")], q.profile_source(compiler, "selfhost_elf"),
                   q.mutate_compiler(compiler), sources["frame"], [take(10, "packer-source")],
                   (p.PART/"partition.hepta").read_bytes()])
        group(12, [(self.root/(p.SRC+k+".hepta")).read_bytes() for k in p.PARTS[:-1]]+[compiler])
        sample = q.SAMPLE.read_bytes()
        group(13, [*q.invalid_sources(sample).values(), sample, sample, sample])
        group(14, [[b"L", take(11 if k == "selfhost" else 12, k)] for k in p.PARTS])
        records = [take(14, k+".record") for k in p.PARTS]
        group(15, [[tag, *records] for tag in (b"0", b"1", b"2")]+
              [[b"2", *records[:-1], take(14, "selfhost.record", count=records[-1][2]-1)]])
        group(16, [[take(15, k+".request")] for k in ("flat", "elf", "exec")]+
              [[b"X", take(15, "exec.request", skip=1)]])

        class StaticGroupsReady(Exception):
            pass

        sequence = iter(range(17, 20))

        def static(key, rows):
            index = next(sequence)
            group(index, [x.src for x in rows])
            if index == 19:
                raise StaticGroupsReady

        try:
            mod.routes.frontends(self.root, q, static, {})
        except StaticGroupsReady:
            pass
        group(20, [[take(i, k)] for i, k in ((18, "json-sample"), (18, "json-framer"),
                                               (18, "json-partition"), (19, "expand-v2"))])
        group(21, [[take(20, "compile-"+k)] for k in
                   ("json-sample", "json-framer", "expand-v2", "expand-v2")])
        group(22, [b"verify", b"check-assembly"])

    def scalar(self):
        fragments = []

        def inputs(tool, cases):
            ix = {"arm64_scalar_packet":140, "arm64_scalar_lowering":141, "arm64_encoding":142,
                  "arm64_object_container":143}[tool]
            payloads = [c.src for c in cases]
            if ix == 141:
                for j, c in enumerate(cases[:-1]):
                    payloads[j] = [self.part(140, c.name)]
            elif ix == 142:
                for c in cases:
                    if c.name.startswith("fragment-"):
                        n = unpack_from("<Q", c.expected)[0]
                        fragments.append((c.name, n))
            elif ix == 143:
                for j, c in enumerate(cases[:-1]):
                    first = 64+len(c.name)
                    n = len(c.src)-first
                    if c.name == "hia_portable_u8_subtracted":
                        code = [self.part(142, name, 8, size) for name, size in fragments]
                    else:
                        code = [self.part(141, c.name, 16, n)]
                    payloads[j] = [c.src[:first], *code]
            return self.cases(ix, tool, cases, payloads)

        objects = r.fixtures.objects(scalar_q, inputs, {k:k for k in r.scalar.WORDS})
        need({k:pin(v) for k, v in objects.items()} == self.prior["scalar_objects"], "scalar products")

    def build(self, tmp):
        source, _, large, _ = self.sources
        seed = r.boot(tmp, source, self.results)
        need(seed[2] == self.images["cold"], "actual interpreted seed")
        self.bodies["cold"] = seed[1]
        corpus, digest = r.resume.roster(self.root)
        need(digest == self.prior["roles_sha256"], "role inputs")
        tools = r.workload.tools(self.root)
        math = r.boundary.programs()
        partition = (r.n.cycle.link.prior.PART/"partition.hepta").read_bytes()
        support = [(self.root/r.n.cycle.link.prior.SRC/(k+".hepta")).read_bytes() for k in r.scalar.WORDS]
        subjects = {pin(v):v for v in (source, r.cold.assembly(edited=True), r.cold.assembly(sparse=True),
                    partition, *tools.values(), *math.values(), *support, *corpus.values())}
        phases = {i:p for p in self.prior["phases"] for i in range(p["begin"], p["end"])}

        def produce(ix):
            phase = phases[ix]
            for held in self.runs[ix]["rows"][3::4]:
                key = held["name"]
                raw = subjects[phase["sources"][key]]
                products, meta = r.reference(raw, phase["edited"], phase["sparse"])
                need(dict(meta, key=key) == self.images[key], "reconstructed image "+key)
                self.bodies[key] = products[2]
                case = Case(key, r.frame(raw), products[0], fill=phase["fill"])
                self.add(ix, pack("<I", 1)+case.wire(), child=key, cases=[case])

        for i in range(10):
            produce(i)
        self.agent()
        order = iter([23, 24, *range(26, 34), *range(46, 129)])

        def probes(key, cases):
            self.cases(next(order), key, cases)

        for key in ("json", "dispatch"):
            name = "app-"+key
            need(r.resume.probes(probes, name, tools[key]) == self.prior["probes"][name], "frontend")
        self.cases(25, "partition", r.challenges.planner(self.root, r.n.cycle.link.prior.PART))
        r.boundary.exercise(probes, {k:k for k in math}, math)
        sample = (self.root/r.n.cycle.link.prior.SRC/"bytesum.hepta").read_bytes()
        self.cases(34, "restored", r.refusal_cases(sample))
        for ix in range(35, 46):
            produce(ix)
        for key, src in corpus.items():
            need(r.resume.probes(probes, key, src) == self.prior["probes"][key], "role "+key)
        for ix in range(129, 132):
            produce(ix)
        for j, key in enumerate(sorted(large["records"])):
            cases, _, observations = r.arena.cases(r.wide.admit(corpus[key]))
            need(observations == large["records"][key], "workspace return "+key)
            self.cases(132+j, "large-"+key, cases)
        produce(139)
        self.scalar()
        need(set(ix for ix, _, _ in self.controls) == set(range(144)) and len(self.bodies) == 94 and
             sum(len(s["calls"]) for s in self.steps) == 689 and next(order, None) is None, "all subjects")
        flow.inspect(self.steps)
        return seed[0].read_bytes()

    def check(self, data):
        responses, clocks, streams, rows_by_process = [], [], [], {}
        pos = 0
        for i, (step, (ix, rows, cases)) in enumerate(zip(self.steps, self.controls, strict=True)):
            text = self.bodies[step["program"]]
            block = data[pos:pos+step["response_bytes"]]
            pos += len(block)
            body = self.wires[step["static_sha256"]]
            parts = step["segments"]
            wire = b"".join((body if j < 0 else responses[j])[k:k+n] for j, k, n in parts) if parts else body
            need(pin(wire) == step["wire_sha256"], "reconstruct chained request "+str(i))
            if cases is None:
                cursor = 4
                cases = []
                need(unpack_from("<I", wire)[0] == len(rows), "request count")
                for z in rows:
                    n, cap, area, fill, full = unpack_from("<5I", wire, cursor)
                    cursor += 20
                    src = wire[cursor:cursor+n]
                    cursor += n
                    cases.append(Case(z["name"], src, rc=z["rc"], cap=cap, area=area, fill=fill, full=bool(full),
                                      digest=z["output_sha256"] if z["output_bytes"] else ""))
                need(cursor == len(wire), "request size")
            observed, payloads = observe(cases, text, block, step["status"])
            need(audit.stable_rows(dict(rows=observed)) == audit.stable_rows(dict(rows=rows)),
                 "entire retained result "+str(ix))
            responses.append(block)
            clocks.append([z["elapsed_ns"] for z in observed if "elapsed_ns" in z])
            streams.append(pin(block))
            if 10 <= ix <= 22 or ix >= 140:
                rows_by_process[ix] = (step["program"], wire, payloads)

        # Replay the original checks using actual device products. No
        # executable or payload produced here goes back to the device.
        need(pos == len(data), "complete output stream")
        indices = iter([*range(10, 23), *range(140, 144)])

        def replay(tool, cases):
            key, wire, outputs = rows_by_process[next(indices)]
            need(tool == key and wire == pack("<I", len(cases))+b"".join(c.wire() for c in cases),
                 "dynamic request matched original protocol")
            return dict(outputs)

        work = r.workload.replay(self.root, self_q, replay, {k:"app-"+k for k in r.workload.tools(self.root)})
        objects = r.fixtures.objects(scalar_q, replay, {k:k for k in r.scalar.WORDS})
        need(work == self.prior["workload"] and {k:pin(v) for k, v in objects.items()} ==
             self.prior["scalar_objects"] and next(indices, None) is None, "all chained tool outputs")
        return dict(clocks=clocks, streams=streams)

    def observations(self):
        steps = self.steps
        return dict(steps_sha256=pin(canonical(steps)), programs=len(self.bodies), processes=len(steps),
                    calls=sum(len(s["calls"]) for s in steps), guards=sum(bool(s["status"]) for s in steps),
                    generated=sum(bool(s["output"]) for s in steps),
                    dynamic_requests=sum(bool(s["segments"]) for s in steps),
                    response_slices=sum(j >= 0 for s in steps for j, _, _ in s["segments"]),
                    response_bytes_reused=sum(n for s in steps for j, _, n in s["segments"] if j >= 0),
                    rows_sha256=pin(canonical([audit.stable_rows(dict(rows=rows)) for _, rows, _ in self.controls])))
