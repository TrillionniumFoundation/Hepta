"""Native finite proof keeps real scalar call frames and its original bounds.

These are role-level controls. A complete installed Worker and real MCP replay
must independently bind these exact sources and images in one release.
"""
from contextlib import ExitStack
import copy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import HIAProgramBudgetExceeded, HIAProgramTrap, _Owner, _View
from hepta.hia_program_runtime_prepared import prepare_runtime_program
from hepta.hia_scalar_reference_native import NativeScalarReference
from hepta.hia_scalar_reference_wire import PROGRAM_MAGIC, PROGRAM_RESULT, TYPES, program_wire
from tests.hia_independent_vm import IndependentMachine
from tests.test_hia_program import b, branch, c, f, i, jump, ret
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_worker_finite_domain as domain
from tools import generate_hia_worker_finite_reference as reference
from tools.generate_hia_worker_finite_batch import REQUEST as FLAT_REQUEST, CALL_REQUEST, RESPONSE as BATCH_TAG
from tools.generate_hia_worker_finite_transcript import REQUEST as TRANSCRIPT_REQUEST, RESPONSE as TRANSCRIPT_REPLY
from tools.hia_agent_native_qualification import add_program
from tools.qualify_hia_selfhost import build_seed, compile_stage

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "examples/hia_bootstrap"
BAD = 0xFFFFFFFD
MASK = (1 << 64) - 1


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def core(functions, exports=("transform",)):
    return {"schema": "hepta.hia.program.v7", "module": "finite_calls",
            "functions": functions, "exports": list(exports)}


def caller(name, target):
    params = [("x", "u8")]
    return f(name, params, ["u8"], [], [b("start", params,
        [i("call", ["x"], [("answer", "u8")], function=target)], ret("answer"))])


def three_functions(*, optimized=False, increment=17, redundant=0):
    leaf = add_program(optimized=optimized, increment=increment,
                       redundant_additions=0 if optimized else redundant)["functions"][0]
    leaf["name"] = "leaf"
    # Declaration order differs from breadth-first invocation order.
    return core([leaf, caller("middle", "leaf"), caller("transform", "middle")])


def request(raw, args, name="transform"):
    return b"[" + raw + b"," + wire({"function": name, "arguments": args}) + b"]"


def expected_packet(checked, args, name="transform"):
    body, registers, bounce, returns, sites = program_wire(checked.canonical_bytes, name)
    assert not sites
    head = struct.pack("<8Q", PROGRAM_MAGIC, 10000, 256, registers, bounce,
                       len(body), len(args), len(returns))
    tail = struct.pack("<" + str(len(args)) + "Q", *(int(value or 0) & MASK for value in args))
    functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
    order = [name]
    for selected in order:
        for block in functions[selected]["blocks"]:
            for ins in block["ops"]:
                if ins["op"] == "call" and ins["attrs"]["function"] not in order:
                    order.append(ins["attrs"]["function"])
    if len(order) > 1:
        def depth(selected):
            children = [ins["attrs"]["function"] for block in functions[selected]["blocks"]
                        for ins in block["ops"] if ins["op"] == "call"]
            return 1 + max((depth(child) for child in children), default=0)
        cursor, ranges = 64 + 8 * len(order), []
        for selected in order:
            end = cursor + sum(64 * (1 + len(block["ops"])) for block in functions[selected]["blocks"])
            ranges.extend((cursor, end)); cursor = end
        tail += struct.pack("<4Q", reference.CALL_PROFILE, len(order), depth(name), cursor)
        tail += struct.pack("<" + str(len(ranges)) + "Q", *ranges)
    return head + body[64:] + tail


def source_vm(source, raw):
    owners = [_Owner(index + 1, bytearray(value)) for index, value in enumerate(
        (raw, bytes(1 << 20), bytes(32 << 20)))]
    with patch("hepta.hia_program_runtime.selected_scalar_reference", return_value=None):
        machine = IndependentMachine(assemble_program(source.read_bytes()), 8_000_000,
                                     64 << 20, None, 128)
    code = machine.invoke(machine.functions["f0"],
        [_View(owner, index != 0) for index, owner in enumerate(owners)])[0]
    assert bytes(owners[0].data) == raw
    return code, bytes(owners[1].data[:code]) if code <= len(owners[1].data) else b"", machine.steps


class WorkerFiniteCallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        retained = os.environ.get("HEPTA_HIA_FINITE_CALLS_OUTPUT")
        if retained:
            cls.folder = Path(retained)
            cls.folder.mkdir(exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-finite-calls-")
            cls.addClassCleanup(temporary.cleanup)
            cls.folder = Path(temporary.name)
        checked = verify_program(three_functions(optimized=True))
        sample = request(checked.canonical_bytes, [250])
        expected = expected_packet(checked, [250])
        status, packet, steps = source_vm(reference.SOURCE, sample)
        if (status, packet) != (len(expected), expected):
            raise AssertionError("independent source VM call projection differs")
        pair = b"[" + checked.canonical_bytes + b"," + checked.canonical_bytes + b",true]"
        planned, plan, plan_steps = source_vm(domain.SOURCE, pair)
        if planned != 88 or struct.unpack_from("<4Q", plan) != (domain.MAGIC, 3, 1, 256):
            raise AssertionError("independent source VM call plan differs")
        cls.observations = {"scope": "native roles; not installed-release or MCP qualification",
            "independent_source_vm_before_seed": {"reference_steps": steps, "domain_steps": plan_steps},
            "images": {}, "controls": {}}
        seed, _ = build_seed(cls.folder)
        compiler_source = (SOURCES / "selfhost.hepta").read_bytes()
        first, _ = compile_stage(cls.folder, "B1", seed, compiler_source, image_format="seed-shared")
        compiler, _ = compile_stage(cls.folder, "B2", first, compiler_source)
        if first.read_bytes() != compiler.read_bytes():
            raise AssertionError("self-hosted compiler generations differ")
        cls.observations["compiler_sha256"] = sha256(compiler.read_bytes()).hexdigest()
        cls.images = {}
        for name in ("worker_finite_domain", "worker_finite_reference", "scalar_reference", "worker_finite_batch",
                     "worker_finite_transcript", "worker_emit_proof_flow", "worker_verify_finite_flow"):
            source = (SOURCES / (name + ".hepta")).read_bytes()
            image, _ = compile_stage(cls.folder, name, compiler, source)
            raw = image.read_bytes()
            klass = NativeScalarReference if name == "scalar_reference" else NativeHiaJsonImage
            cls.images[name] = klass(raw, sha256(raw).hexdigest())
            cls.addClassCleanup(cls.images[name]._mapping.close)
            cls.observations["images"][name] = {"source_sha256": sha256(source).hexdigest(),
                                                "image_sha256": sha256(raw).hexdigest()}
        cls.output = ctypes.create_string_buffer(1 << 20)
        cls.work = ctypes.create_string_buffer(32 << 20)
        cls.calls = 0

    @classmethod
    def tearDownClass(cls):
        cls.observations["actual_native_role_calls"] = cls.calls
        (cls.folder / "observations.json").write_text(json.dumps(cls.observations, indent=2, sort_keys=True) + "\n")

    def invoke(self, role, raw, *, capacity=1 << 20, workspace=32 << 20):
        ctypes.memset(self.work, 0, 64)
        size = self.images[role]._entry(raw, len(raw), self.output, capacity, self.work, workspace)
        type(self).calls += 1
        self.assertTrue(size <= capacity or size >= 0xFFFFFFFC, (role, size))
        return size, bytes(self.output[:size]) if size <= capacity else b""

    def project(self, raw, args, name="transform"):
        code, packet = self.invoke("worker_finite_reference", request(raw, args, name))
        self.assertEqual(code, len(packet))
        self.assertEqual(struct.unpack_from("<3Q", packet), (PROGRAM_MAGIC, 10000, 256))
        return packet

    def plan(self, first, second=None):
        return self.invoke("worker_finite_domain", b"[" + first + b"," + (second or first) + b",true]")

    def batch_request(self, packet, *, kinds=b"\x08", calls=True):
        return struct.pack("<3Q", CALL_REQUEST if calls else FLAT_REQUEST, 10000, 256 if calls else 1) + packet[24:] + kinds.ljust(12, b"\0")

    def observe(self, packet, checked, args, name="transform"):
        code, raw = self.invoke("scalar_reference", packet)
        magic, status, steps, detail = struct.unpack_from("<4Q", raw)
        self.assertEqual(magic, PROGRAM_RESULT)
        with patch("hepta.hia_program_runtime.selected_scalar_reference", return_value=None):
            machine = IndependentMachine(prepare_runtime_program(checked), 10000, 1 << 20, None, 256)
        expected_error = None
        try:
            expected_values = machine.invoke(machine.functions[name], args)
        except (HIAProgramTrap, HIAProgramBudgetExceeded) as error:
            expected_values, expected_error = None, (type(error), error.code)
        returns = machine.functions[name]["returns"]
        ticks, values, error = self.images["scalar_reference"]._program_result(raw, code, status, steps, detail, returns)
        actual_error = None if error is None else (type(error), error.code)
        self.assertEqual((ticks, values, actual_error), (machine.steps, expected_values, expected_error))
        return raw.ljust(40, b"\0"), status, ticks, values

    def transcript(self, base_rows, candidate_rows, *, kinds=b"\x08", returns="u8", name="transform"):
        quoted = wire(name)
        count = len(base_rows)
        batches = [struct.pack("<5Q", BATCH_TAG, 0, count, len(kinds), int(returns is not None)) + b"".join(rows)
                   for rows in (base_rows, candidate_rows)]
        head = struct.pack("<6Q", TRANSCRIPT_REQUEST, 3, MASK if returns is None else TYPES.index(returns),
                           len(quoted), len(batches[0]), len(batches[1])) + kinds.ljust(16, b"\0")
        return self.invoke("worker_finite_transcript", head + quoted + b"".join(batches))

    def test_shared_authors_and_original_scalar_packet_bytes_are_unchanged(self):
        from tools import generate_hia_evaluate_reference_wire as evaluate
        from tools import generate_hia_evaluate_reference_batch as batch
        from tools import generate_hia_worker_verify_finite_flow as verify_flow
        from tools.generate_hia_worker_emit_flow import ADMISSION, PROFILES, native_recipe
        from tools.generate_hia_worker_emit_proof import proof_recipe
        from tools.generate_hia_worker_context_flow import flow_source, function
        constants, _, _ = native_recipe()
        proof, controls = proof_recipe(function(ADMISSION, 'emit_admission_error'),
                                       function(PROFILES, 'emit_open_profile'))
        for source, generated in (
            (reference.OBSERVATION_SOURCE, reference.program(observation=True)),
            (evaluate.SOURCE, evaluate.program()), (batch.SOURCE, batch.program()),
            (domain.SOURCE, domain.program()), (reference.SOURCE, reference.program()),
            (verify_flow.SOURCE, verify_flow.program()),
            (SOURCES / "worker_emit_proof_flow.hepta", flow_source(proof, controls, constants)),
        ):
            with self.subTest(source=str(source)):
                self.assertEqual(source.read_text(), render_assembly(document(generated, source.stem)))
        checked = verify_program(add_program(optimized=False, increment=17, typ="u8"))
        for value in (0, 127, 239, 255):
            actual = self.project(checked.canonical_bytes, [value])
            self.assertEqual(actual, expected_packet(checked, [value]))
            self.observe(actual, checked, [value])

    def test_all_256_inputs_keep_nested_frames_ticks_and_complete_native_transcript(self):
        programs = [verify_program(three_functions(optimized=opt, redundant=128)) for opt in (False, True)]
        raws = [program.canonical_bytes for program in programs]
        size, plan = self.plan(*raws)
        self.assertEqual((size, struct.unpack_from("<4Q", plan)), (88, (domain.MAGIC, 3, 1, 256)))
        rows, ticks = [[], []], [set(), set()]
        for value in range(256):
            for side, checked in enumerate(programs):
                expected = expected_packet(checked, [value])
                with ExitStack() as stack:
                    for target in ("json.loads", "hepta.hia_scalar_reference_wire.program_wire",
                                   "hepta.hia_program.verify_program"):
                        stack.enter_context(patch(target, side_effect=AssertionError("host proof path entered")))
                    actual = self.project(raws[side], [value])
                self.assertEqual(actual, expected)
                row, status, steps, values = self.observe(actual, checked, [value])
                self.assertEqual((status, values), (0, [(value + 17) & 255]))
                rows[side].append(row)
                ticks[side].add(steps)
        self.assertEqual(ticks, [{141}, {10}])
        for side, checked in enumerate(programs):
            batch = self.batch_request(self.project(checked.canonical_bytes, [0]))
            code, actual = self.invoke("worker_finite_batch", batch)
            expected = struct.pack("<5Q", BATCH_TAG, 0, 256, 1, 1) + b"".join(rows[side])
            self.assertEqual((code, actual), (len(expected), expected))
        code, transcript = self.transcript(*rows)
        self.assertGreater(code, 64)
        self.assertEqual(struct.unpack_from("<5Q", transcript), (TRANSCRIPT_REPLY, 0, 256, 256, MASK))
        self.observations["controls"]["complete_three_function_domain"] = {
            "required_tuples": 256, "actual_reference_executions": 512,
            "actual_v2_batch_executions": 512, "unchanged_tick_counter_across_nested_frames": True,
            "baseline_ticks_per_tuple": 141, "candidate_ticks_per_tuple": 10,
            "transcript_sha256": sha256(transcript).hexdigest(), "transcript_bytes": code}
        changed = verify_program(three_functions(optimized=True, increment=18))
        row, _, _, _ = self.observe(self.project(changed.canonical_bytes, [0]), changed, [0])
        modified = [row, *rows[1][1:]]
        _, transcript = self.transcript(rows[0], modified)
        self.assertEqual(struct.unpack_from("<5Q", transcript), (TRANSCRIPT_REPLY, 0, 1, 256, 0))

    def test_branches_repeated_calls_empty_results_wide_callee_and_first_traps(self):
        params = [("x", "i8")]
        leaf = f("negate", params, ["i8"], ["trap"], [b("entry", params,
            [i("int.neg.checked", ["x"], [("y", "i8")])], ret("y"))])
        root = f("transform", params, ["i8"], ["trap"], [
            b("entry", params, [c("zero", "i8", 0), i("compare.lt", ["x", "zero"], [("negative", "bool")])],
              branch("negative", ("left", "x"), ("right", "x"))),
            b("left", [("left_arg", "i8")], [i("call", ["left_arg"], [("left_value", "i8")], function="negate")], ret("left_value")),
            b("right", [("right_arg", "i8")], [i("call", ["right_arg"], [("right_value", "i8")], function="negate"),
              i("call", ["right_value"], [("s", "i8")], function="negate")], ret("s"))])
        checked = verify_program(core([leaf, root]))
        self.assertEqual(self.plan(checked.canonical_bytes)[0], 88)
        for value in (-128, -127, -1, 0, 1, 127):
            packet = self.project(checked.canonical_bytes, [value])
            self.assertEqual(packet, expected_packet(checked, [value]))
            _, status, _, _ = self.observe(packet, checked, [value])
            self.assertEqual(status == 0, value != -128)
        empty = f("empty", [], [], [], [b("entry", [], [], ret())])
        params = [("wide", "u64")]
        wide = f("wide", params, ["u64"], [], [b("entry", params, [], ret("wide"))])
        root = f("transform", [("x", "u8")], ["u64"], [], [b("entry", [("x", "u8")], [
            i("call", [], [], function="empty"), i("int.cast", ["x"], [("wide", "u64")], mode="wrap"),
            i("call", ["wide"], [("answer", "u64")], function="wide")], ret("answer"))])
        checked = verify_program(core([wide, empty, root]))
        self.assertEqual(self.plan(checked.canonical_bytes)[0], 88)
        self.observe(self.project(checked.canonical_bytes, [255]), checked, [255])

    def test_recursive_cfg_memory_and_unexported_policies_refuse(self):
        recursive = core([caller("transform", "transform")])
        mutual = core([caller("transform", "other"), caller("other", "transform")])
        loop = core([f("transform", [("x", "u8")], ["u8"], [],
            [b("entry", [("x", "u8")], [], jump("loop", "x")),
             b("loop", [("again", "u8")], [], jump("loop", "again"))])])
        memory = core([f("transform", [("x", "u8")], ["u8"], ["alloc", "trap"],
            [b("entry", [("x", "u8")], [c("size", "usize", 0),
              i("buffer.new", ["size"], [("owner", "buffer")]), i("owner.drop", ["owner"])], ret("x"))])])
        for doc in (recursive, mutual, loop, memory):
            raw = verify_program(doc).canonical_bytes
            with self.subTest(doc=doc):
                self.assertEqual(self.plan(raw), (16, struct.pack("<2Q", domain.INELIGIBLE, 0)))
                self.assertEqual(self.invoke("worker_finite_reference", request(raw, [7])), (BAD, b""))
        # The planner still checks every body. The selected projector only
        # encodes reachable callees, and a private root is never public input.
        doc = three_functions(optimized=True)
        unused = copy.deepcopy(memory["functions"][0]); unused["name"] = "private_memory"
        doc["functions"].append(unused)
        raw = verify_program(doc).canonical_bytes
        self.assertEqual(self.plan(raw)[0], 16)
        self.project(raw, [1])
        self.assertEqual(self.invoke("worker_finite_reference", request(raw, [1], "leaf")), (BAD, b""))

    def test_12_bit_4096_tuple_256_frame_and_10000_tick_limits_are_real(self):
        for count, accepted in ((12, True), (13, False)):
            params = [("p" + str(index), "bool") for index in range(count)]
            checked = verify_program(core([f("transform", params, ["bool"], [], [b("entry", params, [], ret("p0"))])]))
            size, plan = self.plan(checked.canonical_bytes)
            self.assertEqual(size == 88, accepted)
            if accepted:
                self.assertEqual(struct.unpack_from("<Q", plan, 24)[0], 4096)
                self.project(checked.canonical_bytes, [False] * count)
                second = checked.as_dict(); other = copy.deepcopy(second["functions"][0]); other["name"] = "second"
                second["functions"].append(other); second["exports"].append("second")
                self.assertEqual(self.plan(verify_program(second).canonical_bytes)[0], 16)
            else:
                self.assertEqual(self.invoke("worker_finite_reference", request(checked.canonical_bytes, [False] * count))[0], BAD)
        for depth, accepted in ((256, True), (257, False)):
            functions = [caller("transform" if index == 0 else "f" + str(index), "f" + str(index + 1))
                         for index in range(depth - 1)]
            functions.append(f("f" + str(depth - 1), [("x", "u8")], ["u8"], [],
                [b("entry", [("x", "u8")], [], ret("x"))]))
            checked = verify_program(core(functions))
            self.assertEqual(self.plan(checked.canonical_bytes)[0] == 88, accepted)
            result = self.invoke("worker_finite_reference", request(checked.canonical_bytes, [7]))
            self.assertEqual(result[0] != BAD, accepted)
            if accepted:
                self.assertEqual(struct.unpack_from("<Q", result[1], 16)[0], 256)
                # Native execution is below the original tick limit; the
                # independent source VM reaches the same 256 live frames.
                self.observe(result[1], checked, [7])
        functions = [f("f13", [], [], [], [b("entry", [], [], ret())])]
        for index in range(12, -1, -1):
            name = "transform" if index == 0 else "f" + str(index)
            functions.append(f(name, [], [], [], [b("entry", [], [
                i("call", [], [], function="f" + str(index + 1)),
                i("call", [], [], function="f" + str(index + 1))], ret())]))
        checked = verify_program(core(functions))
        self.assertEqual(struct.unpack_from("<Q", self.plan(checked.canonical_bytes)[1], 24)[0], 1)
        row, status, ticks, _ = self.observe(self.project(checked.canonical_bytes, []), checked, [])
        self.assertEqual((status, ticks), (5, 10001))
        self.assertEqual(self.invoke("worker_finite_batch", self.batch_request(self.project(checked.canonical_bytes, []), kinds=b"")),
                         (BAD, b""))
        self.assertEqual(self.transcript([row], [row], kinds=b"", returns=None), (BAD, b""))
        self.observations["controls"]["unchanged_limits"] = {
            "public_bits": 12, "total_tuples": 4096, "maximum_frames": 256,
            "step_budget": 10000, "exhausted_step_counter": ticks,
            "budget_exhaustion_transcript_refused": True}

    def test_malformed_call_signatures_and_original_ABI_extents_refuse(self):
        checked = verify_program(three_functions(optimized=True))
        original = checked.as_dict()
        for changed in ("missing", "argument-count", "argument-type", "result-count", "result-type"):
            doc = copy.deepcopy(original)
            ins = next(fn for fn in doc["functions"] if fn["name"] == "transform")["blocks"][0]["ops"][0]
            if changed == "missing": ins["attrs"]["function"] = "absent"
            if changed == "argument-count": ins["args"] = []
            if changed == "argument-type":
                fn = next(fn for fn in doc["functions"] if fn["name"] == "middle")
                fn["params"][0]["type"] = "i8"
            if changed == "result-count": ins["out"] = []
            if changed == "result-type": ins["out"][0]["type"] = "i8"
            with self.subTest(change=changed):
                self.assertEqual(self.invoke("worker_finite_reference", request(wire(doc), [7])), (BAD, b""))
        raw = request(checked.canonical_bytes, [7])
        self.assertEqual(self.invoke("worker_finite_reference", raw, capacity=(1 << 20) - 1), (BAD, b""))
        self.assertEqual(self.invoke("worker_finite_reference", raw, workspace=(32 << 20) - 1), (BAD, b""))
        self.assertEqual(self.invoke("worker_finite_reference", request(checked.canonical_bytes, [256])), (BAD, b""))

    def test_per_function_block_operation_and_public_width_bounds_are_preserved(self):
        for count in (128, 129):
            blocks = []
            for index in range(count):
                value = "x" if index == 0 else "p" + str(index)
                term = ret(value) if index + 1 == count else jump("b" + str(index + 1), value)
                blocks.append(b("b" + str(index), [(value, "u8")], [], term))
            checked = verify_program(core([f("transform", [("x", "u8")], ["u8"], [], blocks)]))
            self.assertEqual(self.plan(checked.canonical_bytes)[0] == 88, count == 128)
            self.assertEqual(self.invoke("worker_finite_reference", request(checked.canonical_bytes, [7]))[0] != BAD,
                             count == 128)
        # The original one-MiB decoder scratch envelope can refuse large
        # textual inputs before the independent 4096-operation guard. Keep
        # that earlier refusal; a larger call graph gains no larger buffer.
        for count in (1024, 4096, 4097):
            leaf = f("leaf", [("x", "u8")], ["u8"], [], [b("entry", [("x", "u8")],
                [c("v" + str(index), "u8", index & 255) for index in range(count)], ret("x"))])
            checked = verify_program(core([leaf, caller("transform", "leaf")]))
            self.assertEqual(self.plan(checked.canonical_bytes)[0] == 88, count == 1024)
            self.assertEqual(self.invoke("worker_finite_reference", request(checked.canonical_bytes, [7]))[0] != BAD,
                             count == 1024)
        wide = verify_program(add_program(optimized=True, typ="u16"))
        self.assertEqual(self.plan(wide.canonical_bytes)[0], 16)
        self.assertEqual(self.invoke("worker_finite_reference", request(wide.canonical_bytes, [7])), (BAD, b""))

    def test_explicit_batch_profile_rechecks_graph_and_keeps_legacy_frame_refusals(self):
        checked = verify_program(three_functions(optimized=True))
        packet = self.project(checked.canonical_bytes, [0])
        valid = self.batch_request(packet)
        code, expected = self.invoke("worker_finite_batch", valid)
        self.assertEqual(code, 40 + 256 * 40)
        for fill in (0xA5, 0x5A):
            ctypes.memset(self.work, fill, len(self.work))
            self.assertEqual(self.invoke("worker_finite_batch", valid), (code, expected))
        arguments, count = struct.unpack_from("<2Q", valid, 40)
        trailer = arguments + 8 * count
        self.assertEqual(struct.unpack_from("<3Q", valid, trailer), (reference.CALL_PROFILE, 3, 3))
        changes = [(0, 0), (8, 10001), (16, 257), (24, MASK), (32, MASK),
                   (trailer, 0), (trailer + 8, 0), (trailer + 8, 1025),
                   (trailer + 16, 0), (trailer + 16, 1), (trailer + 16, 2),
                   (trailer + 16, 4), (trailer + 16, 257),
                   (trailer + 24, MASK), (trailer + 32, 0), (trailer + 40, MASK)]
        start = struct.unpack_from("<Q", valid, trailer + 32)[0]
        changes += [(64, 0), (start + 8, 0), (start + 8, 3), (start, 38), (start + 48, 8)]
        for at, value in changes:
            changed = bytearray(valid); struct.pack_into("<Q", changed, at, value)
            with self.subTest(offset=at, value=value):
                self.assertEqual(self.invoke("worker_finite_batch", bytes(changed)), (BAD, b""))
        for changed in (valid[:-1], valid + b"x", valid + valid[trailer:-12],
                        valid[:trailer] + valid[-12:], valid[:trailer] + valid[trailer:-12] * 2 + valid[-12:]):
            self.assertEqual(self.invoke("worker_finite_batch", changed), (BAD, b""))
        # The original tag accepts only depth=1 and no extension. Neither a
        # call trailer nor a real nested CALL can silently widen that profile.
        self.assertEqual(self.invoke("worker_finite_batch", self.batch_request(packet, calls=False)), (BAD, b""))
        old_call = struct.pack("<3Q", FLAT_REQUEST, 10000, 1) + packet[24:trailer] + b"\x08" + bytes(11)
        self.assertEqual(self.invoke("worker_finite_batch", old_call), (BAD, b""))
        flat = verify_program(add_program(optimized=True, increment=17))
        flat_packet = self.project(flat.canonical_bytes, [0])
        flat_request = self.batch_request(flat_packet, calls=False)
        expected_flat = struct.pack("<5Q", BATCH_TAG, 0, 256, 1, 1) + b"".join(
            struct.pack("<5Q", PROGRAM_RESULT, 0, 4, 0, (value + 17) & 255) for value in range(256))
        self.assertEqual(self.invoke("worker_finite_batch", flat_request), (len(expected_flat), expected_flat))
        changed = bytearray(flat_request); struct.pack_into("<Q", changed, 16, 256)
        self.assertEqual(self.invoke("worker_finite_batch", bytes(changed)), (BAD, b""))
        self.assertEqual(self.invoke("worker_finite_batch", self.batch_request(flat_packet)), (BAD, b""))
        # The untaken branch still contributes to the static call graph; a
        # false shorter-frame claim must fail before sampling can hide it.
        doc = three_functions(optimized=True)
        root = next(fn for fn in doc["functions"] if fn["name"] == "transform")
        root["blocks"] = [b("start", [("x", "u8")], [c("fast", "bool", True)],
            branch("fast", ("quick", "x"), ("slow", "x"))),
            b("quick", [("q", "u8")], [], ret("q")),
            b("slow", [("s", "u8")], [i("call", ["s"], [("y", "u8")], function="middle")], ret("y"))]
        branch_core = verify_program(doc)
        branch_packet = self.project(branch_core.canonical_bytes, [0])
        branch_request = bytearray(self.batch_request(branch_packet))
        self.assertEqual(self.invoke("worker_finite_batch", bytes(branch_request))[0], 40 + 256 * 40)
        end = struct.unpack_from("<Q", branch_request, 40)[0] + 8
        struct.pack_into("<Q", branch_request, end + 16, 2)
        self.assertEqual(self.invoke("worker_finite_batch", bytes(branch_request)), (BAD, b""))
        self.observations["controls"]["explicit_call_batch"] = {
            "legacy_request": "HIAVFB01/10000/1", "call_request": "HIAVFB02/10000/256",
            "trailer": "HIAFCF01 + function-count + static-depth + code-end + contiguous-function-ranges",
            "full_graph_depth_recomputed": True, "understated_untaken_branch_refused": True,
            "legacy_exact_256_rows": True, "poisoned_frame_replays": 2,
            "malformed_inputs_refused": len(changes) + 10}

    def test_fresh_and_retained_native_selectors_feed_exact_sealed_projection_to_batch(self):
        from tools.generate_hia_worker_emit_flow import native_recipe
        from tools.generate_hia_worker_verify_finite_flow import finite_constants
        constants, _, _ = native_recipe()
        finite_constants(constants)
        nonce, fd, deadline = 99, 7, 987654321

        def select(role, packet):
            work = ctypes.create_string_buffer(12288 if role == "worker_verify_finite_flow" else 9216)
            fields = {0: constants["EMIT_COMPLETE_WIRE"], 8: nonce, 16: constants["RUN"],
                      constants["EMIT_COMPLETE_ARITY"]: 1, constants["EMIT_COMPLETE_KINDS"]: 8,
                      constants["EMIT_ABSOLUTE_DEADLINE"]: deadline}
            if role == "worker_verify_finite_flow":
                fields[constants["VERIFY_FINITE_END"]] = deadline
            for at, value in fields.items():
                struct.pack_into("<Q", work, at, value)
            sealed = struct.pack("<Q", len(packet)) + packet
            observed = struct.pack("<8Q", constants["OBSERVATION"], nonce, constants["RUN"],
                                   0, fd, len(sealed), 0, len(sealed)) + sealed
            ctypes.memset(self.output, 0, len(self.output))
            size = self.images[role]._entry(observed, len(observed), self.output, len(self.output), work, len(work))
            type(self).calls += 1
            if size == BAD:
                return None
            command = bytes(self.output[:size])
            self.assertEqual(size, constants["HEADER"] + 24)
            self.assertEqual(struct.unpack_from("<8Q", command),
                (constants["COMMAND"], nonce + 1, constants["RUN"], constants["EMIT_COMPLETE_BATCH_ROLE"],
                 0, 2, 24, constants["HEADER"]))
            self.assertEqual(struct.unpack_from("<3Q", work),
                             (constants["EMIT_COMPLETE_BATCH"], nonce + 1, constants["RUN"]))
            self.assertEqual(struct.unpack_from("<Q", command, 144)[0],
                             deadline if role == "worker_verify_finite_flow" else 0)
            self.assertEqual(struct.unpack_from("<Q", command, 184)[0], 1)
            # These are the original two descriptor fragments, assembled from
            # the sealed role output and the native command's own inline bytes.
            parts = [command[constants["HEADER"]:]]
            for index in range(2):
                source, at, count = struct.unpack_from("<3Q", command, 64 + 24 * index)
                backing = command if source == constants["INLINE_FRAGMENT"] else sealed
                self.assertEqual(source, fd if index == 0 else constants["INLINE_FRAGMENT"])
                self.assertLessEqual(at + count, len(backing))
                parts.append(backing[at:at + count])
            return b"".join(parts)

        packets = [(self.project(verify_program(add_program(optimized=True, increment=17)).canonical_bytes, [0]), False),
                   (self.project(verify_program(three_functions(optimized=True)).canonical_bytes, [0]), True)]
        for role in ("worker_emit_proof_flow", "worker_verify_finite_flow"):
            for packet, calls in packets:
                with self.subTest(role=role, calls=calls):
                    actual = select(role, packet)
                    self.assertEqual(actual, self.batch_request(packet, calls=calls))
                    self.assertEqual(self.invoke("worker_finite_batch", actual)[0], 40 + 256 * 40)
            packet = packets[1][0]
            for at, value in ((0, 0), (8, 10001), (16, 257), (40, MASK), (48, 2)):
                changed = bytearray(packet); struct.pack_into("<Q", changed, at, value)
                self.assertIsNone(select(role, bytes(changed)))
            self.assertIsNone(select(role, packet[:-1]))
            self.assertIsNone(select(role, packet + b"x"))
            # The selector cannot replace the batch's independent full graph
            # check: a sealed but understated trailer still reaches refusal.
            changed = bytearray(packet)
            trailer = struct.unpack_from("<Q", changed, 40)[0] + 8
            struct.pack_into("<Q", changed, trailer + 16, 2)
            forwarded = select(role, bytes(changed))
            self.assertIsNotNone(forwarded)
            self.assertEqual(self.invoke("worker_finite_batch", forwarded), (BAD, b""))
        self.observations["controls"]["native_flow_selectors"] = {
            "fresh_verify_and_retained_emit": True, "exact_projection_fragments": True,
            "legacy_and_call_profiles": True, "fresh_frozen_deadline_preserved": True,
            "malformed_projection_refusals": 14, "forwarded_bad_graph_refusals": 2}


if __name__ == "__main__":
    unittest.main()
