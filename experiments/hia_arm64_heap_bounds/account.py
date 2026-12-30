# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Arithmetic obligations for an alternative quota policy. No runtime change."""
from z3 import Ints, And, Not, Solver, If, unsat
from analysis import need


def check():
    cap,old,quota,physical,n,mark = Ints("cap old quota physical n mark")
    valid = And(cap >= 0,cap < 2**64,physical >= 0,physical <= quota,quota <= cap,
                old == quota,n >= 0,n < 2**64)
    accepted = n <= cap-old
    reused = And(n <= cap-quota,n <= cap-physical)
    old_next = old+If(accepted,n,0)
    charged_next = quota+If(reused,n,0)
    used_next = physical+If(reused,n,0)
    results = {}

    def prove(key,condition,claim):
        solver = Solver()
        solver.set(timeout=3000)
        solver.add(valid,condition,Not(claim))
        answer = solver.check()
        need(answer == unsat,key)
        results[key] = str(answer)

    # The freed suffix is physically reusable only under separate lifetime
    # assumptions. Both policies keep the original monotonically charged quota.
    prove("same_result",True,accepted == reused)
    prove("step_invariant",True,And(used_next <= charged_next,charged_next <= cap,
                                   old_next == charged_next,charged_next < 2**64))
    prove("unchanged_on_failure",Not(accepted),And(used_next == physical,charged_next == old))
    prove("pop_retains_quota",And(0 <= mark,mark <= physical),
          And(mark <= quota,accepted == And(n <= cap-quota,n <= cap-mark)))
    prove("empty_succeeds",n == 0,And(accepted,reused))
    return results
