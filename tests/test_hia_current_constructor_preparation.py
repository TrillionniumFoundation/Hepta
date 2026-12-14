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
                a9 = registration.a9_comparison_read(name)
                if name in current.unified_source.RELATIONS:
                    row = registration.unified_relation["source_relations"][name]
                    self.assertEqual(current.unified_source.predecessor(
                        actual, name, registration.unified_relation), a9)
                    self.assertEqual(current.unified_source.splice.project(
                        a9, row, reverse=False), actual)
                    with self.assertRaises(ValueError):
                        current.registration_project(name, actual, inverse=True)
                else:
                    self.assertEqual(a9, actual)
                earlier = current.registration_project(name, a9, inverse=True)
                self.assertEqual(current.registration_project(name, earlier, inverse=False), a9)
                self.assertEqual(registration.comparison_read(name), earlier)
                self.assertEqual(selected.read(name), actual)
                changed = actual[:-1] + bytes((actual[-1] ^ 1,))
                with self.assertRaises(ValueError):
                    current.registration_project(name, changed, inverse=True)
                if name in current.unified_source.RELATIONS:
                    with self.assertRaises(ValueError):
                        current.unified_source.predecessor(
                            changed, name, registration.unified_relation)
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
        self.assertEqual(value["native_contract"]["source_files"], 1888)
        self.assertEqual(value["native_contract"]["authority_paths"], 1889)
        self.assertEqual(value["native_contract"]["source_profile"],
                         "native-unified-runtime-1889-stage37-v1")
        self.assertEqual(value["native_contract"]["retained_enum_domain"],
                         {"source_files": 1887, "authority_paths": 1888})
        self.assertFalse(value["native_contract"]["unified_source_relation"][
            "historical_qualification_transferred"])
        self.assertEqual(value["native_contract"]["retained_encoder_domain"],
                         {"source_files": 1884, "authority_paths": 1885})
        self.assertFalse(value["native_contract"]["enum_source_relation"][
            "historical_qualification_transferred"])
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

class CurrentConstructorEvidenceRefusalSourceTests(unittest.TestCase):
    """Exercise evidence refusal without an unrelated shared construction fixture."""

    def test_missing_new_evidence_never_falls_back_to_old_record(self):
        from tools import hia_current_constructor_physical_evidence as physical
        def read(name):
            return b"" if name == physical.MANIFEST else (current.ROOT / name).read_bytes()
        with self.assertRaises(ValueError):
            physical.checked_record(read)
        self.assertNotEqual(physical.REPORT, historical.REPORT)




    def test_original_physical_capture_guard_still_refuses_current_source(self):
        before = (current.ROOT / historical.SELF).read_bytes()
        with self.assertRaises(ValueError):
            historical.checked_record()
        self.assertEqual((current.ROOT / historical.SELF).read_bytes(), before)


class CurrentInitializerComparisonSourceTests(unittest.TestCase):
    """Real four-source inputs exercise lifetime mechanics, not C6 execution."""

    def _open(self, read=None, *, root=current.ROOT):
        from types import SimpleNamespace
        read = (lambda name: (current.ROOT / name).read_bytes()) if read is None else read
        reader = SimpleNamespace()
        owner = current._initializer_begin(reader, root, read,
            current.compiler.CurrentPrepareInputs,
            current.compiler.CurrentPrepareInputs.comparison_current)
        try:
            reader.root = current.ROOT
            reader.take = read
            reader.physical = outer.Capture(current.ROOT)
            reader.prepare_inputs = current.compiler.CurrentPrepareInputs(
                current.ROOT, read, physical=reader.physical)
            return reader, owner
        except BaseException:
            owner.close(reader)
            raise

    def test_one_initializer_multiple_local_scopes_keep_fresh_physical_reads(self):
        import sys
        counts = {"inputs": 0, "verify": 0}
        codes = {current.compiler.CurrentPrepareInputs.__init__.__code__: "inputs",
                 current.compiler.CurrentPrepareInputs.verify.__code__: "verify"}
        before = sys.getprofile()
        def observe(frame, event, arg):
            if event == "call" and frame.f_code in codes:
                counts[codes[frame.f_code]] += 1
            if before is not None:
                before(frame, event, arg)
        reads, scopes = [[], []], []
        try:
            sys.setprofile(observe)
            reader, owner = self._open()
            try:
                expected = dict(reader.prepare_inputs.previous)
                for index in range(2):
                    def read(name, index=index):
                        reads[index].append(name)
                        return (current.ROOT / name).read_bytes()
                    selected = current._initializer_slice(reader, read, current.compiler.CurrentPrepareInputs)
                    self.assertEqual(selected.comparison_current(
                        dict(reader.prepare_inputs.current)), expected)
                    selected.verify()
                    scopes.append(selected)
                self.assertEqual(counts["inputs"], 1)
                self.assertGreaterEqual(counts["verify"], 5)
                self.assertIsNot(scopes[0].physical, scopes[1].physical)
                self.assertIsNot(scopes[0].physical, reader.physical)
                self.assertIsNot(scopes[0].take, scopes[1].take)
                required = set(reader.prepare_inputs.captures)
                self.assertTrue(all(required.issubset(items) for items in map(set, reads)))
            finally:
                owner.close(reader)
            self.assertTrue(owner.closed)
            self.assertNotIn(current._INITIALIZER_ATTRIBUTE, vars(reader))
            for selected in scopes:
                with self.assertRaisesRegex(ValueError, "closed or belongs"):
                    selected.verify()
                with self.assertRaisesRegex(ValueError, "outlived its own initializer"):
                    selected.read(current.compiler.NATIVE_PATHS[0])
        finally:
            sys.setprofile(before)

    def test_cross_reader_and_after_close_never_use_another_initializer(self):
        from types import SimpleNamespace
        first, owner = self._open()
        other = SimpleNamespace(**vars(first))
        try:
            with self.assertRaisesRegex(ValueError, "closed or belongs"):
                current._initializer_slice(other, other.take, current.compiler.CurrentPrepareInputs)
            self.assertIs(vars(first)[current._INITIALIZER_ATTRIBUTE], owner)
            class DifferentInputs(current.compiler.CurrentPrepareInputs):
                pass
            with self.assertRaisesRegex(ValueError, "different initializer input class"):
                current._initializer_slice(first, first.take, DifferentInputs)
            with self.assertRaisesRegex(ValueError, "fresh explicit"):
                current._initializer_begin(first, current.ROOT, first.take,
                    current.compiler.CurrentPrepareInputs,
                    current.compiler.CurrentPrepareInputs.comparison_current)
        finally:
            owner.close(first)
        with self.assertRaisesRegex(ValueError, "still-open explicit"):
            current._initializer_slice(first, first.take, current.compiler.CurrentPrepareInputs)
        second, next_owner = self._open()
        try:
            self.assertIsNot(next_owner, owner)
            self.assertIsNot(next_owner.primary, first.prepare_inputs)
            current._initializer_slice(second, second.take, current.compiler.CurrentPrepareInputs).verify()
            self.assertIs(next_owner.primary, second.prepare_inputs)
            self.assertIsNot(next_owner.primary, first.prepare_inputs)
        finally:
            next_owner.close(second)

    def test_local_callback_and_complete_source_pair_mutations_refuse(self):
        reader, owner = self._open()
        name = current.compiler.NATIVE_PATHS[0]
        raw = reader.prepare_inputs.current[name]
        selected = None
        try:
            def wrong_read(path):
                value = (current.ROOT / path).read_bytes()
                return value + b"\n" if path == name else value
            with self.assertRaisesRegex(ValueError, "not physical|differs"):
                current._initializer_slice(reader, wrong_read, current.compiler.CurrentPrepareInputs)
            selected = current._initializer_slice(reader, reader.take, current.compiler.CurrentPrepareInputs)
            changed = dict(reader.prepare_inputs.current, **{name: raw + b"\n"})
            with self.assertRaisesRegex(ValueError, "current map differs"):
                selected.comparison_current(changed)
            selected.current[name] += b"\n"
            with self.assertRaisesRegex(ValueError, "source mapping changed"):
                selected.verify()
            selected.current[name] = raw
            selected.verify()
            previous = reader.prepare_inputs.previous[name]
            reader.prepare_inputs.previous[name] += b"\n"
            with self.assertRaisesRegex(ValueError, "immutable source domain changed"):
                selected.verify()
            reader.prepare_inputs.previous[name] = previous
            selected.verify()
        finally:
            owner.close(reader)

    def test_actual_selected_function_globals_and_capture_changes_refuse_before_io(self):
        reader, owner = self._open()
        try:
            selected = current._initializer_slice(reader, reader.take, current.compiler.CurrentPrepareInputs)
            marker = object()
            namespace = current.compiler.CurrentPrepareInputs.comparison_current.__globals__
            with patch.dict(namespace, {"_initializer_test_marker": marker}):
                with self.assertRaisesRegex(ValueError, "class/function/default/closure identity changed"):
                    selected.verify()
            selected.verify()
            called = []
            original = outer.Capture.read
            def replacement(self, name):
                called.append(name)
                return original(self, name)
            with patch.object(outer.Capture, "read", replacement):
                with self.assertRaisesRegex(ValueError, "identity changed|data/defaults/closure changed"):
                    selected.verify()
            self.assertEqual(called, [])
            selected.verify()
        finally:
            owner.close(reader)

    def test_failure_exit_closes_even_when_final_guard_refuses(self):
        reader, owner = self._open()
        current._initializer_slice(reader, reader.take, current.compiler.CurrentPrepareInputs)
        original = reader.prepare_inputs
        reader.prepare_inputs = object()
        with self.assertRaisesRegex(ValueError, "input/capture/callback owner changed"):
            owner.close(reader)
        self.assertTrue(owner.closed)
        self.assertNotIn(current._INITIALIZER_ATTRIBUTE, vars(reader))
        reader.prepare_inputs = original
        with self.assertRaisesRegex(ValueError, "still-open explicit"):
            current._initializer_slice(reader, reader.take, current.compiler.CurrentPrepareInputs)

    def test_standalone_checker_keeps_fresh_input_constructor_and_original_closure(self):
        import sys
        calls, constructed = [], []
        def original(now, old, read=None):
            calls.append((dict(now), dict(old), read))
            return now == old
        namespace = dict(vars(current.compiler), _initializer_slice=current._initializer_slice)
        factory = current.FunctionType(current._initializer_selected_checker.__code__,
                                       namespace, "_selected_checker")
        checker = factory(original)
        self.assertEqual(checker.__code__.co_freevars, ("original",))
        inputs = current.compiler.CurrentPrepareInputs()
        code = current.compiler.CurrentPrepareInputs.__init__.__code__
        before = sys.getprofile()
        def observe(frame, event, arg):
            if event == "call" and frame.f_code is code:
                constructed.append(frame.f_code)
            if before is not None:
                before(frame, event, arg)
        try:
            sys.setprofile(observe)
            for _ in range(2):
                self.assertTrue(checker(dict(inputs.current), dict(inputs.previous)))
        finally:
            sys.setprofile(before)
        self.assertEqual(len(constructed), 2)
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(row[0] == row[1] == inputs.previous for row in calls))

    def test_actual_factory_has_five_explicit_calls_and_unchanged_original_checkers(self):
        import dis
        factory = current.make_reader(outer)
        seen, rows, initializers = set(), [], []
        def walk(cls):
            if cls in seen:
                return
            seen.add(cls)
            for item in cls.__mro__:
                for name, fn in vars(item).items():
                    if not isinstance(fn, current.FunctionType):
                        continue
                    if name == "__init__" and fn.__code__.co_qualname.endswith(
                            "CurrentPrepareReader.__init__"):
                        initializers.append(fn)
                    names = set(fn.__code__.co_names) & set(current.compiler.CHECKERS)
                    if names:
                        self.assertEqual(name, "__init__")
                        self.assertIn(item.__name__, current._INITIALIZER_CHECKERS)
                        checker_name = current._INITIALIZER_CHECKERS[item.__name__]
                        self.assertEqual(names, {checker_name})
                        wrapped = fn.__globals__[checker_name]
                        self.assertEqual(wrapped.__code__.co_freevars, ("original",))
                        self.assertIn("_constructor_reader",
                                      tuple(value for constant in fn.__code__.co_consts
                                            if isinstance(constant, tuple) for value in constant))
                        rows.append((item.__name__, checker_name, fn))
                    for cell in fn.__closure__ or ():
                        value = cell.cell_contents
                        if isinstance(value, type):
                            walk(value)
        walk(factory)
        unique = {(name, checker, id(fn)) for name, checker, fn in rows}
        self.assertEqual({(name, checker) for name, checker, _ in unique},
                         set(current._INITIALIZER_CHECKERS.items()))
        self.assertEqual(len(unique), 5)
        input_classes = {id(fn.__globals__[checker].__globals__["CurrentPrepareInputs"])
                         for _, checker, fn in rows}
        self.assertEqual(len(input_classes), 1)
        self.assertTrue(initializers)
        for fn in initializers:
            self.assertIn("_constructor_initializer_begin", fn.__code__.co_names)
            self.assertIn("close", fn.__code__.co_names)
            self.assertTrue(any(row.opname == "RERAISE" for row in dis.get_instructions(fn)))
        for name in current.compiler.CHECKERS:
            if hasattr(outer, name):
                self.assertIs(getattr(outer, name).__globals__, vars(outer))


    def test_real_reader_exception_closes_the_exact_initializer_in_finally(self):
        import sys
        factory = current.make_reader(outer)
        begun, closed = [], []
        begin_code = current._initializer_begin.__code__
        close_code = current._InitializerOwner.close.__code__
        old = sys.getprofile()
        def observe(frame, event, arg):
            if event == "return" and frame.f_code is begin_code and isinstance(
                    arg, current._InitializerOwner):
                begun.append(arg)
            if event == "call" and frame.f_code is close_code:
                closed.append(frame.f_locals["self"])
            if old is not None:
                old(frame, event, arg)
        def read(name):
            raw = (current.ROOT / name).read_bytes()
            return raw + b"\n" if name == outer.PROOF.RECIPE else raw
        try:
            sys.setprofile(observe)
            with self.assertRaisesRegex(ValueError, "callback|actual"):
                factory(read=read)
        finally:
            sys.setprofile(old)
        self.assertEqual(len(begun), 1)
        self.assertEqual(closed, begun)
        self.assertTrue(begun[0].closed)
        self.assertNotIn(current._INITIALIZER_ATTRIBUTE, vars(begun[0].reader))


    def test_initializer_preserves_the_original_resolved_root_acceptance(self):
        reader, owner = self._open(root=current.ROOT / "tools" / "..")
        try:
            selected = current._initializer_slice(reader, reader.take,
                current.compiler.CurrentPrepareInputs)
            self.assertEqual(selected.root, current.ROOT)
            self.assertEqual(selected.comparison_current(
                dict(reader.prepare_inputs.current)), reader.prepare_inputs.previous)
        finally:
            owner.close(reader)

    def test_real_rebased_checker_refuses_a_foreign_initializer_before_original(self):
        import sys
        factory = current.make_reader(outer)
        seen, found = set(), []
        def walk(cls):
            if cls in seen:
                return
            seen.add(cls)
            for item in cls.__mro__:
                for fn in vars(item).values():
                    if not isinstance(fn, current.FunctionType):
                        continue
                    names = set(fn.__code__.co_names) & set(current.compiler.CHECKERS)
                    found.extend(fn.__globals__[name] for name in names)
                    for cell in fn.__closure__ or ():
                        if isinstance(cell.cell_contents, type):
                            walk(cell.cell_contents)
        walk(factory)
        self.assertTrue(found)
        checked = found[0]
        original = checked.__closure__[0].cell_contents
        calls = []
        prior = sys.getprofile()
        def observe(frame, event, arg):
            if event == "call" and frame.f_code is original.__code__:
                calls.append(frame.f_code)
            if prior is not None:
                prior(frame, event, arg)
        reader, owner = self._open()
        try:
            sys.setprofile(observe)
            with self.assertRaisesRegex(ValueError, "different initializer input class"):
                checked(dict(reader.prepare_inputs.current),
                        dict(reader.prepare_inputs.previous), reader.take,
                        _constructor_reader=reader)
        finally:
            sys.setprofile(prior)
            owner.close(reader)
        self.assertEqual(calls, [])

    def test_initializer_selection_refuses_changed_call_inventory(self):
        raw = Path(outer.previous.__file__).read_bytes()
        program = current.compiler._selected_policy_program(raw)
        selected = current._initializer_method(program, "PolicyReader",
            outer.previous.__file__, "checked_preimages")
        self.assertIsInstance(selected, current.ast.Module)
        with self.assertRaisesRegex(ValueError, "call inventory differs"):
            current._initializer_method(selected, "PolicyReader",
                outer.previous.__file__, "checked_preimages")
        changed = deepcopy(program)
        policy = next(item for item in changed.body
                      if isinstance(item, current.ast.ClassDef) and item.name == "PolicyReader")
        init = next(item for item in policy.body
                    if isinstance(item, current.ast.FunctionDef) and item.name == "__init__")
        call = next(item for item in current.ast.walk(init)
                    if isinstance(item, current.ast.Call)
                    and isinstance(item.func, current.ast.Name)
                    and item.func.id == "checked_preimages")
        init.body.append(current.ast.Expr(value=deepcopy(call)))
        with self.assertRaisesRegex(ValueError, "call inventory differs"):
            current._initializer_method(changed, "PolicyReader",
                outer.previous.__file__, "checked_preimages")



