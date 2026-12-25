"""Generate an explicit u32 root-coin operator and parameter contract."""
from __future__ import annotations
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

DRAW_COUNT = 1 << 32

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()

def root_program(*, threshold=None):
    params = [{"name": "draw", "type": "u32"}]
    ops = []
    if threshold is None:
        params.append({"name": "threshold", "type": "u32"})
    else:
        if type(threshold) is not int or not 0 <= threshold < DRAW_COUNT:
            raise ValueError("threshold must be an exact u32")
        ops.append({"op": "const", "args": [], "out": [{"name": "threshold", "type": "u32"}], "attrs": {"value": threshold}})
    ops.extend([
        {"op": "compare.lt", "args": ["draw", "threshold"], "out": [{"name": "below", "type": "bool"}], "attrs": {}},
        {"op": "const", "args": [], "out": [{"name": "wait", "type": "u8"}], "attrs": {"value": 1}},
        {"op": "const", "args": [], "out": [{"name": "submit", "type": "u8"}], "attrs": {"value": 4}},
        {"op": "select", "args": ["below", "wait", "submit"], "out": [{"name": "action", "type": "u8"}], "attrs": {}},
    ])
    return {"schema": "hepta.hia.program.v8", "module": "native_root_coin", "functions": [{"name": "root_action", "params": params, "returns": ["u8"], "effects": [], "entry": "entry", "blocks": [{"id": "entry", "params": params, "ops": ops, "term": {"op": "ret", "values": ["action"]}}]}]}

ASSEMBLY = """hia-asm.v2 hepta.hia.program.v8 native_root_coin
fn root_action(draw:u32,threshold:u32) -> (u8) effects() entry(entry)
block entry(*)
  below:bool = compare.lt(draw,threshold)
  wait:u8 = const 1
  submit:u8 = const 4
  action:u8 = select(below,wait,submit)
  ret(action)
end
"""

def generate(policy_path, output):
    raw = Path(policy_path).read_bytes()
    policy = json.loads(raw)
    if policy.get("completed") is not True:
        raise ValueError("source policy is incomplete")
    root = {int(action): Fraction(probability) for action, probability in policy["rows"][0]}
    if set(root) != {1, 4} or sum(root.values()) != 1 or any(p < 0 for p in root.values()):
        raise ValueError("requires the exact WAIT/SUBMIT_0 root mixture")
    p = root[1]
    if not 0 <= p < 1:
        raise ValueError("u32 threshold format covers 0 <= p < 1")
    scaled = p * DRAW_COUNT
    k = scaled.numerator // scaled.denominator
    q = Fraction(k, DRAW_COUNT)
    draws = sorted(v for v in {0, 1, k-1, k, k+1, (1<<31)-1, 1<<31, (1<<31)+1, DRAW_COUNT-2, DRAW_COUNT-1} if 0 <= v < DRAW_COUNT)
    cases = [{"function": "root_action", "arguments": [draw, threshold], "expected": {"status": "returned", "values": [1 if draw < threshold else 4]}} for threshold in (0, k) for draw in draws]
    files = {"root_coin.core.hepta": encoded(root_program()), "root_coin.hepta": ASSEMBLY.encode(), "baseline_k0.core.hepta": encoded(root_program(threshold=0)), "constant_k32.core.hepta": encoded(root_program(threshold=k)), "boundary_workload.json": encoded({"schema": "hepta.hia.agent.workload.v1", "cases": cases, "warmup_iterations": 0, "repetitions": 1})}
    manifest = {
        "schema": "hepta.ndu.native-root-coin.parameter-contract.v1",
        "source_policy_sha256": sha256(raw).hexdigest(), "source_policy_schema": policy["schema"], "source_root_row": 0,
        "wait_probability_exact": str(p), "draw_bits": 32, "draw_cardinality": str(DRAW_COUNT),
        "threshold_rounding": "floor(p * 2**32) using exact rational arithmetic",
        "baseline_threshold": 0, "candidate_threshold": k, "candidate_threshold_u32_le_hex": k.to_bytes(4, "little").hex(),
        "quantized_wait_probability_exact": str(q), "downward_probability_error_exact": str(p-q),
        "entry": {"function": "root_action", "arguments": ["draw:u32", "threshold:u32"], "result": "u8", "semantics": "1 if unsigned(draw) < unsigned(threshold) else 4"},
        "actions": {"1": "WAIT", "4": "SUBMIT_0"},
        "caller_obligations": [
            "Supply an exactly uniform u32 draw, conditionally independent of the future environment.",
            "Invoke the mixture exactly once, at the root of each episode.",
            "Persist draw and decision/invocation key before dispatch; never resample an unknown attempt.",
            "Retain the same source state, cumulative-fee DAG, environment law and deterministic continuation policy.",
            "Bind episode, root, generation, parameter and policy identities; changed arguments are not a quality-admission receipt."],
        "source_files": {name: {"sha256": sha256(data).hexdigest(), "bytes": len(data)} for name, data in files.items()},
        "qualification_draws": draws, "qualification_cases": len(cases),
        "claims": {"new_control_scalar": True, "original_159_weight_realization": False, "uniform_randomness_generated_or_qualified": False, "episode_once_enforcement_implemented": False, "full_resident_policy_quality_qualified": False, "native_all_u32_inputs_exhausted": False, "risk_or_quality_gate_replaced": False, "new_rng_or_gate_physical_cost_in_source_ndu_objective": False}}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (output/name).write_bytes(data)
    (output/"PARAMETERS.json").write_bytes(encoded(manifest))
    return manifest

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = generate(args.policy, args.output)
    print(json.dumps({"threshold": result["candidate_threshold"], "cases": result["qualification_cases"], "output": str(args.output)}))
