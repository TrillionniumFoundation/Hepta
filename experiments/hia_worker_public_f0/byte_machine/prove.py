"""Rebuild the frozen byte functions and check the full domain of each entry."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from machine import need, check, decode, ENTRY, PREFIX
from mirror import cross_check

DRIVER = "bf793f82458ada2f66d6c5dcde32e1ac8f9c7f79fa56fd622385bec6c0657ff5"
GRAPH = "7c9248074dcc197be6dfdbfecb59ab573a0d5abc9d8898d3d5c753d1e26fa035"


def controls(images):
    """Exercise the decoder and semantics without the original-image digest gate."""
    rejected = {}

    def change(label, key, pos, value, message, oracle=None):
        data = bytearray(images[key])
        data[pos:pos + len(value)] = value
        try:
            check(decode(bytes(data)), oracle)
        except ValueError as exc:
            need(str(exc).startswith(message), f"wrong refusal for {label}: {exc}")
            rejected[label] = str(exc)
            return
        raise ValueError("accepted " + label)

    def at(key, code):
        return images[key].index(bytes.fromhex(code), ENTRY)

    def word(n):
        return n.to_bytes(4, "little", signed=True)

    change("platform", "identity", 18, b"\x00", "ELF or caller")
    change("length", "identity", 96, word(9000), "ELF segment sizes")
    change("frame", "identity", ENTRY + 7, word(9), "frame size")
    change("missing_local", "identity", ENTRY + 7, word(16), "arity")
    change("missing_probe", "identity", ENTRY + 11, b"\x90", "frame probe")
    change("missing_argument", "identity", ENTRY + 25, word(16), "argument offset")
    change("pointer_slot", "identity", at("identity", "488b85") + 3, word(-8), "local displacement")
    change("unknown_slot", "identity", at("identity", "488b85") + 3, word(-48), "uninitialized local")
    change("bad_return", "identity", len(images["identity"]) - 1, b"\x90", "local displacement")
    change("bad_callee", "fanout_limit", at("fanout_limit", "e86e000000") + 1, word(1), "bad call")
    change("bad_args", "fork", at("fork", "488dbd") + 3, word(-96), "undefined call input")
    change("back_edge", "classify", at("classify", "0f84") + 2, word(-6), "non-forward edge")
    change("jump_into_operand", "classify", at("classify", "0f84") + 2, word(1), "nonlocal")
    golden = bytes((x + 97) & 255 for x in range(256))
    change("wrong_constant", "add_97", at("add_97", "48b961") + 2,
           b"\x62", "wrong result", golden)
    change("wrong_op", "add_97", at("add_97", "4801c8") + 1, b"\x29", "wrong result", golden)
    change("no_wrap", "add_97", at("add_97", "4825ff") + 2,
           word(511), "noncanonical result", golden)
    return rejected


def replay(root, seed_path):
    base = root / "experiments/hia_worker_public_f0/byte_graphs"
    need(sha256((base / "graphs.py").read_bytes()).hexdigest() == DRIVER, "different graph driver")
    sys.path.insert(0, str(base))
    import graphs as g

    q, model, n, legacy = g.setup(root)
    old, _, _ = n.setup(root)
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_program_selfhost import _read

    need(seed_path.resolve(strict=True) == seed_path, "canonical seed path required")
    seed = _read(seed_path, 1 << 20)
    old.validate_seed(seed.raw, root)
    graphs = json.loads(g.checked_file(base / "qualification.json", GRAPH))
    inventory = {**graphs["qualification"]["new_matrix"], **legacy["qualification"]["matrix"]}
    cases = {**g.examples(q), **q.corpus()}
    formulas = {**model.functions(), **q.independent_examples()}
    need(inventory.keys() == formulas.keys() == cases.keys() and len(cases) == 28, "different corpus")
    wrapper = q.inputs()["loop.hepta.inc"]
    images, reports = {}, {}
    with tempfile.TemporaryDirectory(prefix="byte-translation-") as work:
        for name, raw in sorted(cases.items()):
            checked = assemble_program(raw)
            graph = assemble_program(wrapper + raw.split(b"\n", 1)[1])
            wire = model.reference_wire(graph.as_dict())
            image = n.call(work, seed.raw, old.SEED, render_assembly(graph.as_dict()).encode())
            need(inventory[name] == [g.digest(raw), checked.sha256, g.digest(wire), graph.sha256,
                                     g.digest(image), len(image)], "identity mismatch " + name)
            limits = model.bounds(checked)
            values, ticks = model.domain(checked, limits)
            need(values == bytes(map(formulas[name], range(256))), "VM mismatch")
            functions = decode(image)
            actual, metrics = check(functions, values, cross_check(image))
            need(actual == values and metrics["functions"] == limits["functions"]
                 and metrics["maxima"]["calls"] <= limits["max_invocations"]
                 and metrics["maxima"]["depth"] <= limits["max_call_depth"], "unexpected resource use")
            images[name] = image
            reports[name] = dict(metrics, elf_sha256=g.digest(image), core=checked.sha256,
                                 outputs=g.digest(actual), vm_ticks=ticks)
    need(seed == _read(seed_path, 1 << 20), "changed seed")
    return dict(schema="hia.byte-map.finite-x86.v1", cases=reports, seed=old.SEED, caller=PREFIX,
                corpus=g.digest(q.compact(inventory)), controls=controls(images), domains=len(cases)*256,
                engine="unicorn-2.1.4", abi="Linux x86-64 private byte_map", release_authority=False,
                target_native_execution=False, entry_file_offset=ENTRY, caller_proved=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--seed", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(replay(args.root.resolve(strict=True), args.seed), indent=2, sort_keys=True))