class CurrentEnumConstructorCompositionSourceTests(unittest.TestCase):
    def read(self, name):
        return (current.ROOT / name).read_bytes()

    def test_both_complete_registration_paths_reach_the_same_original_bytes(self):
        unified, selected = current.unified_source_relation(self.read)
        for name in current.ENUM_REGISTRATION_RELATIONS:
            physical = self.read(name)
            actual = current.unified_source.predecessor(physical, name, unified)
            self.assertNotEqual(actual, physical)
            constructor_first = current.registration_project(name, actual, inverse=True)
            enum_only = current.enum_registration_predecessor(name, actual)
            enum_first = current.enum_source.predecessor(enum_only, name, selected)
            self.assertEqual(constructor_first, enum_first)
            self.assertEqual(current.pin(enum_only),
                             current.ENUM_REGISTRATION_RELATIONS[name]["enum_only"])
            self.assertEqual(current.registration_project(
                name, constructor_first, inverse=False), actual)
        self.assertEqual(len(current.ENUM_REGISTRATION_NAMES), 16)
        self.assertEqual(len(current.REGISTRATION_NAMES), 12)

    def test_composed_registration_refuses_changes_in_either_complete_block(self):
        unified, _ = current.unified_source_relation(self.read)
        for name, row in current.ENUM_REGISTRATION_RELATIONS.items():
            raw = current.unified_source.predecessor(self.read(name), name, unified)
            for changed in (raw + b"\n",
                            raw.replace(row["additions"].encode(), b"", 1),
                            raw.replace(current.REGISTRATION_RELATIONS[name][
                                "additions"].encode(), b"", 1)):
                with self.subTest(path=name, bytes=len(changed)):
                    with self.assertRaises(ValueError):
                        current.registration_project(name, changed, inverse=True)
                    with self.assertRaises(ValueError):
                        current.enum_registration_predecessor(name, changed)

    def test_actual_native_source_map_keeps_all_three_enum_owners_and_one_ledger(self):
        sources, contract = generation.unified_native_source_map(self.read)
        self.assertEqual(len(sources), 1889)
        self.assertEqual(len(contract["source_identity"]["files"]), 1888)
        self.assertIn(current.unified_source.NATIVE_ADDITION, sources)
        self.assertTrue(set(current.unified_source.NATIVE_CHANGES).issubset(sources))
        self.assertEqual(set(sources), set(contract["source_identity"]["files"]) |
                         {generation.support.SUPPORT})
        self.assertTrue(set(current.enum_source.NATIVE_SOURCES).issubset(sources))
        def changed(name):
            raw = self.read(name)
            return raw + b"\n" if name == current.enum_source.NATIVE_SOURCES[0] else raw
        with self.assertRaises(ValueError):
            generation.unified_native_source_map(changed)
        def omitted(name):
            raw = self.read(name)
            if name == generation.release_contract.NATIVE_AUTHORITY:
                value = json.loads(raw)
                value["paths"].remove(current.enum_source.NATIVE_SOURCES[0])
                return current.constructors.canonical(value)
            return raw
        with self.assertRaises(ValueError):
            generation.unified_native_source_map(omitted)


class CurrentUnifiedConstructorCompositionSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = current.ConstructorInputs()

    def read(self, name):
        return (current.ROOT / name).read_bytes()

    def test_current_capture_keeps_ledger_and_changed_wire_bytes(self):
        owner = self.inputs
        self.assertEqual(owner.catalog["native_source_count"], 1889)
        self.assertEqual(owner.catalog["native_cold_source_count"], 1888)
        self.assertEqual(owner.catalog["retained_enum_domain"],
            {"native_sources": 1888, "cold_sources": 1887,
             "stages": 37, "publications": 153})
        for name in (current.unified_source.NATIVE_ADDITION,
                     *current.unified_source.NATIVE_CHANGES):
            self.assertEqual(owner.captures[name], self.read(name))
            self.assertEqual(owner.physical.rows[name][0], self.read(name))
        for name in current.unified_source.NATIVE_CHANGES:
            self.assertNotEqual(owner.registration.a9_comparison_read(name),
                                owner.read(name))
        record = owner.record()
        self.assertEqual(record["normal_catalog_relation"]["native_source_profile"],
                         current.unified_profile.PROFILE)
        for name in ("physical_capture_rewritten", "historical_qualification_transferred",
                     "native_execution_claimed", "whole_cold_qualified",
                     "whole_native_delivery_qualified"):
            self.assertIs(record[name], False)
        owner.verify()

    def test_registration_is_current_then_a9_then_original_full_source(self):
        registration = self.inputs.registration
        for name in current.REGISTRATION_RELATIONS:
            self.assertEqual(registration.current[name], self.read(name))
            self.assertEqual(current.registration_project(
                name, registration.previous[name], inverse=False), registration.a9[name])
            if name in current.unified_source.REGISTRATIONS:
                self.assertNotEqual(registration.current[name], registration.a9[name])
                self.assertEqual(current.pin(registration.a9[name]),
                                 current.unified_source.BASE_ENDPOINTS[name])
                self.assertEqual(registration.enum_comparison_read(name),
                    current.enum_registration_predecessor(name, registration.a9[name]))
                with self.assertRaises(ValueError):
                    current.registration_project(name, registration.current[name], inverse=True)
        registration.verify()

    def test_actual_callback_cannot_substitute_a9_wire_for_physical_current(self):
        name = current.unified_source.NATIVE_CHANGES[0]
        previous = self.inputs.registration.a9_comparison_read(name)
        observed = []
        def comparison(path):
            observed.append(path)
            return previous if path == name else self.read(path)
        with self.assertRaisesRegex(ValueError, "callback differs from physical bytes"):
            current.ConstructorInputs(read=comparison)
        self.assertIn(name, observed)
        self.inputs.verify()

    def test_warm_unified_relation_and_registration_cannot_be_replaced(self):
        owner = self.inputs
        changed = deepcopy(owner.unified_relation)
        changed["qualification"]["native_execution_qualified"] = True
        with patch.object(owner, "unified_relation", changed):
            with self.assertRaisesRegex(ValueError, "maps or source relations changed"):
                owner.verify()
        registration = owner.registration
        changed = deepcopy(registration.unified_relation)
        changed["native_changes"] = []
        with patch.object(registration, "unified_relation", changed):
            with self.assertRaisesRegex(ValueError, "relation changed"):
                registration.a9_comparison_read(current.unified_source.NATIVE_CHANGES[0])
        owner.verify()

    def test_old_1888_entry_remains_closed_and_new_owner_source_is_required(self):
        with self.assertRaises(ValueError):
            current.enum_source_relation(self.read)
        with self.assertRaises(ValueError):
            generation.current_native_source_map(self.read)
        for changed_name in (current.unified_source.NATIVE_ADDITION,
                             *current.unified_source.NATIVE_CHANGES):
            def changed(name):
                raw = self.read(name)
                return raw + b"\n" if name == changed_name else raw
            with self.subTest(path=changed_name):
                with self.assertRaises(ValueError):
                    generation.unified_native_source_map(changed)
        self.inputs.verify()

    def test_loaded_unified_source_declarations_are_checked(self):
        with patch.object(current.unified_source, "SUPPORT_SOURCES",
                          (*current.unified_source.SUPPORT_SOURCES, "unowned.hepta")):
            with self.assertRaisesRegex(ValueError, "source declaration changed"):
                current.unified_source_relation(self.read)
        self.inputs.verify()

    def test_a9_operation_lifetime_implementation_is_wholly_retained(self):
        from hashlib import sha256
        marker = b"class _BridgeOperationOwner:"
        self.assertEqual(current.EXECUTED_SOURCE.count(marker), 1)
        body = marker + current.EXECUTED_SOURCE.split(marker, 1)[1]
        # A12 adds a separately checked profile scope and one call-site
        # selection inside this suffix. Recover the complete A9 suffix;
        # its original digest and all original function bodies stay fixed.
        import ast
        start_marker = b"def _profile_original_bindings("
        end_marker = b"def _policy_namespace():"
        self.assertEqual(body.count(start_marker), 1)
        self.assertEqual(body.count(end_marker), 1)
        start, end = body.index(start_marker), body.index(end_marker)
        self.assertLess(start, end)
        additions = ast.parse(body[start:end]).body
        self.assertTrue(all(type(node) in (ast.FunctionDef, ast.ClassDef) for node in additions))
        self.assertEqual(tuple(node.name for node in additions), (
            "_profile_original_bindings", "_profile_selected_function",
            "_ProfileOperationOwner", "_profile_scoped_original", "_profile_operation_view"))
        body = body[:start] + body[end:]
        selected = (b"        selected = _bridge_operation_view(original_bridge(base, reader), reader)\n"
                    b"        return _profile_operation_view(selected)")
        original = b"        return _bridge_operation_view(original_bridge(base, reader), reader)"
        self.assertEqual(body.count(selected), 1)
        self.assertNotIn(original, body)
        body = body.replace(selected, original, 1)
        self.assertEqual(sha256(body).hexdigest(),
                         "2cee78c0b1e69a5ec3abed9e9da55bdcdf4c32087666fe9bd94a40fa79d90752")


class CurrentNativeSupplierSourceTests(unittest.TestCase):
    def provenance(self):
        return {
            "schema": "hepta.hia.current-constructor-native-input-provenance.v2",
            "input_domain": "enum-workspace-1888-post-release-and-publication-v1",
            "post_release_report": dict(replay.POST_RELEASE_PIN),
            "publication_report": dict(replay.PUBLICATION_PIN),
            "cold_report": dict(replay.COLD_PIN),
            "compiler_generations": [dict(replay.COMPILER_PIN) for _ in range(3)],
            "source_builder": dict(replay.BUILDER_PIN),
            "native_source_count": 1888, "native_source_domain_matches_current": True,
            "actual_retained_supplier_source": "/qualification/retained-1888-source",
            "actual_retained_supplier_identity": {
                "commit": "9edc26e5e1af676d639a956b95bd8268ebc9b9cd",
                "tree": "dee16ef13ffdb1a562b9fa420e8bd8b6c869004d"},
            "old_seed_report_used": False, "new_cold_run_claimed": False,
            "default_public_both_profiles_qualified": False,
            "whole_current_release_qualification_transferred": False,
        }

    def test_supplier_provenance_does_not_upgrade_scope_or_accept_old_domain(self):
        inputs = {
            "compiler": dict(replay.COMPILER_PIN), "source_builder": dict(replay.BUILDER_PIN),
            "post_release_report": dict(replay.POST_RELEASE_PIN),
            "publication_report": dict(replay.PUBLICATION_PIN),
            "cold_report": dict(replay.COLD_PIN)}
        self.assertTrue(replay.check_provenance(self.provenance(), inputs))
        changes = (
            ("schema", "hepta.hia.current-constructor-native-input-provenance.v1"),
            ("input_domain", "ACTUAL_ORDINARY_NATIVE_DISTRIBUTION_AND_ADMITTED_COLD"),
            ("native_source_count", 1885),
            ("native_source_domain_matches_current", False),
            ("default_public_both_profiles_qualified", True),
            ("whole_current_release_qualification_transferred", True),
            ("new_cold_run_claimed", True),
            ("actual_retained_supplier_identity", {
                "commit": "cfa0afb0dea802671abaed5d10fb637b398dffae",
                "tree": "a231e79c10b95124ce9b7141d7a43da5366383b6"}),
        )
        for key, value in changes:
            changed = self.provenance()
            changed[key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                replay.check_provenance(changed, inputs)
        for name in tuple(inputs):
            missing = dict(inputs)
            del missing[name]
            with self.subTest(missing=name), self.assertRaises(ValueError):
                replay.check_provenance(self.provenance(), missing)
        renamed = dict(inputs)
        renamed["distribution_report"] = renamed.pop("post_release_report")
        with self.assertRaises(ValueError):
            replay.check_provenance(self.provenance(), renamed)

    def test_observer_cli_names_the_two_actual_records_and_rejects_old_alias(self):
        import io
        import sys
        from tools import verify_hia_current_constructor_components as observer
        calls = []
        argv = [observer.SELF, "--base", "0" * 40, "--compiler", "/input/compiler",
                "--source-builder", "/input/builder", "--cold-report", "/input/cold",
                "--post-release-report", "/input/post", "--publication-report", "/input/publication",
                "--output", "/output/new"]
        with patch.object(observer, "run", side_effect=lambda args: calls.append(vars(args))), \
             patch.object(observer.resource, "setrlimit"), patch.object(sys, "argv", argv):
            observer.main()
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["post_release_report"], Path("/input/post"))
        self.assertEqual(calls[0]["publication_report"], Path("/input/publication"))
        self.assertNotIn("distribution_report", calls[0])
        old = list(argv)
        old[old.index("--post-release-report")] = "--distribution-report"
        with patch.object(observer, "run", side_effect=AssertionError("native dispatch is forbidden")), \
             patch.object(sys, "argv", old), patch.object(sys, "stderr", io.StringIO()), \
             self.assertRaises(SystemExit) as rejected:
            observer.main()
        self.assertEqual(rejected.exception.code, 2)


    def test_retained_phase_indexes_bind_all_original_execution_rows(self):
        contract = json.loads((current.ROOT / generation.support.SUPPORT).read_bytes())
        catalog = contract["native_cold_qualification"]["phase_plan_catalog"]
        ordered = [row for kind in ("reference", "base", "qualification")
                   for row in catalog if row["kind"] == kind]
        root = Path("/qualification/current-cold")
        executions, indexes = [], []
        for index, row in enumerate(ordered):
            execution = {name: row[name] for name in (
                "id", "kind", "family", "label", "plan_sha256", "node_count")}
            execution.update(nodes_retained=row["node_count"], returncode=0,
                cleanup_complete=True, sealed=True, journal_sha256=format(index, "064x"),
                archive_sha256=format(index + 60, "064x"))
            executions.append(execution)
            indexes.append({"id": row["id"],
                "archive": {"bytes": 1, "sha256": execution["archive_sha256"],
                    "path": str(root / "qualification" / (row["id"] + ".hiaqar"))},
                "journal": {"bytes": 1, "sha256": execution["journal_sha256"],
                    "path": str(root / "qualification" / row["id"] / "evidence.hiaqj")}})
        post = {"phases": indexes,
                "qualification_nodes": sum(row["node_count"] for row in executions)}
        cold = {"phases": executions}
        self.assertTrue(replay._check_supplier_phases(post, cold, contract, root))
        bad_cases = []
        changed = deepcopy(post)
        changed["phases"][-1]["archive"]["sha256"] = "f" * 64
        bad_cases.append(("archive identity", changed, cold))
        changed = deepcopy(post)
        changed["phases"][-1]["journal"]["path"] += "/.."
        bad_cases.append(("exact journal path", changed, cold))
        changed = deepcopy(post)
        changed["phases"][-1]["journal"]["bytes"] = True
        bad_cases.append(("integer byte count", changed, cold))
        changed = deepcopy(post)
        changed["phases"] = changed["phases"][:-1]
        bad_cases.append(("complete count", changed, cold))
        changed = deepcopy(post)
        changed["phases"][-1], changed["phases"][-2] = (
            changed["phases"][-2], changed["phases"][-1])
        bad_cases.append(("ordered identity", changed, cold))
        changed = deepcopy(cold)
        changed["phases"][-1]["cleanup_complete"] = False
        bad_cases.append(("actual cleanup", post, changed))
        changed = deepcopy(cold)
        changed["phases"][-1]["plan_sha256"] = "f" * 64
        bad_cases.append(("current source plan", post, changed))
        for label, post_row, cold_row in bad_cases:
            with self.subTest(case=label), self.assertRaises(ValueError):
                replay._check_supplier_phases(post_row, cold_row, contract, root)




    def _profile_provenance(self, selected):
        """Schema controls only; this fixture does not claim native execution."""
        identities = deepcopy(selected["inputs"])
        return {
            "schema": "hepta.hia.current-constructor-native-input-provenance.v2",
            "input_domain": selected["profile"],
            "post_release_report": identities["post_release_report"],
            "publication_report": identities["publication_report"],
            "cold_report": identities["cold_report"],
            "compiler_generations": [deepcopy(identities["compiler"]) for _ in range(3)],
            "source_builder": identities["source_builder"],
            "native_source_count": selected["native_sources"],
            "native_source_domain_matches_current": True,
            "actual_retained_supplier_source": "/qualification/fixture-source",
            "actual_retained_supplier_identity": deepcopy(selected["source"]),
            "old_seed_report_used": False, "new_cold_run_claimed": False,
            "default_public_both_profiles_qualified": False,
            "whole_current_release_qualification_transferred": False,
        }

    def _profile_contract(self, selected):
        return {
            "authority_paths": selected["native_sources"],
            "source_files": selected["cold_sources"],
            "source_profile": selected["source_profile"],
            "normal_source_domain_check_passed": True,
        }

    def test_supplier_domains_cannot_be_crossed_or_upgrade_scope(self):
        profiles = [replay._supplier_profile(name) for name in replay.NATIVE_INPUT_PROFILES]
        self.assertEqual([(row["native_sources"], row["cold_sources"]) for row in profiles],
                         [(1888, 1887), (1889, 1888)])
        self.assertNotEqual(profiles[0]["source"], profiles[1]["source"])
        for selected, other in (profiles, list(reversed(profiles))):
            with self.subTest(profile=selected["profile"]):
                inputs = replay._input_identities(selected["profile"])
                provenance = self._profile_provenance(selected)
                domain = self._profile_contract(selected)
                self.assertTrue(replay.check_provenance(provenance, inputs,
                                                       native_contract=domain))
                with self.assertRaises(ValueError):
                    replay.check_provenance(provenance, inputs,
                        native_contract=self._profile_contract(other))
                for field in ("post_release_report", "publication_report", "cold_report",
                              "actual_retained_supplier_identity", "input_domain",
                              "native_source_count"):
                    mixed = deepcopy(provenance)
                    mixed[field] = deepcopy(self._profile_provenance(other)[field])
                    with self.subTest(mixed=field), self.assertRaises(ValueError):
                        replay.check_provenance(mixed, inputs, native_contract=domain)
                refused = deepcopy(provenance)
                refused["native_source_domain_matches_current"] = False
                with self.assertRaises(ValueError):
                    replay.check_provenance(refused, inputs, native_contract=domain)
                for field in ("old_seed_report_used", "new_cold_run_claimed",
                              "default_public_both_profiles_qualified",
                              "whole_current_release_qualification_transferred"):
                    expanded = deepcopy(provenance)
                    expanded[field] = True
                    with self.subTest(expanded=field), self.assertRaises(ValueError):
                        replay.check_provenance(expanded, inputs, native_contract=domain)
                for field in inputs:
                    missing = deepcopy(inputs)
                    del missing[field]
                    with self.subTest(missing_input=field), self.assertRaises(ValueError):
                        replay.check_provenance(provenance, missing, native_contract=domain)
                for field in domain:
                    missing = dict(domain)
                    del missing[field]
                    with self.subTest(missing_domain=field), self.assertRaises(ValueError):
                        replay.check_provenance(provenance, inputs, native_contract=missing)
                changed = dict(domain, normal_source_domain_check_passed=False)
                with self.assertRaises(ValueError):
                    replay.check_provenance(provenance, inputs, native_contract=changed)
                changed_inputs = replay._input_identities(selected["profile"])
                changed_inputs["compiler"]["bytes"] += 1
                self.assertEqual(replay._input_identities(selected["profile"]), inputs)

    def test_unknown_supplier_is_refused_before_any_input_read(self):
        from types import SimpleNamespace
        def forbidden(*args):
            self.fail("invalid supplier must not read, retain or dispatch native inputs")
        for profile in (None, "", [], "unified-runtime-1890-post-release-and-publication-v1"):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                replay.check_inputs(SimpleNamespace(native_input_profile=profile),
                                    forbidden, forbidden)

    def test_complete_input_bytes_are_checked_before_json_or_source_replay(self):
        from types import SimpleNamespace
        for profile in replay.NATIVE_INPUT_PROFILES:
            reads = []
            args = SimpleNamespace(native_input_profile=profile,
                compiler=Path("/input/compiler"), source_builder=Path("/input/builder"),
                cold_report=Path("/input/cold"), post_release_report=Path("/input/post"),
                publication_report=Path("/input/publication"))
            def different_bytes(path):
                reads.append(path)
                return b"not a retained supplier buffer"
            with self.subTest(profile=profile), \
                 patch.object(replay.json, "loads",
                              side_effect=AssertionError("JSON admission must not start")), \
                 self.assertRaisesRegex(ValueError, "complete independently retained (1888 )?native input bytes"):
                replay.check_inputs(args, different_bytes,
                    lambda raw: self.fail("mismatched bytes must not be retained as admitted input"))
            self.assertEqual(reads, [args.compiler, args.source_builder, args.post_release_report,
                                     args.publication_report, args.cold_report])

    def test_observer_profile_selection_is_explicit_and_closed(self):
        import io
        import sys
        from tools import verify_hia_current_constructor_components as observer
        base = [observer.SELF, "--base", "0" * 40, "--compiler", "/input/compiler",
                "--source-builder", "/input/builder", "--cold-report", "/input/cold",
                "--post-release-report", "/input/post", "--publication-report", "/input/publication",
                "--output", "/output/new"]
        for requested in (None, *replay.NATIVE_INPUT_PROFILES):
            calls = []
            argv = base if requested is None else base + ["--native-input-profile", requested]
            with self.subTest(profile=requested), \
                 patch.object(observer, "run", side_effect=lambda args: calls.append(vars(args))), \
                 patch.object(observer.resource, "setrlimit"), patch.object(sys, "argv", argv):
                observer.main()
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0]["native_input_profile"],
                             replay.NATIVE_INPUT_PROFILE if requested is None else requested)
        with patch.object(observer, "run",
                          side_effect=AssertionError("unknown profile must not dispatch")), \
             patch.object(sys, "argv", base + ["--native-input-profile", "unknown"]), \
             patch.object(sys, "stderr", io.StringIO()), self.assertRaises(SystemExit) as rejected:
            observer.main()
        self.assertEqual(rejected.exception.code, 2)



