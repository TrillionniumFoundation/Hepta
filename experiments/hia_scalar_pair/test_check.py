"""Source controls with synthetic inputs, independent of retained host runs."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.hia_scalar_pair import check


class ScalarPairControls(unittest.TestCase):
    def test_digest_and_exact_json(self):
        self.assertEqual(check.decoded(b'{"status":"PASS"}\n'), {"status": "PASS"})
        with self.assertRaises(ValueError):
            check.decoded(b'{"status":"FAIL","status":"PASS"}\n')
        with self.assertRaises(ValueError):
            check.exact({"returncode": False}, {"returncode": 0}, "type changed")

    def test_pinned_terminal_and_exact_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp).resolve()
            (folder / "qualification").mkdir()
            for name in check.streams(check.OUTER) | {"TERMINAL.json", "source-manifest.json"}:
                (folder / name).write_bytes(b"{}\n")
            with self.assertRaisesRegex(ValueError, "independent pin"):
                check.read_run(folder, folder, "0" * 64)
            (folder / "extra.json").write_bytes(b"{}\n")
            with self.assertRaisesRegex(ValueError, "inventory"):
                check.read_run(folder, folder, "0" * 64)

    def test_no_aliases(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp).resolve()
            (folder / "one").write_bytes(b"data")
            (folder / "two").hardlink_to(folder / "one")
            with self.assertRaises(ValueError):
                check.read_set(folder, {"one", "two"})
            (folder / "two").unlink()
            (folder / "two").symlink_to(folder / "one")
            with self.assertRaises((OSError, ValueError)):
                check.read_set(folder, {"one", "two"})

    def test_retained_commands(self):
        files = {"run.stdout": b"data", "run.stderr": b""}
        row = {"argv": ["bin"], "label": "run", "status": "COMPLETED", "returncode": 0,
               "wall_seconds": 0.5, "timeout_seconds": 1, "effective_timeout_seconds": 1,
               "stdout_sha256": check.digest(b"data"), "stdout_retained_bytes": 4,
               "stderr_sha256": check.digest(b""), "stderr_retained_bytes": 0}
        expected = [("run", ["bin"], 1)]
        check.check_commands([row], expected, files, inner=True)
        for key, value in (("argv", ["wrong"]), ("returncode", False), ("status", "STARTED"),
                           ("wall_seconds", 1.01), ("wall_seconds", float("nan")),
                           ("effective_timeout_seconds", 60), ("stdout_retained_bytes", 3),
                           ("stderr_sha256", "0" * 64)):
            with self.subTest(field=key), self.assertRaises(ValueError):
                check.check_commands([{**row, key: value}], expected, files, inner=True)

    def test_all_frozen_returns_and_missing_row(self):
        workload = check.scalar.fixtures()
        values = [c["expected"] for w in workload for c in w["cases"]]
        raw = "".join(f"case {i} {n:016x}\n" for i, n in enumerate(values)).encode()
        inner = {"native-observer.stdout": raw, "native-observer.stderr": b""}
        observation, rows = check.replay(inner, workload, [b""] * 11, False)
        self.assertEqual((observation["cases"], len(rows.splitlines())), (868, 868))
        self.assertEqual(rows, raw)
        for invalid in (raw[:-1], raw.split(b"\n", 1)[1], raw + raw, raw.replace(b"case 2 ", b"case 1 ")):
            with self.assertRaises(ValueError):
                check.replay({**inner, "native-observer.stdout": invalid}, workload, [b""] * 11, False)

    def test_wrong_host(self):
        files = {"uname.stdout": b"Linux test-host 1 version x86_64\n",
                 "cpu.stdout": b'{"lscpu":[{"data":"x86_64"}]}'}
        terminal = {"uname": dict(system="Linux", machine="x86_64", node="test-host",
                                  release="1", version="version")}
        check.check_host(terminal, files, False)
        with self.assertRaises(ValueError):
            check.check_host(terminal, files, True)
        files["cpu.stdout"] = b'{"lscpu":[{"data":"aarch64"}]}'
        with self.assertRaises(ValueError):
            check.check_host(terminal, files, False)


if __name__ == "__main__":
    unittest.main()
