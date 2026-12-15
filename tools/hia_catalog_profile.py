"""Generate a separate HIA name lookup for the reviewed paired catalog.

Indices are one-based positions in the new catalog. They are not historical
gateway opcodes. This classifier neither forwards requests nor authorizes them.
A host supplies the independently observed catalog hash and a complete name.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from hepta.hia_agent_assembly import assemble_program

CATALOG = "1c6b0533ec7e9487c82efb79f500ccf7030ac83be9456314dd8bc66255a7362d"
SYMBOL = "hia_catalog_entry"


def definitions(data):
    if sha256(data).hexdigest() != CATALOG:
        raise ValueError("reviewed catalog bytes required")
    tools = json.loads(data)["tools"]
    names = [x["name"] for x in tools]
    if (len(set(names)) != len(names) or len(names) != 12 or names[-1] != "hia_slot_status"
            or any(len(n.encode("ascii")) > 16 for n in names)):
        raise ValueError("unexpected catalog layout")
    return tools


def identify(observation, data):
    """Compare independently observed names and hash without claiming capability."""
    required = [r["name"] for r in definitions(data)]
    actual = observation.get("exposed", [])
    if type(actual) is not list or any(type(n) is not str for n in actual):
        raise ValueError("expected a list of observed HIA names")
    exact = (observation.get("status") == "completed" and observation.get("catalog") == CATALOG
             and len(actual) == len(required) and set(actual) == set(required))
    return {"name_and_pin_match": exact, "missing": sorted(set(required)-set(actual)),
            "unexpected": sorted(set(actual)-set(required)), "duplicates": len(set(actual)) != len(actual),
            "observed": observation.get("catalog"), "expected": CATALOG,
            "requires_definition_and_profile_check": True, "activation_authorized": False}


def words(name, catalog):
    """Seven u64 arguments. Exact ASCII byte count, zero padded name, binary SHA256."""
    raw = name.encode("ascii")
    if not 1 <= len(raw) <= 16 or len(catalog) != 64 or catalog != bytes.fromhex(catalog).hex():
        raise ValueError("invalid name or digest")
    return (len(raw), *struct.unpack("<6Q", raw.ljust(16,b"\0")+bytes.fromhex(catalog)))


def generate(data):
    tools = definitions(data)
    params = ",".join(f"p{i}:u64" for i in range(7))
    lines = ["hia-asm.v1 hepta.hia.program.v8 hia_catalog_profile",
             f"exports({SYMBOL})", f"fn {SYMBOL}({params}) -> (u64) effects() entry(start)",
             f"block start({params})"]
    def emit(t, rhs):
        name = "op"+str(len(lines))
        lines.append(f"  {name}:{t} = {rhs}")
        return name
    def literal(n):
        return emit("u64", 'const() {"value":'+str(n)+'}')
    def diff(base, start, values):
        for i, n in enumerate(values, start):
            term = emit("u64",f"bit.xor(p{i},{literal(n)})")
            base = emit("u64",f"bit.or({base},{term})")
        return base
    zero = result = literal(0)
    digest = diff(zero,3,struct.unpack("<4Q",bytes.fromhex(CATALOG)))
    for ordinal, tool in enumerate(tools,1):
        check = diff(digest,0,words(tool["name"],CATALOG)[:3])
        yes = emit("bool",f"compare.eq({check},{zero})")
        result = emit("u64",f"select({yes},{literal(ordinal)},{result})")
    lines += [f"  ret({result})", "end", ""]
    src = "\n".join(lines).encode()
    return src, assemble_program(src)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--observation", type=Path)
    parser.add_argument("--emit", type=Path)
    args = parser.parse_args()
    data = args.catalog.read_bytes()
    if args.observation:
        result = identify(json.loads(args.observation.read_bytes()), data)
        print(json.dumps(result, sort_keys=True))
        if not result["name_and_pin_match"]:
            return 2
    if args.emit:
        source, program = generate(data)
        with args.emit.open("xb") as f:
            f.write(source)
        print(json.dumps({"core":program.sha256, "catalog":CATALOG, "activation_authorized":False}))
    if not (args.emit or args.observation):
        parser.error("provide --observation or --emit")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
