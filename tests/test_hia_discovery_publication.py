"""Discovery may batch only before a complete service escapes its constructor."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import os
from pathlib import Path
import stat
import tempfile
import threading
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentStore, AgentRejected


class DiscoveryPublication(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_one_directory_barrier_and_full_wal_commit(self):
        seen = []
        fsync = os.fsync
        def observe(fd):
            seen.append("directory" if stat.S_ISDIR(os.fstat(fd).st_mode) else "file")
            return fsync(fd)
        with closing(AgentStore(self.root)) as store:
            self.assertEqual(store.db.execute("PRAGMA synchronous").fetchone()[0], 2)
            store.db.set_trace_callback(lambda sql: seen.append(sql) if sql == "COMMIT" else None)
            with patch("os.fsync", side_effect=observe):
                with store.publish_discovery():
                    refs = [store.put(bytes([index]), "discovery") for index in range(12)]
                    self.assertEqual(store.get(refs[0])[0], b"\0")
                    self.assertEqual(store.put(b"\0", "discovery"), refs[0])
            self.assertEqual(seen, ["file"] * 12 + ["directory", "COMMIT"])
        with closing(AgentStore(self.root)) as current:
            self.assertEqual([current.get(r)[0] for r in refs], [bytes([n]) for n in range(12)])

    def test_no_early_visibility_or_journal_entry_on_barrier_error(self):
        with closing(AgentStore(self.root)) as first, closing(AgentStore(self.root)) as other:
            def fail():
                self.assertEqual(other.db.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0], 0)
                raise OSError("directory barrier")
            with patch.object(first, "_sync_artifact_directory", side_effect=fail):
                with self.assertRaisesRegex(OSError, "directory barrier"):
                    with first.publish_discovery():
                        first.profile("test", {"v": 1})
            for table in ("artifacts", "profiles"):
                self.assertEqual(first.db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0], 0)
            self.assertFalse(first.db.in_transaction)
            self.assertIsNone(first._discovery_writes)
            with first.publish_discovery():
                profile, artifact = first.profile("test", {"v": 1})
            self.assertEqual(other.check_profile(profile, profile), {"v": 1})
            self.assertEqual(other.get_json(artifact)[0], {"v": 1})

    def test_file_sync_failure_leaves_no_name_or_row(self):
        with closing(AgentStore(self.root)) as store:
            with patch("os.fsync", side_effect=OSError("file barrier")):
                with self.assertRaisesRegex(OSError, "file barrier"):
                    with store.publish_discovery():
                        store.put(b"first", "discovery")
            self.assertEqual(list(store.artifacts.iterdir()), [])
            self.assertEqual(store.db.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0], 0)
            ref = store.put(b"first", "discovery")
            self.assertEqual(store.get(ref)[0], b"first")

    def test_aborted_constructor_keeps_no_visible_refs(self):
        with closing(AgentStore(self.root)) as store:
            with self.assertRaisesRegex(RuntimeError, "cancel"):
                with store.publish_discovery():
                    previous = store.put(b"abort", "discovery")
                    raise RuntimeError("cancel")
            with self.assertRaises(AgentRejected):
                store.get(previous)
            self.assertFalse(any(p.name.startswith(".write-") for p in store.artifacts.iterdir()))

    def test_no_file_barrier_skipped_outside_bootstrap(self):
        with closing(AgentStore(self.root)) as store:
            with patch.object(store, "_sync_artifact_directory", wraps=store._sync_artifact_directory) as barrier:
                store.put(b"one", "user")
                store.put(b"two", "user")
                self.assertEqual(barrier.call_count, 2)

    def test_concurrent_startup_reopens_same_manifest(self):
        barrier = threading.Barrier(4)
        def open_service(_):
            barrier.wait(timeout=10)
            with closing(HIAAgentService(self.root)) as service:
                return service.manifest, service.profiles, service.resources
        with ThreadPoolExecutor(max_workers=4) as executor:
            records = list(executor.map(open_service, range(4)))
        self.assertTrue(all(row == records[0] for row in records))
        with closing(HIAAgentService(self.root)) as service:
            self.assertEqual((service.manifest, service.profiles, service.resources), records[0])


if __name__ == "__main__":
    unittest.main()
