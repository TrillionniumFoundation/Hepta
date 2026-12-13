"""Source and refusal controls for the explicit current constructor caller."""
from __future__ import annotations
from copy import deepcopy
import gzip
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

from tools import hia_current_constructor_release_binding as current
from tools import hia_current_prepare_c6_source_generation as generation
from tools import hia_current_constructor_component_replay as replay
from tools import hia_native_final_proof_consumer_prepare as outer
from tools import hia_current_publication_root_physical_evidence as historical


class CurrentConstructorPreparationSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = replay.RootInputs()
        cls.history = json.loads(gzip.decompress((current.ROOT / generation.HISTORY).read_bytes()))



    def test_source_author_module_passes_original_loaded_code_guard(self):
        read = lambda name: (current.ROOT / name).read_bytes()
        self.assertEqual(outer._checked_ndu_module(generation, read),
                         generation.EXECUTED_SOURCE)
        self.assertIs(type(vars(generation._SourceAuthorMemo)["_identity"]), staticmethod)
        memo = generation._SourceAuthorMemo()
        self.assertFalse(memo.is_closed())
        memo.close()
        self.assertTrue(memo.is_closed())

    def test_source_author_capture_checks_complete_entry_body_and_attribute_domain(self):
        read = lambda name: (current.ROOT / name).read_bytes()
        capture = outer.Capture
        invoked = []
        original = capture.read
        def replacement(self, name):
            invoked.append(name)
            return original(self, name)
        with patch.object(capture, "read", replacement):
            with self.assertRaisesRegex(ValueError, "Capture method differs: read"):
                generation._SourceAuthorScope(read)
        self.assertEqual(invoked, [])
        with patch.object(capture, "audit_marker", "new class attribute", create=True):
            with self.assertRaisesRegex(ValueError, "Capture attribute domain differs"):
                generation._SourceAuthorScope(read)
        generation._SourceAuthorScope(read).verify()

    def test_source_author_scope_rejects_warm_capture_methods_before_io(self):
        admission = generation.products.admission
        read = lambda name: (current.ROOT / name).read_bytes()
        scope = generation._SourceAuthorScope(read)
        actual = read(admission.ADAPTER)
        base = admission.predecessor(admission.ADAPTER, actual)
        self.assertEqual(scope.products.admission.adapter_transform(base), actual)
        capture = outer.Capture
        for method in ("read", "verify"):
            with self.subTest(method=method):
                invoked = []
                original = vars(capture)[method]
                def replacement(self, *args):
                    invoked.append(method)
                    return original(self, *args)
                with patch.object(capture, method, replacement):
                    with self.assertRaisesRegex(ValueError, "source author data/defaults/closure changed"):
                        scope.products.admission.adapter_transform(base)
                self.assertEqual(invoked, [])
                scope.verify()

    def test_source_author_memo_rejects_warm_capture_before_construction_or_io(self):
        import sys
        admission = generation.products.admission
        read = lambda name: (current.ROOT / name).read_bytes()
        memo = generation._SourceAuthorMemo()
        try:
            scope = generation._SourceAuthorScope(read, memo=memo)
            actual = read(admission.ADAPTER)
            base = admission.predecessor(admission.ADAPTER, actual)
            self.assertEqual(scope.products.admission.adapter_transform(base), actual)
            capture = outer.Capture
            for method in ("__init__", "read", "verify"):
                with self.subTest(method=method):
                    invoked, constructed = [], []
                    original = vars(capture)[method]
                    constructor_code = capture.__init__.__code__
                    prior = sys.getprofile()
                    def replacement(self, *args):
                        invoked.append(method)
                        return original(self, *args)
                    def observe(frame, event, arg):
                        if event == "call" and frame.f_code is constructor_code:
                            constructed.append(frame.f_code)
                        if prior is not None:
                            prior(frame, event, arg)
                    try:
                        sys.setprofile(observe)
                        with patch.object(capture, method, replacement):
                            with self.assertRaisesRegex(ValueError, "source author memo complete author data/defaults/closure changed"):
                                memo.verify()
                    finally:
                        sys.setprofile(prior)
                    self.assertEqual(invoked, [])
                    self.assertEqual(constructed, [])
                    memo.verify()
        finally:
            memo.close()
        self.assertTrue(memo.is_closed())

    def test_shared_author_memo_reuses_two_strings_with_fresh_each_call_admission(self):
        import sys
        admission = generation.products.admission
        actual = {name: (current.ROOT / name).read_bytes()
                  for name in (admission.ADAPTER, admission.PACKER)}
        bases = {name: admission.predecessor(name, raw) for name, raw in actual.items()}
        reads = [[], []]
        def first_read(name):
            reads[0].append(name)
            return (current.ROOT / name).read_bytes()
        def second_read(name):
            reads[1].append(name)
            return (current.ROOT / name).read_bytes()
        memo = generation._SourceAuthorMemo()
        counts = {"wrapper": 0, "wrap": 0, "check": 0}
        codes = {admission.wrappers.__code__: "wrapper", admission.wrap.__code__: "wrap",
                 admission.check_program.__code__: "check"}
        prior = sys.getprofile()
        def observe(frame, event, arg):
            if event == "call" and frame.f_code in codes:
                counts[codes[frame.f_code]] += 1
            if prior is not None:
                prior(frame, event, arg)
        scopes = []
        try:
            sys.setprofile(observe)
            for read in (first_read, second_read):
                scope = generation._SourceAuthorScope(read, memo=memo)
                scopes.append(scope)
                for name in actual:
                    self.assertEqual(scope.products.admission.TRANSFORMS[name](bases[name]),
                                     actual[name])
            self.assertEqual(counts, {"wrapper": 2, "wrap": 4, "check": 4})
            self.assertEqual(scopes[0].counts(), {"generated": 2, "reused": 0, "uncached": 0})
            self.assertEqual(scopes[1].counts(), {"generated": 0, "reused": 2, "uncached": 0})
            self.assertIsNot(scopes[0].physical, scopes[1].physical)
            self.assertIsNot(scopes[0].read, scopes[1].read)
            self.assertTrue(reads[0] and reads[1])
        finally:
            sys.setprofile(prior)
            memo.close()
        self.assertTrue(memo.is_closed())
        # A separate caller must actually generate both strings again.
        next_memo = generation._SourceAuthorMemo()
        try:
            fresh = generation._SourceAuthorScope(first_read, memo=next_memo)
            for name in actual:
                self.assertEqual(fresh.products.admission.TRANSFORMS[name](bases[name]),
                                 actual[name])
            self.assertEqual(fresh.counts(), {"generated": 2, "reused": 0, "uncached": 0})
        finally:
            next_memo.close()

    def test_shared_author_memo_checks_each_callback_and_closes_after_failure(self):
        admission = generation.products.admission
        actual = (current.ROOT / admission.ADAPTER).read_bytes()
        base = admission.predecessor(admission.ADAPTER, actual)
        changed = {}
        def first_read(name):
            return (current.ROOT / name).read_bytes()
        def second_read(name):
            return changed.get(name, (current.ROOT / name).read_bytes())
        memo = generation._SourceAuthorMemo()
        try:
            first = generation._SourceAuthorScope(first_read, memo=memo)
            self.assertEqual(first.products.admission.adapter_transform(base), actual)
            second = generation._SourceAuthorScope(second_read, memo=memo)
            self.assertEqual(second.products.admission.adapter_transform(base), actual)
            self.assertEqual(second.counts()["reused"], 1)
            name = "tools/generate_hia_core_register_bindings.py"
            raw = second_read(name)
            changed[name] = raw[:-1] + bytes((raw[-1] ^ 1,))
            with self.assertRaisesRegex(ValueError, "source author bytes changed"):
                second.products.admission.adapter_transform(base)
            changed.clear()
            second.verify()
        finally:
            memo.close()
        self.assertTrue(memo.is_closed())
        with self.assertRaisesRegex(ValueError, "source author memo is closed"):
            second.products.admission.adapter_transform(base)
        with self.assertRaisesRegex(ValueError, "source author memo is closed"):
            generation._SourceAuthorScope(first_read, memo=memo)

    def test_shared_author_memo_rejects_a_different_capture_owner(self):
        admission = generation.products.admission
        read = lambda name: (current.ROOT / name).read_bytes()
        memo = generation._SourceAuthorMemo()
        try:
            first = generation._SourceAuthorScope(read, memo=memo)
            actual = read(admission.ADAPTER)
            base = admission.predecessor(admission.ADAPTER, actual)
            self.assertEqual(first.products.admission.adapter_transform(base), actual)
            class DifferentCapture(outer.Capture):
                pass
            with patch.object(outer, "Capture", DifferentCapture):
                with self.assertRaisesRegex(ValueError, "complete source author Capture owner differs"):
                    generation._SourceAuthorScope(read, memo=memo)
            first.verify()
        finally:
            memo.close()

    def test_shared_author_memo_rejects_changed_loaded_author_between_scopes(self):
        import sys
        from types import FunctionType
        admission = generation.products.admission
        author = sys.modules[admission.wrappers.__module__]
        read = lambda name: (current.ROOT / name).read_bytes()
        memo = generation._SourceAuthorMemo()
        try:
            first = generation._SourceAuthorScope(read, memo=memo)
            actual = read(admission.ADAPTER)
            base = admission.predecessor(admission.ADAPTER, actual)
            self.assertEqual(first.products.admission.adapter_transform(base), actual)
            with patch.object(author.RequestBuilder, "__doc__", "another author domain"):
                with self.assertRaisesRegex(ValueError, "another complete capture/author domain"):
                    generation._SourceAuthorScope(read, memo=memo)
            original = admission.wrappers
            duplicate = FunctionType(original.__code__, original.__globals__, original.__name__,
                                     original.__defaults__, original.__closure__)
            duplicate.__kwdefaults__ = original.__kwdefaults__
            with patch.object(author, "wrappers", duplicate), patch.object(admission, "wrappers", duplicate):
                with self.assertRaisesRegex(ValueError, "another complete capture/author domain"):
                    generation._SourceAuthorScope(read, memo=memo)
            first.verify()
        finally:
            memo.close()

    def test_shared_author_memo_failure_exit_retires_private_views(self):
        admission = generation.products.admission
        read = lambda name: (current.ROOT / name).read_bytes()
        memo = generation._SourceAuthorMemo()
        with self.assertRaisesRegex(RuntimeError, "owner rejected"):
            try:
                scope = generation._SourceAuthorScope(read, memo=memo)
                actual = read(admission.ADAPTER)
                base = admission.predecessor(admission.ADAPTER, actual)
                self.assertEqual(scope.products.admission.adapter_transform(base), actual)
                raise RuntimeError("owner rejected")
            finally:
                memo.close()
        self.assertTrue(memo.is_closed())
        with self.assertRaisesRegex(ValueError, "source author memo is closed"):
            scope.products.admission.adapter_transform(base)

    def test_current_initializer_closes_its_local_memo_on_original_refusal(self):
        import sys
        from tools import hia_current_prepare_c6_source_generation_binding as selected
        created = []
        prior = sys.getprofile()
        def observe(frame, event, arg):
            if event == "return" and frame.f_code is generation._SourceAuthorMemo.__init__.__code__:
                created.append(frame.f_locals["self"])
            if prior is not None:
                prior(frame, event, arg)
        sys.setprofile(observe)
        try:
            with self.assertRaisesRegex(ValueError, "callback differs from actual complete bytes"):
                selected.CurrentPrepareSourceGenerationInputs(
                    current.ROOT, lambda name: b"not the actual source")
        finally:
            sys.setprofile(prior)
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].is_closed())
        with self.assertRaisesRegex(ValueError, "source author memo is closed"):
            created[0].verify()

    def test_scoped_author_reuses_text_with_fresh_complete_admission(self):
        import sys
        admission = generation.products.admission
        scope = generation._SourceAuthorScope(lambda name: (current.ROOT / name).read_bytes())
        actual = (current.ROOT / admission.ADAPTER).read_bytes()
        base = admission.predecessor(admission.ADAPTER, actual)
        calls = []
        prior = sys.getprofile()
        def observe(frame, event, arg):
            if event == "call" and frame.f_code is admission.check_program.__code__:
                calls.append(frame.f_code)
            if prior is not None:
                prior(frame, event, arg)
        sys.setprofile(observe)
        try:
            for _ in range(2):
                self.assertEqual(scope.products.admission.adapter_transform(base), actual)
        finally:
            sys.setprofile(prior)
        self.assertEqual(len(calls), 2)
        self.assertEqual(scope.counts(), {"generated": 1, "reused": 1, "uncached": 0})
        self.assertIs(generation.products.admission, admission)
        self.assertIs(admission.wrappers.__globals__,
                      vars(sys.modules[admission.wrappers.__module__]))

    def test_scoped_author_keys_complete_strings_and_bounds_storage(self):
        admission = generation.products.admission
        scope = generation._SourceAuthorScope(lambda name: (current.ROOT / name).read_bytes())
        actual = (current.ROOT / admission.ADAPTER).read_bytes()
        base = admission.predecessor(admission.ADAPTER, actual)
        header, text = base.decode("ascii").split("\n", 1)
        text = header + "\n" + text.replace("fn f0(", "fn f0_before_compiler_admission(", 1)
        source = admission.policy()
        wrapped = scope.products.admission.wrap.__globals__["wrappers"]
        first = wrapped(text, source, "prepare_compiler_admission")
        self.assertEqual(first, wrapped(text, source, "prepare_compiler_admission"))
        self.assertEqual(first, wrapped(text, source, "different_module_argument"))
        changed = source.replace("return 4294967293", "return 4294967294", 1)
        self.assertNotEqual(changed, source)
        result = wrapped(text, changed, "prepare_compiler_admission")
        self.assertNotEqual(result, first)
        self.assertEqual(result, admission.wrappers(text, changed, "prepare_compiler_admission"))
        self.assertEqual(result, wrapped(text, changed, "prepare_compiler_admission"))
        self.assertEqual(scope.counts(), {"generated": 4, "reused": 1, "uncached": 2})

    def test_scoped_author_rechecks_callback_after_warm_reuse(self):
        admission = generation.products.admission
        changed = {}
        def read(name):
            return changed.get(name, (current.ROOT / name).read_bytes())
        scope = generation._SourceAuthorScope(read)
        actual = (current.ROOT / admission.ADAPTER).read_bytes()
        base = admission.predecessor(admission.ADAPTER, actual)
        self.assertEqual(scope.products.admission.adapter_transform(base), actual)
        name = "tools/generate_hia_core_register_bindings.py"
        raw = read(name)
        changed[name] = raw[:-1] + bytes((raw[-1] ^ 1,))
        with self.assertRaisesRegex(ValueError, "source author bytes changed"):
            scope.products.admission.adapter_transform(base)
        changed.clear()
        scope.verify()

    def test_scoped_author_rejects_in_place_loaded_constant_change(self):
        admission = generation.products.admission
        scope = generation._SourceAuthorScope(lambda name: (current.ROOT / name).read_bytes())
        actual = (current.ROOT / admission.ADAPTER).read_bytes()
        base = admission.predecessor(admission.ADAPTER, actual)
        self.assertEqual(scope.products.admission.adapter_transform(base), actual)
        with patch.dict(admission.BASE_SHA, {admission.ADAPTER: "0" * 64}):
            with self.assertRaisesRegex(ValueError, "source author data/defaults/closure changed"):
                scope.verify()
        scope.verify()

    def test_scoped_author_rejects_loaded_function_and_class_changes(self):
        import sys
        admission = generation.products.admission
        scope = generation._SourceAuthorScope(lambda name: (current.ROOT / name).read_bytes())
        author = sys.modules[admission.wrappers.__module__]
        original = author.wrappers.__defaults__
        try:
            author.wrappers.__defaults__ = ("changed",)
            with self.assertRaises(ValueError):
                scope.verify()
        finally:
            author.wrappers.__defaults__ = original
        with patch.object(author.RequestBuilder, "expr", lambda self, node: None):
            with self.assertRaisesRegex(ValueError, "source author data/defaults/closure changed"):
                scope.verify()
        scope.verify()


    def test_scoped_author_rejects_complete_class_attribute_domain_changes(self):
        import sys
        admission = generation.products.admission
        author = sys.modules[admission.wrappers.__module__]
        scope = generation._SourceAuthorScope(lambda name: (current.ROOT / name).read_bytes())
        actual = (current.ROOT / admission.ADAPTER).read_bytes()
        base = admission.predecessor(admission.ADAPTER, actual)
        self.assertEqual(scope.products.admission.adapter_transform(base), actual)
        cls = author.RequestBuilder
        for name, value in (("__doc__", "changed scalar documentation"),
                            ("_source_scope_probe", frozenset({"new", "semantic"})),
                            ("expr", property(lambda self: 1))):
            with self.subTest(attribute=name):
                with patch.object(cls, name, value, create=True):
                    with self.assertRaisesRegex(ValueError, "source author data/defaults/closure changed"):
                        scope.verify()
                scope.verify()
        # Deleting a real method changes the ordered class namespace. Exercise
        # that refusal in a fresh process so no retained class is partly restored.
        import subprocess
        original_members = tuple(vars(cls).items())
        program = "\n".join((
            "import sys",
            "from pathlib import Path",
            "root=Path(" + repr(str(current.ROOT)) + ")",
            "sys.path.insert(0,str(root))",
            "from tools import hia_current_prepare_c6_source_generation as generation",
            "admission=generation.products.admission",
            "author=sys.modules[admission.wrappers.__module__]",
            "scope=generation._SourceAuthorScope(lambda name:(root/name).read_bytes())",
            "actual=(root/admission.ADAPTER).read_bytes()",
            "base=admission.predecessor(admission.ADAPTER,actual)",
            "assert scope.products.admission.adapter_transform(base)==actual",
            "delattr(author.RequestBuilder,'expr')",
            "try:",
            " scope.verify()",
            "except ValueError as error:",
            " assert 'source author data/defaults/closure changed' in str(error)",
            "else:",
            " raise AssertionError('removed class method was accepted')",
        ))
        child = subprocess.run([sys.executable, "-I", "-B", "-c", program],
            cwd=current.ROOT, capture_output=True, timeout=30)
        self.assertEqual(child.returncode, 0, child.stderr.decode(errors="replace"))
        self.assertEqual(tuple(vars(cls).items()), original_members)
        scope.verify()

    def test_scoped_author_property_code_and_scalar_values_are_bound(self):
        class Subject:
            scalar = 1
            allowed = frozenset({"read"})
            @property
            def selected(self):
                return self.scalar
        held = []
        original = generation._author_value(Subject, set(), held)
        for name, value in (("scalar", 2), ("allowed", frozenset({"write"}))):
            with patch.object(Subject, name, value):
                self.assertNotEqual(generation._author_value(Subject, set(), []), original)
        getter = Subject.selected.fget
        code = getter.__code__
        try:
            getter.__code__ = (lambda self: 2).__code__
            self.assertNotEqual(generation._author_value(Subject, set(), []), original)
        finally:
            getter.__code__ = code
        self.assertEqual(generation._author_value(Subject, set(), []), original)

    def test_scoped_native_relations_equal_complete_original_generation(self):
        read = lambda name: (current.ROOT / name).read_bytes()
        before = generation.retained.source_predecessors(read)
        after = generation.source_predecessors(read)
        self.assertEqual(before, after)
        self.assertEqual(set(after[0]), set(generation.NATIVE_PATHS))
        for name, earlier in after[0].items():
            self.assertNotEqual(earlier, read(name))

    def test_complete_eleven_source_and_root_inverse(self):
        selected = self.inputs.constructor_inputs
        relation = self.inputs.root_relation
        self.assertEqual(len(selected.previous), 11)
        self.assertEqual(len(relation.current), 4)
        self.assertEqual(len(relation.edits), 17)
        original = relation.retained_current[relation.GRAPH]
        actual = relation.current[relation.GRAPH]
        self.assertEqual(relation.forward(original), actual)
        self.assertEqual(relation.predecessor(actual), original)
        self.assertFalse(relation.record()["native_execution_claimed"])
        registration = selected.registration
        self.assertEqual(set(registration.current), set(current.REGISTRATION_RELATIONS))
        for name, actual in registration.current.items():
            with self.subTest(registration=name):
                earlier = current.registration_project(name, actual, inverse=True)
                self.assertEqual(current.registration_project(name, earlier, inverse=False), actual)
                self.assertEqual(registration.comparison_read(name), earlier)
                self.assertEqual(selected.read(name), actual)
                changed = actual[:-1] + bytes((actual[-1] ^ 1,))
                with self.assertRaises(ValueError):
                    current.registration_project(name, changed, inverse=True)
        self.assertFalse(registration.record()["comparison_is_current_physical_source"])

    def test_current_root_reader_owns_actual_buffers(self):
        namespace = current._root_input_namespace()
        selected = namespace["CurrentPublicationRootInputs"]()
        self.assertEqual(selected.current, self.inputs.root_relation.current)
        self.assertEqual(selected.forward_graph(selected.previous[current.ConstructorRootRelation.GRAPH]),
                         selected.current[current.ConstructorRootRelation.GRAPH])
        for name in (current.constructors.depots.PROOF, current.constructors.depots.CONSTRUCTOR):
            self.assertEqual(selected.read(name), (current.ROOT / name).read_bytes())
            self.assertEqual(selected.historical_read(name), self.inputs.constructor_inputs.previous[name])
        selected.verify()

    def test_policy_factory_classes_share_the_exact_selected_root_owner(self):
        namespace = current._policy_namespace()
        root_type = namespace["root_binding"].CurrentPublicationRootInputs
        for name in ("CurrentPublicationPolicyInputs", "CurrentPublicationPolicyReader"):
            actual = namespace[name]
            original = getattr(current.policy_binding, name)
            self.assertIsNot(actual, original)
            for member, function in vars(original).items():
                if isinstance(function, current.FunctionType):
                    selected = vars(actual)[member]
                    self.assertIs(selected.__globals__, namespace)
                    self.assertEqual(outer.LOADED._code_shape(selected.__code__),
                                     outer.LOADED._code_shape(function.__code__))
        owner = root_type()
        selected = namespace["CurrentPublicationPolicyInputs"](
            current.ROOT, owner.take, custody=owner)
        self.assertIs(selected.custody, owner)
        self.assertIs(selected.physical, owner.physical)
        self.assertIs(selected.take, owner.take)
        selected.verify()
        with self.assertRaisesRegex(ValueError, "same complete physical source owner"):
            namespace["CurrentPublicationPolicyInputs"](current.ROOT, custody=object())
        with self.assertRaisesRegex(ValueError, "same complete physical source owner"):
            namespace["CurrentPublicationPolicyInputs"](
                current.ROOT, lambda name: owner.take(name), custody=owner)

    def test_complete_c6_frozen_comparison_keeps_all_domains(self):
        value = self.inputs.source_generation["source_generation"]
        self.assertEqual({key: len(rows) for key, rows in value["actual_current_inputs"].items()},
            {"production_files": 18, "native_qualification_inputs": 57, "source_control_files": 4})
        self.assertEqual(set(value["complete_history_relations"]), set(generation.PATHS))
        self.assertTrue(value["native_contract"]["normal_source_domain_check_passed"])
        self.assertEqual(value["native_contract"]["source_files"], 1884)
        self.assertEqual(value["native_contract"]["authority_paths"], 1885)
        self.assertTrue(set(generation.NATIVE_CHECK_SOURCES).issubset(self.inputs.captures))
        self.assertIn(generation.HISTORY_AUTHOR, self.inputs.captures)
        self.assertEqual(value["frozen_reader_serialization"]["original_complete_ast_sha256"],
                         "4198cbd093d57484ff2fc1f5d48cae5a84faf78fe482c903c72f384be0399f5b")
        self.assertFalse(value["frozen_reader_serialization"]["old_reader_and_checker_files_changed"])
        checker = generation.retained.support.SELF
        def changed_checker(name):
            raw = (current.ROOT / name).read_bytes()
            return raw[:-1] + bytes((raw[-1] ^ 1,)) if name == checker else raw
        with self.assertRaises(ValueError):
            generation.checked_frozen_reader(changed_checker)
        self.assertFalse(value["retained_complete_frozen_comparison"]["actual_current_capture"])
        self.assertFalse(value["nominal_source_controls_reexecuted"])
        self.assertFalse(value["physical_capture_rewritten"])

    def test_every_history_endpoint_and_complete_edit_is_checked(self):
        for name in generation.PATHS:
            with self.subTest(path=name):
                raw = (current.ROOT / name).read_bytes()
                row = self.history["relations"][name]
                before = generation.project(name, raw, row, inverse=True)
                self.assertEqual(generation.project(name, before, row, inverse=False), raw)
                changed = raw[:-1] + bytes((raw[-1] ^ 1,))
                with self.assertRaises(ValueError):
                    generation.project(name, changed, row, inverse=True)
                wrong = deepcopy(row)
                wrong["splices"] = wrong["splices"][1:]
                with self.assertRaises(ValueError):
                    generation.project(name, raw, wrong, inverse=True)

    def test_original_physical_capture_guard_still_refuses_current_source(self):
        before = (current.ROOT / historical.SELF).read_bytes()
        with self.assertRaises(ValueError):
            historical.checked_record()
        self.assertEqual((current.ROOT / historical.SELF).read_bytes(), before)

    def test_physical_root_callback_cannot_return_retained_bytes(self):
        name = current.ConstructorRootRelation.GRAPH
        old = self.inputs.root_relation.retained_current[name]
        def read(path):
            return old if path == name else (current.ROOT / path).read_bytes()
        selected = current.ConstructorInputs(read=read)
        with self.assertRaises(ValueError):
            current.ConstructorRootRelation(selected)

    def test_all_current_graph_comparisons_and_shapes_are_preserved(self):
        self.assertEqual(set(self.inputs.expected), set(replay.STAGES))
        for stage, (nodes, comparisons) in replay.SHAPES.items():
            row = self.inputs.expected[stage]
            self.assertEqual(row["nodes"], nodes)
            self.assertEqual(len(row["comparisons"]), comparisons)
            self.assertTrue(all(item["matched"] for item in row["comparisons"]))
            wrong = deepcopy(row)
            wrong["comparisons"] = wrong["comparisons"][:-1]
            with self.assertRaises(ValueError):
                self.inputs.check_observation(stage, wrong)

        root = self.inputs.expected["generation_root"]
        nodes = replay.constructor.parse_graph(
            self.inputs.current[current.ConstructorRootRelation.GRAPH])[1]
        publication_names = {payload.decode("ascii") for op, handle, args, payload in nodes if op == 7}
        self.assertEqual(set(root["publications"]), publication_names)
        self.assertEqual(set(replay.PRODUCTS), publication_names | {
            "hia-generation-prepare.so", "hia-generation-sidecar-component.so"})
        for node, role, source in (
            (173, "proof_catalog_source", current.constructors.depots.PROOF),
            (385, "constructor_catalog_source", current.constructors.depots.CONSTRUCTOR),
        ):
            item = next(row for row in root["comparisons"] if row["node"] == node)
            self.assertEqual(item["left"], replay.pin((current.ROOT / source).read_bytes()))
            self.assertEqual(item["right"], root["subjects"][role])
        for node in (173, 174, 385, 386):
            wrong = deepcopy(root)
            item = next(row for row in wrong["comparisons"] if row["node"] == node)
            item["left"]["sha256"] = "0" * 64
            item["right"] = deepcopy(item["left"])
            with self.assertRaises(ValueError):
                self.inputs.check_observation("generation_root", wrong)
        wrong = deepcopy(root)
        identity = wrong["publications"].pop(next(iter(publication_names)))
        wrong["publications"]["hia-generation-root.so"] = identity
        with self.assertRaises(ValueError):
            self.inputs.check_observation("generation_root", wrong)

    def test_original_call_inventory_and_caps_cannot_be_reduced(self):
        rows = [dict(row, elapsed_seconds=0.0) for row in self.inputs.native_call_controls]
        # These are only historical shape controls, not current execution or
        # complete byte-replay evidence. The public consumer needs both.
        self.inputs.check_native_calls(rows)
        with self.assertRaises(ValueError):
            self.inputs.check_native_calls(rows[:-1])
        wrong = deepcopy(rows)
        wrong[0]["per_call_limit_seconds"] = 121
        with self.assertRaises(ValueError):
            self.inputs.check_native_calls(wrong)
        wrong = deepcopy(rows)
        wrong[0]["elapsed_seconds"] = 120
        with self.assertRaises(ValueError):
            self.inputs.check_native_calls(wrong)

    def test_direct_script_delegates_to_the_real_canonical_main(self):
        self.assertIs(current.root_binding._outer(), outer)
        with patch.object(outer, "main") as delegated:
            runpy.run_path(str(current.ROOT / outer.SELF), run_name="__main__")
        delegated.assert_called_once_with()
        self.assertIs(current.root_binding._outer(), outer)

    def test_public_selection_uses_the_explicit_c6_module(self):
        from tools import hia_current_prepare_c6_source_generation_binding as c6
        self.assertIs(current._current_preparation(None), c6)
        reader = current.make_reader(outer)
        self.assertTrue(isinstance(reader, type))
        with self.assertRaises(ValueError):
            current._current_preparation(current.compiler)

    def test_missing_new_evidence_never_falls_back_to_old_record(self):
        from tools import hia_current_constructor_physical_evidence as physical
        def read(name):
            return b"" if name == physical.MANIFEST else (current.ROOT / name).read_bytes()
        with self.assertRaises(ValueError):
            physical.checked_record(read)
        self.assertNotEqual(physical.REPORT, historical.REPORT)


if __name__ == "__main__":
    unittest.main()
