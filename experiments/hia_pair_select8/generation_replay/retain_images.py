"""Run the unchanged M3 replay and retain both measured sets of 192 ELF images."""
from hashlib import sha256
import json
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
REPLAY = HERE/"m3_replay.py"
PIN = "dcc11c48bb8799639146612ccecd7128edfc5e7734a4cf681c88d2f90f30da93"


def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise RuntimeError("run isolated with -I -B")
    import types
    raw = REPLAY.read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise RuntimeError("reviewed driver changed")
    m = types.ModuleType("m3_replay")
    m.__file__ = str(REPLAY)
    exec(compile(raw, str(REPLAY), "exec"), m.__dict__)
    observed = []
    trace = m.arm_run
    def retain(image, request, leaves, linux):
        result = trace(image, request, leaves, linux)
        m.require(len(image) == 256 and image == linux.fixture(request,leaves), "unexpected ELF")
        observed.append((bytes(image), [request.hex(), sha256(image).hexdigest(), result]))
        return result
    m.arm_run = retain
    x86 = []
    consume = m.consume
    def capture(work,static,*tail):
        original = static._execute
        def run(folder,raw,*args):
            result = original(folder,raw,*args)
            m.require(len(raw) == 4096 and result[1] == sha256(raw).hexdigest(), "wrong x86 image")
            x86.append((raw,[result[1],result[2]]))
            return result
        static._execute = run
        try:
            return consume(work,static,*tail)
        finally:
            static._execute = original
    m.consume = capture
    output = Path(sys.argv[sys.argv.index("--output")+1])
    m.main()
    report = json.loads((output/"report.json").read_bytes())
    m.require(report["status"] == "PASS" and len(observed) == 192
              and [r for _,r in observed] == report["execution"]["arm"], "wrong outputs")
    m.require(REPLAY.read_bytes() == raw, "replay changed")
    m.require(len(x86) == 192 and [r for _,r in x86] == [r[2:] for r in report["execution"]["x86"]],
              "x86 receipt does not match")
    with (output/"x86.bin").open("xb") as stream:
        for data,_ in x86:
            stream.write(data)
    with (output/"arm256.bin").open("xb") as stream:
        for data,_ in observed:
            stream.write(data)


if __name__ == "__main__":
    main()
