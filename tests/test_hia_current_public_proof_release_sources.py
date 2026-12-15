"""Check real, frozen release sources; these tests grant no native qualification."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
BOOT = "examples/hia_bootstrap/"
GRAPH = BOOT + "release_stage_proof.hiastd"
CONSUMER = BOOT + "release_stage_background_rank.hiastd"
PROOF_Q2 = BOOT + "background_rank_proof_depot_catalog.hepta"
CONSTRUCTOR_Q2 = BOOT + "native_runtime_depot_resource_catalog.hepta"
METADATA = "docs/HIA_CURRENT_CONSTRUCTOR_CONSUMERS_V1.json"
PROFILE = "docs/HIA_CURRENT_PUBLIC_PROOF_RELEASE_SOURCES_V1.json"
EVIDENCE = "docs/hia_current_public_proof_release_evidence/"
PATHS = (GRAPH, CONSUMER, PROOF_Q2, CONSTRUCTOR_Q2, METADATA)
BEFORE_SHA = {
    GRAPH: "1b2f65e795156819c33ef3073c1dbc67f4d85c26971d3a4b6e381e6fb24d3d21",
    CONSUMER: "075e8abaddd37e943fccc6d34505ebc4f602b3b257a697024ea7d1a57189bae6",
    PROOF_Q2: "4bd9a3196b46943b89779fecf24d7977da642be2f450f1352e754f6d595f24f1",
    CONSTRUCTOR_Q2: "d90dd781b79c2e6eb0b2dfcedf9b5f62e106c625ac39df96a0f228f89358f47b",
    METADATA: "3e67b022392291e7d81beb11d27eee670b5769c9da744310374f09f2be570134",
}
PRODUCTS = {
    "hia-native-scalar-proof": (3483371, "702d12b391a6d0083a68b533684bd04023caa0a216918e797401dc1ef674c642"),
    "hia-native-call-proof": (3268627, "8794d27a8500c29ef48a5d7dac9b23744f633b65ba60ffda1a06154b4e9d416b"),
    "hia-nominal-constructor": (6369993, "89f26a2bb68837872d47d4323aee5836d6eabc063f2baa6145026d487c33ed8b"),
    "hia-rank-public-proof.bin": (16538812, "4cf037d1aba3c66798fff91b42df2bf9f5c07d515825b54631f27ab986501056"),
}


def graph_records(raw):
    """Independent frame reader, including every original node and trailing byte."""
    if raw[:8] != b"HIASTD01":
        raise AssertionError("wrong graph magic")
    count, publications = struct.unpack_from("<QQ", raw, 8)
    cursor, rows = 24, []
    for _ in range(count):
        opcode, handle, argc, size = struct.unpack_from("<QQQQ", raw, cursor)
        cursor += 32
        operands = tuple(int.from_bytes(raw[j:j + 8], "little")
                         for j in range(cursor, cursor + argc * 8, 8))
        cursor += argc * 8
        rows.append((opcode, handle, operands, raw[cursor:cursor + size]))
        cursor += size
    if cursor != len(raw):
        raise AssertionError("unconsumed graph bytes")
    return publications, rows


def prior_bytes(current, relation):
    """Recover fixture bytes backwards without invoking the author's projector."""
    result = bytearray(current)
    for edit in reversed(relation["edits"]):
        start = edit["new_offset"]
        new, old = bytes.fromhex(edit["new_hex"]), bytes.fromhex(edit["old_hex"])
        if result[start:start + len(new)] != new:
            raise AssertionError("fixture inverse preimage differs")
        result[start:start + len(new)] = old
    return bytes(result)


def functions(raw):
    starts = list(re.finditer(rb"(?m)^fn (f[0-9]+)\(", raw))
    return {m.group(1): raw[m.start():starts[i + 1].start() if i + 1 < len(starts) else len(raw)]
            for i, m in enumerate(starts)}


class CurrentPublicProofReleaseSourcesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location(
            "current_public_proof_release_author_test",
            ROOT / "tools/hia_current_public_proof_release_sources.py")
        cls.author = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.author)
        names = (*PATHS, PROFILE, *(EVIDENCE + name for name in
                                  ("construction-readback.json", "native-calls.json", "consumer-readback.json")))
        cls.files = {name: (ROOT / name).read_bytes() for name in names}
        cls.profile = json.loads(cls.files[PROFILE])
        if sha256(cls.files[PROFILE]).hexdigest() != "ed6cf092f167b70e684a28d89e66079becd38f62f12eb0104c57deb4eb64d919":
            raise AssertionError("reviewed complete profile differs")
        cls.previous = {name: prior_bytes(cls.files[name], cls.profile["relations"][name]) for name in PATHS}
        for name in PATHS:
            if sha256(cls.previous[name]).hexdigest() != BEFORE_SHA[name]:
                raise AssertionError("complete historical fixture differs: " + name)
        cls.construction = json.loads(cls.files[EVIDENCE + "construction-readback.json"])
        cls.calls = json.loads(cls.files[EVIDENCE + "native-calls.json"])
        cls.consumers = json.loads(cls.files[EVIDENCE + "consumer-readback.json"])

    def test_complete_five_source_inverse_and_forward_match_actual_files(self):
        generated, profile = self.author.generate(dict(self.previous), self.files.__getitem__)
        self.assertEqual(generated, {name: self.files[name] for name in PATHS})
        self.assertEqual(profile, self.files[PROFILE])
        recovered, checked = self.author.predecessors(self.files.__getitem__)
        self.assertEqual(recovered, self.previous)
        self.assertEqual(checked, self.profile)
        for name, (size, digest) in PRODUCTS.items():
            actual = self.construction["actual_products"][name]
            self.assertEqual((actual["bytes"], actual["sha256"]), (size, digest))
            self.assertEqual(self.consumers["original_products"][name], {"bytes": size, "sha256": digest})

    def test_every_proof_node_retains_operations_and_binds_actual_inputs(self):
        old_published, old = graph_records(self.previous[GRAPH])
        published, new = graph_records(self.files[GRAPH])
        self.assertEqual((old_published, published, len(old), len(new)), (4, 4, 943, 943))
        self.assertEqual(sum(n[0] == 8 for n in new), 346)
        literals = {}

        def identity(length_node, digest_node, value):
            literals[length_node] = value["bytes"].to_bytes(8, "little")
            literals[digest_node] = bytes.fromhex(value["sha256"])

        identity(241, 244, self.calls[39]["program"])
        for name, source_nodes, image_nodes in (
                ("core_admission", (355, 358), (361, 364)),
                ("json_canonical", (403, 406), (409, 412)),
                ("selfhost", (643, 646), (649, 652))):
            module = self.construction["proof_modules"][BOOT + name + ".hepta"]
            identity(*source_nodes, module["source"])
            identity(*image_nodes, module["image"])
        literals[816] = self.calls[41]["stdout"]["bytes"].to_bytes(8, "little")
        literals[826] = self.calls[42]["stdout"]["bytes"].to_bytes(8, "little")
        identity(820, 823, self.calls[43]["program"])
        identity(830, 833, self.calls[46]["program"])
        for name, pair in (("hia-native-scalar-proof", (893, 896)),
                           ("hia-native-call-proof", (902, 905)),
                           ("hia-nominal-constructor", (909, 912)),
                           ("hia-rank-public-proof.bin", (918, 921))):
            identity(*pair, self.construction["actual_products"][name])
        identity(937, 940, {"bytes": len(self.files[METADATA]), "sha256": sha256(self.files[METADATA]).hexdigest()})
        self.assertEqual(len(literals), 30)
        slices = {818: self.calls[43]["program"]["bytes"], 828: self.calls[46]["program"]["bytes"]}
        self.assertEqual({i for i, pair in enumerate(zip(old, new)) if pair[0] != pair[1]}, set(literals) | set(slices))
        for i, (before, after) in enumerate(zip(old, new, strict=True)):
            with self.subTest(node=i):
                self.assertEqual(before[:2], after[:2])
                if i in slices:
                    self.assertEqual(after, (15, before[1], (before[2][0], 0, slices[i]), b""))
                else:
                    self.assertEqual(before[2], after[2])
                if i in literals:
                    self.assertEqual((after[0], after[2], after[3]), (12, (), literals[i]))
                else:
                    self.assertEqual(before[3], after[3])

    def test_every_rank_consumer_node_keeps_the_actual_public_product_binding(self):
        old_published, old = graph_records(self.previous[CONSUMER])
        published, new = graph_records(self.files[CONSUMER])
        self.assertEqual((old_published, published, len(old), len(new)), (2, 2, 954, 954))
        size, digest = PRODUCTS["hia-rank-public-proof.bin"]
        literals = {939: size.to_bytes(8, "little"), 942: bytes.fromhex(digest)}
        for i, (before, after) in enumerate(zip(old, new, strict=True)):
            with self.subTest(node=i):
                self.assertEqual(before[:3], after[:3])
                self.assertEqual(after[3], literals.get(i, before[3]))
        self.assertEqual(new[937], (11, 576, (), b"hia-rank-public-proof.bin"))
        self.assertEqual(new[940], (8, 0, (577, 578), b""))
        self.assertEqual(new[943], (8, 0, (579, 580), b""))

    def test_q2_unsigned_selected_record_words_and_all_other_functions_are_preserved(self):
        variables = (b"v12", b"v26", b"v30", b"v34", b"v38")
        constants = re.compile(rb'(?m)^  (v[0-9]+):u64 = const\(\) \{"value":([0-9]+)\}\n')
        records = {PROOF_Q2: {b"f1": "hia-rank-public-proof.bin"},
                   CONSTRUCTOR_Q2: {b"f1": "hia-nominal-constructor", b"f2": "hia-native-scalar-proof"}}
        for path, selected in records.items():
            with self.subTest(catalog=path):
                before, after = functions(self.previous[path]), functions(self.files[path])
                self.assertEqual(set(before), set(after))
                for name in before.keys() - selected.keys():
                    self.assertEqual(before[name], after[name])
                mask = lambda raw: constants.sub(lambda m: b"<identity " + m[1] + b">\n" if m[1] in variables else m[0], raw)
                masked_old, masked_new = self.previous[path], self.files[path]
                for function, product in selected.items():
                    size, digest = PRODUCTS[product]
                    raw_digest = bytes.fromhex(digest)
                    expected = (size, *(int.from_bytes(raw_digest[i:i + 8], "little") for i in range(0, 32, 8)))
                    values = {m[1]: int(m[2]) for m in constants.finditer(after[function])}
                    self.assertEqual(tuple(values[name] for name in variables), expected)
                    self.assertTrue(all(0 <= value < 2**64 for value in expected))
                    if function == b"f1":
                        self.assertTrue(any(value >= 2**63 for value in expected[1:]))
                    self.assertTrue(any(value > 2**53 for value in expected[1:]))
                    self.assertEqual(mask(before[function]), mask(after[function]))
                    masked_old = masked_old.replace(before[function], mask(before[function]), 1)
                    masked_new = masked_new.replace(after[function], mask(after[function]), 1)
                    self.assertEqual(sum(a != b for a, b in zip(before[function].splitlines(), after[function].splitlines(), strict=True)), 5)
                self.assertEqual(masked_old, masked_new)
                self.assertEqual(self.profile["q2_changed_records"][path],
                                 {"record_ids": [int(name[1:]) for name in selected],
                                  "identity_constants": 5 * len(selected)})

    def test_previous_scalar_catalog_record_cannot_mix_with_current_constructor(self):
        current = functions(self.files[CONSTRUCTOR_Q2])
        previous = functions(self.previous[CONSTRUCTOR_Q2])
        stale = self.files[CONSTRUCTOR_Q2].replace(current[b"f2"], previous[b"f2"], 1)
        self.assertNotEqual(stale, self.files[CONSTRUCTOR_Q2])
        self.assertEqual(functions(stale)[b"f1"], current[b"f1"])
        mixed = dict(self.files, **{CONSTRUCTOR_Q2: stale})
        with self.assertRaises(ValueError):
            self.author.predecessors(mixed.__getitem__)

    def test_mixed_generations_and_a_self_consistent_forged_profile_are_rejected(self):
        for path in PATHS:
            with self.subTest(mixed=path):
                mixed = dict(self.files, **{path: self.previous[path]})
                with self.assertRaises(ValueError):
                    self.author.predecessors(mixed.__getitem__)
                previous = dict(self.previous, **{path: self.files[path]})
                with self.assertRaises(ValueError):
                    self.author.generate(previous, self.files.__getitem__)
        changed = bytearray(self.files[GRAPH])
        changed[24] ^= 1  # An operation outside the authorized literal/slice domain.
        forged = dict(self.files, **{GRAPH: bytes(changed)})
        profile = json.loads(self.files[PROFILE])
        profile["relations"][GRAPH]["after"]["sha256"] = sha256(changed).hexdigest()
        forged[PROFILE] = (json.dumps(profile, sort_keys=True, indent=2) + "\n").encode()
        with self.assertRaises(ValueError):
            self.author.predecessors(forged.__getitem__)

    def test_complete_evidence_and_later_reads_are_bound_to_identical_bytes(self):
        for filename in ("construction-readback.json", "native-calls.json", "consumer-readback.json"):
            path = EVIDENCE + filename
            with self.subTest(evidence=path):
                altered = dict(self.files, **{path: self.files[path] + b"\n"})
                with self.assertRaises(ValueError):
                    self.author.generate(dict(self.previous), altered.__getitem__)
        for path in (GRAPH, PROFILE, EVIDENCE + "native-calls.json"):
            with self.subTest(changed_on_reread=path):
                counts = Counter()

                def read(name):
                    counts[name] += 1
                    return self.files[name] + (b"\n" if name == path and counts[name] > 1 else b"")

                with self.assertRaises(ValueError):
                    self.author.predecessors(read)
                self.assertGreaterEqual(counts[path], 2)

    def test_source_selection_never_grants_native_or_runtime_qualification(self):
        metadata = json.loads(self.files[METADATA])
        flags = ("historical_qualification_transferred", "historical_twenty_semantic_groups_rerun",
                 "current_full_release_graph_executed", "whole_cold_qualified", "installed_release_qualified",
                 "worker_qualified", "whole_native_release_qualified", "whole_language_soundness_proved",
                 "core_to_machine_refinement_proved", "execution_authority", "production_activated")
        for document in (metadata, self.profile):
            self.assertTrue(all(document[name] is False for name in flags))
            self.assertEqual(document["native_source_authority_paths_added"], [])
        self.assertEqual(metadata["original_component_limit_seconds"], 180)
        self.assertEqual(metadata["original_per_call_limit_seconds"], 120)
        self.assertEqual(metadata["proof_facade_limit_bytes"], 16777216)
        self.assertEqual(metadata["current_products"], {name: {"bytes": n, "sha256": digest} for name, (n, digest) in PRODUCTS.items()})
        self.assertIs(self.profile["native_operations_removed"], False)
        self.assertIs(self.profile["native_comparisons_removed"], False)
        self.assertIs(self.profile["native_limits_changed"], False)


if __name__ == "__main__":
    unittest.main()
