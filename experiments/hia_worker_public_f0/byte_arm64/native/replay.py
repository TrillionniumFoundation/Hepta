"""Rebuild a native HIA CALL26 linker and compare the complete device images."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = "f689e71d93fc6a07fdbf1d7376703fd3ff7e7d58b86521e2aadab6b467d35518"
CORE = "8ea078b67a2a4afb205daef8e101d3a8a8c8f8c45d8be73b2aa0bb5e418af742"
LINKER = "5fab06f6c1c2630b6d2a349bd07c38f1b4b3a0c31b18a99f14ba4db712ee851a"
MATRIX = "a8d6d1164fe1c95c3dbd1d26e9a01f4a6b958a99d4b798787e52e13afd99e5df"
ARM = "7480996aab172252e7ea41b81f07fc36805e35bcf39557199f91ed1171682ac2"


def replay(root, seed_path):
    base = root/"experiments/hia_worker_public_f0"
    sys.path[:0] = [str(base/"byte_graphs"), str(base/"byte_arm64")]
    import graphs as g
    from emulate import observe
    from link import relocate, digest, need

    q, model, n, _ = g.setup(root)
    old, _, _ = n.setup(root)
    from hepta.hia_program_selfhost import _read
    from tools.hia_selfhost_native_observer import execute
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct

    need(seed_path.resolve(strict=True) == seed_path, "canonical seed required")
    seed = _read(seed_path, 1 << 20)
    old.validate_seed(seed.raw, root)
    source = g.checked_file(HERE/"relocate.hepta", SOURCE)
    need(assemble_program(source).sha256 == CORE, "changed linker graph")
    matrix = json.loads(g.checked_file(base/"byte_arm64/qualification.json", MATRIX))["cases"]
    cases = {**g.examples(q), **q.corpus()}
    need(cases.keys() == matrix.keys() and len(cases) == 28, "different roster")
    bodies = {}
    negatives = [b"", bytes(63), bytes(65536), bytes(65537)]
    call_count = 0
    with tempfile.TemporaryDirectory() as work:
        linker = n.call(work, seed.raw, old.SEED, source)
        need(digest(linker) == LINKER, "linker identity")
        for name, raw in sorted(cases.items()):
            record = matrix[name]
            program = assemble_program(raw)
            need(digest(raw) == record["source"] and program.sha256 == record["v9"], "program")
            bounds = model.bounds(program)
            v8 = verify_program(dict(program.as_dict(), schema="hepta.hia.program.v8", exports=["transform"]))
            need(v8.sha256 == record["v8"], "producer input")
            issued = emit_program_aarch64_direct(v8)
            obj = issued.object_bytes
            need(digest(obj) == record["object"], "object identity")
            # HIA receives only ET_REL. No symbols, offsets, descriptors or intermediate
            # images from the control path are passed into this process.
            final = n.call(work, linker, LINKER, obj)
            need(digest(final) == record["elf"] and len(final) == record["size"], "device ELF identity")
            reference, branches = relocate(obj, issued.text_bytes, bounds["functions"], bounds["call_sites"])
            need(final == reference and len(branches) == record["calls"], "different control image")
            call_count += len(branches)
            outputs, _ = model.domain(program, bounds)
            observe(final, outputs, branches)
            bodies[name] = final
            negatives.extend((obj[:-1], obj+b"\0", obj[:64]+bytes([obj[64]^1])+obj[65:], final))
        for altered in negatives[1:]:
            n.call(work, linker, LINKER, altered, refusal=True)
        try:
            n.call(work, linker, LINKER, b"", refusal=True)
        except ValueError as exc:
            need(str(exc) == "invalid observer request extent", "unexpected observer failure")
        else:
            raise ValueError("observer admitted empty sealed request")
        empty = execute(linker, b"", cwd=work, timeout=10, _sealed_stdin=False)
        need(empty.returncode == 2 and not empty.stdout and not empty.stderr, "empty pipe input")
    need(seed == _read(seed_path, 1 << 20) and g.checked_file(HERE/"relocate.hepta", SOURCE) == source,
         "inputs changed")
    stream = sha256(b"".join(bodies[n] for n in sorted(bodies))).hexdigest()
    need(stream == ARM, "different aggregate")
    return dict(schema="hia.byte-map.hia-link.v1", target="aarch64-unknown-linux-gnu", seed=old.SEED,
                source=SOURCE, core=CORE, native_linker=LINKER, linker_bytes=len(linker),
                matched_files=len(bodies), byte_total=sum(map(len, bodies.values())), sha256=stream,
                outputs_emulated=256*len(bodies), linked_calls=call_count, refusals=len(negatives),
                empty_pipe_native_rejected=True, empty_sealed_observer_rejected=True,
                execution_on_device_repeated=False, deployment_authority=False, generic_linker=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--seed", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(replay(args.root.resolve(strict=True), args.seed), indent=2, sort_keys=True))
