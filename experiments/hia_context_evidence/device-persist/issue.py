"""Create a fresh, finite public fixture. No private key is serialized."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from state import d, u, Policy, START, MOBILE, ROLES  # noqa: E402 (explicit local source above)


def make(checkout):
    public, private = u.dev.keys()
    pin = d.sha(public)
    approvals = {}
    for t in MOBILE:
        p = Policy(checkout, t, public, pin)

        def sign(prior, action, v, *, role=None, **changes):
            body = p.subject(prior, action, v, START, START + 90)
            body.update(changes)
            role = role or ROLES[action]
            return u.dev.sign(private, role, body)

        empty = p.initial()
        first = sign(empty, "activate", 1)
        one = p.advance(empty, d.wire(first), START + 1)
        second = sign(one, "activate", 2)
        two = p.advance(one, d.wire(second), START + 2)
        rollback = sign(two, "rollback", 1)
        three = p.advance(two, d.wire(rollback), START + 3)
        approvals[t] = dict(
            first=first,
            second=second,
            rollback=rollback,
            short_lived=sign(one, "activate", 2, expires=START + 3),
            duplicate=sign(one, "activate", 1),
            silent=sign(two, "activate", 1),
            stale_rollback=sign(two, "rollback", 1, sequence=2),
            gap_rollback=sign(two, "rollback", 1, sequence=4),
            wrong_role=sign(two, "rollback", 1, role="release"),
            wrong_previous=sign(two, "rollback", 1, predecessor="0" * 64),
            wrong_original_permit=sign(two, "rollback", 1, historical_permit="0" * 64),
            wrong_arithmetic=sign(two, "activate", 3),
            same_release=sign(three, "activate", 2),
        )
    return public, approvals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", required=True, type=Path)
    args = parser.parse_args()
    public, approvals = make(args.checkout)
    # Only stdout, only reviewed public fields. Existing evidence is never overwritten.
    print(d.wire(dict(root=d.parse(public), root_sha256=d.sha(public), approvals=approvals)).decode())
