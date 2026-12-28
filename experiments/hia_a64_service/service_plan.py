"""Build and verify the physical handoffs. Upload plain source frames, test data and a shell recipe."""
from struct import pack
from plan import r, observe
from run_cold import Case, pin, need, canonical
import run_awk as boot
import service_reference as v
import service_layout as layout
import semantics
import controller as c

SEED = "../source/stage3"
SCRIPT = r'''set -eu
umask 077
check() {
    mark=$(sha256sum "$1") || exit 80
    [ "__TRIM__" = "$2" ] || exit "$3"
}
case "$1" in
    badseed|badchild|full) ;;
    *) exit 81 ;;
esac
'''


class Replay:
    def __init__(self, root, seed):
        need(pin(seed) == boot.IMAGE and pin(seed[8192:280600]) == boot.TEXT, "Android self-generation")
        self.files = {}
        self.runs = []
        self.outputs = {"response", "service", "utility", "prefix"}
        self.rows = [SCRIPT.replace("__TRIM__", "$"+"{mark%% *}"),
                     'if [ "$1" = badseed ]; then', "check "+SEED+" "+"0"*64+" 91", "exit 82", "fi"]
        self.programs = {SEED:(seed, seed[8192:280600])}
        programs = v.programs(root)
        bodies = {k:r.reference(raw)[0][2] for k,raw in programs.items()}
        source, dims, service, addresses = layout.product(bodies)
        (utility, _, code, _), _ = r.reference(source)
        self.programs["./utility"] = utility, code
        text = b"".join(bodies.values())
        self.programs["./service"] = service, text
        # Raw HIA frames contain assembly text and no encoded native instructions.
        for raw in [*programs.values(),source]:
            need(raw.isascii() and b"\0" not in raw, "textual HIA source")
        stats = []
        for key, blob in bodies.items():
            model = r.n.cycle.model(r.wide.admit(programs[key]))
            stats.append(dict(name=c.ROLES.get(key, "control"), address=addresses[key], text_bytes=len(blob),
                              text_sha256=pin(blob), **{k:model[k] for k in ("functions","operations","source_bytes",
                                                                           "source_sha256","core_sha256")}))
        self.report = dict(programs=stats, linker_source_sha256=pin(source), service_sha256=pin(service),
                           file_bytes=len(service), text_sha256=pin(text), text_bytes=len(text), reference={})
        self.run(SEED, Case("linker", r.frame(source), utility), "utility")
        self.rows.append("chmod 500 utility")
        self.run("./utility", Case("bad-extent", bytes(16), rc=0xffffffff))
        self.run("./utility", Case("prefix", dims, service[:8192]), "prefix")
        names = ["prefix"]
        for key, raw in programs.items():
            name = "p"+str(key)
            names.append(name)
            self.outputs.add(name)
            self.run(SEED, Case(name, r.frame(raw,2), bodies[key]), name)
        padding = len(service)-8192-len(text)
        self.rows.extend(["cat "+" ".join(names)+" > service", f"head -c {padding} /dev/zero >> service",
                          "check service "+pin(service)+" 90", "chmod 500 service"])
        for variant in ("alpha","beta","blocked"):
            data = v.fixture(root, variant)
            answer, timeline, ticks = v.execute(programs, data, rejected=variant == "blocked")
            result = dict(events=len(timeline), events_sha256=pin(canonical(timeline)),
                          reference_blocks=[ticks[k] for k in programs])
            if variant == "blocked":
                need(answer == b"" and len(timeline) == 50 and timeline[-1][:4] == (1,6,6,0),
                     "worker route is refused")
            else:
                result.update(semantics.check_payload(answer, variant))
            self.report["reference"][variant] = result
            self.run("./service", Case(variant, data, answer))
        self.run("./service", Case("bad-length", data[:-1]))
        self.run("./service", Case("short-report", data, cap=1048575))
        self.run("./service", Case("fresh-alpha", v.fixture(root), self.runs[-5][1].expected))
        self.files["driver"] = ("\n".join(self.rows)+"\n").encode()
        need(not any(b"\x7fELF" in data for data in self.files.values()), "native upload")
        self.report.update(driver_sha256=pin(self.files["driver"]), files=len(self.files),
                           upload_bytes=sum(map(len,self.files.values())),
                           uploaded=pin(canonical({k:pin(v) for k,v in self.files.items()})))

    def run(self, program, case, output=""):
        image, code = self.programs[program]
        tag = "w"+str(len(self.runs))
        wire = self.files[tag] = pack("<I",1)+case.wire()
        size = 2*len(code)+24+len(case.expected)
        self.runs.append((program, case, size))
        self.rows.extend([f"check {program} {pin(image)} 83", f"check {tag} {pin(wire)} 84",
                          f"{program} < {tag} > response || exit 85",
                          f'[ "$(wc -c < response)" -eq {size} ] || exit 87',
                          f"check {program} {pin(image)} 88", f"check {tag} {pin(wire)} 89"])
        if output:
            self.rows.append(f"tail -c +{len(code)+25} response | head -c {len(case.expected)} > {output}")
            if output == "utility":
                self.rows.extend(['if [ "$1" = badchild ]; then', "check utility "+"0"*64+" 92", "exit 82","fi"])
            self.rows.append(f"check {output} {pin(case.expected)} 93")
        self.rows.append("cat response")

    def check(self, data):
        results = []
        offset = 0
        for program, case, size in self.runs:
            _, code = self.programs[program]
            part = data[offset:offset+size]
            rows, outputs = observe([case], code, part, 0)
            record, = rows
            actual = outputs[case.name]
            if case.name in ("alpha", "beta", "fresh-alpha"):
                variant = case.name.removeprefix("fresh-")
                held = self.report["reference"][variant]
                for key,value in semantics.check_payload(actual, variant).items():
                    need(value == held[key], "actual service result")
            if case.name in ("bad-extent", "bad-length", "short-report"):
                need(record["output_unchanged"], "reject before publication")
            if case.name == "blocked":
                need(not record["output_unchanged"] and not actual, "post-handshake rejection")
            n = len(code)
            results.append(dict(**record, stream_sha256=pin(part), stream_bytes=size,
                                before=pin(part[:n]), after=pin(part[-n:])))
            offset += size
        need(offset == len(data), "complete observations")
        return results

    def reconstruct(self, rows):
        parts = []
        for (program, case, size), row in zip(self.runs, rows, strict=True):
            _, code = self.programs[program]
            status = case.rc if case.rc is not None else len(case.expected)
            parts.append(code+pack("<3Q", status,row["elapsed_ns"],int(row["output_unchanged"]))+case.expected+code)
        return b"".join(parts)
