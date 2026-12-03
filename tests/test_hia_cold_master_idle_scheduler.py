"""Compare native scheduler transitions with the original D316 policy.

These controls execute policy functions and observe their requested syscalls.
They do not replace the full 60-phase, traced native cold qualification.
"""
from collections import Counter
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import ast
import itertools
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
AUTHOR = ROOT / "tools/generate_hia_cold_master.py"
IDLE = 2312
MASK = (1 << 64) - 1
EINTR = MASK - 3
ECHILD = MASK - 9
HELPERS = {
    "phaserow": "93d6d9b49a63056c91023b289dc04f5aaa5d9876d33db84b787aa2527f709840",
    "state": "6fe67acf36927456d05653db3ea7bcb81e690d648d227ac1dc67469535f2eae5",
    "counts": "82e4328cb80065a1329913b4e37746a358697a8385ad7e8cc8edb4cdb5cc9415",
    "ready": "02d1e66d0fe75df06d9b500a1ea0225c95939e47bf8662fdd2a8c00f802914d9",
}


def author_policy():
    """Read literal policy text without importing any compiler or producer."""
    tree = ast.parse(AUTHOR.read_text())
    value = ""
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "SOURCE"
                for target in node.targets):
            value = ast.literal_eval(node.value)
        elif (isinstance(node, ast.AugAssign)
              and isinstance(node.target, ast.Name) and node.target.id == "SOURCE"):
            value += ast.literal_eval(node.value)
    return re.sub(r"@[A-Z0-9_]+@", "0", value)


@lru_cache(maxsize=2)
def policy_code(original):
    tree = ast.parse(author_policy())
    nodes = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    selected = [nodes[name] for name in (*HELPERS, "schedule")]
    if original:
        selected[-1] = ast.parse(_BASELINE_SCHEDULE).body[0]
    return compile(ast.Module(body=selected, type_ignores=[]), str(AUTHOR), "exec")


class Policy:
    def __init__(self, original=False):
        self.calls = Counter()
        self.trace = []

        def read(memory, at, count=8):
            return memory.get(at, 0) & ((1 << (count * 8)) - 1)

        def put(memory, at, value):
            memory[at] = value & MASK

        def call(output, work, after, syscall, *args):
            return ("call", after, syscall, args)

        self.ns = dict(u64=int, u32=int, readbuf=dict, mutbuf=dict,
                       get=read, getn=read, uint=read, put=put,
                       choose=lambda condition, left, right: left if condition else right,
                       failed=lambda value: value >= (1 << 64) - 4095,
                       call=call, resume=lambda source, output, work, after: ("resume", after),
                       finish=lambda output, work, code: ("finish", code))
        exec(policy_code(original), self.ns)
        for name in ("counts", "ready"):
            function = self.ns[name]

            def observe(*args, _function=function, _name=name):
                self.calls[_name] += 1
                return _function(*args)

            self.ns[name] = observe

    def state(self, index):
        return self.ns["state"](index)

    def run(self, source, work, *, now=1_000_000, wait_results=(0,),
            status=0, clock_result=0, start_phase=300, start_result=0):
        phase, result = start_phase, start_result
        waits = iter(wait_results)
        for _ in range(50):
            action = self.ns["schedule"](source, {}, work, phase, result)
            if action[0] == "resume":
                phase, result = action[1], 0
                if phase >= 400:
                    return ("dispatch", phase)
                continue
            if action[0] == "finish":
                return action
            _, phase, syscall, arguments = action
            self.trace.append((syscall, arguments))
            if syscall == 228:
                work[1400], work[1408] = divmod(now, 1_000_000_000)
                result = clock_result
            elif syscall == 61:
                result = next(waits)
                work[1440] = status
            elif syscall == 35:
                return ("sleep", phase, work[1500], work[1508], arguments)
            else:
                raise AssertionError((phase, syscall))
        raise AssertionError("scheduler did not produce a bounded action")


def fixture(statuses=(1, 1), *, count=60):
    source = {16: 180_000_000_000, 32: 8, 40: count, 88: 0}
    work = {2016: 21}
    for index in range(count):
        state = 200000 + index * 384
        kind = 1 if index < 21 else (2 if index == 21 else 3)
        source[128 + 8 * 192 + index * 256 + 64] = kind
        work[state] = statuses[index] if index < len(statuses) else 0
        work[state + 8] = 1000 + index
        work[state + 88] = 2000 + index if work[state] == 3 else 0
    return source, work


def without_idle(work):
    return {key: value for key, value in work.items() if key != IDLE and value != 0}