class CurrentBridgeOperationLifetimeSourceTests(unittest.TestCase):
    """Real retained bridge bodies plus finite custody lifecycle controls.

    The small fixture exercises owner mechanics only. It does not qualify a
    complete source reader, an HIA component or an ordinary preparation run.
    """
    @classmethod
    def setUpClass(cls):
        cls.actual_view = outer.bridge_view()
        cells = dict(zip(cls.actual_view.load_profile.__code__.co_freevars,
            (cell.cell_contents for cell in cls.actual_view.load_profile.__closure__ or ()),
            strict=True))
        cls.actual_layers = cells["layers"]
        cls.actual_reader = cells["reader"]
        cls.actual_binding = cells["binding"]
        cls.actual_held = cells["held"]

    def _fixture(self, read=None, *, late_failure=False):
        from types import FunctionType, SimpleNamespace
        namespace = {
            "__name__": "finite_bridge_owner_lifecycle_fixture",
            "__builtins__": __import__("builtins"),
            "ROOT": current.ROOT, "Path": Path, "Capture": outer.Capture,
            "SELF": current.SELF, "require": current.require,
            "LATE_FAILURE": late_failure,
        }
        exec(compile(
            "def identity(profile, *unused):\n"
            "    return {'files': dict(profile['files']), 'profile': profile['profile']}\n"
            "def later_profile(profile, *unused):\n"
            "    if LATE_FAILURE: raise ValueError('fixture later layer refusal')\n"
            "    return identity(profile)\n"
            "def leaf_load(root=ROOT, *, read=None):\n"
            "    take = (lambda name: (root / name).read_bytes()) if read is None else read\n"
            "    return {'files': {SELF: take(SELF)}, 'profile': 'finite lifecycle only'}\n"
            "def leaf_predecessors(read, *, profile):\n"
            "    if LATE_FAILURE: raise ValueError('fixture later layer refusal')\n"
            "    return {'files': {SELF: read(SELF)}, 'profile': 'finite lifecycle only'}\n"
            "class FixtureReader:\n"
            "    def __init__(self, root=ROOT, read=None):\n"
            "        self.root = Path(root).resolve(strict=True)\n"
            "        require(self.root == ROOT, 'fixture root differs')\n"
            "        self.take = (lambda name: (self.root / name).read_bytes()) if read is None else read\n"
            "        self.physical = Capture(self.root)\n"
            "        raw = self.physical.read(SELF)\n"
            "        require(self.take(SELF) == raw, 'fixture callback is not physical')\n"
            "        self.current_files = {SELF: raw}\n"
            "        self.previous_files = dict(self.current_files)\n"
            "        self.root_inputs = self.policy_inputs = self.depot_profile = None\n"
            "        self.verify()\n"
            "    def read(self, name):\n"
            "        self.verify()\n"
            "        return self.previous_files[name]\n"
            "    def verify(self):\n"
            "        require(self.root == ROOT and self.take(SELF) == self.current_files[SELF]\n"
            "                and self.physical.read(SELF) == self.current_files[SELF]\n"
            "                and self.previous_files == self.current_files, 'fixture custody changed')\n"
            "        self.physical.verify()\n",
            "<finite-bridge-owner-lifecycle-fixture>", "exec"), namespace)
        reader = namespace["FixtureReader"]
        layers = [None] * 4
        for index in reversed(range(4)):
            original = self.actual_layers[index]
            values = dict(vars(original))
            for operation in ("load_profile", "predecessors"):
                if operation == "predecessors" and index == 3:
                    continue
                function = getattr(original, operation)
                selected_globals = dict(function.__globals__)
                bridge_leaf = SimpleNamespace(load_profile=namespace["leaf_load"],
                    predecessors=namespace["leaf_predecessors"])
                selected_globals.update(
                    root_binding=SimpleNamespace(current_bridge_profile=namespace["identity"],
                        retained_bridge_profile=namespace["identity"]),
                    current_bridge_profile=namespace["identity"],
                    retained_bridge_profile=namespace["identity"],
                    _current_sidecar_bridge_profile=namespace["later_profile"],
                    _retained_sidecar_bridge_profile=namespace["identity"],
                    _current_depot_bridge_profile=namespace["identity"],
                    _retained_depot_bridge_profile=namespace["identity"],
                    BRIDGE=bridge_leaf,
                    previous=SimpleNamespace(previous=SimpleNamespace(BRIDGE=bridge_leaf)))
                cells = dict(zip(function.__code__.co_freevars,
                    (cell.cell_contents for cell in function.__closure__ or ()), strict=True))
                if "base" in cells:
                    cells["base"] = layers[index + 1]
                if "original_profile" in cells:
                    profile_function = cells["original_profile"]
                    cells["original_profile"] = FunctionType(profile_function.__code__,
                        selected_globals, profile_function.__name__, profile_function.__defaults__,
                        profile_function.__closure__)
                    cells["original_profile"].__kwdefaults__ = profile_function.__kwdefaults__
                if index == 0:
                    cells["reader"] = reader
                else:
                    selected_globals[("reader", "CurrentSidecarReader", "DepotReader", "ProofReader")[index]] = reader
                selected = FunctionType(function.__code__, selected_globals, function.__name__,
                    function.__defaults__,
                    tuple(current._bridge_cell(cells[name]) for name in function.__code__.co_freevars) or None)
                selected.__kwdefaults__ = function.__kwdefaults__
                values[operation] = selected
            layers[index] = SimpleNamespace(**values)
        layers = tuple(layers)
        self.assertEqual(current._bridge_layers(layers[0], reader), layers)
        held = []
        binding = generation._author_value(
            current._bridge_execution_bindings(reader, layers), set(), held)
        return layers, reader, binding, held

    def _owner(self, *, read=None, operation="load_profile", root=None):
        layers, reader, binding, held = self._fixture(read)
        owner = current._BridgeOperationOwner(layers, reader,
            current.ROOT if root is None else root, read, operation, binding, held)
        return owner

    def test_actual_public_bridge_selects_four_identical_reader_factories(self):
        self.assertEqual(current._bridge_layers(self.actual_layers[0], self.actual_reader),
                         self.actual_layers)
        self.assertEqual(len(self.actual_layers), 4)
        self.assertEqual(current._checked_module(
            current, lambda name: (current.ROOT / name).read_bytes()),
            current.EXECUTED_SOURCE)
        self.assertIn("_bridge_scoped_call", self.actual_view.load_profile.__code__.co_names)
        self.assertIn("_bridge_scoped_call", self.actual_view.predecessors.__code__.co_names)

    def test_private_selection_preserves_each_original_code_defaults_and_finally(self):
        from types import SimpleNamespace
        import dis
        owner = SimpleNamespace(factory=self.actual_reader, acquire=lambda *args, **kwargs: None)
        for operation, count in (("load_profile", 4), ("predecessors", 3)):
            selected = current._bridge_clone(self.actual_layers, owner, operation)
            for index in range(count):
                before = getattr(self.actual_layers[index], operation)
                after = getattr(selected, operation)
                self.assertIs(after.__code__, before.__code__)
                self.assertIs(after.__defaults__, before.__defaults__)
                self.assertIs(after.__kwdefaults__, before.__kwdefaults__)
                self.assertTrue(any(row.opname == "RERAISE" for row in dis.get_instructions(after)))
                cells = dict(zip(after.__code__.co_freevars,
                    (cell.cell_contents for cell in after.__closure__ or ()), strict=True))
                if index + 1 < count:
                    selected = cells["base"]
        self.assertEqual(current._bridge_layers(self.actual_layers[0], self.actual_reader),
                         self.actual_layers)

    def test_one_synchronous_owner_constructs_once_and_next_owner_is_fresh(self):
        import sys
        owner = self._owner()
        counts = {"construct": 0, "verify": 0}
        codes = {owner.factory.__init__.__code__: "construct",
                 owner.factory.verify.__code__: "verify"}
        previous = sys.getprofile()
        def observe(frame, event, argument):
            if event == "call" and frame.f_code in codes:
                counts[codes[frame.f_code]] += 1
            if previous is not None:
                previous(frame, event, argument)
        try:
            sys.setprofile(observe)
            selected = [owner.acquire(current.ROOT / "tools" / "..") for _ in range(4)]
            self.assertTrue(all(value is selected[0] for value in selected))
            self.assertEqual(counts["construct"], 1)
            self.assertGreaterEqual(counts["verify"], 8)
            with self.assertRaisesRegex(ValueError, "constructor inventory exceeded"):
                owner.acquire()
        finally:
            sys.setprofile(previous)
            owner.close()
        self.assertTrue(owner.closed)
        self.assertIsNone(owner.selected)
        with self.assertRaisesRegex(ValueError, "closed"):
            owner.acquire()
        second = self._owner(operation="predecessors")
        try:
            later = [second.acquire() for _ in range(3)]
            self.assertTrue(all(value is later[0] for value in later))
            self.assertIsNot(later[0], selected[0])
        finally:
            second.close()

    def test_changed_root_callback_or_selected_maps_never_borrow_another_owner(self):
        read = lambda name: (current.ROOT / name).read_bytes()
        owner = self._owner(read=read)
        try:
            with self.assertRaisesRegex(ValueError, "another root or callback"):
                owner.acquire(current.ROOT / "tools", read)
            with self.assertRaisesRegex(ValueError, "another root or callback"):
                owner.acquire(current.ROOT, lambda name: read(name))
            self.assertIsNone(owner.selected)
            selected = owner.acquire(current.ROOT, read)
            original = dict(selected.previous_files)
            selected.previous_files[current.SELF] += b"\n"
            with self.assertRaisesRegex(ValueError, "source maps changed"):
                owner.verify()
            selected.previous_files = original
            owner.verify()
        finally:
            owner.close()

    def test_warm_factory_method_change_refuses_before_any_replacement_or_capture_io(self):
        owner = self._owner()
        selected = owner.acquire()
        for name in ("__init__", "verify"):
            with self.subTest(method=name):
                invoked = []
                original = vars(owner.factory)[name]
                def replacement(self, *args, **kwargs):
                    invoked.append(name)
                    return original(self, *args, **kwargs)
                with patch.object(owner.factory, name, replacement):
                    with self.assertRaisesRegex(ValueError, "reader/class/namespace identity changed"):
                        owner.acquire()
                self.assertEqual(invoked, [])
                owner.verify()
        owner.close()
        self.assertIsNotNone(selected)

    def test_actual_loaded_class_change_refuses_before_new_capture(self):
        import sys
        factory = self.actual_reader
        calls, constructed = [], []
        original = factory.verify
        capture_code = outer.Capture.__init__.__code__
        previous = sys.getprofile()
        def replacement(self):
            calls.append(self)
            return original(self)
        def observe(frame, event, argument):
            if event == "call" and frame.f_code is capture_code:
                constructed.append(frame.f_code)
            if previous is not None:
                previous(frame, event, argument)
        try:
            sys.setprofile(observe)
            with patch.object(factory, "verify", replacement):
                with self.assertRaisesRegex(ValueError, "factory changed"):
                    self.actual_view.load_profile()
        finally:
            sys.setprofile(previous)
        self.assertEqual(calls, [])
        self.assertEqual(constructed, [])

    def test_each_warm_callback_is_read_again_and_physical_change_refuses(self):
        changed, reads = [False], []
        def read(name):
            reads.append(name)
            raw = (current.ROOT / name).read_bytes()
            return raw + b"\n" if changed[0] and name == current.SELF else raw
        owner = self._owner(read=read)
        try:
            owner.acquire(current.ROOT, read)
            before = reads.count(current.SELF)
            owner.acquire(current.ROOT, read)
            self.assertGreater(reads.count(current.SELF), before)
            changed[0] = True
            with self.assertRaisesRegex(ValueError, "source or callback changed"):
                owner.acquire(current.ROOT, read)
            changed[0] = False
            owner.verify()
        finally:
            owner.close()

    def test_actual_factory_refusal_closes_exact_owner_without_native_work(self):
        import sys
        owners = []
        code = current._BridgeOperationOwner.close.__code__
        previous = sys.getprofile()
        def observe(frame, event, argument):
            if event == "call" and frame.f_code is code:
                owners.append(frame.f_locals["self"])
            if previous is not None:
                previous(frame, event, argument)
        def read(name):
            raw = (current.ROOT / name).read_bytes()
            return raw + b"\n" if name == outer.PROOF.RECIPE else raw
        try:
            sys.setprofile(observe)
            with self.assertRaisesRegex(ValueError, "callback|actual"):
                self.actual_view.load_profile(read=read)
        finally:
            sys.setprofile(previous)
        self.assertEqual(len(owners), 1)
        self.assertTrue(owners[0].closed)
        self.assertIsNone(owners[0].selected)
        with self.assertRaisesRegex(ValueError, "closed"):
            owners[0].acquire()

    def test_original_four_and_three_layer_bodies_all_run_with_one_finite_owner(self):
        import sys
        for operation, expected in (("load_profile", 4), ("predecessors", 3)):
            with self.subTest(operation=operation):
                layers, reader, binding, held = self._fixture()
                visited, owners, constructed = [], [], []
                codes = {getattr(layer, operation).__code__: index
                         for index, layer in enumerate(layers[:expected])}
                previous = sys.getprofile()
                def observe(frame, event, argument):
                    if event == "call":
                        if frame.f_code in codes:
                            visited.append(codes[frame.f_code])
                        if frame.f_code is reader.__init__.__code__:
                            constructed.append(frame.f_code)
                        if frame.f_code is current._BridgeOperationOwner.close.__code__:
                            owners.append(frame.f_locals["self"])
                    if previous is not None:
                        previous(frame, event, argument)
                read = lambda name: (current.ROOT / name).read_bytes()
                profile = {"files": {current.SELF: read(current.SELF)},
                           "profile": "finite lifecycle only"}
                try:
                    sys.setprofile(observe)
                    result = current._bridge_scoped_call(layers, reader, binding, held,
                        operation, current.ROOT, read, profile)
                finally:
                    sys.setprofile(previous)
                self.assertEqual(visited, list(range(expected)))
                self.assertEqual(len(constructed), 1)
                self.assertEqual(result, profile)
                self.assertEqual(len(owners), 1)
                self.assertEqual(owners[0].calls, expected)
                self.assertTrue(owners[0].closed)
                self.assertIsNone(owners[0].selected)
                def plain(value):
                    self.assertIn(type(value), (dict, tuple, list, str, bytes, int, bool, type(None)))
                    if type(value) is dict:
                        for key, item in value.items(): plain(key); plain(item)
                    elif type(value) in (list, tuple):
                        for item in value: plain(item)
                plain(result)
                with self.assertRaisesRegex(ValueError, "closed"):
                    owners[0].acquire(current.ROOT, read)

    def test_later_layer_failure_closes_without_returning_a_partial_profile(self):
        import sys
        for operation, expected in (("load_profile", 4), ("predecessors", 3)):
            with self.subTest(operation=operation):
                layers, reader, binding, held = self._fixture(late_failure=True)
                owners = []
                previous = sys.getprofile()
                def observe(frame, event, argument):
                    if event == "call" and frame.f_code is current._BridgeOperationOwner.close.__code__:
                        owners.append(frame.f_locals["self"])
                    if previous is not None:
                        previous(frame, event, argument)
                read = lambda name: (current.ROOT / name).read_bytes()
                profile = {"files": {current.SELF: read(current.SELF)},
                           "profile": "finite lifecycle only"}
                try:
                    sys.setprofile(observe)
                    with self.assertRaisesRegex(ValueError, "fixture later layer refusal"):
                        current._bridge_scoped_call(layers, reader, binding, held,
                            operation, current.ROOT, read, profile)
                finally:
                    sys.setprofile(previous)
                self.assertEqual(len(owners), 1)
                self.assertEqual(owners[0].calls, expected)
                self.assertTrue(owners[0].closed)
                self.assertIsNone(owners[0].selected)
                with self.assertRaisesRegex(ValueError, "closed"):
                    owners[0].acquire(current.ROOT, read)

    def test_private_namespace_transform_mutation_refuses_before_use(self):
        owner = self._owner()
        owner.acquire()
        namespace = owner.layers[0].load_profile.__globals__["root_binding"]
        calls = []
        original = namespace.current_bridge_profile
        def replacement(*args):
            calls.append(args)
            return original(*args)
        try:
            with patch.object(namespace, "current_bridge_profile", replacement):
                with self.assertRaisesRegex(ValueError, "reader/class/namespace identity changed"):
                    owner.acquire()
            self.assertEqual(calls, [])
            owner.verify()
        finally:
            owner.close()

    def test_original_predecessor_defaults_and_profile_body_are_bound(self):
        layers, reader, _, _ = self._fixture()
        function = layers[0].predecessors
        original_defaults, original_keywords = function.__defaults__, function.__kwdefaults__
        try:
            function.__defaults__ = (None,)
            with self.assertRaisesRegex(ValueError, "signature differs"):
                current._bridge_layers(layers[0], reader)
            function.__defaults__ = original_defaults
            function.__kwdefaults__ = {"profile": None}
            with self.assertRaisesRegex(ValueError, "signature differs"):
                current._bridge_layers(layers[0], reader)
        finally:
            function.__defaults__, function.__kwdefaults__ = original_defaults, original_keywords
        cells = dict(zip(function.__code__.co_freevars, function.__closure__, strict=True))
        cell = cells["original_profile"]
        original = cell.cell_contents
        try:
            cell.cell_contents = lambda profile: profile
            with self.assertRaisesRegex(ValueError, "profile transform differs"):
                current._bridge_layers(layers[0], reader)
        finally:
            cell.cell_contents = original
        current._bridge_layers(layers[0], reader)


class CurrentOrdinaryNduFactorySourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual_view = current.view(outer)
        cls.actual_binding = cls.actual_view.binding_view()
        function = cls.actual_binding.prepare
        closure = dict(zip(function.__code__.co_freevars,
                           (cell.cell_contents for cell in function.__closure__ or ()),
                           strict=True))
        cls.inputs = closure["selected"]
        cls.input_type = type(cls.inputs)

    def test_actual_binding_factory_uses_current_complete_ndu_inputs_and_loader(self):
        selected = self.inputs
        self.assertIsNot(type(selected), outer.CurrentNduInputs)
        self.assertEqual(set(selected.current), set(outer.NDU_PATHS))
        self.assertEqual(len(selected.current), 7)
        for name, raw in selected.current.items():
            self.assertEqual(raw, (current.ROOT / name).read_bytes())
            self.assertEqual(selected.physical.rows[name][0], raw)
        rank = outer.NDU_CONSTRUCTOR.RANK
        self.assertEqual(selected.constructor_inputs.historical_read(rank),
                         selected.constructor_inputs.previous[rank])
        self.assertNotEqual(selected.current[rank],
                            selected.constructor_inputs.previous[rank])
        count = selected.loader_checks
        self.assertEqual(selected.load_profile(current.ROOT), selected.profile_data)
        self.assertEqual(selected.loader_checks, count + 1)
        record = selected.record()
        self.assertFalse(record["physical_capture_rewritten"])
        self.assertFalse(record["native_execution_claimed"])
        self.assertIn("current_constructor_selection", record)
        selected.verify()

    def test_selected_namespace_retains_original_factory_function_bodies(self):
        namespace = current._ordinary_ndu_namespace(outer)
        selected = namespace["CurrentNduInputs"]
        self.assertIsNot(selected, outer.CurrentNduInputs)
        self.assertIs(selected.__init__.__globals__["_constructor_ndu_predecessors"],
                      current._ndu_predecessors)
        for name in ("_sidecar_view", "_current_ndu_factory",
                     "_current_ndu_binding_view", "_profile_call_program"):
            original, actual = getattr(outer, name), namespace[name]
            self.assertIs(actual.__code__, original.__code__)
            self.assertEqual(actual.__defaults__, original.__defaults__)
            self.assertEqual(actual.__kwdefaults__, original.__kwdefaults__)
            self.assertIs(actual.__globals__, namespace)

    def test_original_unselected_ndu_constructor_keeps_its_exact_refusal(self):
        rank = current.ROOT / outer.NDU_CONSTRUCTOR.RANK
        before = rank.read_bytes()
        with self.assertRaisesRegex(ValueError,
                "^complete audit manifest endpoint differs$"):
            outer.CurrentNduInputs(current.ROOT)
        self.assertEqual(rank.read_bytes(), before)
        self.inputs.verify()

    def test_selected_factory_refuses_historical_bytes_as_physical_callback(self):
        rank = outer.NDU_CONSTRUCTOR.RANK
        before = (current.ROOT / rank).read_bytes()
        historical = self.inputs.constructor_inputs.previous[rank]
        self.assertNotEqual(before, historical)
        def read(name):
            return historical if name == rank else (current.ROOT / name).read_bytes()
        with self.assertRaisesRegex(ValueError,
                "callback differs from (actual )?physical bytes"):
            self.input_type(current.ROOT, read)
        self.assertEqual((current.ROOT / rank).read_bytes(), before)
        self.inputs.verify()

    def test_foreign_outer_refuses_before_constructing_a_selected_author(self):
        from types import SimpleNamespace
        with patch.object(current, "ConstructorRebase") as rebase:
            with self.assertRaisesRegex(ValueError,
                    "^current constructor consumers: ordinary NDU factory selected another executing outer module$"):
                current._ordinary_ndu_namespace(SimpleNamespace(**vars(outer)))
            rebase.assert_not_called()

    def test_selected_factory_refuses_changed_loaded_original_ndu_body(self):
        calls = []
        def replacement(*args, **kwargs):
            calls.append((args, kwargs))
        with patch.object(outer.CurrentNduInputs, "__init__", replacement):
            with self.assertRaisesRegex(ValueError,
                    "^background bridge successor: complete NDU method differs: CurrentNduInputs:__init__$"):
                self.input_type(current.ROOT)
        self.assertEqual(calls, [])
        self.inputs.verify()


class CurrentProfileOperationLifetimeSourceTests(unittest.TestCase):
    """One actual profile author operation; no graph/native qualification."""

    @classmethod
    def setUpClass(cls):
        from types import FunctionType
        cls.actual_view = outer.bridge_view()
        cells = dict(zip(cls.actual_view.retained_graph.__code__.co_freevars,
            (cell.cell_contents for cell in cls.actual_view.retained_graph.__closure__),
            strict=True))
        selected_profile = cells["original_profile"]
        profile_cells = dict(zip(selected_profile.__code__.co_freevars,
            (cell.cell_contents for cell in selected_profile.__closure__), strict=True))
        cls.values = dict(profile_cells)
        cls.values["selected_profile"] = selected_profile
        original = cls.values["profile"]
        namespace = original.__globals__
        rooted = namespace["root_binding"]
        root = rooted.CurrentPublicationRootInputs(current.ROOT)
        try:
            policy = namespace["CurrentPublicationPolicyInputs"](current.ROOT, custody=root)
            previous = outer.previous.previous.BRIDGE
            old = json.loads((current.ROOT / previous.PROFILE).read_bytes())
            previous.checked_profile(old)
            depot = outer._current_depot_bridge_profile(old, outer.depots.load_profile())
            sidecar = outer._current_sidecar_bridge_profile(depot)
            root_profile = rooted.current_bridge_profile(sidecar, root)
            cls.profile = namespace["current_bridge_profile"](root_profile, policy)
            cls.expected = sidecar
            policy.verify()
        finally:
            root.verify()
        assert type(original) is FunctionType and original.__closure__ is None

    def _owner(self):
        return current._ProfileOperationOwner(self.values["profile"],
            self.values["binding"], self.values["held"])

    def _trace(self, callback):
        import sys
        owners, calls, factories, finally_calls = [], [], [], []
        root_factory = current._root_input_namespace()["CurrentPublicationRootInputs"]
        def observe(frame, event, argument):
            if event != "call":
                return
            if frame.f_code is current._ProfileOperationOwner.acquire_root.__code__:
                owner = frame.f_locals["self"]
                if not any(row is owner for row in owners):
                    owners.append(owner)
                calls.append((owner, owner.calls))
            if frame.f_code is root_factory.__init__.__code__:
                factories.append(frame.f_locals["self"])
            if frame.f_code.co_name == "verify" and frame.f_code.co_qualname in (
                    "CurrentPublicationRootInputs.verify",
                    "CurrentPublicationPolicyInputs.verify"):
                finally_calls.append(frame.f_code.co_qualname)
        previous = sys.getprofile()
        sys.setprofile(observe)
        try:
            result = callback()
        finally:
            sys.setprofile(previous)
        return result, owners, calls, factories, finally_calls

    def test_actual_profile_keeps_complete_result_with_three_acquires_and_one_root(self):
        original = self.values["profile"]
        self.assertEqual(original(self.profile), self.expected)
        result, owners, calls, factories, verifies = self._trace(
            lambda: self.values["selected_profile"](self.profile))
        self.assertEqual(result, self.expected)
        self.assertEqual([count for _, count in calls], [0, 1, 2])
        self.assertEqual(len(owners), 1)
        self.assertEqual(len(factories), 1)
        self.assertEqual(owners[0].root_builds, 1)
        self.assertTrue(owners[0].is_closed())
        self.assertIsNone(owners[0].selected)
        self.assertGreaterEqual(verifies.count("CurrentPublicationRootInputs.verify"), 3)
        self.assertGreaterEqual(verifies.count("CurrentPublicationPolicyInputs.verify"), 2)
        self.assertIs(type(result), dict)
        json.dumps(result, sort_keys=True, allow_nan=False)
        with self.assertRaisesRegex(ValueError, "publication profile owner is closed"):
            owners[0].acquire_root()

    def test_independent_profile_calls_have_distinct_closed_owners_and_physical_roots(self):
        first = self._trace(lambda: self.values["selected_profile"](self.profile))
        second = self._trace(lambda: self.values["selected_profile"](self.profile))
        self.assertEqual(first[0], second[0])
        self.assertIsNot(first[1][0], second[1][0])
        self.assertIsNot(first[3][0], second[3][0])
        self.assertIsNot(first[3][0].physical, second[3][0].physical)
        self.assertTrue(first[1][0].is_closed() and second[1][0].is_closed())

    def test_three_dispatch_bodies_and_a9_load_predecessor_selection_remain_original(self):
        from types import FunctionType
        for operation in ("retained_reader", "retained_graph", "bind_graph"):
            actual = getattr(self.actual_view, operation)
            expected = current._bridge_code(current.policy_binding.EXECUTED_SOURCE,
                current.policy_binding.__file__, "bridge_view.<locals>." + operation)
            self.assertEqual(outer.LOADED._code_shape(actual.__code__),
                             outer.LOADED._code_shape(expected))
            self.assertIsNone(actual.__defaults__)
            self.assertIsNone(actual.__kwdefaults__)
            cells = dict(zip(actual.__code__.co_freevars,
                (cell.cell_contents for cell in actual.__closure__), strict=True))
            self.assertEqual(set(cells), {"base", "original_profile"})
            self.assertIs(cells["original_profile"], self.values["selected_profile"])
        self.assertIn("_bridge_scoped_call", self.actual_view.load_profile.__code__.co_names)
        self.assertIn("_bridge_scoped_call", self.actual_view.predecessors.__code__.co_names)
        cells = dict(zip(self.actual_view.load_profile.__code__.co_freevars,
            (cell.cell_contents for cell in self.actual_view.load_profile.__closure__), strict=True))
        self.assertEqual(current._bridge_layers(cells["layers"][0], cells["reader"]),
                         cells["layers"])
        original = self.values["profile"]
        self.assertIs(type(original), FunctionType)
        self.assertIsNone(original.__closure__)
        self.assertEqual(current._checked_module(
            current, lambda name: (current.ROOT / name).read_bytes()),
            current.EXECUTED_SOURCE)

    def test_owner_closes_before_actual_retained_reader_consumes_the_callback(self):
        import sys
        owners, callbacks = [], []
        def observe(frame, event, argument):
            if event == "call" and frame.f_code is current._ProfileOperationOwner.close.__code__:
                owners.append(frame.f_locals["self"])
        def read(name):
            callbacks.append(name)
            self.assertEqual(len(owners), 1)
            self.assertTrue(owners[0].is_closed())
            self.assertIsNone(owners[0].selected)
            raise RuntimeError("finite original retained reader dispatch stop")
        previous = sys.getprofile()
        sys.setprofile(observe)
        try:
            with self.assertRaisesRegex(RuntimeError,
                    "^finite original retained reader dispatch stop$"):
                self.actual_view.retained_reader(read, profile=self.profile)
        finally:
            sys.setprofile(previous)
        self.assertTrue(callbacks)
        self.assertEqual(owners[0].calls, 3)

    def test_later_profile_comparison_failure_closes_without_returning_partial_profile(self):
        import sys
        bad = deepcopy(self.profile)
        bad["publication_policy_selection"]["complete_relation_edges"] -= 1
        owners = []
        def observe(frame, event, argument):
            if event == "call" and frame.f_code is current._ProfileOperationOwner.close.__code__:
                owners.append(frame.f_locals["self"])
        previous = sys.getprofile()
        sys.setprofile(observe)
        try:
            with self.assertRaisesRegex(ValueError,
                    "complete current publication policy bridge selection differs"):
                self.values["selected_profile"](bad)
        finally:
            sys.setprofile(previous)
        self.assertEqual(len(owners), 1)
        self.assertTrue(owners[0].is_closed())
        self.assertEqual(owners[0].calls, 2)
        self.assertEqual(owners[0].root_builds, 1)
        self.assertIsNone(owners[0].selected)

    def test_incomplete_profile_refuses_before_any_root_and_still_closes(self):
        import sys
        owners = []
        def observe(frame, event, argument):
            if event == "call" and frame.f_code is current._ProfileOperationOwner.close.__code__:
                owners.append(frame.f_locals["self"])
        previous = sys.getprofile()
        sys.setprofile(observe)
        try:
            with self.assertRaisesRegex(ValueError,
                    "explicit current publication policy bridge selection required"):
                self.values["selected_profile"]({})
        finally:
            sys.setprofile(previous)
        self.assertEqual(len(owners), 1)
        self.assertTrue(owners[0].is_closed())
        self.assertEqual((owners[0].calls, owners[0].root_builds), (0, 0))

    def test_root_and_callback_cannot_be_substituted_or_shared_into_this_operation(self):
        owner = self._owner()
        try:
            for root, read in (
                    (current.ROOT.parent, None),
                    (current.ROOT, lambda name: (current.ROOT / name).read_bytes())):
                with self.subTest(root=str(root), has_read=read is not None):
                    with self.assertRaisesRegex(ValueError,
                            "publication profile cannot reuse another root or callback"):
                        owner.acquire_root(root, read)
                    self.assertEqual((owner.calls, owner.root_builds), (0, 0))
        finally:
            owner.close()
        self.assertTrue(owner.is_closed())

    def test_same_loaded_root_class_mutation_refuses_before_factory_or_method_execution(self):
        owner = self._owner()
        calls = []
        def changed(*args, **kwargs):
            calls.append((args, kwargs))
        try:
            for name in ("__init__", "read", "verify"):
                with self.subTest(method=name):
                    with patch.object(owner.factory, name, changed):
                        with self.assertRaisesRegex(ValueError,
                                "complete publication profile class/function/namespace changed"):
                            owner.acquire_root()
                    self.assertEqual(calls, [])
                    self.assertEqual((owner.calls, owner.root_builds), (0, 0))
                    owner.verify()
        finally:
            owner.close()

    def test_private_root_view_function_mutation_refuses_before_construction(self):
        owner = self._owner()
        calls = []
        rooted = owner.function.__globals__["root_binding"]
        def changed(*args, **kwargs):
            calls.append((args, kwargs))
        try:
            with patch.object(rooted, "retained_bridge_profile", changed):
                with self.assertRaisesRegex(ValueError,
                        "complete publication profile class/function/namespace changed"):
                    owner.acquire_root()
            self.assertEqual(calls, [])
            self.assertEqual((owner.calls, owner.root_builds), (0, 0))
            owner.verify()
        finally:
            owner.close()

    def test_warm_owner_keeps_three_acquire_limit_and_checks_actual_capture_callback(self):
        owner = self._owner()
        try:
            first = owner.acquire_root()
            self.assertIs(owner.acquire_root(), first)
            original_take = first.take
            observed = []
            def changed(name):
                observed.append(name)
                return b"not the physical source"
            first.take = changed
            try:
                with self.assertRaisesRegex(ValueError,
                        "complete publication profile Root/capture/source maps changed"):
                    owner.acquire_root()
            finally:
                first.take = original_take
            self.assertEqual(observed, [])
            self.assertIs(owner.acquire_root(), first)
            with self.assertRaisesRegex(ValueError,
                    "complete publication profile constructor inventory exceeded"):
                owner.acquire_root()
            self.assertEqual((owner.calls, owner.root_builds), (3, 1))
            owner.verify()
        finally:
            owner.close()
        with self.assertRaisesRegex(ValueError, "publication profile owner is closed"):
            owner.acquire_root()

    def test_constructor_failure_closes_after_the_original_guard_rejects_changed_body(self):
        import sys
        owners, calls = [], []
        root_class = current._root_input_namespace()["CurrentPublicationRootInputs"]
        original = root_class.__init__
        changed_once = False
        def changed(*args, **kwargs):
            calls.append((args, kwargs))
        def observe(frame, event, argument):
            nonlocal changed_once
            if event == "call" and frame.f_code is current._ProfileOperationOwner.acquire_root.__code__:
                if not changed_once:
                    root_class.__init__ = changed
                    changed_once = True
            if event == "call" and frame.f_code is current._ProfileOperationOwner.close.__code__:
                owners.append(frame.f_locals["self"])
        previous = sys.getprofile()
        sys.setprofile(observe)
        try:
            with self.assertRaisesRegex(ValueError,
                    "complete publication profile class/function/namespace changed"):
                self.values["selected_profile"](self.profile)
        finally:
            sys.setprofile(previous)
            root_class.__init__ = original
        self.assertTrue(changed_once)
        self.assertEqual(calls, [])
        self.assertEqual(len(owners), 1)
        self.assertTrue(owners[0].is_closed())
        self.assertEqual((owners[0].calls, owners[0].root_builds), (0, 0))
        self.assertIsNone(owners[0].selected)



