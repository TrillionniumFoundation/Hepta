"""Selected experimental Win64 hosted-only refusal before Core admission."""
from hashlib import sha256
import os
import unittest
from unittest.mock import patch
from hepta import hia_native_helpers as helpers
from hepta import hia_core_lowering_selection as lowering
from hepta import hia_machine_x64 as machine
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE
from experiments.hia_win64_ndu_word_object_20261224 import emit


class Win64HostedBoundaryTests(unittest.TestCase):
    def test_selected_owners_refuse_before_admission_or_native_image(self):
        raw, wire = b"inert source", b"{}"
        clean = {k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        with patch.dict(os.environ, clean, clear=True), \
             patch.object(emit,"SOURCE_SHA",sha256(raw).hexdigest()), \
             patch.object(emit,"MANIFEST_SHA",sha256(wire).hexdigest()), \
             patch.object(emit,"assemble_program",side_effect=AssertionError("assembly entered")) as assembly, \
             patch.object(emit,"verify_program",side_effect=AssertionError("Core entered")) as core, \
             patch.object(emit,"_implementation_hash",side_effect=AssertionError("native owner queried")) as identity:
            for value in ("selected",""):
                with self.subTest(manifest=value), patch.dict(os.environ, {"HEPTA_HIA_ASSEMBLY_CORE_MANIFEST":value}):
                    with self.assertRaisesRegex(ValueError,"native helper selections"):
                        emit.emit(raw,wire)
            with helpers.native_helpers_scope():
                with self.assertRaisesRegex(ValueError,"native helper scope"):
                    emit.emit(raw,wire)
                with patch.object(helpers,"_CORE_ARM64_BUILD",object()):
                    with self.assertRaisesRegex(ValueError,"native helper scope"):
                        emit.emit(raw,wire)
            for state, message in ((MODULE_CORE_JSON_INTAKE,"private producer state"),
                                   (lowering._OWNER,"selected native machine owner"),
                                   (machine._NATIVE_OWNER,"selected native machine owner")):
                token = state.set(object())
                try:
                    with self.assertRaisesRegex(ValueError,message):
                        emit.emit(raw,wire)
                finally:
                    state.reset(token)
            assembly.assert_not_called()
            core.assert_not_called()
            identity.assert_not_called()


if __name__ == "__main__":
    unittest.main()
