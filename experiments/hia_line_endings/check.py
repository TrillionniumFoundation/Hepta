# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Host, direct text, framed input, original bug reports, and whole-object comparisons."""
import argparse
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import NORMAL, PREVIOUS, SEED, checked, digest, execution, require, IMAGE
from corpus import mixed

HOST = "2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7"
SCAN = "d735105cb30cc9a068ed828ac6875814944e2bed54b5e260fdc78d0cce1587f9"
FIXTURES = {"u8.hepta": "9b5a477a8e68178f14ad29a5e783d026759b005fa0694d466291b469f76e7b70",
            "u32.hepta": "b3b99632b4244c764df57bc9894662caaea91e72ba77ddd170de5c22d937e84e"}
SOURCE = b'''hia-asm.v1 hepta.hia.program.v8 simple
exports(work)
fn work(x:u8) -> (u8) effects() entry(start)
block start(x:u8)
  c:u8 = const() {"value":19}
  sum:u8 = int.add.wrap(x,c)
  ret(sum)
end
'''


def crlf(raw):
    require(b"\r" not in raw, "expected LF input")
    return raw.replace(b"\n", b"\r\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "cold", "build", "allocator"):
        parser.add_argument("--"+name, type=lambda p: Path(p).resolve(strict=True), required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python -IB")
    before, after = args.build/"normalize-old", args.build/"normalize"
    seed, tool = args.cold/"hia-self", args.build/"hia-self-crlf"
    for path, pin in [(before, PREVIOUS), (after, NORMAL), (seed, SEED), (tool, IMAGE),
                      (args.root/"hepta/hia_agent_assembly.py", HOST)]:
        checked(path, pin)
    run = execution(args.allocator)
    sys.path.insert(0, str(args.root))
    from hepta.hia_agent_assembly import assemble_program

    def host(source):
        return assemble_program(source).canonical_bytes

    regressions = {}
    for name, pin in FIXTURES.items():
        raw = checked(HERE/name, pin)
        windows = crlf(raw)
        core, expected = host(raw), run(seed, raw)
        require(run(before, windows) == windows, "previous passthrough")
        run(seed, windows, 2)
        for data in (raw, windows, mixed(raw)):
            require(host(data) == core and run(after, data) == raw, name)
            require(run(tool, data) == expected == run(tool, b"HBJ1"+core), name)
        regressions[name] = dict(lf_sha256=pin, crlf_sha256=digest(windows), core_sha256=digest(core),
                                 bytes=len(expected), object_sha256=digest(expected),
                                 previous_crlf_status=2, revised_crlf_status=0)

    core, expected = host(SOURCE), run(seed, SOURCE)
    require(run(seed, b"HBJ1"+core) == expected, "host Core witness")
    lines = SOURCE.split(b"\n")
    require(len(lines) == 9 and not lines.pop(), "expected eight LF terminators")
    masks = 1 << len(lines)
    for mask in range(masks):
        data = b"".join(row + (b"\r\n" if mask & (1 << i) else b"\n") for i, row in enumerate(lines))
        require(host(data) == core and run(after, data) == SOURCE and run(tool, data) == expected,
                ("line endings", mask))

    v2 = (SOURCE.replace(b".v1 ", b".v2 ").replace(b"block start(x:u8)", b"block start(*)")
          .replace(b'const() {"value":19}', b'const 19').replace(b' = ', b'\t=\t') + b"# utf8 \xc3\xa9\n")
    expanded = run(before, v2)
    for data in (v2, crlf(v2), mixed(v2), v2[:-1]+b"\r"):
        require(host(data) == core and run(before, data) == expanded == run(after, data), "v2 expansion")
        require(run(seed, data) == expected == run(tool, data), "v2 output")
    for data, status in ((v2.replace(b"19", b"1\r9"), 2), (v2 + b"x"*16385, 3)):
        for path in (before, after, seed, tool):
            run(path, data, status)

    invalid_cr = dict(terminal=SOURCE[:-1]+b"\r", separated=SOURCE.replace(b"\n", b"\r", 1),
                      repeated=SOURCE.replace(b"\n", b"\r\r\n", 1),
                      token=SOURCE.replace(b"sum", b"s\rum"), quoted=SOURCE.replace(b"value", b"va\rlue"),
                      tab=SOURCE.replace(b" = ", b"\r\t= ", 1), late=SOURCE.ljust(1048575)+b"\r")
    for data in invalid_cr.values():
        require(run(before, data) == data, "changed old passthrough")
        for path in (after, seed, tool):
            run(path, data, 2)

    malformed = dict(no_final_lf=SOURCE[:-1], leading_blank=b"\n"+SOURCE, nul=SOURCE+b"\x00",
                     invalid_utf8=SOURCE+b"\xff", comment=SOURCE+b"# v1\n",
                     raw_json_newline=SOURCE.replace(b"19", b'"a\nb"'),
                     escaped_json_newline=SOURCE.replace(b"19", b'"a\\r\\nb"'),
                     duplicate_attr=SOURCE.replace(b"19", b'19,"value":19'),
                     shorthand=SOURCE.replace(b'const() {"value":19}', b"const 19"),
                     token_tab=SOURCE.replace(b"sum:u8 = ", b"sum:u8\t= "))
    for name, raw in malformed.items():
        require(run(after, crlf(raw)) == raw, name)
        run(seed, raw, 2)
        run(tool, raw, 2)
        run(tool, crlf(raw), 2)
    for name, data in (("terminal", invalid_cr["terminal"]), ("no_final_lf", malformed["no_final_lf"]),
                       ("token_tab", malformed["token_tab"])):
        require(host(data) == core, ("documented host/native difference", name))

    for data in (SOURCE, crlf(SOURCE)):
        full = data.ljust(1 << 20)
        require(run(after, full) == full.replace(b"\r\n", b"\n"), "size boundary")
        require(run(tool, full) == expected, "one MiB source")
        for path in (before, after, seed, tool):
            run(path, full+b" ", 3)

    header = b"HBE1"+struct.pack("<I", 2573)+b"exports(work)\n"
    body = SOURCE.replace(b"exports(work)\n", b"")
    require(run(seed, header+body) == expected, "original explicit exports")
    run(seed, header+crlf(body), 2)
    for data in (body, crlf(body), mixed(body)):
        require(run(tool, header+data) == expected, "explicit exports")
    for path in (seed, tool):
        run(path, header[:-1]+b"\r\n"+body, 2)
        run(path, (header+crlf(body)).ljust(1048577), 3)
    scan = checked(args.root/"benchmarks/hia_source_scan/scan.hepta", SCAN)
    bounds = {}
    for bound in (2573, 10):
        prefix = b"HBE1"+struct.pack("<I", bound)+b"exports(count_lf,count_starts)\n"
        obj = run(seed, prefix+scan)
        require(run(tool, prefix+crlf(scan)) == obj, "buffer bound")
        bounds[bound] = digest(obj)
    require(bounds[2573] != bounds[10], "bound comparison insensitive")

    pretty = json.dumps(json.loads(core), indent=2).encode()
    for data in (core, pretty, crlf(pretty), mixed(pretty)):
        run(after, data, 2)
        require(run(seed, b"HBJ1"+data) == expected == run(tool, b"HBJ1"+data), "JSON whitespace")
    for bad in (b"si\r\nmple", b"si\\r\\nmple"):
        damaged = core.replace(b"simple", bad)
        require(damaged != core, "missing name")
        for path in (seed, tool):
            run(path, b"HBJ1"+damaged, 2)
    print(json.dumps(dict(image=IMAGE, normalize=NORMAL, regressions=regressions,
                          masks=masks, lines=len(lines), mask_object_sha256=digest(expected),
                          mask_core_sha256=digest(core), v2_normalized_sha256=digest(expanded),
                          v2_preserved=["lf", "crlf", "mixed", "terminal_cr", "embedded_cr_error", "width_limit"],
                          v1_normalization_rejects=sorted(invalid_cr), v1_parser_rejects=sorted(malformed),
                          hosted_only_here=["terminal_cr", "no_final_lf", "token_tab"],
                          raw_limit=1048576, hbe1_bound_objects=bounds, json_formats=4, json_invalid_names=2,
                          application_outputs_executed=False), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
