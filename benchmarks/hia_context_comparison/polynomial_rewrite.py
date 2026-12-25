"""Change the mathematical expression only under an explicit u8 return contract."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def mul_linear(poly, root):
    result = [0] * (len(poly) + 1)
    for k, value in enumerate(poly):
        result[k] -= root * value
        result[k + 1] += value
    return result


def reduce_expression():
    # Ascending powers. The original is Horner with coefficients 7 through 55.
    source = list(range(55, 6, -1))
    divisor = [1]
    for i in range(10):
        divisor = mul_linear(divisor, i)
    reduced = list(source)
    quotient = [0] * (len(source) - 10)
    for degree in range(48, 9, -1):
        factor = quotient[degree - 10] = reduced[degree]
        for n, coefficient in enumerate(divisor):
            reduced[degree - 10 + n] -= factor * coefficient
    # Check exact division in the integers before reducing the coefficients.
    restored = list(reduced)
    for k, term in enumerate(quotient):
        for n, coefficient in enumerate(divisor):
            restored[k + n] += term * coefficient
    if restored != source or any(reduced[10:]):
        raise ValueError("division identity")
    result = [x % 256 for x in reduced[:10]][::-1]
    while result and result[0] == 0:
        result.pop(0)
    return result


def horner(coefficients, x):
    y = coefficients[0]
    for term in coefficients[1:]:
        y = (y * x + term) % 256
    return y


def render(coefficients):
    lines = ["hia-asm.v2 hepta.hia.program.v8 layout_example",
             "fn transform(x:u8) -> (u8) effects() entry(entry)",
             "block entry(*)", f"  seed:u8 = const {coefficients[0]}"]
    previous = "seed"
    for i, coefficient in enumerate(coefficients[1:], 1):
        lines += [f"  product{i}:u8 = int.mul.wrap({previous},x)",
                  f"  term{i}:u8 = const {coefficient}",
                  f"  value{i}:u8 = int.add.wrap(product{i},term{i})"]
        previous = f"value{i}"
    return "\n".join(lines + [f"  ret({previous})", "end", ""])


def prepare(checkout):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import agent_pair
    base, _, _ = agent_pair.prepare(checkout, 48)
    from hepta.hia_agent_assembly import canonicalize_assembly
    long = list(range(7, 56))
    short = reduce_expression()
    agent_pair.require(render(long) == agent_pair.polynomial(48), "same 48-step source")
    expected = bytes(horner(long, x) for x in range(256))
    candidate = bytes(horner(short, x) for x in range(256))
    agent_pair.require(candidate == expected and len(short) <= 10, "u8 values")
    text = render(short)
    migration = canonicalize_assembly(text, include_provenance=True)
    return {"hepta": agent_pair.HEPTA, "baseline_core": base.sha256,
            "candidate_core": migration["core_sha256"], "v2": text, "v1": migration["source"],
            "results_sha256": sha256(expected).hexdigest(), "degree": len(short) - 1,
            "coefficients": short, "inputs": 256, "contract": "pure-u8-return",
            "effects_or_ticks_preserved": False}


if __name__ == "__main__":
    print(json.dumps(prepare(sys.argv[1]), indent=2, sort_keys=True))