class CurrentSourceGenerationConstructionSourceTests(unittest.TestCase):
    """One real initializer construction; no new native qualification is implied."""

    @staticmethod
    def _observe(input_type, read=None):
        import sys
        from tools import hia_current_prepare_c6_source_generation_binding as binding
        owners, roots, calls = [], [], {"predecessors": 0, "capture": 0}
        def observe(frame, event, argument):
            if event == "return" and frame.f_code is binding._SourceGenerationOwner.__init__.__code__:
                owners.append(frame.f_locals["self"])
            if event == "return" and frame.f_code is replay.RootInputs.__init__.__code__:
                value = frame.f_locals["self"]
                if hasattr(value, "source_generation") and hasattr(value, "expected"):
                    roots.append(value)
            if event == "call" and frame.f_code is generation.source_predecessors.__code__:
                calls["predecessors"] += 1
            if event == "call" and frame.f_code is generation.capture_source_generation.__code__:
                calls["capture"] += 1
        old = sys.getprofile()
        value = error = None
        sys.setprofile(observe)
        try:
            try:
                value = input_type(current.ROOT, read)
            except ValueError as caught:
                error = caught
        finally:
            sys.setprofile(old)
        return {"value": value, "error": error, "owners": owners,
                "roots": roots, "calls": calls}

    @classmethod
    def setUpClass(cls):
        from tools import hia_current_prepare_c6_source_generation_binding as binding
        cls.binding = binding
        cls.actual = cls._observe(binding.CurrentPrepareSourceGenerationInputs)
        if len(cls.actual["roots"]) != 1 or len(cls.actual["owners"]) != 1:
            raise AssertionError("actual initializer did not reach its one complete component")
        selected = cls.actual["roots"][0]
        physical = binding.physical_evidence
        record = physical._REPORT_VALUE
        cls.report_binding_matches = (
            record["source_binding"] == selected.record()
            and record["observer"] == replay.pin(selected.read(replay.OBSERVER))
            and record["binding"] == replay.pin(selected.read(replay.SELF))
            and record["retained_constructor"] == replay.ENGINE_PIN
            and record["component_constructor"] == replay.COMPONENT_CONSTRUCTOR_PIN)
        cls.expected_report_refusal = (
            None if cls.report_binding_matches else
            "current publication root: complete current source author or construction binding differs")
        if cls.report_binding_matches:
            # Equal author metadata does not grant the earlier report to new
            # physical bytes. Follow the original consumer's ordered inventory
            # and pin check so that the producer requires its exact refusal.
            source_root = Path(record["source_root"])
            captures = {Path(name).relative_to(source_root).as_posix(): row
                        for name, row in record["input_captures"].items()
                        if Path(name).is_relative_to(source_root)}
            if not (len(captures) == physical.SOURCE_CAPTURE_COUNT
                    and set(captures) == set(record["source_inputs"])
                    and set(selected.captures) <= set(captures)):
                raise AssertionError("complete physical report input inventory differs")
            for name, row in captures.items():
                recorded_pin = {key: row[key] for key in ("bytes", "sha256")}
                if not (record["source_inputs"][name] == recorded_pin
                        and len(row["physical_stamp"]) == 9
                        and row["physical_stamp"][5] == 1
                        and row["physical_stamp"][6] == row["bytes"]):
                    raise AssertionError("complete retained physical input row differs: " + name)
                if replay.pin(selected.read(name)) != recorded_pin:
                    cls.report_binding_matches = False
                    cls.expected_report_refusal = (
                        "current publication root: actual source differs from the newly recorded physical input: " + name)
                    break

    def _check_outcome(self, observed):
        if self.report_binding_matches:
            self.assertIsNone(observed["error"])
            self.assertIsNotNone(observed["value"])
            observed["value"].verify()
        else:
            # A producer source has no receipt from its own future native run.
            # Its real construction is still exercised, and the original
            # consumer must refuse the earlier report at the unchanged guard.
            self.assertIs(type(observed["error"]), ValueError)
            self.assertEqual(str(observed["error"]), self.expected_report_refusal)
            self.assertIsNone(observed["value"])
        self.assertTrue(all(owner.is_closed() for owner in observed["owners"]))

    @staticmethod
    def _retained_selector_source(binding):
        from hashlib import sha256
        raw = binding.EXECUTED_SOURCE.decode()
        begin = raw.index("\ndef _default_physical_callback(")
        end = raw.index("\ndef _input_class():", begin)
        raw = raw[:begin] + raw[end:]
        edits = (
            ("from copy import deepcopy\n", ""),
            ("from types import FunctionType, MethodType", "from types import FunctionType"),
            ("from tools import hia_native_final_release_prepare as _ordinary_release\n", ""),
            ("'_source_generation_owner.predecessors(self.read, _author_memo=_source_author_memo)'",
             "'generation.source_predecessors(self.read, _author_memo=_source_author_memo)'"),
            ("'_source_generation_owner.checked_record(self.read, _author_memo=_source_author_memo)'",
             "'physical_evidence.checked_record(self.read, _author_memo=_source_author_memo)'"),
            ("'_source_generation_owner.capture(self.read, selection, _author_memo=_source_author_memo)'",
             "'generation.capture_source_generation(self.read, selection, _author_memo=_source_author_memo)'"),
            ("            owner = None\n", ""),
            ("                owner = _SourceGenerationOwner(self, memo, read_argument=read)\n", ""),
            ("                private = dict(original.__globals__, _source_author_memo=memo,\n"
             "                               _source_generation_owner=owner)",
             "                private = dict(original.__globals__, _source_author_memo=memo)"),
            ("                require(owner.phase in (\"captured\", \"legacy-captured\"),\n"
             "                        \"complete source-generation initializer did not finish its original phases\")\n", ""),
            ("                try:\n"
             "                    if owner is not None:\n"
             "                        owner.close()\n"
             "                finally:\n"
             "                    memo.close()",
             "                memo.close()"),
        )
        for before, after in edits:
            if raw.count(before) != 1:
                raise AssertionError("complete retained selector inverse is not unique")
            raw = raw.replace(before, after, 1)
        result = raw.encode()
        if len(result) != 5067 or sha256(result).hexdigest() != \
                "bd1df4d0e8e913654ce9cade6108a2fa5fadfe8bc3d4b005c150ccf5a980811e":
            raise AssertionError("complete original selector bytes changed")
        return result

    def _warm(self):
        reader = self.binding.previous.CurrentPrepareInputs(current.ROOT)
        memo = generation._SourceAuthorMemo()
        owner = self.binding._SourceGenerationOwner(reader, memo)
        try:
            owner.predecessors(reader.read, _author_memo=memo)
        except BaseException:
            try:
                owner.close()
            finally:
                memo.close()
            raise
        self.assertEqual(owner.mode, "shared")
        return reader, memo, owner

    def _close(self, memo, owner):
        try:
            if not owner.is_closed():
                owner.close()
        finally:
            if not memo.is_closed():
                memo.close()

    def test_actual_initializer_owns_one_derivation_and_one_complete_component(self):
        self._check_outcome(self.actual)
        owner, selected = self.actual["owners"][0], self.actual["roots"][0]
        self.assertEqual(self.actual["calls"], {"predecessors": 1, "capture": 1})
        self.assertEqual((owner.mode, owner.component_builds, owner.predecessor_adoptions),
                         ("shared", 1, 1))
        self.assertIsNone(owner.component)
        self.assertIsNone(owner.partial)
        self.assertIsNone(owner._component_owners)
        self.assertIsNone(owner._evidence_namespace)
        self.assertIsNone(owner.default_callback)
        value = selected.record()
        self.assertFalse(value["native_execution_claimed"])
        self.assertFalse(value["historical_qualification_transferred"])
        self.assertFalse(value["serialized_evidence_is_execution_authority"])
        selected.verify()

    def test_complete_retained_selector_and_original_component_body_are_reversible(self):
        import ast
        from hashlib import sha256
        original = self._retained_selector_source(self.binding)
        ast.parse(original)
        raw = replay.EXECUTED_SOURCE.decode()
        changes = (
            ("    def __init__(self, read=None, *, _author_memo=None, _source_owner=None):\n"
             "        if _source_owner is not None:\n"
             "            from tools import hia_current_prepare_c6_source_generation_binding as source_binding\n"
             "            require(type(_source_owner) is source_binding._SourceGenerationOwner,\n"
             "                    \"one explicit current source-generation construction is required\")\n"
             "            _source_owner._component_start(_author_memo)\n"
             "        self.take =",
             "    def __init__(self, read=None, *, _author_memo=None):\n"
             "        self.take ="),
            ("            if _source_owner is None:\n"
             "                self.native_predecessors, self.native_reference = generation.source_predecessors(\n"
             "                    self.read, _author_memo=memo)\n"
             "            else:\n"
             "                self.native_predecessors, self.native_reference = _source_owner.component_predecessors(\n"
             "                    self, memo)",
             "            self.native_predecessors, self.native_reference = generation.source_predecessors(\n"
             "                self.read, _author_memo=memo)"),
        )
        for before, after in changes:
            self.assertEqual(raw.count(before), 1)
            raw = raw.replace(before, after, 1)
        self.assertEqual(len(raw.encode()), 57306)
        self.assertEqual(sha256(raw.encode()).hexdigest(),
                         "3b9ea916be7400d033b4a0102baca9014ab43e664fe7c645d2896ccc6e7505c3")
        ast.parse(raw)
        for module in (self.binding, replay):
            self.assertEqual(outer._checked_ndu_module(
                module, lambda name: (current.ROOT / name).read_bytes()), module.EXECUTED_SOURCE)

    def test_external_callback_retains_the_whole_original_order_and_result(self):
        from types import CodeType, FunctionType
        original = self._retained_selector_source(self.binding)
        compiled = compile(original, self.binding.__file__, "exec",
                           dont_inherit=True, optimize=__import__("sys").flags.optimize)
        codes = [code for code in compiled.co_consts
                 if type(code) is CodeType and code.co_name == "_input_class"]
        self.assertEqual(len(codes), 1)
        reference_type = FunctionType(codes[0], vars(self.binding))()
        actual_reads, reference_reads = [], []
        def actual_read(name):
            actual_reads.append(name)
            return (current.ROOT / name).read_bytes()
        def reference_read(name):
            reference_reads.append(name)
            return (current.ROOT / name).read_bytes()
        actual = self._observe(self.binding.CurrentPrepareSourceGenerationInputs, actual_read)
        reference = self._observe(reference_type, reference_read)
        self._check_outcome(actual)
        self._check_outcome(reference)
        self.assertEqual(actual_reads, reference_reads)
        self.assertEqual(actual["calls"], reference["calls"])
        self.assertEqual(actual["calls"]["predecessors"], 2)
        self.assertEqual(actual["calls"]["capture"], 2 if self.report_binding_matches else 1)
        self.assertEqual(len(actual["owners"]), 1)
        self.assertEqual(actual["owners"][0].mode, "legacy")
        self.assertEqual(actual["owners"][0].component_builds, 0)
        self.assertEqual(actual["roots"][0].record(), reference["roots"][0].record())

    def test_second_actual_initializer_has_an_independent_closed_owner_and_capture(self):
        other = self._observe(self.binding.CurrentPrepareSourceGenerationInputs)
        self._check_outcome(other)
        self.assertEqual(other["calls"], {"predecessors": 1, "capture": 1})
        self.assertIsNot(self.actual["owners"][0], other["owners"][0])
        self.assertIsNot(self.actual["roots"][0], other["roots"][0])
        self.assertIsNot(self.actual["owners"][0].memo, other["owners"][0].memo)
        self.assertIsNot(self.actual["roots"][0].constructor_inputs.physical,
                         other["roots"][0].constructor_inputs.physical)
        self.assertEqual(self.actual["roots"][0].record(), other["roots"][0].record())

    def test_closed_owner_cannot_supply_predecessors_inputs_or_captured_data(self):
        owner = self.actual["owners"][0]
        read = owner.reader.read
        operations = (
            lambda: owner.predecessors(read, _author_memo=owner.memo),
            lambda: owner.checked_record(read, _author_memo=owner.memo),
            lambda: owner.component_inputs(read, _author_memo=owner.memo),
            lambda: owner.component_predecessors(self.actual["roots"][0], owner.memo),
            lambda: owner.capture(read, {}, _author_memo=owner.memo),
        )
        for operation in operations:
            with self.subTest(operation=operations.index(operation)):
                with self.assertRaisesRegex(ValueError,
                        "source-generation construction is closed or failed"):
                    operation()

    def test_manifest_guard_still_precedes_the_actual_component_constructor(self):
        reader, memo, owner = self._warm()
        physical = self.binding.physical_evidence
        try:
            self.assertEqual(owner.component_builds, 0)
            with patch.object(physical, "_manifest_raw", physical._manifest_raw + b"\n"):
                with self.assertRaisesRegex(ValueError,
                        "complete c6 evidence manifest or actual consumer differs"):
                    owner.checked_record(reader.read, _author_memo=memo)
            self.assertEqual((owner.component_builds, owner.predecessor_adoptions), (0, 0))
            self.assertTrue(owner.failed)
        finally:
            self._close(memo, owner)
        self.assertTrue(owner.is_closed())

    def test_loaded_component_method_mutations_refuse_before_any_factory(self):
        reader, memo, owner = self._warm()
        calls = []
        def changed(*args, **kwargs):
            calls.append((args, kwargs))
        try:
            for name in ("__init__", "read", "verify"):
                with self.subTest(method=name):
                    with patch.object(replay.RootInputs, name, changed):
                        with self.assertRaisesRegex(ValueError,
                                "complete source-generation class/function/namespace changed"):
                            owner.checked_record(reader.read, _author_memo=memo)
                    self.assertEqual(calls, [])
                    self.assertEqual(owner.component_builds, 0)
                    owner._verify()
        finally:
            self._close(memo, owner)

    def test_default_callback_mutation_and_foreign_component_owner_refuse(self):
        reader, memo, owner = self._warm()
        original = reader.take.__defaults__
        try:
            reader.take.__defaults__ = (None,)
            with self.assertRaisesRegex(ValueError,
                    "retained default physical callback identity changed"):
                owner.checked_record(reader.read, _author_memo=memo)
            self.assertEqual(owner.component_builds, 0)
        finally:
            reader.take.__defaults__ = original
            self._close(memo, owner)
        with self.assertRaisesRegex(ValueError,
                "one explicit current source-generation construction is required"):
            replay.RootInputs(_source_owner=object())

    def test_mutable_predecessor_data_refuses_before_component_construction(self):
        reader, memo, owner = self._warm()
        name = next(iter(owner.predecessors_value))
        before = owner.predecessors_value[name]
        try:
            owner.predecessors_value[name] = before + b"\n"
            with self.assertRaisesRegex(ValueError,
                    "complete source-generation predecessor data changed"):
                owner.checked_record(reader.read, _author_memo=memo)
            self.assertEqual(owner.component_builds, 0)
        finally:
            owner.predecessors_value[name] = before
            self._close(memo, owner)

    def test_original_callback_exception_closes_owner_and_memo_without_partial_output(self):
        import sys
        owners = []
        physical = self.binding.physical_evidence
        def read(name):
            if name == physical.MANIFEST:
                raise RuntimeError("finite original physical-manifest callback refusal")
            return (current.ROOT / name).read_bytes()
        def observe(frame, event, argument):
            if event == "return" and frame.f_code is self.binding._SourceGenerationOwner.__init__.__code__:
                owners.append(frame.f_locals["self"])
        old = sys.getprofile()
        sys.setprofile(observe)
        try:
            with self.assertRaisesRegex(RuntimeError,
                    "^finite original physical-manifest callback refusal$"):
                self.binding.CurrentPrepareSourceGenerationInputs(current.ROOT, read)
        finally:
            sys.setprofile(old)
        self.assertEqual(len(owners), 1)
        self.assertTrue(owners[0].is_closed())
        self.assertTrue(owners[0].memo.is_closed())
        self.assertEqual(owners[0].mode, "legacy")
        self.assertTrue(owners[0].failed)
        self.assertEqual(owners[0].component_builds, 0)
        self.assertIsNone(owners[0].component)
        self.assertIsNone(owners[0]._evidence_namespace)

    def test_owner_construction_exception_still_closes_the_actual_author_memo(self):
        import sys
        memos, calls = [], []
        component_calls = []
        def refuse(reader, anchor=None):
            calls.append((reader, anchor))
            raise RuntimeError("finite actual construction binding refusal")
        def observe(frame, event, argument):
            if event == "return" and frame.f_code is generation._SourceAuthorMemo.__init__.__code__:
                memos.append(frame.f_locals["self"])
            if event == "call" and frame.f_code is replay.RootInputs.__init__.__code__:
                component_calls.append(frame.f_locals["self"])
        old = sys.getprofile()
        sys.setprofile(observe)
        try:
            with patch.object(self.binding, "_source_generation_bindings", refuse):
                with self.assertRaisesRegex(RuntimeError,
                        "^finite actual construction binding refusal$"):
                    self.binding.CurrentPrepareSourceGenerationInputs(current.ROOT)
        finally:
            sys.setprofile(old)
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(memos), 1)
        self.assertTrue(memos[0].is_closed())
        self.assertEqual(component_calls, [])

    def test_same_shaped_foreign_namespace_and_explicit_callback_keep_the_original_path(self):
        from types import FunctionType
        original = self.binding.previous.CurrentPrepareInputs.__init__
        namespace = dict(original.__globals__)
        initialize = FunctionType(original.__code__, namespace, original.__name__,
                                  original.__defaults__, original.__closure__)
        initialize.__kwdefaults__ = original.__kwdefaults__
        alias = type("ForeignNamespaceInputs", (self.binding.previous.CurrentPrepareInputs,),
                     {"__init__": initialize})
        for input_type, explicit in ((alias, False),
                (self.binding.previous.CurrentPrepareInputs, True)):
            with self.subTest(foreign_namespace=not explicit, explicit_callback=explicit):
                reader = input_type(current.ROOT)
                reference = current._bridge_code(self.binding.previous.EXECUTED_SOURCE,
                    self.binding.previous.__file__, "CurrentPrepareInputs.__init__.<locals>.<lambda>")
                self.assertEqual(outer.LOADED._code_shape(reader.take.__code__),
                                 outer.LOADED._code_shape(reference))
                if not explicit:
                    self.assertIs(reader.take.__globals__, namespace)
                    self.assertIsNot(namespace, vars(self.binding.previous))
                argument = reader.take if explicit else None
                self.assertIsNone(self.binding._default_physical_callback(reader, argument))
                memo = generation._SourceAuthorMemo()
                owner = self.binding._SourceGenerationOwner(reader, memo, read_argument=argument)
                try:
                    old, report = owner.predecessors(reader.read, _author_memo=memo)
                    self.assertEqual(owner.mode, "legacy")
                    self.assertTrue(old)
                    self.assertTrue(report)
                    self.assertEqual((owner.component_builds, owner.predecessor_adoptions), (0, 0))
                    self.assertIsNone(owner.guard)
                finally:
                    self._close(memo, owner)
                self.assertTrue(owner.is_closed())
                self.assertTrue(memo.is_closed())



