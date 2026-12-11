"""Select the current proof consumer around complete retained preparation.

The existing eleven policy predecessors remain unchanged. Three additional,
named complete buffers retain the old consumer graph and the two public
entrypoint sources. Current descriptors always describe actual current bytes.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import CodeType, FunctionType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_final_policy_prepare as previous
from tools import hia_proof_consumer_successor as consumer

SELF = "tools/hia_native_final_proof_consumer_prepare.py"
MODULE = "tools.hia_native_final_proof_consumer_prepare"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (32661, "40bfdaf8d7e0a5d226e7bd09f0cb9437e47d41f062ccd6ba0637fd76c14227db")
ENTRYPOINT_BEFORE = {
    "tools/hia_native_final_native_prepare.py": (6852, "a50b51fad3f0329958e67673d800e12616315a3af4f2f0c97167b9802790e5ef"),
    "tools/hia_native_final_source_derivation.py": (11089, "3f95ada547bc5c26119c5a68739c176b6724f80f51f24cab0de7d79178f72304"),
}
ENTRYPOINT_AFTER = {'tools/hia_native_final_native_prepare.py': (6860, 'fc92887d2d6b46d721c002e2ce13991082f65a5821088e79da0249158e784f9f'), 'tools/hia_native_final_source_derivation.py': (11097, 'd321e78e99f94254ae7c1a18f19a1d1904d3b34199dc06997b00d0490b38eef2')}
ENTRYPOINT_EDIT = (
    b"from tools import hia_native_final_policy_prepare as release",
    b"from tools import hia_native_final_proof_consumer_prepare as release",
)
ADDITIONAL_PATHS = tuple(sorted((consumer.GRAPH, *ENTRYPOINT_BEFORE)))
CURRENT_PATHS = tuple(sorted((*previous.CURRENT_PATHS, *ADDITIONAL_PATHS)))
GRAPH_PATHS = dict(previous.GRAPH_PATHS, **{consumer.STAGE: consumer.GRAPH})
SOURCES = tuple(dict.fromkeys((*previous.SOURCES, SELF, *consumer.SOURCES)))
PROOF_SOURCES = SOURCES
PROOF = previous.PROOF
Capture, HISTORY, LOADED = previous.Capture, previous.HISTORY, previous.LOADED
require, pin = previous.require, previous.pin


def checked_previous():
    raw = Path(previous.__file__).read_bytes()
    require(pin(raw) == PREVIOUS_PIN and previous.EXECUTED_SOURCE == raw,
            "complete eleven-policy preparer differs")
    previous.checked_previous()
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            "executing proof-consumer selector differs")
    require(set(ADDITIONAL_PATHS).isdisjoint(previous.CURRENT_PATHS)
            and len(ADDITIONAL_PATHS) == 3 and len(CURRENT_PATHS) == 14,
            "explicit consumer and public-entrypoint domain differs")
    return raw


def entrypoint_input_predecessor(name, raw):
    require(name in ENTRYPOINT_BEFORE and type(raw) is bytes
            and pin(raw) == tuple(ENTRYPOINT_AFTER[name]),
            "complete current proof-consumer entrypoint differs")
    before, after = ENTRYPOINT_EDIT
    require(raw.count(after) == 1 and raw.count(before) == 0,
            "one explicit current proof-consumer selection required")
    restored = raw.replace(after, before, 1)
    require(pin(restored) == ENTRYPOINT_BEFORE[name]
            and restored.count(before) == 1
            and restored.replace(before, after, 1) == raw,
            "complete public entrypoint inverse or replay differs")
    return restored


def entrypoint_predecessor(name, raw):
    # Run every existing canonical/idempotent/policy-to-proof preimage check
    # against the independently named complete public entrypoint predecessor.
    return previous.entrypoint_predecessor(name, entrypoint_input_predecessor(name, raw))


def _retained_policy_class():
    raw = checked_previous().decode("utf-8")
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.ClassDef) and node.name == "PolicyReader"]
    require(len(nodes) == 1, "complete original policy reader class missing")
    body = ast.get_source_segment(raw, nodes[0])
    require(body is not None, "complete original policy reader source missing")
    namespace = dict(vars(previous), entrypoint_predecessor=entrypoint_predecessor)
    # Compile the complete original module: module-level import knowledge can
    # affect method-call bytecode. Execute only its unchanged class code, with
    # the original base and a private entrypoint binding.
    module_code = compile(raw, str(previous.__file__), "exec",
                          dont_inherit=True, optimize=sys.flags.optimize)
    classes = [code for code in module_code.co_consts
               if type(code) is CodeType and code.co_name == "PolicyReader"]
    require(len(classes) == 1, "complete original policy class code differs")
    selected = __build_class__(FunctionType(classes[0], namespace),
                               "PolicyReader", previous.previous.ProofReader)
    for name, value in vars(previous.PolicyReader).items():
        if type(value) is FunctionType:
            require(LOADED._code_shape(vars(selected)[name].__code__)
                    == LOADED._code_shape(value.__code__),
                    "an original policy-reader method changed: " + name)
    return selected


class ConsumerReader(_retained_policy_class()):
    """Actual source custody plus fourteen separately named whole preimages."""

    def __init__(self, root=ROOT, read=None):
        self.consumer_captures = {}
        self.consumer_namespaces = []
        super().__init__(root, read)
        for name in (SELF, *consumer.SOURCES):
            raw = self.physical.read(name)
            require(self.take(name) == raw,
                    "consumer callback differs from actual physical bytes: " + name)
            self.consumer_captures[name] = raw
        require(self.consumer_captures[SELF] == EXECUTED_SOURCE
                and self.consumer_captures[consumer.SELF] == consumer.EXECUTED_SOURCE,
                "current consumer relationship source differs")
        raw = self.consumer_captures[consumer.GRAPH]
        self.current_files[consumer.GRAPH] = raw
        self.previous_files[consumer.GRAPH] = consumer.predecessor(raw, self.physical.read)
        for name in ENTRYPOINT_BEFORE:
            current = self.physical.read(name)
            self.current_files[name] = current
            self.previous_files[name] = entrypoint_input_predecessor(name, current)
        checked_preimages(self.current_files, self.previous_files)
        self.consumer_namespaces = [
            (previous, HISTORY._namespace(previous)),
            (consumer, HISTORY._namespace(consumer)),
        ]
        self.verify()

    def verify(self):
        super().verify()
        for module, before in self.consumer_namespaces:
            require(sys.modules.get(module.__name__) is module,
                    "consumer relationship module was replaced")
            HISTORY._verify_namespace(module, before)
        for name, raw in self.consumer_captures.items():
            require(self.take(name) == raw,
                    "terminal consumer callback differs from complete current bytes: " + name)
        self.physical.verify()

    def forward_graph(self, stage, raw):
        if stage != consumer.STAGE:
            return super().forward_graph(stage, raw)
        require(raw == self.previous_files[consumer.GRAPH],
                "retained author did not reproduce the complete previous proof consumer")
        result = consumer.forward(raw, self.physical.read)
        require(result == self.current_files[consumer.GRAPH],
                "author did not reproduce the complete current proof consumer")
        self.verify()
        return result

    def consumer_record(self):
        self.verify()
        record = consumer.observation(self.current_files[consumer.GRAPH], self.physical.read)
        return dict(record,
            additional_whole_predecessors={
                name: {"actual_current": consumer.pin(self.current_files[name]),
                       "historical_predecessor": consumer.pin(self.previous_files[name])}
                for name in ADDITIONAL_PATHS},
            complete_original_policy_predecessors=11,
            complete_additional_predecessors=3,
            current_physical_capture_rewritten=False)


def checked_preimages(current, old):
    require(type(current) is dict and type(old) is dict
            and set(current) == set(old) == set(CURRENT_PATHS),
            "copied fixture requires eleven policy and three consumer preimages")
    previous.checked_preimages(
        {name: current[name] for name in previous.CURRENT_PATHS},
        {name: old[name] for name in previous.CURRENT_PATHS})
    require(consumer.predecessor(current[consumer.GRAPH]) == old[consumer.GRAPH],
            "complete consumer fixture inverse differs")
    for name in ENTRYPOINT_BEFORE:
        require(entrypoint_input_predecessor(name, current[name]) == old[name],
                "complete public entrypoint fixture inverse differs")
    return True


def _policy_namespaces():
    rows = previous._policy_namespaces()
    rows.extend((module, HISTORY._namespace(module)) for module in (previous, consumer))
    return rows


def _previous_view():
    checked_previous()
    namespace = dict(vars(previous), MODULE=MODULE, PolicyReader=ConsumerReader,
                     SOURCES=SOURCES, GRAPH_PATHS=GRAPH_PATHS,
                     checked_preimages=checked_preimages,
                     _policy_namespaces=_policy_namespaces)
    original = previous._previous_view
    selected = FunctionType(original.__code__, namespace, original.__name__,
                            original.__defaults__, original.__closure__)
    selected.__kwdefaults__ = original.__kwdefaults__
    require(LOADED._code_shape(selected.__code__) == LOADED._code_shape(original.__code__),
            "complete original preparation factory changed")
    return selected()


def historical_reader(read, *, root=ROOT):
    selected = ConsumerReader(root, read)
    selected.verify()
    return selected.read


def historical_buffers(capture):
    """Keep extra current-source relationships separate from the old 18 rows."""
    selected = ConsumerReader(capture.root, capture.read)
    return selected, {name: selected.previous_files[name] for name in ADDITIONAL_PATHS}


def bridge_view():
    return _previous_view().bridge_view()


def binding_view(selected_bridge=None):
    return _previous_view().binding_view(selected_bridge)


def native_bridge_view():
    return _previous_view().native_bridge_view()


def common_native_view():
    return _previous_view().common_native_view()


def bridge_derivation_view():
    return _previous_view().bridge_derivation_view()


def prepare(root=ROOT, *, write=False):
    selected = ConsumerReader(root)
    try:
        result = _previous_view().prepare(root, write=write)
        return dict(result, native_final_policy_selection=selected.record(),
                    native_final_proof_consumer_selection=selected.consumer_record())
    finally:
        selected.verify()


def run_borrowed(root=ROOT, *, suite="borrowed"):
    selected = ConsumerReader(root)
    try:
        result = _previous_view().run_borrowed(root, suite=suite)
        require(result["copied_fixture_custody"]["changed_paths"] == list(CURRENT_PATHS),
                "complete borrowed fixture differs from fourteen registered paths")
        return dict(result, native_final_policy_selection=selected.record(),
                    native_final_proof_consumer_selection=selected.consumer_record())
    finally:
        selected.verify()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--suite", choices=("borrowed",))
    args = parser.parse_args()
    require(not (args.write and args.suite), "historical controls never write current sources")
    result = run_borrowed(args.root, suite=args.suite) if args.suite else prepare(args.root, write=args.write)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
