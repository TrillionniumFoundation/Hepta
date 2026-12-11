"""Retain one complete two-protocol assertion after Worker v2 retirement."""
import ast
from hashlib import sha256
from pathlib import Path

from tools.hia_page_retired_profile import original_two_profile_inputs

CONTROL = "tests/test_hia_page_profile_composition.py"
CLASS = "CurrentPageProfileCompositionTests"
METHOD = "test_two_path_inverse_rejects_unrelated_current_profile_changes"
METHOD_PIN = (658, "54a52cbad7882621505fb7d3c9a817fa228712a428350d45c4f260a68695210d")


def bind(namespace):
    root = Path(namespace["ROOT"]).resolve(strict=True)
    path = root / CONTROL
    if Path(namespace["__file__"]).resolve(strict=True) != path:
        raise ValueError("retained Page assertion selected another control source")
    raw = path.read_bytes()
    classes = [node for node in ast.parse(raw).body
               if isinstance(node, ast.ClassDef) and node.name == CLASS]
    if len(classes) != 1:
        raise ValueError("one complete current Page control class required")
    methods = [node for node in classes[0].body
               if isinstance(node, ast.FunctionDef) and node.name == METHOD]
    if len(methods) != 1:
        raise ValueError("one unchanged two-protocol Page assertion required")
    node = methods[0]
    method = b"".join(raw.splitlines(keepends=True)[node.lineno - 1:node.end_lineno])
    if (len(method), sha256(method).hexdigest()) != METHOD_PIN:
        raise ValueError("complete original Page assertion bytes differ")
    cls = namespace[CLASS]
    original = getattr(cls, METHOD)

    def historical_inputs(self):
        if namespace["ROOT"] != root:
            raise ValueError("Page assertion source root changed before selection")
        with original_two_profile_inputs(root) as (fixture, review):
            namespace["ROOT"] = fixture
            try:
                original(self)
            finally:
                observed = namespace["ROOT"]
                namespace["ROOT"] = root
                if observed != fixture or path.read_bytes() != raw:
                    raise ValueError("Page assertion input selection or complete source changed")
            self.retired_profile_input_review = review

    historical_inputs.__name__ = METHOD
    historical_inputs.__doc__ = original.__doc__
    setattr(cls, METHOD, historical_inputs)
