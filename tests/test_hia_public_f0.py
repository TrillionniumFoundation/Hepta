"""No live M3 installation or generated code is required for these controls."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import cli, hia_public_f0 as public
from hepta.hia_producer_scope_state import COMPILER_PRODUCER
from tools import hia_core_reference


class PublicF0Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        self.manifest = self.folder / "package" / public.MANIFEST
        self.manifest.parent.mkdir()
        self.manifest.write_bytes(b"{}")
        self.pin = sha256(b"{}").hexdigest()
        self.selection = dict(checkout=self.folder / "subject", manifest=self.manifest,
                              manifest_sha256=self.pin)
        self.output = self.folder / "new.o"
        self.options = ["--checkout", str(self.selection["checkout"]), "--manifest", str(self.manifest),
                        "--manifest-sha256", self.pin, "-o", str(self.output)]

    def test_explicit_mode_and_reference_route(self):
        args = ["emit-public-f0", *self.options]
        for command, prefix in ((cli.hia_main, ["--bootstrap"]), (hia_core_reference.main, [])):
            with patch.object(public, "emit_public_f0", return_value=(b"", {"ok": True})) as emit:
                out = io.StringIO()
                with redirect_stdout(out):
                    self.assertEqual(command(prefix + args), 0)
                self.assertEqual(json.loads(out.getvalue()), {"ok": True})
                emit.assert_called_once_with(**self.selection, output=self.output)
        self.assertNotIn("emit-public-f0", cli.HIA_AGENT_ACTIONS)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.hia_main(args)

    def test_unknown_and_missing_options(self):
        for tail in (["--kind", "shared"], ["--source", "changed"], ["--execute"], ["--adopt"],
                     ["--entry", "f32"], ["--target", "arm64"], ["--foreign-buffer-exports", "f0"]):
            with self.subTest(tail=tail), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                cli.hia_main(["--bootstrap", "emit-public-f0", *self.options, *tail])
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.hia_main(["--bootstrap", "emit-public-f0", *self.options[:-2]])

    def test_explicit_native_selection_does_not_fall_back(self):
        with patch.dict(os.environ, {"HEPTA_HIA_CLI_MANIFEST": "native-selection"}), \
                patch("hepta.hia_cli_native.installed_cli") as selected, \
                patch.object(public, "emit_public_f0") as emit:
            selected.return_value.run.return_value = 2
            self.assertEqual(cli.hia_main(["--bootstrap", "emit-public-f0", *self.options]), 2)
            selected.assert_called_once_with("native-selection")
            emit.assert_not_called()
        with patch.dict(os.environ, {"HEPTA_HIA_CLI_MANIFEST": "native-selection"}):
            with self.assertRaisesRegex(ValueError, "cannot inherit"):
                public.emit_public_f0(**self.selection)

    def test_nested_producer_and_stale_pin(self):
        token = COMPILER_PRODUCER.set(object())
        try:
            with self.assertRaisesRegex(ValueError, "cannot inherit"):
                public.emit_public_f0(**self.selection)
        finally:
            COMPILER_PRODUCER.reset(token)
        with self.assertRaisesRegex(ValueError, "stale operator"):
            public.emit_public_f0(**dict(self.selection, manifest_sha256="0"*64))
        alias = self.folder / public.MANIFEST
        alias.symlink_to(self.manifest)
        with self.assertRaisesRegex(ValueError, "canonical installed"):
            public.emit_public_f0(**dict(self.selection, manifest=alias))

    def test_paths_fail_before_starting_compiler(self):
        self.output.write_bytes(b"existing owner")
        alias = self.folder / "alias.o"
        alias.symlink_to(self.output)
        for path in (self.output, alias, self.folder / "wrong.so", self.manifest.parent / "extra.o",
                     self.folder / "absent" / "new.o"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "fresh, external"):
                public.emit_public_f0(**self.selection, output=path)
        self.assertTrue(alias.is_symlink())
        self.assertEqual(self.output.read_bytes(), b"existing owner")

    def test_reviewed_revisions_are_whole_pairs(self):
        root = self.folder.resolve()
        heads, trees = zip(*public.REVIEWED)
        self.assertEqual(len(set(heads)), len(public.REVIEWED))
        self.assertEqual(len(set(trees)), len(public.REVIEWED))
        for rev in ((h, t) for h in (*heads, "0"*40) for t in (*trees, "0"*40)):
            with self.subTest(revision=rev), patch.object(public.sys, "platform", "linux"), \
                    patch.object(public.platform, "machine", return_value="x86_64"), \
                    patch.object(public.subprocess, "check_output", side_effect=[
                        ("\n".join(rev)+"\n").encode(), b""]):
                if rev in public.REVIEWED:
                    self.assertEqual(public.check_checkout(root), rev)
                else:
                    with self.assertRaisesRegex(ValueError, "wrong bootstrap revision"):
                        public.check_checkout(root)

    def test_manifest_checkout_binding(self):
        root = self.folder.resolve()
        for rev in public.REVIEWED:
            with patch.object(public, "check_checkout", return_value=rev):
                row = dict(head=rev[0], tree=rev[1], root=str(root), status="")
                wire = json.dumps(row)
                self.assertEqual(public._bind_checkout(root, json.dumps({"checkout":row})), rev)
                with self.assertRaisesRegex(ValueError, "duplicate manifest key"):
                    public._bind_checkout(root, '{"checkout":'+wire+',"checkout":'+wire+'}')
                for k in row:
                    with self.subTest(changed=k), self.assertRaisesRegex(ValueError, "checkout differ"):
                        public._bind_checkout(root, json.dumps({"checkout": dict(row, **{k:"other"})}))

    def test_incomplete_or_foreign_elf(self):
        for data in (b"", b"\x7fELF", bytes(628688), bytearray(628688), bytes(629272), bytes(628108)):
            with self.assertRaisesRegex(ValueError, "pinned public"):
                public.recheck_public_f0(data)
        self.output.write_bytes(b"bad")
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.hia_main(["--bootstrap", "recheck-public-f0", str(self.output)])
        self.assertEqual(code, 2)
        self.assertFalse(json.loads(out.getvalue())["ok"])


if __name__ == "__main__":
    unittest.main()
