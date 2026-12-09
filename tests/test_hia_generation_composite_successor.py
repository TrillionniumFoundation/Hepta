"""Exact generation component relations and refusal controls; no native claims."""
from copy import deepcopy
import gzip
from pathlib import Path
import unittest

from tools import hia_generation_composite_successor as current

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_bytes()


class GenerationCompositeSuccessor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = current.load_profile(ROOT, read=read)
        cls.previous = current.predecessors(read)
        cls.graphs = {stage: read(row["path"]) for stage, row in cls.profile["graphs"].items()}
        cls.evidence = current.parse(gzip.decompress(read(current.EVIDENCE)))

    def alter(self, stage, operation):
        raw = self.previous[self.profile["graphs"][stage]["path"]]
        published, nodes = current.parse_graph(raw)
        operation(nodes)
        return current.encode_graph(published, nodes)

    def refuse_structure(self, mutate, stage="generation_sidecar"):
        raw = self.alter(stage, mutate)
        with self.assertRaises(ValueError):
            current.rewrite(raw, stage, self.profile["graphs"][stage])

    def override(self, names):
        return lambda name: names[name] if name in names else read(name)

    def test_four_complete_predecessors_and_bidirectional_graphs(self):
        self.assertEqual(len(self.previous), 4)
        changed = 0
        for stage, record in self.profile["graphs"].items():
            with self.subTest(stage=stage):
                before, after = self.previous[record["path"]], self.graphs[stage]
                self.assertEqual(current.pin(before), record["previous"])
                self.assertEqual(current.pin(after), record["current"])
                self.assertEqual(current.bind_graph(before, stage, profile=self.profile), after)
                self.assertEqual(current.bind_graph(after, stage, profile=self.profile), after)
                self.assertEqual(current.predecessor(after, stage, profile=self.profile), before)
                self.assertEqual(current.retained_graph(before, stage, profile=self.profile), before)
                old_pub, old = current.parse_graph(before)
                new_pub, new = current.parse_graph(after)
                self.assertEqual(old_pub, new_pub)
                self.assertEqual(len(old), len(new))
                for index, (one, two) in enumerate(zip(old, new, strict=True)):
                    self.assertEqual(one[:3], two[:3])
                    if one != two:
                        changed += 1
                        self.assertEqual(one[0], 12)
                        self.assertEqual(len(one[3]), len(two[3]))
                        self.assertIn(index, {edit["node"] for edit in record["edits"]})
        self.assertEqual(changed, 19)

    def test_all_current_comparisons_and_original_budget_retained(self):
        self.assertEqual(len(self.evidence["native_calls"]), 318)
        self.assertEqual((self.evidence["budget_seconds"], self.evidence["per_native_call_seconds"]), (1830, 120))
        self.assertEqual(sum(len(row["comparisons"]) for row in self.evidence["replay"].values()), 1449)
        self.assertEqual(sum(row["original_publications"] for row in self.evidence["replay"].values()), 4)
        current._check_evidence(self.evidence, self.profile)
        self.assertTrue(all(self.profile[key] is False for key in current.FALSE_CLAIMS))

    def test_only_catalog_id_two_and_five_change(self):
        old, new = current._catalog_endpoints(self.profile)
        before, after = current.parse(old[current.CATALOG]), current.parse(new[current.CATALOG])
        changed = []
        for previous, selected in zip(before["components"], after["components"], strict=True):
            difference = {key for key in previous if previous[key] != selected[key]}
            if difference:
                self.assertEqual(difference, {"bytes", "sha256"})
                changed.append(selected["id"])
        self.assertEqual(changed, [2, 5])
        self.assertEqual(old[current.CATALOG_SOURCE], self.previous[current.CATALOG_SOURCE])
        self.assertEqual(new[current.CATALOG_SOURCE], read(current.CATALOG_SOURCE))

    def test_complete_retained_control_inputs_are_supported(self):
        restored_read = self.override(self.previous)
        self.assertEqual(current.load_profile(ROOT, read=restored_read), self.profile)
        self.assertEqual(current.predecessors(restored_read), self.previous)

    def test_only_exact_older_strict_root_is_passthrough(self):
        from tools import hia_ndu_binding_release_successor as strict
        record = self.profile["graphs"]["generation_root"]
        retained = self.previous[record["path"]]
        before_strict, _ = strict.rewrite(retained, "generation_root", strict.CURRENT, strict.PREVIOUS)
        self.assertEqual(current.pin(before_strict), self.profile["strict_root_passthrough"])
        self.assertEqual(current.retained_graph(before_strict, "generation_root", profile=self.profile), before_strict)
        with self.assertRaises(ValueError):
            current.bind_graph(before_strict, "generation_root", profile=self.profile)
        with self.assertRaises(ValueError):
            current.retained_graph(before_strict[:-1] + bytes([before_strict[-1] ^ 1]),
                                   "generation_root", profile=self.profile)

    def test_other_twelve_stages_are_unchanged(self):
        from tools.hia_borrowed_u64_release_binding import STAGES
        self.assertEqual(len(set(STAGES) - set(current.STAGES)), 12)
        for stage in set(STAGES) - set(current.STAGES):
            raw = read("examples/hia_bootstrap/release_stage_" + stage + ".hiastd")
            self.assertIs(current.retained_graph(raw, stage, profile=self.profile), raw)
            self.assertIs(current.bind_graph(raw, stage, profile=self.profile), raw)

    def test_unregistered_graph_or_truncation_refused(self):
        for stage, raw in self.graphs.items():
            for corrupt in (raw[:-1], raw + b"\0", b"HIASTD01", bytes([raw[0] ^ 1]) + raw[1:]):
                with self.subTest(stage=stage, extent=len(corrupt)), self.assertRaises(ValueError):
                    current.retained_graph(corrupt, stage, profile=self.profile)

    def test_changed_subject_producer_refused(self):
        def mutate(nodes):
            index = self.profile["graphs"]["generation_sidecar"]["subjects"]["code_packet"]["producer"]["node"]
            op, handle, args, payload = nodes[index]
            nodes[index] = op, handle, tuple(reversed(args)), payload
        self.refuse_structure(mutate)

    def test_missing_or_role_confused_digest_view_refused(self):
        for operation, subject in ((17, 687), (13, 692)):
            def mutate(nodes):
                op, handle, args, payload = nodes[1021]
                nodes[1021] = operation, handle, (subject,), payload
            with self.subTest(operation=operation, subject=subject):
                self.refuse_structure(mutate)

    def test_removed_comparison_refused(self):
        def mutate(nodes):
            nodes[1023] = 12, 0, (), b""
        self.refuse_structure(mutate)

    def test_changed_original_comparison_operands_refused(self):
        def mutate(nodes):
            op, handle, args, payload = nodes[1023]
            nodes[1023] = op, handle, (args[0], 694), payload
        self.refuse_structure(mutate)

    def test_expected_digest_cannot_become_native_construction_data(self):
        def mutate(nodes):
            op, handle, args, payload = nodes[1216]
            nodes[1216] = op, handle, (*args, 689), payload
        self.refuse_structure(mutate)

    def test_only_two_original_actual_length_data_uses_survive(self):
        for stage, view, index in (("generation_sidecar", 695, 1216), ("generation_root", 394, 1823)):
            def mutate(nodes):
                op, handle, args, payload = nodes[index]
                nodes[index] = op, handle, (*args, view), payload
            with self.subTest(stage=stage):
                self.refuse_structure(mutate, stage)

    def test_changed_complete_identity_literal_refused(self):
        def mutate(nodes):
            op, handle, args, payload = nodes[1022]
            nodes[1022] = op, handle, args, bytes([payload[0] ^ 1]) + payload[1:]
        self.refuse_structure(mutate)

    def test_publication_name_or_target_refused(self):
        for change_name in (True, False):
            def mutate(nodes):
                index = next(i for i, row in enumerate(nodes) if row[0] == 7)
                op, handle, args, payload = nodes[index]
                nodes[index] = op, handle, args if change_name else (836, args[1]), payload + b"x" if change_name else payload
            with self.subTest(change_name=change_name):
                self.refuse_structure(mutate)

    def test_unrelated_literal_change_cannot_be_admitted(self):
        record = self.profile["graphs"]["generation_sidecar"]
        selected = {row["literal"]["node"] for row in record["bindings"]}
        def mutate(nodes):
            index = next(i for i, row in enumerate(nodes) if row[0] == 12 and i not in selected and row[3])
            op, handle, args, payload = nodes[index]
            nodes[index] = op, handle, args, bytes([payload[0] ^ 1]) + payload[1:]
        raw = self.alter("generation_sidecar", mutate)
        with self.assertRaises(ValueError):
            current.bind_graph(raw, "generation_sidecar", profile=self.profile)

    def test_unknown_operation_and_duplicate_handle_refused(self):
        def operation(nodes):
            op, handle, args, payload = nodes[0]
            nodes[0] = 19, handle, args, payload
        def duplicate(nodes):
            op, handle, args, payload = nodes[1]
            nodes[1] = op, nodes[0][1], args, payload
        self.refuse_structure(operation)
        self.refuse_structure(duplicate)

    def test_catalog_refuses_role_export_directory_order_and_extra_identity(self):
        baseline = self.profile["catalog"]["previous_document"]
        source = self.profile["catalog"]["current_document"]
        changes = (
            lambda rows: rows[0].update(bytes=rows[0]["bytes"] + 1),
            lambda rows: rows[1].update(source_directory="source"),
            lambda rows: rows[1].update(artifact="wrong.so"),
            lambda rows: rows[4]["exports"].append("new_export"),
            lambda rows: rows.reverse(),
            lambda rows: rows.append(deepcopy(rows[0])),
            lambda rows: rows[1].update(extra=True),
        )
        for index, change in enumerate(changes):
            value = deepcopy(source)
            change(value["components"])
            with self.subTest(change=index), self.assertRaises(ValueError):
                current._render_catalog(value, baseline)

    def test_catalog_requires_exact_types_and_full_digests(self):
        baseline = self.profile["catalog"]["previous_document"]
        for field, value in (("bytes", True), ("bytes", 63), ("bytes", 1.0), ("bytes", 67108865),
                             ("id", True), ("sha256", "0" * 63), ("sha256", "A" * 64), ("sha256", 0)):
            document = deepcopy(self.profile["catalog"]["current_document"])
            document["components"][1][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                current._render_catalog(document, baseline)

    def test_catalog_document_source_must_be_same_endpoint(self):
        for old_name in (current.CATALOG, current.CATALOG_SOURCE):
            with self.subTest(old_name=old_name), self.assertRaises(ValueError):
                current.load_profile(ROOT, read=self.override({old_name: self.previous[old_name]}))

    def test_changed_profile_or_executing_author_refused(self):
        for name in (current.PROFILE, current.SELF):
            with self.subTest(name=name), self.assertRaises(ValueError):
                current.load_profile(ROOT, read=self.override({name: read(name) + b"\n"}))
        profile = deepcopy(self.profile)
        profile["graphs"]["generation_sidecar"]["edits"].pop()
        with self.assertRaises(ValueError):
            current.bind_graph(self.graphs["generation_sidecar"], "generation_sidecar", profile=profile)

    def test_complete_native_input_and_retained_author_pins_required(self):
        for name in ("examples/hia_bootstrap/selfhost.hepta", "tools/generate_hia_generation_identity_catalog.py"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                current.load_profile(ROOT, read=self.override({name: read(name) + b"\n"}))

    def test_native_evidence_and_probe_require_full_original_bytes(self):
        for name in (current.EVIDENCE, current.OBSERVER, current.PROBE, current.PROBE_OBSERVER):
            with self.subTest(name=name), self.assertRaises(ValueError):
                current.load_profile(ROOT, read=self.override({name: read(name)[:-1]}))

    def test_original_comparisons_calls_and_budgets_cannot_be_deleted(self):
        mutations = (
            lambda e: e["replay"]["generation_root"]["comparisons"].pop(),
            lambda e: e["replay"]["generation_sidecar"]["comparisons"][0].update(matched=False),
            lambda e: e["native_calls"].pop(),
            lambda e: e["native_calls"][0].update(returncode=False),
            lambda e: e["native_calls"][0].update(sealed_memfd=False),
            lambda e: e["native_calls"][0].update(elapsed_seconds=120.001),
            lambda e: e.update(budget_seconds=1831),
            lambda e: e.update(per_native_call_seconds=121),
        )
        for index, mutate in enumerate(mutations):
            evidence = deepcopy(self.evidence)
            mutate(evidence)
            with self.subTest(mutation=index), self.assertRaises(ValueError):
                current._check_evidence(evidence, self.profile)

    def test_component_evidence_cannot_claim_whole_or_installed_qualification(self):
        for field in ("whole_cold_qualified", "whole_release_qualified", "same_installation_qualified"):
            evidence = deepcopy(self.evidence)
            evidence[field] = True
            with self.subTest(field=field), self.assertRaises(ValueError):
                current._check_evidence(evidence, self.profile)
        profile = deepcopy(self.profile)
        profile["native_recipe_qualification_claimed"] = True
        with self.assertRaises(ValueError):
            current._checked_profile(profile)

    def test_terminal_full_input_drift_refused(self):
        name = "examples/hia_bootstrap/selfhost.hepta"
        seen = 0
        def changing(relative):
            nonlocal seen
            raw = read(relative)
            if relative == name:
                seen += 1
                if seen > 1:
                    return raw[:-1]
            return raw
        with self.assertRaisesRegex(ValueError, "changed before termination"):
            current.load_profile(ROOT, read=changing)
        self.assertEqual(seen, 2)

    def test_duplicate_nonfinite_or_noncanonical_json_refused(self):
        for raw in (b'{"a": 1, "a": 2}\n', b'{"a": NaN}\n', b'{"a":1}\n'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                current.parse(raw)


if __name__ == "__main__":
    unittest.main()
