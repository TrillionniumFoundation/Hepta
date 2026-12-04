"""The derived construction frontend does not replace any original trust root."""
import copy
from hashlib import sha256
import struct
import unittest

from tools.generate_hia_cold_toolchain_build import (
    ROOT, BOOTSTRAP, COLD_ASSEMBLY, FRONT, FRONTEND_SOURCE_HISTORY,
    Build, stage_semantic,
)


# Independent complete source pins for the admitted predecessor lanes.
# All other frontend roles retain the original shared-current-wire contract.
HISTORICAL_FRONTENDS = {
    "seed_front_bulk/core_admission": (
        463452, "79cc9309040f3d48e840b313bfed75673f4b082fd23cd95c3bb9c399ba4eb4e2",
        464026, "68ea794f201e19ca118536085fe4261323fce1fd79783bd3a71a4eed39b1018c",
        140281, 27364,
    ),
    "seed_front_bulk/json_canonical": (
        113194, "5911f2842c10822306f30c27b1b279d28510d736b3a382f0c2b27473dad7f82e",
        113768, "531e090f776f9b39a722fe64269e947672f334c0a20efeff217ae3b4fa83439d",
        49615, 27364,
    ),
    "core_edit/publication_policy": (
        91825, "2277004df79b156ee3c328cce3807626916bf4098406b9ab87123a606520a111",
        90735, "bbe10409699e464d715a34fa72dacbfdad17a197ce252aa1c700ae5818a6e97a",
        71, 47410,
    ),
}


class ColdConstructionFrontTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = Build(ROOT)
        stage_semantic(cls.build)
        cls.stage = cls.build.stages[0]
        cls.rows = cls.stage.p.describe()

    def test_original_four_root_equalities_and_published_paths_remain(self):
        labels = {row["label"] for row in self.rows if row["operation"] == 6}
        for name in ("generic-filter", "v1", "assembly", "projector"):
            self.assertIn("bootstrap-" + name + "-entire-image-equality", labels)
        publications = {row["name"]: row for row in self.build.publications}
        for name in BOOTSTRAP[:4]:
            self.assertEqual(publications[name]["path"], name)
            self.assertEqual(publications[name]["flags"], 1)
        self.assertEqual(publications[COLD_ASSEMBLY]["path"], "")
        self.assertEqual(publications[COLD_ASSEMBLY]["flags"], 0)
        self.assertEqual(self.stage.A, self.stage.bound[(0, 0)])

    def test_each_extra_emission_uses_the_same_current_projected_wire(self):
        calls = {row["label"]: row for row in self.rows if row["operation"] == 5}
        labels = {row["label"] for row in self.rows}
        for role in FRONT:
            profile = "word" if role.startswith("seed_front_bulk/") else "v1"
            original = calls[role + ":independent-" + profile + "-machine-emission"]
            if role in HISTORICAL_FRONTENDS:
                derived = calls[role + ":derived-current-frontend-machine-emission"]
            else:
                derived = calls[role + ":derived-cold-frontend-machine-emission"]
                self.assertEqual(original["args"][1], derived["args"][1])
            self.assertEqual(derived["args"][0], self.stage.seeds["cold-bulk-word"])
            self.assertIn(derived["label"] + ":exit-zero", labels)
            self.assertIn(derived["label"] + ":stderr-empty", labels)
            self.assertEqual(calls[role + ":actual-source-to-Core"]["args"][0],
                             self.stage.bound[(0, 0)])
        # Only data framing is literal; no machine-image fixture is embedded.
        for raw, row in self.stage.p.nodes:
            if row["operation"] == 2:
                words = struct.unpack_from("<4Q", raw)
                payload = raw[32 + words[2] * 8:]
                self.assertFalse(payload.startswith(b"\x7fELF"))

    def _assert_historical_lane(self, role, nodes):
        """Follow actual serialized handles, including reuse after drop."""
        def row(index):
            raw, description = nodes[index]
            operation, identifier, count, size = struct.unpack_from("<4Q", raw)
            self.assertEqual((operation, identifier, count, size),
                             (description["operation"], description["id"],
                              len(description["args"]), description["payload_bytes"]))
            self.assertEqual(list(struct.unpack_from("<" + "Q" * count, raw, 32)),
                             description["args"])
            self.assertEqual(len(raw), 32 + count * 8 + size)
            return description

        def payload(index):
            description = row(index)
            return nodes[index][0][32 + len(description["args"]) * 8:]

        def named(label):
            matches = [i for i, (_, item) in enumerate(nodes) if item["label"] == label]
            self.assertEqual(len(matches), 1, label)
            return matches[0]

        def producer(handle, before):
            for index in range(before - 1, -1, -1):
                item = row(index)
                if item["operation"] == 11 and handle in item["args"]:
                    self.fail("dropped handle used by a frontend lane")
                if item["id"] == handle:
                    return index
            self.fail("undefined handle used by a frontend lane")

        def call(index, image, argv):
            item = row(index)
            self.assertEqual(item["operation"], 5)
            self.assertEqual(item["args"][0], image)
            self.assertEqual(item["args"][2:], [20, 0, 0])
            expected = struct.pack("<Q", len(argv))
            expected += b"".join(struct.pack("<Q", len(arg)) + arg for arg in argv)
            self.assertEqual(payload(index), expected)

        def output_call(handle, before):
            part = producer(handle, before)
            self.assertEqual(row(part)["operation"], 14)
            self.assertEqual(row(part)["args"][1], 1)
            invocation = producer(row(part)["args"][0], part)
            self.assertEqual(row(invocation)["operation"], 5)
            return invocation

        def source_of_emission(index, image):
            call(index, image, (b"child",))
            projected = output_call(row(index)["args"][1], index)
            call(projected, self.stage.R, (b"child",))
            wire = producer(row(projected)["args"][1], projected)
            self.assertEqual(row(wire)["operation"], 4)
            self.assertEqual(len(row(wire)["args"]), 3)
            first, core, last = row(wire)["args"]
            for handle, expected in ((first, b"["), (last, b',"f0",1]')):
                literal = producer(handle, wire)
                self.assertEqual(row(literal)["operation"], 2)
                self.assertEqual(payload(literal), expected)
            core_call = output_call(core, wire)
            call(core_call, self.stage.A, (b"hia-seed-assembly", b"--agent-compact"))
            return producer(row(core_call)["args"][1], core_call), core_call, projected

        profile = "word" if role.startswith("seed_front_bulk/") else "v1"
        old_emit = named(role + ":independent-" + profile + "-machine-emission")
        new_emit = named(role + ":derived-current-frontend-machine-emission")
        old_source, old_core, old_projected = source_of_emission(old_emit, self.stage.seeds[profile])
        current_source, new_core, new_projected = source_of_emission(new_emit, self.stage.seeds["cold-bulk-word"])
        self.assertNotEqual(old_projected, new_projected)
        self.assertEqual(row(old_core)["label"], role + ":historical-source-to-Core")
        self.assertEqual(row(new_core)["label"], role + ":actual-source-to-Core")
        self.assertEqual(row(current_source)["operation"], 1)
        bindings = [item for item in self.stage.bindings
                    if item["alias"].encode("ascii") == payload(current_source)]
        self.assertEqual(len(bindings), 1)
        self.assertEqual(bindings[0]["kind"], 1)
        source_path = "examples/hia_bootstrap/" + role + ".hepta"
        self.assertEqual(bindings[0]["source"], source_path)
        current = (ROOT / source_path).read_bytes()
        current_size, current_sha, old_size, old_sha, start, changed_size = HISTORICAL_FRONTENDS[role]
        self.assertEqual((len(current), sha256(current).hexdigest()), (current_size, current_sha))

        predecessor = named(role + ":source-predecessor-from-current")
        self.assertEqual(old_source, predecessor)
        self.assertEqual(row(predecessor)["operation"], 4)
        self.assertEqual(len(row(predecessor)["args"]), 3)
        prefix, function, suffix = [producer(handle, predecessor) for handle in row(predecessor)["args"]]
        end = start + changed_size
        for index, offset, size in ((prefix, 0, start), (suffix, end, len(current) - end)):
            self.assertEqual(row(index)["operation"], 3)
            self.assertEqual(row(index)["args"][1:], [offset, size])
            self.assertEqual(producer(row(index)["args"][0], index), current_source)
        self.assertEqual(row(function)["operation"], 2)
        self.assertEqual(row(function)["label"], role + ":historical-function-source")
        historical = current[:start] + payload(function) + current[end:]
        self.assertEqual((len(historical), sha256(historical).hexdigest()), (old_size, old_sha))

        expected_literals = {}
        for label, source, digest, consumer in (
                ("current", current_source, current_sha, predecessor),
                ("historical", predecessor, old_sha, old_core)):
            comparison = named(role + ":complete-" + label + "-source-identity")
            self.assertEqual(row(comparison)["operation"], 6)
            self.assertEqual(row(comparison)["args"][2:], [0])
            hashed, expected = [producer(handle, comparison) for handle in row(comparison)["args"][:2]]
            self.assertEqual(row(hashed)["operation"], 13)
            self.assertEqual(producer(row(hashed)["args"][0], hashed), source)
            self.assertEqual(row(expected)["operation"], 2)
            self.assertEqual(payload(expected), bytes.fromhex(digest))
            self.assertLess(comparison, consumer)
            expected_literals[label] = expected
        return {"function": function, "current_expected": expected_literals["current"],
                "derived": new_emit, "current_core": new_core}

    def test_two_historical_frontends_bind_complete_separate_source_lanes(self):
        self.assertEqual(set(FRONTEND_SOURCE_HISTORY), set(HISTORICAL_FRONTENDS))
        for role in HISTORICAL_FRONTENDS:
            with self.subTest(role=role):
                self._assert_historical_lane(role, self.stage.p.nodes)

    def test_historical_lane_controls_reject_source_identity_and_routing_changes(self):
        for role in HISTORICAL_FRONTENDS:
            selected = self._assert_historical_lane(role, self.stage.p.nodes)
            for kind in ("function", "current_expected", "derived", "current_core"):
                nodes = copy.deepcopy(self.stage.p.nodes)
                index = selected[kind]
                raw, description = nodes[index]
                args = list(description["args"])
                payload = raw[32 + len(args) * 8:]
                if kind in ("function", "current_expected"):
                    payload = bytes([payload[0] ^ 1]) + payload[1:]
                elif kind == "derived":
                    args[0] = self.stage.seeds["word"]
                else:
                    args[1] = self.stage.A
                description["args"] = args
                rebuilt = struct.pack("<4Q", description["operation"], description["id"],
                                      len(args), len(payload))
                rebuilt += struct.pack("<" + "Q" * len(args), *args) + payload
                nodes[index] = rebuilt, description
                with self.subTest(role=role, corruption=kind), self.assertRaises(AssertionError):
                    self._assert_historical_lane(role, nodes)

    def test_publication_policy_predecessor_rejects_complete_source_drift(self):
        from tools.generate_hia_cold_toolchain_build import frontend_source_predecessor
        role = "core_edit/publication_policy"
        current = (ROOT / ("examples/hia_bootstrap/" + role + ".hepta")).read_bytes()
        old, function = frontend_source_predecessor(current, role)
        self.assertEqual((len(old), sha256(old).hexdigest()),
                         (90735, "bbe10409699e464d715a34fa72dacbfdad17a197ce252aa1c700ae5818a6e97a"))
        self.assertEqual((len(function), sha256(function).hexdigest()),
                         (46320, "426c2cfca8475facfd26dbb773ad7262d9416f8f27d6bda9d619bfb617d27d73"))
        self.assertEqual(current[:71] + function + current[47481:], old)
        self.assertEqual(old[:71] + current[71:47481] + old[46391:], current)
        self.assertIn(b'public_collision:bool = bool.and(collision,enabled)', current)
        self.assertNotIn(b'public_collision:bool = bool.and(collision,enabled)', old)
        for offset in (0, 71, 47480, 47481, len(current) - 1):
            changed = bytearray(current)
            changed[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                frontend_source_predecessor(bytes(changed), role)
        with self.assertRaises(ValueError):
            frontend_source_predecessor(current + b"\n", role)

    def _assert_policy_publication_lanes(self, nodes):
        """Trace complete packed publication operands with handle lifetimes."""
        decoded = []
        for raw, description in nodes:
            op, handle, argc, size = struct.unpack_from("<4Q", raw)
            args = list(struct.unpack_from("<" + "Q" * argc, raw, 32))
            payload = raw[32 + argc * 8:]
            self.assertEqual((op, handle, args, len(payload)),
                             (description["operation"], description["id"], description["args"], size))
            decoded.append((op, handle, args, payload, description["label"]))

        def named(label):
            matches = [i for i, row in enumerate(decoded) if row[4] == label]
            self.assertEqual(len(matches), 1, label)
            return matches[0]

        def producer(handle, before):
            for index in range(before - 1, -1, -1):
                op, output, args, _, _ = decoded[index]
                if op == 11 and handle in args:
                    self.fail("publication follows a dropped handle")
                if output == handle:
                    return index
            self.fail("publication follows an undefined handle")

        def invocation(output, before):
            result = producer(output, before)
            self.assertEqual(decoded[result][0], 14)
            self.assertEqual(decoded[result][2][1], 1)
            call = producer(decoded[result][2][0], result)
            self.assertEqual(decoded[call][0], 5)
            return call

        old_emit = named("core_edit/publication_policy:independent-v1-machine-emission")
        new_emit = named("core_edit/publication_policy:derived-current-frontend-machine-emission")
        result = {}
        for publication, expected_call, label in (
                (BOOTSTRAP[0], old_emit, "self-rebuild-assembly"),
                (COLD_ASSEMBLY, new_emit, "derive-cached-construction-assembly")):
            matches = [i for i, row in enumerate(decoded)
                       if row[0] == 12 and row[3] == publication.encode("ascii")]
            self.assertEqual(len(matches), 1, publication)
            publish = matches[0]
            pack = invocation(decoded[publish][2][0], publish)
            self.assertEqual(decoded[pack][4], label)
            wire = producer(decoded[pack][2][1], pack)
            self.assertEqual(decoded[wire][0], 4)
            parts = decoded[wire][2]
            self.assertEqual(len(parts), 9)  # magic, four lengths, four complete sections
            magic = producer(parts[0], wire)
            self.assertEqual(decoded[magic][0], 2)
            self.assertEqual(decoded[magic][3], b"HIASBA01")
            inner = producer(parts[-1], wire)
            self.assertEqual(decoded[inner][0], 4)
            self.assertEqual(len(decoded[inner][2]), 12)  # six offsets, six full policies
            self.assertEqual(invocation(decoded[inner][2][-1], inner), expected_call)
            result[publication] = inner
        self.assertNotEqual(result[BOOTSTRAP[0]], result[COLD_ASSEMBLY])
        return result

    def test_publication_root_and_current_derived_keep_separate_complete_policies(self):
        self._assert_policy_publication_lanes(self.stage.p.nodes)

    def test_publication_lane_controls_reject_swapping_old_and_current_policy(self):
        selected = self._assert_policy_publication_lanes(self.stage.p.nodes)
        for wrong, other in ((BOOTSTRAP[0], COLD_ASSEMBLY), (COLD_ASSEMBLY, BOOTSTRAP[0])):
            nodes = copy.deepcopy(self.stage.p.nodes)
            index = selected[wrong]
            raw, description = nodes[index]
            args = list(description["args"])
            args[-1] = nodes[selected[other]][1]["args"][-1]
            payload = raw[32 + len(args) * 8:]
            description["args"] = args
            replacement = struct.pack("<4Q", description["operation"], description["id"], len(args), len(payload))
            replacement += struct.pack("<" + "Q" * len(args), *args) + payload
            nodes[index] = replacement, description
            with self.subTest(publication=wrong), self.assertRaises(AssertionError):
                self._assert_policy_publication_lanes(nodes)

    def test_later_construction_uses_the_derived_temporary_publication(self):
        stage = self.build.stage("test-following-stage").semantic_roots()
        row = next(row for row in stage.bindings if row["alias"] == COLD_ASSEMBLY)
        self.assertEqual(row["kind"], 2)
        self.assertEqual(row["index"], self.build.by_publication[COLD_ASSEMBLY])
        self.assertEqual(stage.A, stage.bound[(2, row["index"])])
        self.assertNotIn(BOOTSTRAP[0], [row["alias"] for row in stage.bindings])

    def test_post_bootstrap_sha_rebuild_has_no_prior_stage_dependency(self):
        from tools.generate_hia_cold_source_bootstrap import independent_roots
        from tools.generate_hia_cold_toolchain_build import cold_sha
        build = Build(ROOT, plan_prefix="examples/hia_bootstrap/cold_source_bootstrap_plans/")
        stage = independent_roots(build.stage("source-bootstrap"))
        cold_sha(stage)
        sources = {row["source"] for row in stage.bindings if row["kind"] == 1}
        self.assertIn("examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta", sources)
        self.assertFalse(any(row["kind"] == 2 for row in stage.bindings))
        calls = {row["label"]: row for row in stage.p.describe() if row["operation"] == 5}
        original = calls["seed_cold_endian_shift_backend:independent-v1-machine-emission"]
        self.assertEqual(original["args"][0], stage.bound[(0, 2)])
        fast = calls["cold_sha256_nonalias_rolling:independent-cold-endian-shift-machine-emission"]
        self.assertEqual(fast["args"][0], stage.seeds["cold-endian-shift"])
        self.assertEqual(stage.A, stage.bound[(0, 0)])

    def test_independent_post_cold_root_selection_and_duplicate_refusal(self):
        other = Build(ROOT, plan_prefix="examples/hia_bootstrap/cold_source_bootstrap_plans/")
        stage = other.stage("source-bootstrap").semantic_roots()
        self.assertEqual(stage.A, stage.bound[(0, 0)])
        self.assertNotIn(COLD_ASSEMBLY, [row["alias"] for row in stage.bindings])
        with self.assertRaises(ValueError):
            self.stage.frontend_pair(FRONT[0], "word")
        with self.assertRaises(ValueError):
            stage.frontend_pair("unreviewed_frontend", "word")


if __name__ == "__main__":
    unittest.main()
