"""Finite source-semantic controls for the reviewed stage2 name lookup.

UNEXECUTED PROPOSAL. Runs only extracted, pinned ordinary author-source
functions with bounded bytearray fixtures. It does not generate HIA, call a
native compiler, import a product backend, launch a subprocess, or run cold.
The unchanged next_token call is represented by a trace marker; complete
parser/emitter behavior remains for the original21 and later native gates.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import traceback
import unittest

CHECKPOINT_PIN = (98195, "462b4e1ed1367ca7aebba56ccacf23df6b727a6675de8edb7cd5acea4ac6fa29")
AUTHOR_PIN = (94546, "9a97de45024d962f3dd24ec6fda7486b6f8d4233ea295cd347cb48da2cf4adf9")
BEFORE_PIN = (45871, "ecd9454125335db64c1f2cd1f17eccc86f4bd622871a9bdf079ddd00e8fbc0c7")
AFTER_PIN = (47194, "d610736ca36d02c75239f0e12ae12ccc48f06ff3a0799b8bb89b171af21786c2")
FBASE, FSTRIDE, MAX_FUNCTIONS = 4096, 320, 128
SELECTED = ("identifier", "same_identifier", "lookup_identifier",
            "read_function_name", "reserved_function")
OBSERVATIONS = []
BEFORE = AFTER = AUTHOR = CHECKPOINT = None
ENGINES = {}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def content_pin(raw):
    return len(raw), sha256(raw).hexdigest()


def exact_file(path, expected):
    path = Path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        start = os.fstat(descriptor)
        require((start.st_mode & 0o170000) == 0o100000 and start.st_nlink == 1,
                "control input is not a single-link ordinary file")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(expected[0] + 1)
        finish = os.fstat(descriptor)
        stamp = lambda item: (item.st_dev, item.st_ino, item.st_mode, item.st_uid,
                              item.st_gid, item.st_nlink, item.st_size,
                              item.st_mtime_ns, item.st_ctime_ns)
        require(stamp(start) == stamp(finish) and content_pin(raw) == expected,
                "complete control input changed or differs")
        return raw
    finally:
        os.close(descriptor)


def names_program(module_source):
    """Evaluate only the pinned SOURCE string assembly and its string helper."""
    parsed = ast.parse(module_source)
    chosen = []
    for node in parsed.body:
        if isinstance(node, ast.ImportFrom) and node.module == "__future__":
            chosen.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name == "_reserved_source":
            chosen.append(node)
        elif (isinstance(node, ast.Assign) and len(node.targets) == 1
              and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "SOURCE"):
            chosen.append(node)
        elif (isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name)
              and node.target.id == "SOURCE"):
            chosen.append(node)
    require(len(chosen) == 4, "ordinary names source composition differs")
    namespace = {}
    exec(compile(ast.Module(body=chosen, type_ignores=[]),
                 "<pinned names string author>", "exec"), namespace)
    return namespace["SOURCE"]


def source_function_segments(program):
    """Preserve complete template text; identify only actual top-level def spans."""
    starts = []
    offset = 0
    for line in program.splitlines(keepends=True):
        if line.startswith("def "):
            opening = line.find("(", 4)
            require(opening > 4, "top-level source function header differs")
            name = line[4:opening]
            require(name.isascii() and name.isidentifier(),
                    "top-level source function name differs")
            starts.append((name, offset))
        offset += len(line)
    require(starts and len({name for name, _ in starts}) == len(starts),
            "top-level source function inventory is empty or repeated")
    prefix = program[:starts[0][1]]
    segments = tuple(
        (name, program[start:starts[index + 1][1] if index + 1 < len(starts) else len(program)])
        for index, (name, start) in enumerate(starts))
    require(prefix + "".join(raw for _, raw in segments) == program,
            "complete source template segmentation differs")
    return prefix, segments


def author_function(name):
    marker = "\ndef " + name + "("
    require(AUTHOR.count(marker) == 1, "ambiguous actual helper source")
    start = AUTHOR.index(marker) + 1
    end = AUTHOR.index("\ndef ", start + 1)
    node = ast.parse(AUTHOR[start:end]).body
    require(len(node) == 1 and isinstance(node[0], ast.FunctionDef)
            and node[0].name == name, "actual helper extraction differs")
    return node[0]


def name_hash(name):
    value = 5381
    for item in name.encode("ascii"):
        value = ((value * 33) ^ item) & 0xffffffff
    return value


class Fixture:
    def __init__(self, table, query, definition=0, discovery=0, phase=0,
                 quoted=None, hash_overrides=None, previous_error=0):
        require(len(table) <= MAX_FUNCTIONS and len(set(table)) == len(table),
                "fixture requires the original unique discovery table")
        self.table = tuple(table)
        self.query = query
        self.definition = definition
        self.source = bytearray()
        actual_quote = 1 - definition if quoted is None else quoted
        token = ('"' + query + '"') if actual_quote else query
        self.source.extend(token.encode("ascii"))
        token_end = len(self.source)
        self.source.extend(b"\n")
        self.workspace = bytearray(FBASE + MAX_FUNCTIONS * FSTRIDE)
        self.lookup_calls = 0
        self.hash_probes = 0
        self.next_tokens = 0
        self.writes = []
        self.max_table_probe = None
        for slot, spelling in enumerate(table):
            begin = len(self.source)
            self.source.extend(spelling.encode("ascii") + b"\n")
            record = FBASE + slot * FSTRIDE + 240
            self.initial_put(record, begin)
            self.initial_put(record + 8, len(spelling))
            self.initial_put(record + 16, name_hash(spelling))
        self.source = bytes(self.source)
        for at, value in ((0, token_end), (24, 0), (32, actual_quote),
                          (40, previous_error), (48, phase), (64, len(table)),
                          (432, discovery), (1024, len(table))):
            self.initial_put(at, value)
        for slot, value in (hash_overrides or {}).items():
            require(0 <= slot < len(table), "hash injection outside actual table")
            self.initial_put(FBASE + slot * FSTRIDE + 256, value)

    def initial_put(self, at, value):
        struct.pack_into("<Q", self.workspace, at, value)

    def observation(self, result):
        return (result, bytes(self.workspace), tuple(self.writes), self.next_tokens)


class SourceEngine:
    def __init__(self, module_source):
        self.context = None
        _, segments = source_function_segments(names_program(module_source))
        chosen = []
        for name, raw in segments:
            if name not in SELECTED:
                continue
            require("@" not in raw, "selected function retains a template placeholder")
            parsed = ast.parse(raw).body
            require(len(parsed) == 1 and isinstance(parsed[0], ast.FunctionDef)
                    and parsed[0].name == name, "selected complete function span differs")
            chosen.append(parsed[0])
        require({node.name for node in chosen} == set(SELECTED),
                "actual function selection differs")
        preamble = ast.parse("from __future__ import annotations\n").body
        body = preamble + chosen + [author_function("fail"), author_function("match")]
        namespace = {"FBASE": FBASE, "FSTRIDE": FSTRIDE, "get": self.get,
                     "put": self.put, "byte": self.byte, "next_token": self.next_token}
        exec(compile(ast.Module(body=body, type_ignores=[]),
                     "<actual pinned author functions>", "exec"), namespace)
        original_lookup = namespace["lookup_identifier"]

        def observed_lookup(*arguments):
            self.context.lookup_calls += 1
            return original_lookup(*arguments)

        namespace["lookup_identifier"] = observed_lookup
        self.function = namespace["read_function_name"]

    def byte(self, value, at):
        require(value is self.context.source or value is self.context.workspace,
                "unexpected byte buffer")
        require(type(at) is int and 0 <= at < len(value), "byte read outside fixture")
        return value[at]

    def get(self, value, at):
        require(value is self.context.workspace and type(at) is int
                and 0 <= at <= len(value) - 8, "word read outside fixture")
        first_hash = FBASE + 256
        if at >= first_hash and (at - first_hash) % FSTRIDE == 0:
            slot = (at - first_hash) // FSTRIDE
            require(slot < len(self.context.table), "probe past the admitted function count")
            self.context.hash_probes += 1
            self.context.max_table_probe = max(slot, self.context.max_table_probe or 0)
        return struct.unpack_from("<Q", value, at)[0]

    def put(self, value, at, item):
        require(value is self.context.workspace and type(at) is int
                and 0 <= at <= len(value) - 8, "word write outside fixture")
        require(type(item) is int and 0 <= item < 1 << 64, "fixture scalar exceeds u64")
        self.context.writes.append((at, item))
        struct.pack_into("<Q", value, at, item)
        return 0

    def next_token(self, source, workspace):
        require(source is self.context.source and workspace is self.context.workspace,
                "next token received a different buffer")
        self.context.next_tokens += 1
        return 0

    def run(self, fixture):
        require(self.context is None, "source control engine reused while active")
        self.context = fixture
        try:
            result = self.function(fixture.source, fixture.workspace, fixture.definition)
            return fixture.observation(result)
        finally:
            self.context = None


class LookupSourceControls(unittest.TestCase):
    def compare(self, table, query, *, expected_result=None, expected_error=0, **options):
        old_fixture = Fixture(table, query, **options)
        new_fixture = Fixture(table, query, **options)
        before = ENGINES["before"].run(old_fixture)
        after = ENGINES["after"].run(new_fixture)
        self.assertEqual(before, after)
        self.assertEqual(struct.unpack_from("<Q", after[1], 40)[0], expected_error)
        if expected_result is not None:
            self.assertEqual(after[0], expected_result)
        return old_fixture, new_fixture

    def test_all_8256_canonical_prefix_calls_preserve_actual_ordinals(self):
        probes = {"before": 0, "after": 0}
        total = 0
        for count in range(1, MAX_FUNCTIONS + 1):
            table = ["f" + str(index) for index in range(count)]
            for ordinal, query in enumerate(table):
                old, new = self.compare(table, query, expected_result=ordinal)
                self.assertEqual(old.lookup_calls, 1)
                self.assertEqual(new.lookup_calls, 0)
                self.assertEqual(new.hash_probes, 1)
                self.assertEqual(new.next_tokens, 1)
                probes["before"] += old.hash_probes
                probes["after"] += new.hash_probes
                total += 1
        self.assertEqual(total, 8256)
        OBSERVATIONS.append({"case": "all-canonical-prefixes", "source_calls": total,
                             "source_hash_probes": probes, "native_timing": False})

    def test_reordered_definitions_fall_back_to_the_exact_name(self):
        canonical = ["f" + str(index) for index in range(MAX_FUNCTIONS)]
        tables = [list(reversed(canonical)), canonical[1:] + canonical[:1],
                  canonical[63:] + canonical[:63]]
        swapped = canonical[:]
        for left, right in ((0, 127), (9, 100), (10, 99), (1, 64)):
            swapped[left], swapped[right] = swapped[right], swapped[left]
        tables.append(swapped)
        for table in tables:
            for ordinal, query in enumerate(table):
                with self.subTest(query=query, ordinal=ordinal):
                    _, new = self.compare(table, query, expected_result=ordinal)
                    self.assertEqual(new.lookup_calls, int(ordinal != int(query[1:])))

    def test_noncanonical_and_arbitrary_names_remain_ordinary_names(self):
        names = ("f", "f00", "f01", "f001", "f128", "f999", "f0123", "f1x",
                 "f_2", "F2", "f12_", "ordinary", "a" * 128)
        for query in names:
            _, new = self.compare(["entry", query], query, expected_result=1)
            self.assertEqual(new.lookup_calls, 1)
        for query in ("f0", "f1", "f9", "f10", "f99", "f100", "f127"):
            _, new = self.compare(["entry", query], query, expected_result=1)
            self.assertEqual(new.lookup_calls, int(query != "f1"))

    def test_missing_empty_and_upper_bound_keep_error23(self):
        for count in (0, 1, 9, 10, 99, 100, 127, 128):
            table = ["f" + str(index) for index in range(count)]
            for query in ("absent", "f" + str(count), "f999", "f00"):
                _, new = self.compare(table, query, expected_result=0, expected_error=23)
                self.assertEqual(new.lookup_calls, 1)
                self.assertEqual(new.next_tokens, 0)
        self.compare(["f128", "entry"], "f128", expected_result=0)

    def test_hash_match_never_substitutes_for_exact_source_bytes(self):
        # Same-length wrong slot with an injected equal hash: exact f2 lives at1.
        _, new = self.compare(["entry", "f2", "g2"], "f2", expected_result=1,
                              hash_overrides={2: name_hash("f2")})
        self.assertEqual(new.lookup_calls, 1)
        self.assertEqual(name_hash("aaB"), name_hash("aba"))
        self.compare(["entry", "aaB", "aba"], "aaB", expected_result=1)
        self.compare(["entry", "aaB", "aba"], "aba", expected_result=2)

    def test_discovery_calls_preserve_original_placeholder_and_token_effect(self):
        for query in ("f0", "f127", "ordinary", "missing"):
            old, new = self.compare(["entry"], query, expected_result=0, discovery=1)
            self.assertEqual((old.lookup_calls, new.lookup_calls), (0, 0))
            self.assertEqual(new.next_tokens, 1)
            self.assertEqual(new.hash_probes, 0)

    def test_definition_duplicate_and_capacity_checks_stay_original(self):
        for table, query in (([], "f0"), (["f0"], "f1"),
                             (["ordinary", "f7"], "f1"),
                             (["f" + str(i) for i in range(127)], "fresh")):
            old, new = self.compare(table, query, expected_result=len(table),
                                    definition=1, discovery=1)
            self.assertEqual((old.lookup_calls, new.lookup_calls), (1, 1))
        for table, query in ((["f0"], "f0"), (["ordinary", "f7"], "ordinary"),
                             (["aaB", "aba"], "aba")):
            _, new = self.compare(table, query, expected_result=0, expected_error=67,
                                  definition=1, discovery=1)
            self.assertEqual(new.lookup_calls, 1)
            self.assertEqual(new.next_tokens, 0)
        self.compare(["f" + str(i) for i in range(128)], "fresh",
                     expected_result=0, expected_error=2, definition=1, discovery=1)

    def test_existing_token_and_identifier_refusals_precede_fastpath(self):
        for query in ("", "a" * 129, "f-1", "1bad", "malloc", "__hia_private"):
            _, new = self.compare(["entry"], query, expected_result=0, expected_error=67)
            self.assertEqual(new.lookup_calls, 0)
            self.assertEqual(new.next_tokens, 0)
        self.compare(["f0"], "f0", expected_result=0, expected_error=49, quoted=0)
        self.compare(["f0"], "f0", expected_result=0, expected_error=71, previous_error=71)

    def test_unsafe_numeric_hash_only_and_no_fallback_mutants_are_detected(self):
        bound = (
            "                        if get(w, base + 16) == get(w, 472):\n"
            "                            if same_identifier(s, w, base) == 1:\n"
            "                                f = candidate\n")
        self.assertEqual(AFTER.count(bound), 1)
        mutations = [
            (AFTER.replace(bound, "                        f = candidate\n"),
             ["entry", "f2", "g2"], "f2", {}),
            (AFTER.replace(bound,
                "                        if get(w, base + 16) == get(w, 472):\n"
                "                            f = candidate\n"),
             ["entry", "f2", "g2"], "f2", {"hash_overrides": {2: name_hash("f2")}}),
            (AFTER.replace(
                "                f = lookup_identifier(s, w, FBASE + 240, FSTRIDE, get(w, 1024))\n",
                "                f = count\n"),
             ["entry", "ordinary"], "ordinary", {}),
        ]
        for ordinal, (source, table, query, options) in enumerate(mutations):
            with self.subTest(mutant=ordinal):
                original = ENGINES["before"].run(Fixture(table, query, **options))
                mutated = SourceEngine(source).run(Fixture(table, query, **options))
                self.assertNotEqual(mutated, original)
        OBSERVATIONS.append({"case": "three-unsafe-source-mutations", "rejected": 3,
                             "product_source_mutated": False})

    def test_complete_inverse_and_unchanged_other_author_functions(self):
        edit = CHECKPOINT["edit"]
        self.assertEqual(BEFORE.count(edit["before"]), 1)
        self.assertEqual(AFTER.count(edit["after"]), 1)
        self.assertEqual(BEFORE.replace(edit["before"], edit["after"]), AFTER)
        self.assertEqual(AFTER.replace(edit["after"], edit["before"]), BEFORE)
        old_prefix, old_segments = source_function_segments(names_program(BEFORE))
        new_prefix, new_segments = source_function_segments(names_program(AFTER))
        self.assertEqual(old_prefix, new_prefix)
        self.assertEqual([name for name, _ in old_segments],
                         [name for name, _ in new_segments])
        changed = []
        for (old_name, old_raw), (new_name, new_raw) in zip(old_segments, new_segments, strict=True):
            self.assertEqual(old_name, new_name)
            if old_raw != new_raw:
                changed.append(old_name)
        self.assertEqual(changed, ["read_function_name"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--stage1-author", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    global BEFORE, AFTER, AUTHOR, CHECKPOINT
    report = {"schema": "hia.audit.stage2.lookup-source-controls.v1", "status": "FAIL",
              "scope": "finite ordinary-source semantic controls, not native",
              "native_execution": False, "compiler_source_generated": False,
              "whole_cold_qualified": False, "all_input_correctness_proved": False,
              "next_token_scope": "unchanged call represented by a marker, not scanner execution",
              "observations": OBSERVATIONS}
    try:
        require(not args.report.exists(), "control report already exists")
        checkpoint_raw = exact_file(args.checkpoint, CHECKPOINT_PIN)
        author_raw = exact_file(args.stage1_author, AUTHOR_PIN)
        CHECKPOINT = json.loads(checkpoint_raw)
        BEFORE, AFTER = CHECKPOINT["before"], CHECKPOINT["after"]
        AUTHOR = author_raw.decode("utf-8")
        require(content_pin(BEFORE.encode()) == BEFORE_PIN
                and content_pin(AFTER.encode()) == AFTER_PIN, "embedded full source pins differ")
        ENGINES.update(before=SourceEngine(BEFORE), after=SourceEngine(AFTER))
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(LookupSourceControls)
        result = unittest.TextTestRunner(verbosity=2, stream=sys.stdout).run(suite)
        report.update(tests_run=result.testsRun, expected_tests=10,
                      failures=[test.id() for test, _ in result.failures],
                      errors=[test.id() for test, _ in result.errors],
                      skipped=[test.id() for test, _ in result.skipped])
        require(result.testsRun == 10 and not result.skipped and result.wasSuccessful(),
                "lookup source controls did not complete")
        require(exact_file(args.checkpoint, CHECKPOINT_PIN) == checkpoint_raw
                and exact_file(args.stage1_author, AUTHOR_PIN) == author_raw,
                "control input changed during source checks")
        report["status"] = "PASS"
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
        descriptor = os.open(args.report, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, "wb") as destination:
            destination.write(raw)
            destination.flush()
            os.fsync(destination.fileno())


if __name__ == "__main__":
    main()