class ColdMasterIdleSchedulerTests(unittest.TestCase):
    def compare(self, source, work, **kwargs):
        baseline, current = Policy(True), Policy()
        before, after = deepcopy(work), deepcopy(work)
        left = baseline.run(source, before, **kwargs)
        right = current.run(source, after, **kwargs)
        self.assertEqual(right, left)
        self.assertEqual(current.trace, baseline.trace)
        self.assertEqual(without_idle(after), without_idle(before))
        return left, current, after

    def test_original_state_and_dependency_checks_remain_byte_identical(self):
        text = author_policy()
        nodes = {node.name: node for node in ast.parse(text).body
                 if isinstance(node, ast.FunctionDef)}
        for name, expected in HELPERS.items():
            with self.subTest(helper=name):
                self.assertEqual(sha256(ast.get_source_segment(text, nodes[name]).encode()).hexdigest(), expected)
        self.assertEqual(sha256(_BASELINE_SCHEDULE.encode()).hexdigest(),
                         "71e85a9c2aadde1fa33d37601e403b3737bda2b3198945e7508c389230b4e2ad")

    def test_author_initialization_clears_idle_in_a_reused_private_buffer(self):
        tree = ast.parse(AUTHOR.read_text())
        source_function = next(node for node in tree.body
                               if isinstance(node, ast.FunctionDef) and node.name == "source")
        namespace = dict(SOURCE=author_policy(), helpers=lambda: "", guarded_u64_read=lambda value: value)
        exec(compile(ast.Module(body=[source_function], type_ignores=[]), str(AUTHOR), "exec"), namespace)
        policy = ast.parse(namespace["source"]())
        initialize = next(node for node in policy.body
                          if isinstance(node, ast.FunctionDef) and node.name == "initialize")
        memory = {IDLE: 1}
        scope = dict(mutbuf=dict, u64=int, put=lambda work, at, value: work.__setitem__(at, value))
        exec(compile(ast.Module(body=[initialize], type_ignores=[]), str(AUTHOR), "exec"), scope)
        scope["initialize"](memory)
        self.assertEqual(memory[IDLE], 0)

    def test_idle_keeps_every_clock_wait_and_one_millisecond_sleep(self):
        source, work = fixture()
        baseline, current = Policy(True), Policy()
        before, after = deepcopy(work), deepcopy(work)
        for turn in range(64):
            self.assertEqual(current.run(source, after, now=turn * 1_000_000),
                             baseline.run(source, before, now=turn * 1_000_000))
            self.assertEqual(current.trace, baseline.trace)
            self.assertEqual(without_idle(after), without_idle(before))
        self.assertEqual(after[IDLE], 1)
        self.assertEqual(current.calls["counts"], 1)
        self.assertEqual(baseline.calls["counts"], 64)
        self.assertEqual(after[1508], 1_000_000)

    def test_deadline_and_clock_errors_precede_cached_idle(self):
        source, work = fixture()
        work[IDLE] = 1
        for now in (180_000_000_000, 180_000_000_001):
            action, _, _ = self.compare(source, work, now=now)
            self.assertEqual(action, ("finish", 124))
        source[88] = 10
        action, _, _ = self.compare(source, work, now=9)
        self.assertEqual(action, ("finish", 124))
        action, _, _ = self.compare(source, work, clock_result=MASK)
        self.assertEqual(action, ("finish", 74))

    def test_echild_and_eintr_idle_preserve_original_wait_and_deadline(self):
        source, work = fixture()
        # Populate the same private counts before considering a cached state.
        Policy().run(source, work)
        for waits in ((ECHILD,), (EINTR, 0), (EINTR, ECHILD)):
            with self.subTest(waits=waits):
                action, _, after = self.compare(source, work, wait_results=waits)
                self.assertEqual(action[0], "sleep")
                self.assertEqual(after[IDLE], 1)
        action, _, _ = self.compare(source, work, now=source[16], wait_results=(ECHILD,))
        self.assertEqual(action, ("finish", 124))

    def test_nonzero_exit_unknown_pid_and_other_wait_errors_still_refuse(self):
        source, work = fixture()
        Policy().run(source, work)
        for waits, status, code in (((1000,), 256, 1), ((9999,), 0, 74),
                                    ((MASK,), 0, 74), ((MASK - 4,), 0, 74)):
            with self.subTest(waits=waits, status=status):
                action, _, after = self.compare(source, work, wait_results=waits, status=status)
                self.assertEqual(action, ("finish", code))
                if waits[0] < (1 << 63):
                    self.assertEqual(after[IDLE], 0)

    def test_phase_and_archive_reaping_invalidate_before_original_collection(self):
        for archived in (False, True):
            with self.subTest(archived=archived):
                source, work = fixture()
                if archived:
                    work[200000] = 3
                    work[200000 + 88] = 2000
                    work[200000 + 2 * 384] = 1
                Policy().run(source, work)
                action, _, after = self.compare(source, work,
                                               wait_results=(2000 if archived else 1000,))
                self.assertEqual(action, ("dispatch", 700 if archived else 500))
                self.assertEqual(after[IDLE], 0)

    def test_archive_collection_unlocks_the_original_dependency_and_priority(self):
        source, work = fixture(tuple([4] * 20 + [3]))
        last = 200000 + 20 * 384
        work[last + 88] = 2020
        Policy().run(source, work)
        _, _, after = self.compare(source, work, wait_results=(2020,))
        self.assertEqual(after[IDLE], 0)
        # This is the original collect_archive p713 publication, after all
        # receipt, hash and binding validation; only then may base become ready.
        after[last], after[last + 88] = 4, 0
        action, _, ready = self.compare(source, after)
        self.assertEqual(action, ("dispatch", 400))
        self.assertEqual(ready[2024], 21)

    def test_initial_scheduling_capacity_refusals_and_finish_are_unchanged(self):
        for states in itertools.product(range(6), repeat=4):
            with self.subTest(states=states):
                source, work = fixture(states)
                self.compare(source, work)
        source, work = fixture(tuple([4] * 60))
        action, _, _ = self.compare(source, work)
        self.assertEqual(action, ("dispatch", 900))

    def test_interrupted_sleep_rechecks_clock_and_other_sleep_errors_refuse(self):
        source, work = fixture()
        Policy().run(source, work)
        action, _, _ = self.compare(source, work, start_phase=304, start_result=EINTR)
        self.assertEqual(action[0], "sleep")
        action, _, _ = self.compare(source, work, start_phase=304, start_result=MASK)
        self.assertEqual(action, ("finish", 74))