class CurrentAuthorSnapshotComparisonSourceTests(unittest.TestCase):
    """Exact differential comparison, with every original inspection retained."""

    @classmethod
    def setUpClass(cls):
        from tools import hia_current_prepare_c6_source_generation_binding as binding
        cls.binding = binding

    def _frozen(self, value):
        held = []
        frozen = generation._author_value(value, set(), held)
        return frozen, held

    def _agree(self, value, frozen, expected=None):
        original = generation._author_value(value, set(), []) == frozen
        actual = self.binding._author_snapshot_matches(value, frozen)
        self.assertIs(type(actual), bool)
        self.assertEqual(actual, original)
        if expected is not None:
            self.assertIs(actual, expected)

    def test_every_original_value_kind_and_recursive_shape_has_exact_comparison(self):
        import re, sys
        def function(value=1, *, named=None):
            return value
        class Values:
            scalar = 3
            @staticmethod
            def static():
                return 1
            @classmethod
            def class_method(cls):
                return cls.scalar
            @property
            def property_value(self):
                return self.scalar
        cyclic_list = [1]
        cyclic_list.append(cyclic_list)
        cyclic_dict = {"value": 1}
        cyclic_dict["cycle"] = cyclic_dict
        shared = [1, {"word": b"bytes"}]
        values = (None, False, 1, "text", b"bytes", 0.0, -0.0,
                  float("inf"), float("-inf"), float("nan"), (), [],
                  {"a": 1, "b": [2, 3]}, {1, 2}, frozenset({1, 2}),
                  function, Values, vars(Values)["static"], vars(Values)["class_method"],
                  vars(Values)["property_value"], sys, re.compile("a+"), function.__code__,
                  object(), cyclic_list, cyclic_dict, (shared, shared))
        for index, value in enumerate(values):
            with self.subTest(index=index, kind=type(value).__name__):
                frozen, held = self._frozen(value)
                self._agree(value, frozen, True)
                self._agree((value,), frozen, False)
                self.assertIs(type(held), list)

    def test_equal_replacement_containers_and_order_changes_follow_original_domain(self):
        value = {"first": [1, 2], "second": {"word": b"v"}}
        frozen, held = self._frozen(value)
        self._agree({"first": [1, 2], "second": {"word": b"v"}}, frozen, True)
        self._agree({"second": {"word": b"v"}, "first": [1, 2]}, frozen, False)
        value["first"][1] = 7
        self._agree(value, frozen, False)
        value["first"][1] = 2
        self._agree(value, frozen, True)
        value["second"]["new"] = None
        self._agree(value, frozen, False)
        reflections = []
        def original_type_lookup(item):
            reflections.append(type(item))
            return type(item)
        equivalent = {"first": [1, 2], "second": {"word": b"v"}}
        with patch.object(generation, "type", original_type_lookup, create=True):
            self.assertTrue(self.binding._author_snapshot_matches(equivalent, frozen))
            self.assertTrue(reflections)
            self._agree(equivalent, frozen, True)
        self.assertTrue(held)

    def test_function_code_defaults_keyword_defaults_and_closure_are_reobserved(self):
        def factory():
            captured = ["initial"]
            def function(value=1, *, flag=None):
                return value, flag, captured
            return function, captured
        function, captured = factory()
        frozen, held = self._frozen(function)
        self._agree(function, frozen, True)
        original_defaults = function.__defaults__
        function.__defaults__ = (2,)
        self._agree(function, frozen, False)
        function.__defaults__ = original_defaults
        function.__kwdefaults__["flag"] = True
        self._agree(function, frozen, False)
        function.__kwdefaults__["flag"] = None
        captured.append("changed")
        self._agree(function, frozen, False)
        captured.pop()
        self._agree(function, frozen, True)
        def replacement_factory():
            captured = []
            def changed(value=1, *, flag=None):
                return captured, flag, value
            return changed
        original_code = function.__code__
        function.__code__ = replacement_factory().__code__
        self._agree(function, frozen, False)
        function.__code__ = original_code
        self._agree(function, frozen, True)
        self.assertTrue(held)

    def test_class_attributes_properties_and_method_code_keep_complete_domain(self):
        class Parent:
            marker = "parent"
        class Subject(Parent):
            scalar = 7
            def method(self):
                return self.scalar
            @property
            def item(self):
                return self.scalar
        frozen, held = self._frozen(Subject)
        Subject.scalar = 8
        self._agree(Subject, frozen, False)
        Subject.scalar = 7
        Subject.extra = 1
        self._agree(Subject, frozen, False)
        del Subject.extra
        self._agree(Subject, frozen, True)
        original_code = Subject.method.__code__
        Subject.method.__code__ = (lambda self: 9).__code__
        self._agree(Subject, frozen, False)
        Subject.method.__code__ = original_code
        original_property = Subject.item
        Subject.item = property(lambda self: 10)
        self._agree(Subject, frozen, False)
        Subject.item = original_property
        self._agree(Subject, frozen, True)
        del Subject.scalar
        self._agree(Subject, frozen, False)
        self.assertTrue(held)

    def test_later_empty_cell_error_is_not_hidden_by_an_earlier_mismatch(self):
        def factory():
            captured = "present"
            def function():
                return captured
            return function
        function = factory()
        value = [1, function]
        frozen, held = self._frozen(value)
        value[0] = 2
        del function.__closure__[0].cell_contents
        with self.assertRaises(ValueError) as expected:
            generation._author_value(value, set(), [])
        with self.assertRaises(type(expected.exception)) as actual:
            self.binding._author_snapshot_matches(value, frozen)
        self.assertEqual(str(actual.exception), str(expected.exception))
        self.assertTrue(held)

    def _owner(self):
        reader = self.binding.previous.CurrentPrepareInputs(current.ROOT)
        memo = generation._SourceAuthorMemo()
        return reader, memo, self.binding._SourceGenerationOwner(reader, memo)

    def _close(self, memo, owner):
        try:
            owner.take = None
            owner.close()
        finally:
            memo.close()

    def test_real_owner_rejects_comparator_or_original_body_change_before_any_read(self):
        reader, memo, owner = self._owner()
        calls = []
        def read(name):
            calls.append(name)
            raise AssertionError("no physical callback is permitted before the owner guard")
        def replacement(*args, **kwargs):
            return True
        matcher = self.binding._author_snapshot_matches
        original = generation._author_value
        try:
            owner._open()
            for function, attribute, value in (
                    (matcher, "__code__", replacement.__code__),
                    (matcher, "__defaults__", ((),)),
                    (matcher, "__kwdefaults__", {"foreign": 1}),
                    (original, "__code__", replacement.__code__)):
                with self.subTest(function=function.__name__, attribute=attribute):
                    owner.take = read
                    before = getattr(function, attribute)
                    try:
                        setattr(function, attribute, value)
                        with self.assertRaisesRegex(ValueError,
                                "^current prepare compiler binding: complete source-generation snapshot comparator changed$"):
                            owner._observe_predecessor("not-read")
                    finally:
                        setattr(function, attribute, before)
                        owner.take = None
                    self.assertIs(getattr(function, attribute), before)
                    self.assertEqual(calls, [])
                    owner._open()
        finally:
            self._close(memo, owner)
        self.assertTrue(owner.is_closed() and memo.is_closed())

    def test_real_owner_reobserves_all_namespace_and_class_fields_before_callback(self):
        reader, memo, owner = self._owner()
        calls = []
        def read(name):
            calls.append(name)
            raise AssertionError("changed owner must refuse before physical I/O")
        try:
            owner._open()
            owner.take = read
            with patch.object(self.binding, "snapshot_foreign_field", 7, create=True):
                with self.assertRaisesRegex(ValueError,
                        "complete source-generation class/function/namespace changed$"):
                    owner._observe_predecessor("not-read")
            with patch.object(type(reader), "read", read):
                with self.assertRaisesRegex(ValueError,
                        "complete source-generation class/function/namespace changed$"):
                    owner._observe_predecessor("not-read")
            with patch.object(generation, "FunctionType", str):
                with self.assertRaisesRegex(ValueError,
                        "complete source-generation class/function/namespace changed$"):
                    owner._observe_predecessor("not-read")
            self.assertEqual(calls, [])
            owner.take = None
            owner._open()
        finally:
            self._close(memo, owner)
        self.assertTrue(owner.is_closed() and memo.is_closed())

    def test_actual_current_source_and_complete_initializer_snapshot_use_original_guard(self):
        self.assertEqual(outer._checked_ndu_module(
            self.binding, lambda name: (current.ROOT / name).read_bytes()),
            self.binding.EXECUTED_SOURCE)
        reader = self.binding.CurrentPrepareSourceGenerationInputs.__new__(
            self.binding.CurrentPrepareSourceGenerationInputs)
        value = self.binding._source_generation_bindings(reader)
        frozen, held = self._frozen(value)
        self._agree(value, frozen, True)
        value[1][0]["__name__"] = "changed private namespace"
        self._agree(value, frozen, False)
        self._agree(self.binding._source_generation_bindings(reader), frozen, True)
        self.assertTrue(held)


class CurrentAuthorLeafSnapshotComparisonSourceTests(unittest.TestCase):
    """The new leaves reduce only duplicate authoring in one complete read."""

    _INVERSE_EDITS = (
        ("    traversal: later inspection exceptions keep their original order. Sets,\n    cycles and opaque values use the original snapshot implementation.\n", "    traversal: later inspection exceptions keep their original order. Closed\n    identity/recursive leaves keep their strong reference and exact left-hand\n    tuple comparison. Sets, floats and reflective cases retain the original.\n"),
        ("    for name, expected in lookups:\n        actual = original_globals[name] if name in original_globals else original_builtins.get(name)\n        if actual is not expected:\n            return original(value, set_kind(), held) == before\n\n    def compare(actual, frozen, seen):\n        kind = kind_of(actual)\n", "    original_state = (original.__code__, original.__defaults__,\n                      original.__kwdefaults__, original.__closure__)\n\n    def reflection_unchanged():\n        if original.__code__ is not original_state[0] \\\n                or original.__defaults__ is not original_state[1] \\\n                or original.__kwdefaults__ is not original_state[2] \\\n                or original.__closure__ is not original_state[3]:\n            return False\n        for name, expected in lookups:\n            actual = original_globals[name] if name in original_globals else original_builtins.get(name)\n            if actual is not expected:\n                return False\n        return True\n\n    if not reflection_unchanged():\n        return original(value, set_kind(), held) == before\n    leaf_reflection_current = True\n    custom_author_seen = False\n\n    def retained(actual, frozen, seen):\n        nonlocal leaf_reflection_current\n        result = original(actual, seen, held) == frozen\n        # An original set/float/shape fallback can reach reflective values.\n        # Recheck after its complete comparison, without retaining a result.\n        leaf_reflection_current = not custom_author_seen and reflection_unchanged()\n        return result\n\n    def compare(actual, frozen, seen):\n        nonlocal leaf_reflection_current, custom_author_seen\n        kind = kind_of(actual)\n        if kind_of(kind) is not kind_of:\n            # A custom metaclass may run code during the original membership\n            # checks. This operation keeps the retained leaf path thereafter.\n            custom_author_seen = True\n            leaf_reflection_current = False\n"),
        ("        if kind is float_kind or identity(actual) in seen:\n            return original(actual, seen, held) == frozen\n", "        if kind is float_kind:\n            return retained(actual, frozen, seen)\n        if identity(actual) in seen:\n            if not leaf_reflection_current or kind_of(frozen) is not tuple_kind \\\n                    or size(frozen) != 3 or kind_of(frozen[0]) is not str_kind \\\n                    or frozen[1] is not kind or kind_of(frozen[2]) is not int_kind:\n                return retained(actual, frozen, seen)\n            held.append(actual)\n            return (\"recursive\", kind, identity(actual)) == frozen\n"),
        ("        return original(actual, seen, held) == frozen\n\n    return compare(value, before, set_kind())\n", "        if not leaf_reflection_current or kind is set_kind or kind is frozenset_kind \\\n                or kind_of(frozen) is not tuple_kind or size(frozen) != 3 \\\n                or kind_of(frozen[0]) is not str_kind or frozen[1] is not kind \\\n                or kind_of(frozen[2]) is not int_kind:\n            return retained(actual, frozen, seen)\n        held.append(actual)\n        seen = seen | {identity(actual)}\n        return (\"identity\", kind, identity(actual)) == frozen\n\n    return compare(value, before, set_kind())\n"),
        ("                matched = observed == frozen[6] and matched\n            else:\n", "                matched = observed == frozen[6] and matched\n                leaf_reflection_current = not custom_author_seen and reflection_unchanged()\n            else:\n"),
        ("                return observed == frozen[3] and matched\n            for (name, item), (old_name, old_item) in pair(items.items(), frozen[3], strict=True):\n", "                matched = observed == frozen[3] and matched\n                leaf_reflection_current = not custom_author_seen and reflection_unchanged()\n                return matched\n            for (name, item), (old_name, old_item) in pair(items.items(), frozen[3], strict=True):\n"),
    )

    @classmethod
    def setUpClass(cls):
        from tools import hia_current_prepare_c6_source_generation_binding as binding
        cls.binding = binding

    def _retained_matcher(self):
        import hashlib
        from types import FunctionType
        source = CurrentAuthorParentLeafComparisonSourceTests._predecessor_source(
            self.binding).decode("utf-8")
        for old, new in reversed(self._INVERSE_EDITS):
            self.assertEqual(source.count(new), 1)
            source = source.replace(new, old)
        start = source.index("    def compare(actual, frozen, seen):")
        end = source.index("\n    return compare(value, before, set_kind())", start)
        body = source[start:end]
        selected = "return retained(actual, frozen, seen)"
        original = "return original(actual, seen, held) == frozen"
        self.assertEqual(body.count(selected), 6)
        source = source[:start] + body.replace(selected, original) + source[end:]
        raw = source.encode("utf-8")
        self.assertEqual(len(raw), 34784)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "db0ff79e230bba820773d13dc5dd757a7930fa44b80cf02d15bbe9b00220adb8")
        code = current._bridge_code(raw, self.binding.__file__, "_author_snapshot_matches")
        return FunctionType(code, vars(self.binding), "_author_snapshot_matches",
                            self.binding._author_snapshot_matches.__defaults__)

    def _observe_calls(self, matcher, value, frozen):
        import sys
        calls = []
        original_code = generation._author_value.__code__
        prior = sys.getprofile()
        def observe(frame, event, argument):
            if event == "call" and frame.f_code is original_code:
                calls.append(frame.f_locals["value"])
            if prior is not None:
                prior(frame, event, argument)
        try:
            sys.setprofile(observe)
            result = matcher(value, frozen)
        finally:
            sys.setprofile(prior)
        return result, calls

    def test_opaque_and_recursive_leaves_skip_only_duplicate_authoring(self):
        import sys
        from types import MappingProxyType
        retained = self._retained_matcher()
        selected = self.binding._author_snapshot_matches
        class Opaque:
            def __eq__(self, other):
                raise AssertionError("an opaque instance equality must not be called")
        leaf = Opaque()
        cycle = []
        cycle.extend((cycle, leaf))
        values = (object(), leaf, sys, retained.__code__, len, range(3),
                  MappingProxyType({"key": 1}), object.__str__, cycle)
        held = []
        frozen = generation._author_value(values, set(), held)
        expected, old_calls = self._observe_calls(retained, values, frozen)
        actual, new_calls = self._observe_calls(selected, values, frozen)
        self.assertIs(expected, True)
        self.assertIs(actual, expected)
        self.assertGreater(len(old_calls), 0)
        self.assertEqual(new_calls, [])
        changed = (object(), *values[1:])
        self.assertIs(retained(changed, frozen), False)
        self.assertIs(selected(changed, frozen), False)
        for value in (0.0, -0.0, float("nan"), {1, 2}, frozenset({1, 2})):
            with self.subTest(kind=type(value).__name__):
                old = generation._author_value(value, set(), [])
                expected, old_calls = self._observe_calls(retained, value, old)
                actual, new_calls = self._observe_calls(selected, value, old)
                self.assertIs(actual, expected)
                self.assertGreater(len(old_calls), 0)
                self.assertGreater(len(new_calls), 0)
        events = []
        class ExpectedTag:
            def __eq__(self, other):
                events.append(other)
                raise ValueError("original left tuple comparison")
        mismatched = (ExpectedTag(), type(leaf), id(leaf))
        for matcher in (retained, selected):
            events.clear()
            with self.assertRaisesRegex(ValueError, "^original left tuple comparison$"):
                matcher(leaf, mismatched)
            self.assertEqual(events, ["identity"])
        self.assertTrue(held)

    def test_reflective_fallback_changes_only_unobserved_leaves_and_restores_globals(self):
        retained = self._retained_matcher()
        selected = self.binding._author_snapshot_matches
        namespace = vars(generation)
        absent = object()
        saved = namespace.get("type", absent)
        events = []
        enabled = False
        throwing = False
        def changed_type(value):
            events.append(("type", id(value)))
            return type(value)
        class ReflectiveMeta(type):
            def __eq__(cls, other):
                events.append(("metaclass", id(other)))
                if enabled:
                    namespace["type"] = changed_type
                    if throwing:
                        raise ValueError("original metaclass refusal")
                return type.__eq__(cls, other)
            __hash__ = type.__hash__
        class Reflective(metaclass=ReflectiveMeta):
            pass
        reflective, leaf = Reflective(), object()
        def restore():
            if saved is absent:
                namespace.pop("type", None)
            else:
                namespace["type"] = saved
        def observe(matcher, value, frozen):
            events.clear()
            try:
                try:
                    result = ("return", matcher(value, frozen))
                except ValueError as error:
                    result = ("error", str(error))
                trace = tuple(events)
            finally:
                restore()
            return result, trace
        try:
            # Cover direct, set-contained and both original comprehension
            # fallbacks. A changed reflection affects only later unseen leaves.
            def closure_factory():
                captured = reflective
                def function():
                    return captured
                return function
            class Container:
                item = reflective
            cases = []
            for index, value in enumerate((
                    [reflective, leaf], [{reflective}, leaf],
                    [closure_factory(), leaf], [Container, leaf])):
                enabled = False
                restore()
                frozen = generation._author_value(value, set(), [])
                if index == 2:
                    function_row = frozen[1][0]
                    function_row = (*function_row[:6], ())
                    frozen = (frozen[0], (function_row, frozen[1][1]))
                elif index == 3:
                    class_row = frozen[1][0]
                    class_row = (*class_row[:3], class_row[3][:-1])
                    frozen = (frozen[0], (class_row, frozen[1][1]))
                cases.append((value, frozen, index < 2))
            for value, frozen, expected_value in cases:
                enabled = True
                throwing = False
                expected = observe(retained, value, frozen)
                actual = observe(selected, value, frozen)
                self.assertEqual(actual, expected)
                self.assertEqual(actual[0], ("return", expected_value))
                self.assertIn(("type", id(leaf)), actual[1])
                throwing = True
                expected = observe(retained, value, frozen)
                actual = observe(selected, value, frozen)
                self.assertEqual(actual, expected)
                self.assertEqual(actual[0], ("error", "original metaclass refusal"))
        finally:
            enabled = False
            throwing = False
            restore()
        self.assertIs(namespace.get("type", absent), saved)
        def factory():
            captured = ["present"]
            def function():
                return captured
            return function
        function = factory()
        value = [object(), function]
        frozen = generation._author_value(value, set(), [])
        value[0] = object()
        cell = function.__closure__[0]
        saved_cell = cell.cell_contents
        try:
            del cell.cell_contents
            errors = []
            for matcher in (retained, selected):
                with self.assertRaises(ValueError) as error:
                    matcher(value, frozen)
                errors.append(str(error.exception))
            self.assertEqual(errors[0], errors[1])
        finally:
            cell.cell_contents = saved_cell

