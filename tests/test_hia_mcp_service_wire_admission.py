"""Preserve complete old session authors while restoring original HIA wire admission."""
from hashlib import sha256
from pathlib import Path
import importlib.util
import tempfile
import types
import unittest

from tools import generate_hia_mcp_service_session as session
from tools import generate_hia_mcp_http_session_policy as http

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_AUTHOR = (15357, "96c1c0c70ec75affd34ebe8b639b8efdc651a435887ab8d9c1ea4094ef5f13ab")
ORIGINAL_STDIO = (286088, "be3ce63cd276a6462d18c6dff81cd35157de0cb2fa097427d9dd4ec9c81fe215")
ORIGINAL_HTTP = (313350, 'b3c37ffb61a3d9e71b5312f4c09da81aef7a80c72027bc3d1dd0e61a5c4aaf11')
OLD_SIGNATURE = "def render(*, allow_line_bom=True):"
NEW_SIGNATURE = "def render(*, allow_line_bom=True, enforce_hia_wire=True):"
ADDED_BLOCK = '    if type(enforce_hia_wire) is not bool:\n        raise ValueError(\'unknown HIA wire admission source profile\')\n    if enforce_hia_wire:\n        marker = "        # The independent SDK owns typed envelope and known-field admission."\n        guard = "        if session_get(w, 56) <= 11:\\n            observed = widen(route(s, o, w))\\n            if observed != 88 or get(o, 80) != 0:\\n                return tool_wire(o, session_id(s, o, w))\\n"\n        if policy.count(marker) != 1:\n            raise ValueError(\'reviewed HIA tool wire admission site changed\')\n        policy = policy.replace(marker, guard + marker, 1)\n'

def original_author():
    raw = Path(session.__file__).read_bytes()
    text = raw.decode()
    if text.count(NEW_SIGNATURE) != 1 or text.count(ADDED_BLOCK) != 1:
        raise ValueError("complete wire-admission successor anchors differ")
    original = text.replace(NEW_SIGNATURE, OLD_SIGNATURE).replace(ADDED_BLOCK, "").encode()
    if (len(original), sha256(original).hexdigest()) != ORIGINAL_AUTHOR:
        raise ValueError("complete original session author differs")
    return original

class SessionWireAdmissionSourceTests(unittest.TestCase):
    def test_complete_original_author_and_stdio_source_survive(self):
        original = original_author()
        self.assertEqual((len(original), sha256(original).hexdigest()), ORIGINAL_AUTHOR)
        old_source = session.render(enforce_hia_wire=False).encode()
        self.assertEqual((len(old_source), sha256(old_source).hexdigest()), ORIGINAL_STDIO)

    def test_complete_original_http_source_survives(self):
        original = original_author()
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "original_session.py"
            path.write_bytes(original)
            prior = types.ModuleType("_original_complete_session")
            prior.__file__ = str(path)
            exec(compile(original, str(path), "exec"), prior.__dict__)
            old_base = http.base
            try:
                http.base = prior
                raw = http.render().encode()
            finally:
                http.base = old_base
        self.assertEqual((len(raw), sha256(raw).hexdigest()), ORIGINAL_HTTP)

    def test_current_stdio_and_http_are_normal_generated_sources(self):
        self.assertEqual(session.render().encode(), (ROOT / session.SOURCE).read_bytes())
        self.assertEqual(http.render().encode(), (ROOT / "examples/hia_bootstrap/mcp_http_session_policy.hepta").read_bytes())

    def test_all_original_session_policy_and_capacity_constants_survive(self):
        original = original_author()
        prior = types.ModuleType("_original_complete_session_constants")
        prior.__file__ = session.__file__
        exec(compile(original, str(session.__file__), "exec"), prior.__dict__)
        self.assertEqual(prior.POLICY, session.POLICY)
        for name in ("STATE_OFFSET", "SDK_OFFSET", "WORKSPACE_BYTES", "RESPONSE_BYTES", "LIMIT", "DISPATCH", "CLOSE", "DISPATCH_MAGIC", "SDK_MAGIC"):
            self.assertEqual(getattr(prior, name), getattr(session, name), name)

    def test_unknown_source_profile_is_rejected(self):
        for value in (None, 0, 1, "", "current", [], {}):
            with self.assertRaises(ValueError):
                session.render(enforce_hia_wire=value)

if __name__ == "__main__":
    unittest.main()
