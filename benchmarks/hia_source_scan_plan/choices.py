"""Hand-specified register maps for the HIA source scan consumers."""
import re


def scan_source(root, words):
    """Expand only the straight-line load groups of the existing eight-word scan."""
    raw = (root / "benchmarks/hia_source_scan/scan_batch.hepta").read_text(encoding="utf-8")
    if words == 8:
        return raw
    if words != 16:
        raise ValueError("only 64 and 128 byte batches have validated plans")
    raw = raw.replace('stride:usize = const() {"value":64}', 'stride:usize = const() {"value":128}')
    if raw.count("  distance_0:usize") != 2:
        raise ValueError("unexpected scan template")

    def double(group):
        first = group[0].replace("  bits:u64 = int.add.wrap(lane_7,", "  lane_8:u64 = int.add.wrap(lane_7,")
        second = re.sub(r"_(\d+)\b", lambda m: "_" + str(8 + int(m[1])), group[0])
        for i in range(8):
            original = f"distance_{8+i}:usize = const() " + '{"value":' + str(8*i) + "}"
            second = second.replace(original, original.split("{")[0] + '{"value":' + str(64 + 8*i) + "}")
        return first + second

    return re.sub(r"  distance_0:usize.*?  bits:u64 = int\.add\.wrap\(lane_7,bits_7\)\n",
                  double, raw, flags=re.DOTALL)


def registers(kernel, words):
    # Inclusive interference requires alternating accumulators. Keep rbx for
    # the batch offset and rotate the three scratch values around the live lane.
    result = {"at": "rbx", "lane_0": "r12", "i": "rbx", "value": "r12",
              "extent": "r13", "remaining": "r14", "stride": "r13", "ready": "r15"}
    for i in range(words):
        a, b, c = ("r13" if i % 2 == 0 else "r12"), "r14", "r15"
        common = dict(distance=a, offset=b, w=a, bits=b)
        if kernel == "count_lf":
            common.update(mixed=b, seven_bits=a, high_when_nonzero=c, nonzero=a, zeros=b, hits=a)
        elif kernel == "count_starts":
            common.update(twice=b, not_second=c, continuation_bits=b, lead=a, hits=c)
        else:
            raise ValueError("unsupported kernel")
        result.update({f"{key}_{i}": reg for key, reg in common.items()})
        result[f"lane_{i+1}" if i+1 < words else "bits"] = a
    result.update(ones="r13", sum="r14", shift="r13", top="r12", delta="r14",
                  new_total="r12", after="r13")
    return result


def make_plan(checked, words):
    functions = checked.as_dict()["functions"]
    return {
        "schema": "hepta.hia.agent.machine-plan.v5",
        "core_sha256": checked.sha256,
        "function_alignment": 64,
        "function_order": [fn["name"] for fn in functions],
        "scratch_registers": {"r10": "r10", "r11": "r11"},
        "instruction_selection": {"move_immediate": "mov32_if_exact",
                                  "alu_immediate": "imm8_if_exact", "scalar_select": "branch"},
        "block_order": {fn["name"]: [b["id"] for b in fn["blocks"]] for fn in functions},
        "value_registers": {fn["name"]: registers(fn["name"], words) for fn in functions},
    }
