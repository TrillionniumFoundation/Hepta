"""Regression inputs for the compiler. Their outputs are never run."""

from compiler import need


def block(n, *, value="u64", last_type=None, slot16="u64", duplicate=False,
          drop_operand=False, drop_param=False):
    types = ["u64"] * (n - 1) + [value]
    if n > 16:
        types[15] = slot16
    if duplicate:
        types[0] = types[1] = "mutbuf"
    names = {"readbuf": "v0", "mutbuf": "v1", "u64": "v3", "bool": "v4", "u32": "v5"}
    args = [names[t] for t in types]
    if last_type:
        types[-1] = last_type
    if drop_operand:
        args.pop()
    if drop_param:
        types.pop()
    params = ",".join(f"v{i+6}:{t}" for i, t in enumerate(types))
    return f'''hia-asm.v1 hepta.hia.program.v9 boundary
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {{"value":7}}
  v4:bool = compare.eq(v3,v3)
  v5:u32 = int.cast(v3) {{"mode":"wrap"}}
  jump b1({','.join(args)})
block b1({params})
  v100:u32 = int.cast(v6) {{"mode":"wrap"}}
  ret(v100)
end
'''.encode()


def helper(n, *, call=None, entry=None):
    signature = ",".join(f"v{i}:u64" for i in range(n))
    vals = ",".join(["v3"] * (call or n))
    params = ",".join(f"v{i}:u64" for i in range(entry or n))
    return f'''hia-asm.v1 hepta.hia.program.v9 signed
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {{"value":7}}
  v4:u32 = call({vals}) {{"function":"f1"}}
  ret(v4)
end
fn f1({signature}) -> (u32) effects(read,write,trap) entry(b0)
block b0({params})
  v100:u32 = int.cast(v0) {{"mode":"wrap"}}
  ret(v100)
end
'''.encode()


def controls(run, assemble):
    old = {"edge16": block(16), "helper16": helper(16)}
    new = {"edge17": block(17), "edge18": block(18), "bool18": block(18, value="bool"),
           "mutbuf16_edge18": block(18, slot16="mutbuf")}
    restricted = {"edge19": block(19), "helper17": helper(17),
                  "readbuf17": block(17, value="readbuf"), "mutbuf18": block(18, value="mutbuf"),
                  "u32_18": block(18, value="u32")}
    negative = {"mismatch": block(18, last_type="bool"), "duplicate_capability": block(18, duplicate=True),
                "short_edge": block(18, drop_operand=True), "long_edge": block(18, drop_param=True),
                "call17": helper(16, call=17), "entry17": helper(16, entry=17),
                "signature17": helper(17, call=16)}
    for data in [*old.values(), *new.values(), *restricted.values()]:
        assemble(data)  # Includes legal Core outside this development profile.
    for data in old.values():
        need(run("edge18", data) == run("wide3", data), "16-slot regression")
    for data in new.values():
        run("wide3", data, refuse=True)
        run("edge18", data)
    for data in [*restricted.values(), *negative.values()]:
        run("edge18", data, refuse=True)
    return {"old_identical": sorted(old), "added": sorted(new),
            "valid_core_outside_profile": sorted(restricted), "malformed_rejected": sorted(negative)}