class CurrentAuthorParentLeafComparisonSourceTests(unittest.TestCase):
    """Inline only exact builtin primitive children; every other node recurses."""

    _PARENT_EDITS = (('                matched = compare(item, old, nested) and matched\n', '                item_kind = kind_of(item)\n                if item_kind is none_kind or item_kind is bool_kind \\\n                        or item_kind is int_kind or item_kind is str_kind \\\n                        or item_kind is bytes_kind:\n                    matched = (kind_of(old) is tuple_kind and size(old) == 2\n                               and old[0] is item_kind\n                               and old[1] == item) and matched\n                else:\n                    matched = compare(item, old, nested) and matched\n'), ('                matched = compare(key, old_key, nested) and matched\n', '                key_kind = kind_of(key)\n                if key_kind is none_kind or key_kind is bool_kind \\\n                        or key_kind is int_kind or key_kind is str_kind \\\n                        or key_kind is bytes_kind:\n                    matched = (kind_of(old_key) is tuple_kind and size(old_key) == 2\n                               and old_key[0] is key_kind\n                               and old_key[1] == key) and matched\n                else:\n                    matched = compare(key, old_key, nested) and matched\n'), ('                matched = compare(item, old_item, nested) and matched\n', '                item_kind = kind_of(item)\n                if item_kind is none_kind or item_kind is bool_kind \\\n                        or item_kind is int_kind or item_kind is str_kind \\\n                        or item_kind is bytes_kind:\n                    matched = (kind_of(old_item) is tuple_kind and size(old_item) == 2\n                               and old_item[0] is item_kind\n                               and old_item[1] == item) and matched\n                else:\n                    matched = compare(item, old_item, nested) and matched\n'))

    @staticmethod
    def _predecessor_source(binding):
        from hashlib import sha256
        source = CurrentBuiltinFieldRepresentationSourceTests._predecessor_source(binding).decode("utf-8")
        for before, after in reversed(CurrentAuthorParentLeafComparisonSourceTests._PARENT_EDITS):
            if source.count(after) != 1:
                raise AssertionError("complete parent-leaf inverse is not unique")
            source = source.replace(after, before)
        raw = source.encode("utf-8")
        if len(raw) != 37212 or sha256(raw).hexdigest() != \
                "a93bb85fdec02389a998322ff77a5844de08fb53c4393273fc6d9fd48f18dcb0":
            raise AssertionError("complete original A15 snapshot comparator changed")
        return raw

    def _matchers(self):
        from types import FunctionType
        from tools import hia_current_prepare_c6_source_generation_binding as binding
        raw = self._predecessor_source(binding)
        code = current._bridge_code(raw, binding.__file__, "_author_snapshot_matches")
        retained = FunctionType(code, vars(binding), "_author_snapshot_matches",
                                binding._author_snapshot_matches.__defaults__)
        return retained, binding._author_snapshot_matches

    def _observe_comparisons(self, matcher, value, frozen):
        import sys
        from types import CodeType
        matches = [value for value in matcher.__code__.co_consts
                   if type(value) is CodeType and value.co_name == "compare"]
        self.assertEqual(len(matches), 1)
        observations = []
        previous = sys.getprofile()
        def observe(frame, event, argument):
            if event == "call" and frame.f_code is matches[0]:
                observations.append(frame.f_locals["actual"])
            if previous is not None:
                previous(frame, event, argument)
        try:
            sys.setprofile(observe)
            result = matcher(value, frozen)
        finally:
            sys.setprofile(previous)
        return result, observations

    def test_builtin_children_keep_the_full_inverse_and_reduce_only_leaf_calls(self):
        retained, selected = self._matchers()
        primitives = (None, False, True, -1, 0, 17, "", "source", b"", b"source")
        values = (primitives, list(primitives), dict(enumerate(primitives)))
        held = []
        frozen = generation._author_value(values, set(), held)
        expected, old_calls = self._observe_comparisons(retained, values, frozen)
        actual, new_calls = self._observe_comparisons(selected, values, frozen)
        self.assertIs(expected, True)
        self.assertIs(actual, expected)
        primitive_types = (type(None), bool, int, str, bytes)
        old_leaves = [value for value in old_calls if type(value) in primitive_types]
        self.assertEqual(len(old_leaves), 40)
        self.assertEqual(len(old_calls) - len(new_calls), len(old_leaves))
        self.assertFalse(any(type(value) in primitive_types for value in new_calls))
        self.assertEqual([id(value) for value in new_calls],
                         [id(value) for value in old_calls if type(value) not in primitive_types])
        self.assertTrue(held)
        for value in primitives:
            with self.subTest(value=repr(value)):
                old = generation._author_value(value, set(), [])
                for malformed in ((type(value),), (object, value), [type(value), value]):
                    self.assertIs(selected(value, malformed), retained(value, malformed))
                self.assertIs(selected(value, old), retained(value, old))
        changed = (primitives, list(primitives), dict(enumerate(primitives)))
        changed[2][3] = 99
        self.assertIs(retained(changed, frozen), False)
        self.assertIs(selected(changed, frozen), False)

    def test_parent_leaves_keep_late_reads_exceptions_and_custom_metaclass_order(self):
        retained, selected = self._matchers()
        def outcome(matcher, container):
            events = []
            class Expected:
                def __init__(self, name):
                    self.name = name
                def __eq__(self, value):
                    events.append((self.name, value))
                    if self.name == "first":
                        container[1] = 9
                        return False
                    if self.name == "last":
                        raise ValueError("later primitive comparison still observed")
                    return True
            old = (type(container), tuple((int, Expected(name))
                                          for name in ("first", "middle", "last")))
            with self.assertRaisesRegex(ValueError,
                    "^later primitive comparison still observed$"):
                matcher(container, old)
            return events
        expected = outcome(retained, [1, 2, 3])
        actual = outcome(selected, [1, 2, 3])
        self.assertEqual(actual, expected)
        self.assertEqual(actual, [("first", 1), ("middle", 9), ("last", 3)])

        events = []
        class Meta(type):
            def __eq__(cls, other):
                events.append(other)
                return cls is other
            __hash__ = type.__hash__
        class Opaque(metaclass=Meta):
            pass
        value = (0, Opaque(), {"suffix": [None, 1, b"end"]})
        frozen = generation._author_value(value, set(), [])
        outcomes = []
        for matcher in (retained, selected):
            events.clear()
            outcomes.append((matcher(value, frozen), tuple(events)))
        self.assertTrue(outcomes[0][0])
        self.assertTrue(outcomes[0][1])
        self.assertEqual(outcomes[1], outcomes[0])



class CurrentObservedAuthorSnapshotSourceTests(unittest.TestCase):
    def setUp(self):
        import ast
        import builtins
        from types import FunctionType
        self.source = generation.EXECUTED_SOURCE.decode("utf-8")
        self.namespace = {"__builtins__": dict(vars(builtins)), "FunctionType": FunctionType,
                          "__name__": "a17_private_snapshot_development"}
        definitions = [node for node in ast.parse(self.source).body
                       if isinstance(node, ast.FunctionDef)
                       and node.name in ("_author_value", "_observed_author_value")]
        self.assertEqual([node.name for node in definitions],
                         ["_author_value", "_observed_author_value"])
        module = ast.Module(body=definitions, type_ignores=[])
        exec(compile(module, generation.__file__, "exec"), self.namespace)
        self.original = self.namespace["_author_value"]
        self.observed = self.namespace["_observed_author_value"]
        self.initial = dict(self.namespace)

    def restore(self):
        self.namespace.clear()
        self.namespace.update(self.initial)

    def observe(self, candidate, value, events, setup=None, seen=None):
        self.restore()
        events.clear()
        if setup is not None:
            setup()
        ancestors = set() if seen is None else set(seen)
        retained = []
        try:
            if candidate:
                result = self.observed(self.original, value, ancestors, retained)
            else:
                result = self.original(value, ancestors, retained)
            outcome = ("value", result)
        except Exception as exc:
            outcome = ("error", type(exc).__name__, str(exc), getattr(exc, "name", None))
        answer = (outcome, list(events), tuple(map(id, retained)), set(ancestors))
        self.restore()
        return answer

    def pair(self, value, events=None, setup=None, seen=None):
        events = [] if events is None else events
        before = self.observe(False, value, events, setup, seen)
        after = self.observe(True, value, events, setup, seen)
        self.assertEqual(after, before)
        return before

    def test_complete_shapes_cycles_and_strong_reference_order(self):
        import builtins
        cycle = []
        cycle.append(cycle)
        captured = {"cycle": cycle}
        def function(value=(1, None), *, option=b"word"):
            return captured, value, option
        class Owner:
            scalar = 7
            method = function
            static = staticmethod(function)
            classed = classmethod(function)
            field = property(function, function, function, "all four fields")
        class OpaqueList(list):
            def __iter__(self):
                raise AssertionError("opaque subtype must not be traversed")
        values = [
            None, False, 2**100, "text", b"bytes", -0.0, float("nan"),
            (None, True, 3, "s", b"b"), [cycle, cycle],
            {"tuple": (1, function), 2: Owner}, {3, 2, 1}, frozenset(("a", "b")),
            function, Owner, Owner(), Owner.__dict__["static"],
            Owner.__dict__["classed"], Owner.__dict__["field"], OpaqueList((1, 2)),
            dict(vars(builtins)), dict(self.namespace)]
        for value in values:
            with self.subTest(kind=type(value).__name__):
                result = self.pair(value)
                self.assertEqual(result[0][0], "value")
        self.pair(cycle, seen={id(cycle)})

    def test_reflective_child_preserves_later_dynamic_global_reads(self):
        ns, events, fired = self.namespace, [], [False]
        action = [None]
        class Meta(type):
            __hash__ = type.__hash__
            def __eq__(cls, other):
                events.append(("meta", getattr(other, "__name__", "other")))
                if not fired[0]:
                    fired[0] = True
                    action[0]()
                return False
        class Probe(metaclass=Meta):
            pass
        probe = Probe()
        def logging_type(value):
            events.append(("type", type(value).__name__))
            return type(value)
        def logging_vars(value):
            events.append(("vars", value.__name__))
            return vars(value)
        def replacement(value, seen, held):
            events.append(("replacement", type(value).__name__))
            return ("changed-original-recursion", type(value).__name__)
        class Later:
            member = (3, 5)
        for target, replacement_value in (
                ("type", logging_type), ("vars", logging_vars),
                ("_author_value", replacement)):
            def setup(target=target, replacement_value=replacement_value):
                fired[0] = False
                action[0] = lambda: ns.__setitem__(target, replacement_value)
            with self.subTest(global_name=target):
                result = self.pair([probe, (7, Later, "tail")], events, setup)
                self.assertEqual(result[0][0], "value")
                self.assertTrue(any(row[0] == "meta" for row in result[1]))

    def test_function_tuple_selection_and_missing_global_precede_empty_cell(self):
        ns, events, fired = self.namespace, [], [False]
        action = [None]
        class Meta(type):
            __hash__ = type.__hash__
            def __eq__(cls, other):
                events.append(("meta", getattr(other, "__name__", "other")))
                if not fired[0]:
                    fired[0] = True
                    action[0]()
                return False
        class Probe(metaclass=Meta):
            pass
        probe = Probe()
        def make(empty):
            captured = 19
            def function(*, option=probe):
                return captured, option
            if empty:
                del captured
            return function
        def logging_tuple(values):
            events.append(("tuple", "selected-after-kwdefaults"))
            return tuple(values)
        function = make(False)
        def change_tuple():
            fired[0] = False
            action[0] = lambda: ns.__setitem__("tuple", logging_tuple)
        result = self.pair(function, events, change_tuple)
        self.assertEqual(result[0][0], "value")
        self.assertIn(("tuple", "selected-after-kwdefaults"), result[1])
        empty = make(True)
        def remove_recursive_global():
            fired[0] = False
            def change():
                del ns["_author_value"]
                ns["NameError"] = lambda *args, **kwargs: AssertionError("wrong shadow")
            action[0] = change
        result = self.pair(empty, events, remove_recursive_global)
        self.assertEqual(result[0], ("error", "NameError",
                                    "name '_author_value' is not defined", "_author_value"))

    def test_current_snapshot_precedes_right_operand_and_preserves_short_circuit(self):
        events, ns = [], self.namespace
        def replacement(value, seen, held):
            events.append(("recursive", type(value).__name__))
            return ("replacement", type(value).__name__)
        class Right:
            @property
            def state(self):
                events.append(("state", "after-whole-current"))
                return "different"
            @property
            def second(self):
                raise AssertionError("original false comparison must short-circuit")
        def argument():
            events.append(("argument", "replace-after-callable-selection"))
            ns["_author_value"] = replacement
            return [1, 2, 3]
        results = []
        for candidate in (False, True):
            self.restore()
            events.clear()
            right = Right()
            if candidate:
                value = self.observed(ns["_author_value"], argument(), set(), []) == right.state and right.second
            else:
                value = ns["_author_value"](argument(), set(), []) == right.state and right.second
            results.append((value, list(events)))
        self.restore()
        self.assertEqual(results[0], results[1])
        self.assertIs(results[0][0], False)
        self.assertEqual(results[0][1][-1], ("state", "after-whole-current"))

    def test_source_inverse_keeps_original_body_and_only_one_existing_callsite(self):
        import ast
        import hashlib
        raw = generation.EXECUTED_SOURCE
        source = raw.decode("utf-8")
        start = source.index("\ndef _observed_author_value(")
        end = source.index("\ndef _capture_owner(", start)
        restored = source[:start] + source[end:]
        original = '            require(_author_value(dict(vars(module)), set(), []) == before,\n                    "complete source author data/defaults/closure changed")'
        replacement = '            require(_observed_author_value(_author_value,\n                        dict(vars(module)), set(), []) == before,\n                    "complete source author data/defaults/closure changed")'
        self.assertEqual(restored.count(replacement), 1)
        restored = restored.replace(replacement, original, 1).encode("utf-8")
        self.assertEqual(len(restored), 33326)
        self.assertEqual(hashlib.sha256(restored).hexdigest(),
                         "c966d9149396908a026e92b057f9ff4f35913d90141240811035955a739d37b0")
        old, new = ast.parse(restored), ast.parse(raw)
        old_function = next(n for n in old.body if isinstance(n, ast.FunctionDef)
                            and n.name == "_author_value")
        new_function = next(n for n in new.body if isinstance(n, ast.FunctionDef)
                            and n.name == "_author_value")
        self.assertEqual(ast.get_source_segment(restored.decode("utf-8"), old_function),
                         ast.get_source_segment(source, new_function))
        self.assertEqual(len([n for n in new.body if isinstance(n, ast.FunctionDef)]),
                         len([n for n in old.body if isinstance(n, ast.FunctionDef)]) + 1)

    def test_real_source_scope_checks_new_loaded_observer_before_physical_io(self):
        import sys
        read = lambda name: (current.ROOT / name).read_bytes()
        scope = generation._SourceAuthorScope(read)
        observed = generation._observed_author_value
        original_code, original_defaults = observed.__code__, observed.__defaults__
        original_kwdefaults = observed.__kwdefaults__
        physical_code = type(scope.physical).read.__code__
        counts = {"observer": 0, "physical": 0, "replacement": 0}
        def replacement(*args, **kwargs):
            raise AssertionError("changed observer must not run")
        def observe(frame, event, argument):
            if event == "call":
                if frame.f_code is original_code:
                    counts["observer"] += 1
                if frame.f_code is physical_code:
                    counts["physical"] += 1
                if frame.f_code is replacement.__code__:
                    counts["replacement"] += 1
        previous = sys.getprofile()
        try:
            sys.setprofile(observe)
            scope.verify()
        finally:
            sys.setprofile(previous)
        self.assertEqual(counts["observer"], len(scope.values))
        self.assertGreater(counts["physical"], 0)
        self.assertEqual(counts["replacement"], 0)
        for attribute in ("__code__", "__defaults__", "__kwdefaults__"):
            with self.subTest(attribute=attribute):
                counts.update(observer=0, physical=0, replacement=0)
                try:
                    if attribute == "__code__":
                        observed.__code__ = replacement.__code__
                    elif attribute == "__defaults__":
                        observed.__defaults__ = (original_defaults[0] + (object(),),)
                    else:
                        observed.__kwdefaults__ = {"audit_marker": object()}
                    sys.setprofile(observe)
                    with self.assertRaisesRegex(
                            ValueError, "^CLI history complete function or constant changed$"):
                        scope.verify()
                finally:
                    sys.setprofile(previous)
                    observed.__code__ = original_code
                    observed.__defaults__ = original_defaults
                    observed.__kwdefaults__ = original_kwdefaults
                self.assertEqual(counts, {"observer": 0, "physical": 0, "replacement": 0})
                scope.verify()


