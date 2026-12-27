"""All-word comparison of the unsigned formulas in rules.rs and rules.cpp to the WSP oracle."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from recertify import bv, query, spec, z, cvc5  # noqa:E402
from inputs import RULES, WIDTHS, SIGN, INF, sha, HERE  # noqa:E402


def unsigned(i, v):
    if i == 0:
        m, r, c, j, minimum, scope = v
        ok = z.And(*[z.ULT(q & (SIGN - 1), INF) for q in v[:5]])
        bits = [
            z.Not(ok),
            z.UGT(m, SIGN),
            z.UGT(r, SIGN),
            z.UGT(c, SIGN),
            z.Or(z.UGE(j, SIGN), z.ULE(j, minimum)),
            z.UGE(minimum, SIGN),
            scope != 2,
        ]
        result = bv(0)
        for k, b in enumerate(bits):
            result = result | (z.If(b, bv(1), bv(0)) << k)
        return result
    if i == 1:
        a, b, t, w = v
        return z.If(z.And(t == w, z.ULT(t, 7)), b, a)
    a, b, cdf, mean, scope = v
    return z.If(
        z.And(
            z.ULT(a - 1, 3),
            z.Or(b == 0, z.ULT(b - 4, 2)),
            z.Or(z.ULT(cdf, INF), cdf == SIGN),
            z.ULT(mean - 1, INF - 1),
            scope == 1,
        ),
        b,
        a,
    )


checks = {}
for i, name in enumerate(RULES):
    values = [z.BitVec("x" + str(k), 64) for k in range(WIDTHS[i])]
    checks[name] = query(unsigned(i, values) != spec(name, values), "unsat")
# The all-zero binary64 words have opposite roles at the two boundaries.
a, b, cdf, mean, scope = values
counterexample = z.And(
    a == 1, b == 4, scope == 1, cdf == SIGN, mean == 1, spec(name, values) != a
)
checks["incorrect_negative_zero_cdf_rejection"] = query(counterexample, "sat")
counterexample = z.And(
    a == 1, b == 4, scope == 1, cdf == 0, mean == 0, spec(name, values) != b
)
checks["incorrect_zero_mean_acceptance"] = query(counterexample, "sat")
print(
    json.dumps(
        {
            "checks": checks,
            "solvers": [z.get_version_string(), cvc5.__version__],
            "modeled_sources": {
                k: sha((HERE / k).read_bytes()) for k in ("rules.rs", "rules.cpp")
            },
        },
        indent=2,
        sort_keys=True,
    )
)
