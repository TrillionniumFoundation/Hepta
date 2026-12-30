# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare host Core, normalized bytes, and actual native object bytes without user execution."""
import argparse
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rebuild import prior, require, IMAGE, NORMAL


def crlf(raw):
    require(b"\r" not in raw, "expected LF")
    return raw.replace(b"\n", b"\r\n")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "lines", "build", "previous", "allocator"):
        cli.add_argument("--"+key, type=lambda x: Path(x).resolve(strict=True), required=True)
    args = cli.parse_args()
    v = prior(args.lines)
    from check import SOURCE, SCAN, HOST, FIXTURES
    oldapp, oldnorm = args.previous/"hia-self-crlf", args.previous/"normalize"
    app, norm = args.build/"hia-self-whitespace", args.build/"normalize"
    for path, pin in [(oldapp, v.IMAGE), (oldnorm, v.NORMAL), (app, IMAGE), (norm, NORMAL),
                      (args.root/"hepta/hia_agent_assembly.py", HOST)]:
        v.checked(path, pin)
    run = v.execution(args.allocator)
    sys.path.insert(0, str(args.root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import HIAProgramRejected

    def host(data):
        return assemble_program(data).canonical_bytes

    def rejected(data):
        try:
            host(data)
        except HIAProgramRejected:
            return
        raise ValueError("unexpected host success: "+v.digest(data))

    core = host(SOURCE)
    obj = run(oldapp, SOURCE)
    require(run(app, b"HBJ1"+core) == obj, "Core reference")
    lines = SOURCE.splitlines()
    require(len(lines) == 8, "line count")
    masks = 1 << len(lines)
    for mask in range(masks):
        text = b"".join(line+(b"\r\n" if mask & (1 << i) else b"\n") for i, line in enumerate(lines))
        require(host(text) == core and run(norm, text) == SOURCE and run(app, text) == obj, ("CRLF", mask))
        tabs = b"".join((line.replace(b" ", b"\t") if mask & (1 << i) else line)
                        + (b"\r\n" if i % 2 else b"\n") for i, line in enumerate(lines)).rstrip(b"\n\r")
        require(host(tabs) == core and run(norm, tabs) == SOURCE and run(app, tabs) == obj, ("TAB + EOF", mask))

    fixes = dict(no_lf=SOURCE[:-1], before= b"\n"+SOURCE, middle=SOURCE.replace(b"\n", b"\n\t \n", 1),
                 after=SOURCE+b"\r\n", token_tab=SOURCE.replace(b"sum:u8 = ", b"sum:u8\t= "),
                 json_tab=SOURCE.replace(b'":19}', b'"\t:\t19}'), header=SOURCE.replace(b" ", b"\t", 1),
                 tail=SOURCE[:-1]+b"\t  ", mixed=b"\t\n"+crlf(SOURCE[:-1]).replace(b" ", b"\t"))
    for name, data in fixes.items():
        require(host(data) == core, name)
        run(oldapp, data, 2)
        require(run(app, data) == obj, name)
    fixtures = {}
    for name, pin in FIXTURES.items():
        raw = v.checked(args.lines/name, pin)
        expected = run(oldapp, raw)
        for data in (crlf(raw), raw[:-1], b"\r\n"+crlf(raw[:-1]).replace(b" ", b"\t")):
            require(host(data) == host(raw) and run(norm, data) == raw and run(app, data) == expected, name)
        fixtures[name] = v.digest(expected)

    # Deliberately wrong value types. Never replace quoted bytes or treat a hash as a v1 comment.
    strings = [b'"raw\tTAB"', b'"raw\nLF"', b'"raw\\tTAB"', b'"escaped\\r\\n"',
               b'"a\\"b\t#"', b'"backslash\\\\"', b'"\\\\\\\"\t#"', b'"#text"']
    for token in strings:
        data = SOURCE.replace(b'":19}', b'"\t:\t'+token+b'\t}')
        exact = SOURCE.replace(b'":19}', b'" : '+token+b' }')
        # Raw LF ends this invalid source line. The next quote starts a fresh
        # token on the next line, so its following TAB must remain untouched.
        if b"\n" in token:
            exact = exact.replace(token+b" }", token+b"\t}")
        require(run(norm, crlf(data)) == exact, "quoted bytes")
        rejected(data)
        for path in (oldapp, app):
            run(path, data, 2)
    broken = dict(v1_comment=SOURCE+b"# comment\n", inline=SOURCE.replace(b"19}", b"19} #comment"),
                  leading=b"# leading\n"+SOURCE, malformed=SOURCE.replace(b"value", b"va\tlue"),
                  repeated=SOURCE.replace(b"\n", b"\r\r\n", 1),
                  lone=SOURCE.replace(b"\n", b"\r", 1), quoted=SOURCE.replace(b"value", b"va\rlue"),
                  shorthand=SOURCE.replace(b'const() {"value":19}', b"const 19"),
                  duplicate=SOURCE.replace(b'19}', b'19,"value":19}'),
                  keyword=SOURCE.replace(b"end", b"e\tnd"), nul=SOURCE+b"\x00", invalid_utf8=SOURCE+b"\xff",
                  bom=b"\xef\xbb\xbf"+SOURCE)
    for name, data in broken.items():
        rejected(data)
        for path in (oldapp, app):
            run(path, data, 2)
    for name in ("repeated", "lone", "quoted", "leading"):
        run(norm, broken[name], 2)
    v2 = (SOURCE.replace(b".v1 ", b".v2 ").replace(b"block start(x:u8)", b"block start(*)")
          .replace(b'const() {"value":19}', b'const 19 # v2').replace(b' = ', b'\t=\t') + b"# utf8 \xc3\xa9\n")
    expanded = run(oldnorm, v2)
    for data in (v2, crlf(v2), v2[:-1], v2[:-1]+b"\r"):
        require(host(data) == core and run(norm, data) == expanded and run(app, data) == obj, "v2 comments")
    for data, status in ((v2.replace(b"19", b"1\r9"), 2), (v2+b"x"*16385, 3)):
        for path in (oldapp, oldnorm, app, norm):
            run(path, data, status)

    # Preserve compatibility with native callers padding the final, unterminated blank region.
    for data in (SOURCE, crlf(SOURCE)):
        full = data.ljust(1 << 20)
        rejected(full)
        require(run(norm, full) == full.replace(b"\r\n", b"\n"), "terminal padding")
        require(run(oldapp, full) == obj == run(app, full), "1 MiB")
        for path in (oldnorm, oldapp, norm, app):
            run(path, full+b" ", 3)
    exact = SOURCE+b"\n"*(16383-SOURCE.count(b"\n"))
    require(host(exact) == core and run(app, exact) == obj, "row limit")
    wide = lines[0].ljust(16384)+SOURCE[len(lines[0]):]
    require(host(wide) == core and run(app, wide) == obj, "row width")
    for data in (exact+b"\n", crlf(wide), b" "*16385+b"\n"+SOURCE):
        rejected(data)
        for path in (norm, app):
            run(path, data, 3)
    for data in (SOURCE[:-1]+b"\r", SOURCE.replace(b"value", b"val\\u0075e")):
        require(host(data) == core, "known difference")
        for path in (oldapp, app):
            run(path, data, 2)

    # Exactly 64 visible rows. The final LF fits at 1 MiB minus one, but cannot fit at 1 MiB.
    statements = [b"  extra%d:u8 = int.add.wrap(sum,c)" % i for i in range(56)]
    wide_rows = lines[:-2] + statements + lines[-2:]
    tight = b"\n".join(row.ljust(16383) for row in wide_rows)
    reference = b"\n".join(wide_rows)+b"\n"
    require(len(tight) == 1048575 and host(tight+b" ") == host(reference), "tight input")
    require(run(norm, tight) == tight+b"\n", "exact output limit")
    require(run(app, tight) == run(app, reference), "exact object identity")
    for path in (norm, app):
        run(path, tight+b" ", 3)

    # Framing is byte-exact: a CRLF-like binary bound and quoted JSON fields are not assembly text.
    scan = v.checked(args.root/"benchmarks/hia_source_scan/scan.hepta", SCAN)
    bounds = {}
    for bound in (2573, 10):
        head = b"HBE1"+struct.pack("<I", bound)+b"exports(count_lf,count_starts)\n"
        reference = run(oldapp, head+scan)
        require(run(app, head+b"\t\r\n"+crlf(scan[:-1]).replace(b" ", b"\t")) == reference, "exports")
        run(app, head[:-1]+b"\r\n"+scan, 2)
        bounds[bound] = v.digest(reference)
    require(bounds[2573] != bounds[10], "ineffective buffer limit")
    pretty = json.dumps(json.loads(core), indent="\t").encode()
    for data in (core, pretty, crlf(pretty)):
        run(norm, data, 2)
        require(run(oldapp, b"HBJ1"+data) == obj == run(app, b"HBJ1"+data), "JSON whitespace")
    for bad in (b"si\r\nmple", b"si\\r\\nmple", b"si\tmple"):
        damaged = core.replace(b"simple", bad)
        require(damaged != core, "missing name")
        for path in (oldapp, app):
            run(path, b"HBJ1"+damaged, 2)
    print(json.dumps(dict(image=IMAGE, previous=v.IMAGE, normalize=NORMAL,
                          newline_masks=masks, tabs_without_final_lf=masks, object_sha256=v.digest(obj),
                          fixes=sorted(fixes), regressions=fixtures, invalid=sorted(broken), quoted=len(strings),
                          v2_normalized_sha256=v.digest(expanded), hbe1_bound_objects=bounds,
                          max_bytes=1048576, max_lines=16384, max_row_bytes=16384, native_tail_padding=True,
                          exact_output_bytes=1048576, no_room_for_final_lf_status=3,
                          hosted_only_here=["terminal_cr", "escaped_key"], application_outputs_executed=False),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