class CurrentBuiltinFieldRepresentationSourceTests(unittest.TestCase):
    """One matcher may reuse only fixed immutable builtin field descriptions."""

    _INVERSE_EDITS = [["    leaf_reflection_current = True\n    custom_author_seen = False\n", "    # _SourceGenerationOwner._open checks the exact matcher and its defaults\n    # identity before calling this helper. Reuse that already bound operation\n    # tuple, without introducing a separately replaceable module-level anchor.\n    native_operations = _author_snapshot_matches.__defaults__[0]\n    # Test identities before any additional builtin namespace observation.\n    # In particular, a substituted vars must not acquire six new calls (or a\n    # new first exception) on a primitive input that never reflected before.\n    if (kind_of is not native_operations[0]\n            or identity is not native_operations[1]\n            or size is not native_operations[2]\n            or attributes is not native_operations[3]\n            or tuple_kind is not native_operations[4]\n            or list_kind is not native_operations[5]\n            or dict_kind is not native_operations[6]\n            or set_kind is not native_operations[7]\n            or frozenset_kind is not native_operations[8]\n            or none_kind is not native_operations[9]\n            or bool_kind is not native_operations[10]\n            or int_kind is not native_operations[11]\n            or str_kind is not native_operations[12]\n            or bytes_kind is not native_operations[13]\n            or float_kind is not native_operations[14]\n            or function_kind is not native_operations[15]\n            or static_kind is not native_operations[16]\n            or class_kind is not native_operations[17]\n            or property_kind is not native_operations[18]\n            or pair is not native_operations[19]):\n        return original(value, set_kind(), held) == before\n    leaf_reflection_current = True\n    custom_author_seen = False\n"], ["    leaf_reflection_current = True\n    custom_author_seen = False\n", "    leaf_reflection_current = True\n    custom_author_seen = False\n    # Only these already captured builtin classes participate. Their live MRO\n    # and complete item sequence are still read at every occurrence. The table\n    # stores immutable leaf descriptions, never a comparison or admission.\n    builtin_fields = {cls: None for cls in (\n        kind_of, none_kind, bool_kind, int_kind, str_kind, bytes_kind,\n        float_kind, tuple_kind, list_kind, dict_kind, set_kind, frozenset_kind,\n        function_kind, static_kind, class_kind, property_kind)}\n    immutable_field_kinds = (\n        kind_of(attributes(tuple_kind)[\"__new__\"]),\n        kind_of(attributes(str_kind)[\"join\"]),\n        kind_of(attributes(tuple_kind)[\"__len__\"]),\n        kind_of(attributes(dict_kind)[\"fromkeys\"]),\n        kind_of(attributes(function_kind)[\"__code__\"]),\n        kind_of(attributes(property_kind)[\"fget\"]))\n    builtin_fields_enabled = True\n"], ["    def compare(actual, frozen, seen):\n        nonlocal leaf_reflection_current, custom_author_seen\n", "    def compare(actual, frozen, seen):\n        nonlocal leaf_reflection_current, custom_author_seen, builtin_fields_enabled\n"], ["            for (name, item), (old_name, old_item) in pair(items.items(), frozen[3], strict=True):\n                matched = name == old_name and matched\n                matched = compare(item, old_item, nested) and matched\n            return matched\n", "            layout = builtin_fields.get(actual) if builtin_fields_enabled else None\n            collect = builtin_fields_enabled and actual in builtin_fields and layout is None\n            observed_fields = [] if collect else None\n            field_index = 0\n            for (name, item), (old_name, old_item) in pair(items.items(), frozen[3], strict=True):\n                # The original name comparison remains before its value.\n                # A custom name or frozen leaf keeps the complete old path\n                # for this and all subsequent fields in the invocation.\n                if kind_of(name) is not str_kind or kind_of(old_name) is not str_kind:\n                    builtin_fields_enabled = False\n                matched = name == old_name and matched\n                if layout is None and not collect:\n                    matched = compare(item, old_item, nested) and matched\n                    continue\n                entry = layout[field_index] if layout is not None and field_index < size(layout) else None\n                observed = None\n                if collect:\n                    field_kind = kind_of(item)\n                    scalar = (field_kind is none_kind or field_kind is bool_kind\n                              or field_kind is int_kind or field_kind is str_kind\n                              or field_kind is bytes_kind)\n                    if kind_of(name) is str_kind and (scalar or field_kind is immutable_field_kinds[0]\n                            or field_kind is immutable_field_kinds[1]\n                            or field_kind is immutable_field_kinds[2]\n                            or field_kind is immutable_field_kinds[3]\n                            or field_kind is immutable_field_kinds[4]\n                            or field_kind is immutable_field_kinds[5]):\n                        field_id = identity(item)\n                        observed = (name, item, field_kind, field_id, scalar,\n                                    (\"identity\", field_kind, field_id),\n                                    (\"recursive\", field_kind, field_id))\n                used = False\n                if builtin_fields_enabled and leaf_reflection_current \\\n                        and not custom_author_seen and entry is not None \\\n                        and name is entry[0] and item is entry[1]:\n                    field_kind, field_id, scalar = entry[2:5]\n                    if scalar:\n                        closed = (kind_of(old_item) is tuple_kind and size(old_item) == 2\n                                  and old_item[0] is field_kind\n                                  and kind_of(old_item[1]) is field_kind)\n                        if closed:\n                            matched = (old_item[1] == item) and matched\n                            used = True\n                    else:\n                        closed = (kind_of(old_item) is tuple_kind and size(old_item) == 3\n                                  and kind_of(old_item[0]) is str_kind\n                                  and old_item[1] is field_kind\n                                  and kind_of(old_item[2]) is int_kind)\n                        if closed:\n                            held.append(item)\n                            if field_id in nested:\n                                representation = entry[6]\n                            else:\n                                # Retain the original path-set allocation and\n                                # left-hand identity tuple comparison.\n                                unused_nested = nested | {field_id}\n                                representation = entry[5]\n                            matched = (representation == old_item) and matched\n                            used = True\n                    if not closed:\n                        builtin_fields_enabled = False\n                if not used:\n                    matched = compare(item, old_item, nested) and matched\n                if collect:\n                    observed_fields.append(observed)\n                field_index += 1\n            if collect:\n                builtin_fields[actual] = tuple_kind(observed_fields)\n            return matched\n"]]

    @staticmethod
    def _predecessor_source(binding):
        from hashlib import sha256
        source = binding.EXECUTED_SOURCE.decode("utf-8")
        for before, after in reversed(CurrentBuiltinFieldRepresentationSourceTests._INVERSE_EDITS):
            if source.count(after) != 1:
                raise AssertionError("complete builtin field inverse is not unique")
            source = source.replace(after, before)
        raw = source.encode("utf-8")
        if len(raw) != 38622 or sha256(raw).hexdigest() != \
                "df0ad71d20d68505efa96db37e1d32949d1ddb0e82f96f53bfda9ff6e6060dba":
            raise AssertionError("complete original B12 comparator changed")
        return raw

    def _matchers(self):
        from types import FunctionType
        from tools import hia_current_prepare_c6_source_generation_binding as binding
        before = self._predecessor_source(binding)
        code = current._bridge_code(before, binding.__file__, "_author_snapshot_matches")
        original = FunctionType(code, vars(binding), "_author_snapshot_matches",
                                binding._author_snapshot_matches.__defaults__)
        return binding, original, binding._author_snapshot_matches, before

    def _trace(self, matcher, raw, value, frozen):
        import ast, sys
        from types import CodeType
        tree = ast.parse(raw)
        method = next(node for node in tree.body
                      if isinstance(node, ast.FunctionDef) and node.name == "_author_snapshot_matches")
        compare = next(node for node in method.body
                       if isinstance(node, ast.FunctionDef) and node.name == "compare")
        targets = [node.lineno for node in ast.walk(compare)
                   if isinstance(node, ast.Assign) and len(node.targets) == 1
                   and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "matched"
                   and isinstance(node.value, ast.BoolOp)
                   and isinstance(node.value.values[0], ast.Compare)
                   and isinstance(node.value.values[0].left, ast.Name)
                   and node.value.values[0].left.id == "name"]
        self.assertEqual(len(targets), 1)
        compare_code = next(code for code in matcher.__code__.co_consts
                            if type(code) is CodeType and code.co_name == "compare")
        mro_codes = {code for code in compare_code.co_consts
                     if type(code) is CodeType and code.co_name == "<genexpr>"
                     and code.co_freevars == ("identity",)}
        events, counts = [], {"compare": 0, "mro": 0}
        old_trace, old_profile = sys.gettrace(), sys.getprofile()
        def trace(frame, event, argument):
            if frame.f_code is compare_code:
                if event == "line" and frame.f_lineno == targets[0]:
                    fields = frame.f_locals
                    events.append(("item", id(fields["actual"]), fields["name"], id(fields["item"])))
                return trace
            return None
        def profile(frame, event, argument):
            if event == "call" and frame.f_code is compare_code:
                counts["compare"] += 1
            elif event == "call" and frame.f_code in mro_codes:
                counts["mro"] += 1
            elif event == "c_call" and frame.f_code is compare_code and argument is vars:
                events.append(("vars", id(frame.f_locals["actual"])))
        try:
            sys.settrace(trace)
            sys.setprofile(profile)
            try:
                outcome = ("return", matcher(value, frozen))
            except Exception as error:
                outcome = ("error", type(error), str(error))
        finally:
            sys.setprofile(old_profile)
            sys.settrace(old_trace)
        return outcome, events, counts

    def _agree(self, value, frozen):
        binding, original, selected, before = self._matchers()
        old = self._trace(original, before, value, frozen)
        new = self._trace(selected, binding.EXECUTED_SOURCE, value, frozen)
        self.assertEqual(new[:2], old[:2])
        self.assertEqual(new[2]["mro"], old[2]["mro"])
        return old, new

    def test_fixed_builtin_class_fields_are_reread_with_operation_local_reuse(self):
        from types import FunctionType
        classes = (type, type(None), bool, int, str, bytes, float, tuple, list, dict,
                   set, frozenset, FunctionType, staticmethod, classmethod, property)
        value = (classes, classes, classes)
        held = []
        frozen = generation._author_value(value, set(), held)
        old, new = self._agree(value, frozen)
        self.assertEqual(new[0], ("return", True))
        self.assertLess(new[2]["compare"], old[2]["compare"])
        for cls in classes:
            self.assertEqual(new[1].count(("vars", id(cls))), 3)
        # A second top-level call has its own cold description table.
        repeated_old, repeated_new = self._agree(value, frozen)
        self.assertEqual((repeated_old, repeated_new), (old, new))
        self.assertTrue(held)

    def test_wrong_and_noncanonical_frozen_fields_do_not_short_circuit_later_reads(self):
        value = [int, int, str, str]
        frozen = generation._author_value(value, set(), [])
        class_row = frozen[1][1]
        index = next(i for i, pair in enumerate(class_row[3]) if pair[0] == "__add__")
        for changed in (("identity", type(int.__add__), -1), ["noncanonical"],
                        ("identity", type(int.__add__), True)):
            with self.subTest(changed=changed):
                fields = list(class_row[3])
                fields[index] = (fields[index][0], changed)
                row = (*class_row[:3], tuple(fields))
                snapshots = list(frozen[1])
                snapshots[1] = row
                broken = (frozen[0], tuple(snapshots))
                old, new = self._agree(value, broken)
                self.assertEqual(new[0], ("return", False))
                self.assertEqual(new[1].count(("vars", id(str))), 2)

    def test_python_classes_and_function_code_defaults_and_cells_keep_live_comparison(self):
        def factory():
            payload = ["before"]
            def function(value=3, *, named="before"):
                return payload, value, named
            return function
        function = factory()
        class Mutable:
            values = ["before"]
            method = staticmethod(function)
        value = [int, int, Mutable, Mutable, function, function]
        frozen = generation._author_value(value, set(), [])
        def replacement_factory():
            payload = ["replacement"]
            def replacement(value=3, *, named="before"):
                return "changed code", payload, value, named
            return replacement
        original_code = function.__code__
        replacement_code = replacement_factory().__code__
        original_defaults, original_kwdefaults = function.__defaults__, function.__kwdefaults__
        original_cell = function.__closure__[0].cell_contents
        try:
            for mode in ("class", "code", "defaults", "kwdefaults", "cell"):
                Mutable.values[:] = ["before"]
                function.__code__ = original_code
                function.__defaults__, function.__kwdefaults__ = original_defaults, original_kwdefaults
                function.__closure__[0].cell_contents = original_cell
                if mode == "class":
                    Mutable.values.append("changed")
                elif mode == "code":
                    function.__code__ = replacement_code
                elif mode == "defaults":
                    function.__defaults__ = (4,)
                elif mode == "kwdefaults":
                    function.__kwdefaults__ = {"named": "changed"}
                else:
                    function.__closure__[0].cell_contents = ["changed"]
                with self.subTest(mode=mode):
                    old, new = self._agree(value, frozen)
                    self.assertEqual(new[0], ("return", False))
            # A Python class with the same visible name is not a builtin.
            lookalike = type("int", (), {"values": ["before"]})
            related = [int, int, lookalike, lookalike]
            prior = generation._author_value(related, set(), [])
            lookalike.values.append("changed")
            self.assertEqual(self._agree(related, prior)[1][0], ("return", False))
        finally:
            Mutable.values[:] = ["before"]
            function.__code__ = original_code
            function.__defaults__, function.__kwdefaults__ = original_defaults, original_kwdefaults
            function.__closure__[0].cell_contents = original_cell

    def test_custom_name_comparison_and_later_empty_cell_keep_the_original_exception(self):
        binding, original, selected, before = self._matchers()
        calls = []
        class Name:
            def __eq__(self, other):
                calls.append(("name", other))
                raise ValueError("original frozen-name refusal")
        value = [int, int, str]
        frozen = generation._author_value(value, set(), [])
        rows = list(frozen[1])
        fields = list(rows[1][3])
        fields[0] = (Name(), fields[0][1])
        rows[1] = (*rows[1][:3], tuple(fields))
        changed = (frozen[0], tuple(rows))
        outcomes = []
        for matcher, raw in ((original, before), (selected, binding.EXECUTED_SOURCE)):
            calls.clear()
            result = self._trace(matcher, raw, value, changed)
            outcomes.append((result[:2], tuple(calls)))
        self.assertEqual(outcomes[0], outcomes[1])
        self.assertEqual(outcomes[0][0][0],
                         ("error", ValueError, "original frozen-name refusal"))
        def factory():
            payload = "before"
            def function():
                return payload
            return function
        function = factory()
        value = [int, int, function]
        frozen = generation._author_value(value, set(), [])
        cell = function.__closure__[0]
        saved = cell.cell_contents
        try:
            del cell.cell_contents
            old, new = self._agree(value, frozen)
            self.assertEqual(new[0][0:2], ("error", ValueError))
        finally:
            cell.cell_contents = saved

    def test_custom_metaclass_reflection_after_warm_builtins_keeps_retained_order(self):
        binding, original, selected, before = self._matchers()
        namespace, absent = vars(generation), object()
        saved = namespace.get("id", absent)
        real_id, active, events = id, False, []
        def observed_id(value):
            events.append(("id", real_id(value)))
            return real_id(value)
        class Meta(type):
            def __eq__(cls, other):
                if active:
                    events.append(("meta", real_id(other)))
                    namespace["id"] = observed_id
                return type.__eq__(cls, other)
            __hash__ = type.__hash__
        class Reactive(metaclass=Meta):
            pass
        value = [int, int, Reactive(), str, str]
        frozen = generation._author_value(value, set(), [])
        outcomes = []
        try:
            for matcher, raw in ((original, before), (selected, binding.EXECUTED_SOURCE)):
                if saved is absent:
                    namespace.pop("id", None)
                else:
                    namespace["id"] = saved
                events.clear()
                active = True
                result = self._trace(matcher, raw, value, frozen)
                outcomes.append((result[:2], tuple(events)))
                active = False
            self.assertEqual(outcomes[0], outcomes[1])
            self.assertTrue(any(event[0] == "meta" for event in outcomes[0][1]))
            self.assertTrue(any(event[0] == "id" for event in outcomes[0][1]))
        finally:
            active = False
            if saved is absent:
                namespace.pop("id", None)
            else:
                namespace["id"] = saved
        self.assertIs(namespace.get("id", absent), saved)

    def test_synchronized_reflection_substitute_has_no_new_primitive_observation(self):
        from tools import hia_current_prepare_c6_source_generation as generation
        binding, original, selected, before = self._matchers()
        namespace = generation._author_value.__globals__
        absent = object()
        previous = namespace.get("vars", absent)
        actual_vars = vars
        try:
            for raises in (False, True):
                for expected in (7, 8):
                    outcomes = []
                    for matcher in (original, selected):
                        events = []
                        def observed_vars(value):
                            events.append(("vars", value))
                            if raises:
                                raise RuntimeError("substituted reflection was reached")
                            return actual_vars(value)
                        operations = list(selected.__defaults__[0])
                        operations[3] = observed_vars
                        namespace["vars"] = observed_vars
                        try:
                            outcome = ("return", matcher(7, (int, expected), tuple(operations)))
                        except Exception as error:
                            outcome = ("error", type(error), str(error))
                        outcomes.append((outcome, events))
                    self.assertEqual(outcomes[0], (("return", expected == 7), []))
                    self.assertEqual(outcomes[1], outcomes[0])
        finally:
            if previous is absent:
                namespace.pop("vars", None)
            else:
                namespace["vars"] = previous

    def test_owner_rejects_synchronized_default_reflection_before_any_new_read(self):
        from tools import hia_current_prepare_c6_source_generation as generation
        binding, original, selected, before = self._matchers()
        reader = binding.previous.CurrentPrepareInputs(current.ROOT)
        memo = generation._SourceAuthorMemo()
        owner = binding._SourceGenerationOwner(reader, memo)
        namespace = generation._author_value.__globals__
        absent = object()
        previous = namespace.get("vars", absent)
        original_defaults = selected.__defaults__
        events = []
        def reflected(value):
            events.append(("vars", value))
            raise RuntimeError("changed reflection must remain behind the owner guard")
        def read(name):
            events.append(("physical", name))
            raise RuntimeError("physical read must remain behind the owner guard")
        try:
            owner._open()
            operations = list(original_defaults[0])
            operations[3] = reflected
            selected.__defaults__ = (tuple(operations),)
            namespace["vars"] = reflected
            owner.take = read
            with self.assertRaisesRegex(ValueError,
                    "^current prepare compiler binding: complete source-generation snapshot comparator changed$"):
                owner._observe_predecessor("not-read")
            self.assertEqual(events, [])
        finally:
            selected.__defaults__ = original_defaults
            if previous is absent:
                namespace.pop("vars", None)
            else:
                namespace["vars"] = previous
            try:
                owner.take = None
                owner.close()
            finally:
                memo.close()
        self.assertTrue(owner.is_closed() and memo.is_closed())

    def test_exact_before_source_and_builtin_descriptor_closed_set_are_retained(self):
        import types
        binding, original, selected, before = self._matchers()
        self.assertEqual(len(before), 38622)
        kinds = (type(tuple.__dict__["__new__"]), type(str.__dict__["join"]),
                 type(tuple.__dict__["__len__"]), type(dict.__dict__["fromkeys"]),
                 type(types.FunctionType.__dict__["__code__"]), type(property.__dict__["fget"]))
        self.assertEqual(kinds, (types.BuiltinFunctionType, types.MethodDescriptorType,
                                types.WrapperDescriptorType, types.ClassMethodDescriptorType,
                                types.GetSetDescriptorType, types.MemberDescriptorType))
        self.assertEqual(len(set(kinds)), 6)
        self.assertEqual(original.__defaults__, selected.__defaults__)
        self.assertIs(original.__defaults__[0][-1], generation._author_value)


if __name__ == "__main__":
    unittest.main()