# Exact original schedule from D316 (generator Git blob 66a9d1d9eaaaf99e92ed1ccef3fddde907a9125d).
_BASELINE_SCHEDULE = 'def schedule(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:\n    if p == 300:\n        return call(o,w,301,228,1,1400,0,0,0,0,12)\n    if p == 301:\n        if failed(r):\n            return finish(o,w,74)\n        now = get(w,1400)*1000000000+get(w,1408)\n        if now >= uint(s,16,8) or now < uint(s,88,8):\n            return finish(o,w,124)\n        put(w,2120,now)\n        return call(o,w,302,61,18446744073709551615,1440,1,0,0,0,12)\n    if p == 302:\n        if r == 18446744073709551612:\n            return resume(s,o,w,300)\n        if failed(r) and r != 18446744073709551606:\n            return finish(o,w,74)\n        if r != 0 and not failed(r):\n            if getn(w,1440,4) != 0:\n                return finish(o,w,1)\n            i = 0\n            while i < uint(s,40,8):\n                row = state(i)\n                if get(w,row) == 1 and get(w,row+8) == r:\n                    put(w,2024,i)\n                    put(w,row+104,get(w,2120))\n                    return resume(s,o,w,500)\n                if get(w,row) == 3 and get(w,row+88) == r:\n                    put(w,2024,i)\n                    put(w,row+112,get(w,2120))\n                    put(w,row+88,0)\n                    put(w,row,5)\n                    return resume(s,o,w,700)\n                i = i+1\n            return finish(o,w,74)\n        if counts(s,w) == 0:\n            return finish(o,w,74)\n        if get(w,2072) == uint(s,40,8):\n            return resume(s,o,w,900)\n        if get(w,2048) < 2:\n            i = 0\n            while i < uint(s,40,8):\n                if get(w,state(i)) == 2:\n                    put(w,state(i),3)\n                    if counts(s,w) == 0:\n                        return finish(o,w,74)\n                    return resume(s,o,w,303)\n                i = i+1\n        return resume(s,o,w,303)\n    if p == 303:\n        if get(w,2064) == 0:\n            i = 0\n            while i < uint(s,40,8):\n                if get(w,state(i)) == 3 and get(w,state(i)+88) == 0:\n                    put(w,2024,i)\n                    return resume(s,o,w,600)\n                i = i+1\n        if get(w,2040) < 2:\n            i = 0\n            while i < uint(s,40,8):\n                if ready(s,w,i) != 0:\n                    put(w,2024,i)\n                    return resume(s,o,w,400)\n                i = i+1\n        if get(w,2040) == 0 and get(w,2048) == 0:\n            return finish(o,w,65)\n        put(w,1500,0)\n        put(w,1508,1000000)\n        return call(o,w,304,35,1500,0,0,0,0,0,3)\n    if p == 304:\n        if failed(r) and r != 18446744073709551612:\n            return finish(o,w,74)\n        return resume(s,o,w,300)\n    return finish(o,w,65)'


if __name__ == "__main__":
    unittest.main()
