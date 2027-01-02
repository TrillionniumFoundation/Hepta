"""Adversarial source identity and clean export checks for Selfhost-Core."""
from __future__ import annotations

from collections import Counter
from contextlib import ExitStack, contextmanager
import errno
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from tools.hia_selfhost_contract import (CONTRACT_PATH, PROFILE, ROOT,
                                       validate_contract)
from tools.replay_hia_selfhost_cold import cold_replay
from tools.hia_selfhost_failure_evidence import EVIDENCE_ENV, cold_failure_evidence


@contextmanager
def _snapshot_source_fixture():
    """Real small source files; no executable fixture or native admission."""
    from tools import hia_selfhost_contract as contract
    with tempfile.TemporaryDirectory(prefix="hia-source-snapshot-") as temporary:
        root = Path(temporary)
        for name in ("hepta", "tools", "docs"):
            (root / name).mkdir()
        (root / "hepta/seed.py").write_bytes(b"VALUE = 1\n")
        (root / "tools/helper.py").write_bytes(b"VALUE = 2\n")
        shadow = root / "rust/hia-core-shadow"
        shadow.mkdir(parents=True)
        for name in ("Cargo.toml", "Cargo.lock"):
            (shadow / name).write_bytes((ROOT / "rust/hia-core-shadow" / name).read_bytes())
        with (patch.object(contract, "SOURCE_FILES", ("tools/helper.py",)),
              patch.object(contract, "CURRENT_MODULE_FILES", ()),
              patch.object(contract, "CURRENT_MODULE_DIRECTORIES", ("hepta", "tools"))):
            # Raw contract whitespace is deliberately distinct from the
            # generator's default. Its exact bytes must bind the snapshot.
            raw = json.dumps(contract.support_contract(root), sort_keys=True).encode() + b"\r\n"
            (root / CONTRACT_PATH).write_bytes(raw)
            yield contract, root, raw


class SelfhostContractTests(unittest.TestCase):
    def _qualification_host_refused(self, changes, message):
        from tools import qualify_hia_selfhost as qualification
        with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
            output = Path(temporary) / "qualification.json"
            # Model the declared host for isolated absent-API controls. Actual
            # kernel-probe controls below require a real supported Linux host.
            for change in (
                patch.object(qualification.platform, "system", return_value="Linux"),
                patch.object(qualification.platform, "machine", return_value="x86_64"),
                patch.object(qualification.shutil, "which", return_value="/usr/bin/ld"),
                patch.object(os, "memfd_create", getattr(os, "memfd_create", Mock()), create=True),
                patch.object(os, "MFD_ALLOW_SEALING", 2, create=True),
                patch.object(os, "RTLD_LOCAL", 0, create=True),
                patch.object(os, "RTLD_NOW", 2, create=True),
                *changes,
            ):
                stack.enter_context(change)
            later = [stack.enter_context(patch.object(qualification, name,
                         side_effect=AssertionError("later qualification work: " + name)))
                     for name in ("validate_contract", "validated_snapshot", "source_manifest",
                                  "build_seed", "compile_stage", "invoke")]
            references = stack.enter_context(patch("tools.hia_selfhost_references.build_references",
                                      side_effect=AssertionError("independent references started")))
            child = stack.enter_context(patch("subprocess.Popen", side_effect=AssertionError("child started")))
            with self.assertRaisesRegex(RuntimeError, message):
                qualification.qualify(output)
            for effect in (*later, references, child):
                effect.assert_not_called()
            self.assertEqual(list(Path(temporary).iterdir()), [])

    def _qualification_reference_boundary(self):
        from tools import qualify_hia_selfhost as qualification
        class ReferencesReached(RuntimeError):
            pass
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "qualification.json"
            with (patch.object(qualification, "validated_snapshot", return_value=({}, {})),
                  patch.object(qualification, "source_manifest", return_value={}),
                  patch("tools.hia_selfhost_references.build_references", side_effect=ReferencesReached) as references,
                  patch.object(qualification, "build_seed", side_effect=AssertionError("seed started")) as seed,
                  patch.object(qualification, "invoke", side_effect=AssertionError("native invocation")) as invoke,
                  patch("subprocess.Popen", side_effect=AssertionError("child started")) as child):
                with self.assertRaises(ReferencesReached):
                    qualification.qualify(output)
                references.assert_called_once()
                seed.assert_not_called()
                invoke.assert_not_called()
                child.assert_not_called()
                self.assertTrue(output.with_suffix(".evidence").is_dir())

    def test_qualification_missing_memfd_or_loader_flags_refuses_before_work(self):
        for name in ("memfd_create", "MFD_ALLOW_SEALING", "RTLD_LOCAL", "RTLD_NOW"):
            with self.subTest(name=name):
                self._qualification_host_refused(
                    [patch.object(os, name, None, create=True)], "os\\." + name)

    def test_qualification_missing_fcntl_refuses_before_work(self):
        import sys
        self._qualification_host_refused(
            [patch.dict(sys.modules, {"fcntl": None})], "stdlib loader support.*fcntl")

    def test_qualification_kernel_memfd_refusal_precedes_references(self):
        self._qualification_host_refused(
            [patch.object(os, "memfd_create", side_effect=OSError(errno.ENOSYS, "memfd unavailable"), create=True)],
            "sealed memfd native loader.*memfd unavailable")

    @unittest.skipUnless(platform.system() == "Linux" and callable(getattr(os, "memfd_create", None)),
                         "actual Linux sealed memfd probe required")
    def test_qualification_seal_failure_closes_probe_before_work(self):
        import fcntl
        created, create = [], os.memfd_create
        def tracked_create(*args):
            fd = create(*args)
            created.append(fd)
            return fd
        self._qualification_host_refused(
            [patch.object(os, "memfd_create", side_effect=tracked_create),
             patch.object(fcntl, "fcntl", side_effect=OSError(errno.EPERM, "sealing denied"))],
            "sealed memfd native loader.*sealing denied")
        self.assertEqual(len(created), 1)
        with self.assertRaises(OSError) as closed:
            os.fstat(created[0])
        self.assertEqual(closed.exception.errno, errno.EBADF)

    @unittest.skipUnless(platform.system() == "Linux" and callable(getattr(os, "memfd_create", None)),
                         "actual Linux sealed memfd probe required")
    def test_qualification_incomplete_seals_refuse_and_close_probe(self):
        import fcntl
        created, create, real_fcntl = [], os.memfd_create, fcntl.fcntl
        def tracked_create(*args):
            fd = create(*args)
            created.append(fd)
            return fd
        def incomplete(fd, command, *args):
            return 0 if command == getattr(fcntl, "F_GET_SEALS", 1034) else real_fcntl(fd, command, *args)
        self._qualification_host_refused(
            [patch.object(os, "memfd_create", side_effect=tracked_create),
             patch.object(fcntl, "fcntl", side_effect=incomplete)], "kernel did not retain all required seals")
        self.assertEqual(len(created), 1)
        with self.assertRaises(OSError) as closed:
            os.fstat(created[0])
        self.assertEqual(closed.exception.errno, errno.EBADF)

    @unittest.skipUnless(platform.system() == "Linux" and callable(getattr(os, "memfd_create", None)),
                         "actual Linux sealed memfd probe required")
    def test_qualification_missing_proc_fd_refuses_before_work(self):
        self._qualification_host_refused(
            [patch("builtins.open", side_effect=FileNotFoundError(errno.ENOENT, "/proc/self/fd unavailable"))],
            "sealed memfd native loader.*proc/self/fd unavailable")

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
                         and callable(getattr(os, "memfd_create", None)) and shutil.which("ld"),
                         "actual Linux x86-64 sealed loader host required")
    def test_qualification_supported_host_enters_original_reference_flow(self):
        self._qualification_reference_boundary()

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
                         and callable(getattr(os, "memfd_create", None)) and shutil.which("ld"),
                         "actual Linux x86-64 sealed loader host required")
    def test_qualification_missing_python_seal_names_keeps_existing_uapi_path(self):
        import fcntl
        import sys
        from types import ModuleType
        without_names = ModuleType("fcntl")
        without_names.fcntl = fcntl.fcntl
        with patch.dict(sys.modules, {"fcntl": without_names}):
            self._qualification_reference_boundary()

    def test_validated_snapshot_reads_actual_members_once_and_binds_original_contract_bytes(self):
        from tools.hia_selfhost_contract import validated_snapshot
        expected = validate_contract()
        raw_contract = (ROOT / CONTRACT_PATH).read_bytes()
        reads = Counter()
        original = Path.read_bytes

        def observed(path):
            data = original(path)
            reads[path.relative_to(ROOT).as_posix()] += 1
            return data

        with patch.object(Path, "read_bytes", observed):
            declared, snapshot = validated_snapshot()
        self.assertEqual(declared, expected)
        self.assertEqual(snapshot, {**expected["source_identity"]["files"],
                                    CONTRACT_PATH: sha256(raw_contract).hexdigest()})
        expected_reads = Counter({name: 1 for name in snapshot})
        # Every source is hashed once. The same contract bytes are re-read
        # independently after the scan to reject an in-scan contract change.
        expected_reads[CONTRACT_PATH] = 2
        self.assertEqual(reads, expected_reads)

    def test_validated_snapshot_refuses_actual_inventory_and_support_changes(self):
        with _snapshot_source_fixture() as (contract, root, raw):
            declared, before = contract.validated_snapshot(root)
            self.assertEqual(declared, contract.validate_contract(root))
            self.assertEqual(before[CONTRACT_PATH], sha256(raw).hexdigest())
            self.assertNotEqual(raw, (json.dumps(declared, indent=2, sort_keys=True) + "\n").encode())
            for case in ("missing", "added_package_source", "changed_source", "support_metadata"):
                helper, added = root / "tools/helper.py", root / "hepta/added.py"
                if case == "missing":
                    helper.unlink()
                elif case == "added_package_source":
                    added.write_bytes(b"VALUE = 3\n")
                elif case == "changed_source":
                    helper.write_bytes(b"VALUE = 99\n")
                else:
                    changed = json.loads(raw)
                    changed["limits"]["functions"] += 1
                    (root / CONTRACT_PATH).write_text(json.dumps(changed))
                expected_error = FileNotFoundError if case == "missing" else ValueError
                for reader in (contract.validate_contract, contract.validated_snapshot):
                    with self.subTest(case=case, reader=reader.__name__), self.assertRaises(expected_error):
                        reader(root)
                helper.write_bytes(b"VALUE = 2\n")
                if added.exists():
                    added.unlink()
                (root / CONTRACT_PATH).write_bytes(raw)

    def test_validated_snapshot_does_not_reuse_returned_values_across_boundaries(self):
        with _snapshot_source_fixture() as (contract, root, raw):
            declared, before = contract.validated_snapshot(root)
            before["hepta/seed.py"] = "changed returned map"
            declared["source_identity"]["files"]["hepta/seed.py"] = "changed returned declaration"
            fresh, after = contract.validated_snapshot(root)
            self.assertEqual(after["hepta/seed.py"], sha256((root / "hepta/seed.py").read_bytes()).hexdigest())
            self.assertEqual(fresh["source_identity"]["files"]["hepta/seed.py"], after["hepta/seed.py"])
            (root / "hepta/seed.py").write_bytes(b"VALUE = 7\n")
            with self.assertRaisesRegex(ValueError, "source closure"):
                contract.validated_snapshot(root)
            with self.assertRaises(TypeError):
                contract.validated_snapshot(root, source_manifest=after)

    def test_reference_producer_keeps_distinct_actual_before_and_after_observations(self):
        from tools import hia_selfhost_references as references
        with _snapshot_source_fixture() as (contract, root, raw):
            captures = []

            def capture():
                observed = contract.validated_snapshot(root)
                captures.append(observed[1])
                return observed

            # The reference builder is a data-only stub. Actual contract/source
            # readers and the production producer's before/after checks run.
            builder = SimpleNamespace(independent_resource_reference=lambda: {"cases": []})
            with patch.object(references, "validated_snapshot", capture), \
                    patch.object(references.importlib, "import_module", return_value=builder):
                report = references.produce("resource")
                self.assertEqual(len(captures), 2)
                self.assertIsNot(captures[0], captures[1])
                self.assertEqual(captures[0], captures[1])
                self.assertEqual(report["source_manifest_sha256"], references.digest(captures[0]))

                def change_source_and_contract():
                    (root / "hepta/seed.py").write_bytes(b"VALUE = 8\n")
                    (root / CONTRACT_PATH).write_text(json.dumps(contract.support_contract(root)))
                    return {"cases": []}

                captures.clear()
                builder.independent_resource_reference = change_source_and_contract
                with self.assertRaisesRegex(ValueError, "source changed during execution"):
                    references.produce("resource")
                self.assertEqual(len(captures), 2)
                self.assertNotEqual(captures[0], captures[1])

    def test_reference_parent_still_checks_actual_sources_after_all_workers(self):
        from tools import hia_selfhost_references as references
        from tools.qualify_hia_selfhost import PHASE_REFERENCE_FILES
        with _snapshot_source_fixture() as (contract, root, raw):
            _, before = contract.validated_snapshot(root)
            output = root / "references"
            output.mkdir()
            scans = []

            def final_snapshot():
                observed = {**contract.file_digests(root),
                            CONTRACT_PATH: sha256((root / CONTRACT_PATH).read_bytes()).hexdigest()}
                scans.append(observed)
                return observed

            def source_only_worker(directory, family, identity):
                if family == "resource":
                    (root / "hepta/seed.py").write_bytes(b"VALUE = 9\n")
                return family, {"cases": []}, {"family": family}

            # Scheduling remains real; only worker invocation is replaced by
            # a data-only stub. The parent must refuse before publishing files.
            with patch.object(references, "_run", source_only_worker), \
                    patch.object(references, "snapshot", final_snapshot):
                with self.assertRaisesRegex(ValueError, "source manifest changed before B0"):
                    references.build_references(output, before, PHASE_REFERENCE_FILES, 2)
            self.assertEqual(len(scans), 1)
            self.assertNotEqual(scans[0], before)
            self.assertEqual(list(output.iterdir()), [])

    def test_phase_keeps_independent_actual_final_source_scan(self):
        from tools import qualify_hia_selfhost as qualification
        from tools import hia_selfhost_resources as resources
        with _snapshot_source_fixture() as (contract, root, raw):
            _, before = contract.validated_snapshot(root)
            directory = root / "phase"
            directory.mkdir()
            inputs = {}
            for name in ("native_observer", "compiler", "source", "sample", "modified_source", "reference"):
                data = b"{}" if name == "reference" else b"source-only data; no machine code"
                path = directory / name
                path.write_bytes(data)
                inputs[name] = {"path": str(path), "sha256": sha256(data).hexdigest()}
            request = directory / "request.json"
            request.write_text(json.dumps({"schema": "hepta.hia.selfhost-phase-request.v1",
                "family": "resource", "compiler_label": "original", "directory": str(directory),
                "inputs": inputs, "source_manifest_sha256": qualification._phase_manifest_digest(before)}))
            scans = []

            def final_snapshot():
                observed = {**contract.file_digests(root),
                            CONTRACT_PATH: sha256((root / CONTRACT_PATH).read_bytes()).hexdigest()}
                scans.append(observed)
                return observed

            def source_only_phase(*arguments):
                (root / "hepta/seed.py").write_bytes(b"VALUE = 10\n")
                return []

            # This exercises the phase's source boundary only. No observer or
            # compiler bytes are loaded, emitted, interpreted or executed.
            with patch.object(qualification, "validated_snapshot", lambda: contract.validated_snapshot(root)), \
                    patch.object(qualification, "source_manifest", final_snapshot), \
                    patch.object(qualification, "NATIVE_OBSERVER", None), \
                    patch.object(resources, "qualify_resources", source_only_phase):
                with self.assertRaisesRegex(ValueError, "qualification phase source changed"):
                    qualification.qualification_phase(request)
            self.assertEqual(len(scans), 1)
            self.assertNotEqual(scans[0], before)

    def test_hosted_agent_discovery_resources_are_in_actual_source_identity(self):
        from hepta.hia_agent_contract import DISCOVERY_FILES
        declared = validate_contract()["source_identity"]["files"]
        self.assertNotIn(CONTRACT_PATH, declared)  # generated identity cannot hash itself
        for filename in DISCOVERY_FILES:
            if "docs/" + filename == CONTRACT_PATH:
                continue  # validate_contract checks the generated complete content above
            path = ROOT / "docs" / filename
            self.assertEqual(declared[path.relative_to(ROOT).as_posix()],
                             sha256(path.read_bytes()).hexdigest())


    def test_release_freeze_inventory_covers_the_complete_selfhost_closure(self):
        from tools.hia_release import BOOTSTRAP_FILES
        declared = validate_contract()["source_identity"]["files"]
        # The public freeze reads its own explicit inventory. A newly declared
        # selfhost helper must be present there before a release can be locked.
        self.assertEqual(set(BOOTSTRAP_FILES) - {CONTRACT_PATH}, set(declared))

    def test_contract_binds_support_and_complete_seed_source_closure(self):
        contract = validate_contract()
        self.assertEqual(contract["profile"], PROFILE)
        self.assertEqual(contract["target"]["triple"], "x86_64-unknown-linux-gnu")
        self.assertEqual(contract["abi"]["entry"], "f0")
        files = contract["source_identity"]["files"]
        for path in (ROOT / "hepta").rglob("*.py"):
            self.assertEqual(files[path.relative_to(ROOT).as_posix()], sha256(path.read_bytes()).hexdigest())
        self.assertFalse(contract["claims"]["whole_HIA_language_self_hosted"])
        status = {row["area"]: row["status"] for row in contract["support"]}
        self.assertEqual(status["recursion"], "bounded_subset")
        recursion = next(row for row in contract["support"] if row["area"] == "recursion")
        self.assertEqual(recursion["limits"]["additional_frames_per_self_tail_call"], 0)
        self.assertFalse(recursion["limits"]["runtime_termination_proved"])
        self.assertIn("tools/hia_selfhost_tailcalls.py", files)
        resources = next(row for row in contract["support"] if row["area"] == "resources")
        self.assertIn("buffer.swap with both bounds before access", resources["items"])
        self.assertIn("tools/hia_selfhost_resources.py", files)
        self.assertIn("tools/hia_selfhost_select.py", files)
        self.assertIn("tools/hia_selfhost_loans.py", files)
        self.assertIn("exact capability graph joins and closed loop/edge transfers", resources["items"])
        operations = next(row for row in contract["support"] if row["area"] == "integer_operations")
        self.assertIn("select (bool condition, matching scalars including unit)", operations["items"])
        self.assertEqual(status["successor_object_output"], "bounded_subset")
        self.assertEqual(status["general_object_linking"], "not_implemented")
        self.assertEqual(status["owned_resources"], "bounded_subset")
        owned = next(row for row in contract["support"] if row["area"] == "owned_resources")
        self.assertEqual(owned["output_format"], "selfhost_elf, explicit scalar-export ELF, or buffer-only selfhost_exec")
        self.assertEqual(owned["items"][:4], ["buffer.new", "buffer.try_new", "owner.move", "owner.drop"])
        self.assertFalse(owned["allocation"]["workspace_is_heap"])
        self.assertEqual(owned["allocation"]["imports"], ["calloc", "free"])
        self.assertEqual(owned["excluded"], ["more than three results", "chains in selfhost_exec"])
        executable = owned["executable_allocation"]
        self.assertEqual(executable["imports"], [])
        self.assertEqual(executable["syscalls"], ["mmap", "munmap"])
        self.assertFalse(executable["workspace_is_heap"])
        self.assertFalse(executable["automatic_secret_wipe"])
        self.assertEqual(executable["maximum_size"], (1 << 63) - 1)
        self.assertEqual(executable["native_qualification_wall_seconds"], 5)
        self.assertEqual(owned["chains"]["output_formats"], ["selfhost_elf", "explicit scalar-export ELF"])
        self.assertIn("munmap", contract["executable_cli"]["kernel_dependencies"])
        self.assertIn("prctl", contract["executable_cli"]["kernel_dependencies"])
        self.assertEqual(contract["executable_cli"]["dumpability"]["require"], "PR_GET_DUMPABLE=0")
        self.assertEqual(contract["executable_cli"]["exit_codes"]["process_policy_failure"], 4)
        self.assertEqual(contract["executable_cli"]["dumpability"]["failure_exit_code"], 4)
        self.assertFalse(contract["executable_cli"]["dumpability"]["global_crash_handler_changed"])
        self.assertEqual(contract["limits"]["internal_result_area_bytes"], 64)
        self.assertEqual(contract["limits"]["internal_result_stride_bytes"], 16)
        self.assertEqual(contract["limits"]["internal_result_descriptor_words"], 2)
        self.assertEqual(contract["limits"]["function_results"], 3)
        self.assertEqual(contract["abi"]["core_return"], "u32")
        for path in ("tools/hia_selfhost_owned_elf.py", "tools/hia_selfhost_owned_elf_cases.py",
                     "tools/qualify_hia_selfhost_owned_elf.py", "tools/hia_selfhost_owned_exec.py",
                     "tests/test_hia_selfhost_owned_exec.py", "docs/HIA_SELFHOST_OWNED_EXEC.md"):
            self.assertIn(path, files)

    def test_cargo_build_outputs_do_not_change_identity_but_rust_source_does(self):
        declared = validate_contract()
        with tempfile.TemporaryDirectory(prefix="hia-contract-cargo-output-") as temporary:
            root = Path(temporary)
            for name in [*declared["source_identity"]["files"], CONTRACT_PATH]:
                destination = root / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, destination)
            generated = root / "rust/hia-core-shadow/target/debug/build/serde/out/private.rs"
            generated.parent.mkdir(parents=True)
            generated.write_text("// Generated dependency code is not a source input.\n")
            self.assertEqual(validate_contract(root), declared)
            # Keep actual shadow implementation identity strict after a build.
            source = root / next(name for name in declared["source_identity"]["files"]
                                 if name.startswith("rust/hia-core-shadow/src/")
                                 and name.endswith(".rs"))
            source.write_bytes(source.read_bytes() + b"\n// changed Rust source\n")
            with self.assertRaisesRegex(ValueError, "source closure"):
                validate_contract(root)

    def test_capacity_growth_preserves_workspace_and_core_byte_limits(self):
        from hepta.hia_program import MAX_BYTES, MAX_NODES
        from tools.hia_selfhost_limits import (MAX_INSTRUCTIONS, MAX_CORE_NODES,
            MAX_RELOCATIONS, RELOCATION_UPPER_BOUND, CORE_BYTES_UPPER_BOUND)
        contract = validate_contract()
        self.assertEqual(contract["limits"]["instructions"], MAX_INSTRUCTIONS)
        self.assertEqual(contract["limits"]["core_structural_nodes"], MAX_NODES)
        self.assertEqual(MAX_CORE_NODES, MAX_NODES)
        self.assertEqual(RELOCATION_UPPER_BOUND, 11522)
        self.assertEqual(MAX_RELOCATIONS, 12000)
        self.assertFalse(contract["limits"]["block_entry_must_be_first_in_source"])
        self.assertEqual(contract["limits"]["function_entry_block_index_record_offset"], 264)
        self.assertLessEqual(RELOCATION_UPPER_BOUND, MAX_RELOCATIONS)
        self.assertLess(CORE_BYTES_UPPER_BOUND, MAX_BYTES)
        for key in ("source_bytes", "output_capacity_bytes", "workspace_required_bytes"):
            self.assertEqual(contract["limits"][key], 1 << 20)
        self.assertFalse(contract["capacity_derivation"]["capacity_growth_changes_source_output_workspace_bytes"])

    def test_compiler_source_counts_distinguish_instructions_from_terminators(self):
        from hepta.hia_agent_assembly import assemble_program
        from tools.hia_selfhost_contract import support_contract
        contract = support_contract()

        def counts(name):
            program = assemble_program((ROOT / "examples/hia_bootstrap" / name).read_bytes()).as_dict()
            functions = program["functions"]
            blocks = [block for function in functions for block in function["blocks"]]
            instructions = sum(len(block["ops"]) for block in blocks)
            return {"functions": len(functions), "blocks": len(blocks),
                    "instructions_excluding_terminators": instructions,
                    "operations_including_terminators": instructions + len(blocks)}

        compiler = counts("selfhost.hepta")
        self.assertEqual(contract["fixed_compiler_object_service"]["complete_compiler"], compiler)
        self.assertLessEqual(compiler["instructions_excluding_terminators"],
                             contract["limits"]["instructions"])
        self.assertGreater(compiler["operations_including_terminators"],
                           contract["limits"]["instructions"])
        # This other owner already counts its 744 terminators. Its correct
        # 3,998-operation declaration must not receive the compiler's correction.
        wrapper = counts("owned_scalar_wrappers.hepta")
        del wrapper["instructions_excluding_terminators"]
        self.assertEqual(contract["owned_scalar_wrapper_application"]["machine_source"], wrapper)

    def test_upgrade_refuses_an_unpinned_historical_image_before_execution(self):
        from tools.replay_hia_selfhost_upgrade import upgrade_replay
        with tempfile.TemporaryDirectory(prefix="hia-upgrade-refusal-") as temporary:
            root = Path(temporary)
            (root / "B3.input.bin").write_bytes(b"untrusted source")
            (root / "B3.image.bin").write_bytes(b"untrusted image")
            (root / "B3.receipt.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "pinned upgrade input"):
                upgrade_replay(root, root / "result.json")
            self.assertFalse((root / "result.evidence").exists())

    def test_changed_loader_or_broadened_support_cannot_reuse_the_contract(self):
        declared = validate_contract()
        with tempfile.TemporaryDirectory(prefix="hia-selfhost-contract-") as temporary:
            root = Path(temporary)
            for name in [*declared["source_identity"]["files"], CONTRACT_PATH]:
                destination = root / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, destination)
            validate_contract(root)
            loader = root / "tools/hia_selfhost_child.py"
            original = loader.read_bytes()
            loader.write_bytes(original + b"\n# changed loader\n")
            with self.assertRaisesRegex(ValueError, "source closure"):
                validate_contract(root)
            loader.write_bytes(original)
            broadened = json.loads((root / CONTRACT_PATH).read_text())
            broadened["limits"]["functions"] = 1024
            (root / CONTRACT_PATH).write_text(json.dumps(broadened))
            with self.assertRaisesRegex(ValueError, "source closure"):
                validate_contract(root)

    def test_cold_output_refuses_existing_and_symbolic_paths_before_creating_artifacts(self):
        with tempfile.TemporaryDirectory(prefix="hia-cold-output-refusal-") as temporary:
            root = Path(temporary)
            existing = root / "existing.json"
            existing.write_text("original")
            with self.assertRaisesRegex(ValueError, "new report"):
                cold_replay(existing)
            self.assertEqual(existing.read_text(), "original")
            leaf = root / "leaf.json"
            leaf.symlink_to(root / "absent.json")
            actual = root / "actual"
            actual.mkdir()
            linked = root / "linked"
            linked.symlink_to(actual, target_is_directory=True)
            dangling = root / "dangling"
            dangling.symlink_to(root / "missing", target_is_directory=True)
            for output in (leaf, linked / "report.json", dangling / "report.json"):
                with self.subTest(path=output), self.assertRaisesRegex(ValueError, "symbolic links"):
                    cold_replay(output)
            self.assertFalse((root / "absent.json").exists())
            self.assertEqual(list(actual.iterdir()), [])
            self.assertFalse((root / "missing").exists())

    @contextmanager
    def _cold_runtime_fixture(self):
        """Finite real filesystem controls; no compiler or native subject runs."""
        from tools import replay_hia_selfhost_cold as replay
        with _snapshot_source_fixture() as (contract, root, raw):
            with tempfile.TemporaryDirectory(prefix="hia-cold-runtime-control-") as temporary:
                destination = Path(temporary).resolve()
                def validate(selected=None):
                    return contract.validate_contract(root if selected is None else selected)
                with (patch.object(replay, "ROOT", root),
                      patch.object(replay, "validate_contract", side_effect=validate)):
                    yield replay, contract, root, destination

    def _cold_runtime_owner(self, command, **options):
        """Write only a finite protocol fixture, never a qualification claim."""
        self.assertEqual(options["qualification_seconds"], 180)
        self.assertEqual(options["cleanup_seconds"], 3)
        self.assertEqual(command[1:4], ["-I", "-S", "-B"])
        self.assertEqual(command[-2], "--output")
        export = Path(command[4]).parents[1]
        from tools.hia_selfhost_contract import validate_contract
        contract = validate_contract(export)
        files = {**contract["source_identity"]["files"],
                 CONTRACT_PATH: sha256((export / CONTRACT_PATH).read_bytes()).hexdigest()}
        nested = {
            "status": "SELF_HOSTED_FIXED_CORE_PASS", "source_manifest": files,
            "seed": {"python": {"isolated": True, "no_site": True}, "artifact_sha256": "0" * 64},
            "checkout": {"kind": "source_export"},
            "generations": [{"produced_sha256": "1" * 64}] * 3,
            "modified_generations": [{"produced_sha256": "2" * 64},
                                     {"produced_sha256": "3" * 64},
                                     {"produced_sha256": "3" * 64}],
        }
        Path(command[-1]).write_text(json.dumps(nested))
        return {"status": "OWNED_PROCESS_COMPLETED", "returncode": 0,
                "exit_observed_before_deadline": True, "timed_out": False,
                "cleanup": {"complete": True}}

    def test_cold_runtime_default_and_explicit_paths_keep_source_and_owner_contract(self):
        for separate in (False, True):
            with self.subTest(separate=separate), self._cold_runtime_fixture() as (replay, _, source, destination):
                output = destination / "result.json"
                runtime = destination / "runtime" if separate else output.with_suffix(".cold")
                keywords = {"runtime_directory": runtime} if separate else {}
                with patch.object(replay, "run_owned", side_effect=self._cold_runtime_owner) as owner:
                    result = replay.cold_replay(output, **keywords)
                owner.assert_called_once()
                command, = owner.call_args.args
                options = owner.call_args.kwargs
                export = output.with_suffix(".cold") / "source"
                self.assertEqual(Path(command[4]), export / "tools/qualify_hia_selfhost.py")
                self.assertEqual(Path(command[-1]), runtime / "qualification.json")
                self.assertEqual(options["cwd"], runtime / "home")
                self.assertEqual(options["env"]["HOME"], str(runtime / "home"))
                self.assertEqual(options["env"]["TMPDIR"], str(runtime / "tmp"))
                self.assertEqual(options["receipt_path"], output.with_suffix(".cold") / "process-owner.json")
                self.assertEqual(options["stdout_path"], output.with_suffix(".cold") / "stdout.log")
                self.assertEqual(options["stderr_path"], output.with_suffix(".cold") / "stderr.log")
                self.assertEqual(set(options["env"]), {"PATH", "HOME", "TMPDIR", "LANG", "LC_ALL", "TZ"})
                self.assertEqual(result["status"], "COLD_SELFHOST_REPLAY_PASS")
                self.assertEqual(len(result["checks"]), 11)
                self.assertTrue(all(result["checks"].values()))
                self.assertEqual(result["nested_report"], str(runtime / "qualification.json"))
                for name, digest in result["source_manifest"].items():
                    self.assertEqual(sha256((source / name).read_bytes()).hexdigest(), digest)
                    self.assertEqual(sha256((export / name).read_bytes()).hexdigest(), digest)
                    self.assertEqual((export / name).stat().st_mode & 0o777, 0o400)
                request = json.loads((output.with_suffix(".cold") / "request.json").read_text())
                self.assertEqual(request["source_root"], str(export))
                self.assertEqual(request["new_home"], str(runtime / "home"))
                self.assertEqual(request["preexisting_generated_artifacts"], [])
                if separate:
                    self.assertEqual(result["runtime_directory"], str(runtime))
                    self.assertEqual(result["isolation"]["source_export_directory"], str(export))
                    self.assertTrue(result["isolation"]["separate_runtime_directory"])
                    self.assertFalse(result["isolation"]["runtime_storage_durability_qualified"])
                    self.assertEqual(result["isolation"]["runtime_mount_flags"], os.statvfs(runtime).f_flag)
                    self.assertEqual(request["runtime_directory"], str(runtime))
                else:
                    self.assertNotIn("runtime_directory", result)
                    self.assertNotIn("separate_runtime_directory", result["isolation"])
                    self.assertNotIn("runtime_directory", request)

    def test_cold_runtime_existing_and_symbolic_paths_refuse_before_export_or_dispatch(self):
        with self._cold_runtime_fixture() as (replay, _, _, destination):
            existing = destination / "existing"
            existing.mkdir()
            ordinary = destination / "ordinary"
            ordinary.write_bytes(b"keep")
            dangling = destination / "dangling"
            dangling.symlink_to(destination / "absent")
            linked = destination / "linked"
            linked.symlink_to(existing, target_is_directory=True)
            for index, runtime in enumerate((existing, ordinary, dangling, linked / "runtime")):
                output = destination / ("case-" + str(index) + ".json")
                with self.subTest(runtime=runtime), patch.object(replay, "run_owned") as owner:
                    with self.assertRaisesRegex(ValueError, "must be new|symbolic links"):
                        replay.cold_replay(output, runtime_directory=runtime)
                    owner.assert_not_called()
                self.assertFalse(output.exists())
                self.assertFalse(output.with_suffix(".cold").exists())
            self.assertEqual(ordinary.read_bytes(), b"keep")
            self.assertEqual(list(existing.iterdir()), [])
            self.assertFalse((destination / "absent").exists())

    def test_cold_runtime_relative_overlapping_and_missing_parent_paths_refuse(self):
        with self._cold_runtime_fixture() as (replay, _, source, destination):
            for index in range(7):
                output = destination / ("case-" + str(index) + ".json")
                export = output.with_suffix(".cold")
                runtime = (Path("relative-runtime"), source / "runtime", export,
                           export / "runtime", output, output / "runtime",
                           destination / "missing" / "runtime")[index]
                with self.subTest(runtime=runtime), patch.object(replay, "run_owned") as owner:
                    with self.assertRaisesRegex(ValueError, "absolute|separate|existing parent"):
                        replay.cold_replay(output, runtime_directory=runtime)
                    owner.assert_not_called()
                self.assertFalse(output.exists())
                self.assertFalse(export.exists())
            self.assertFalse((source / "runtime").exists())
            self.assertFalse((destination / "missing").exists())

    def test_cold_runtime_noexec_mount_refuses_before_export_or_dispatch(self):
        with self._cold_runtime_fixture() as (replay, _, _, destination):
            output = destination / "result.json"
            runtime = destination / "runtime"
            with (patch.object(replay.os, "statvfs", return_value=SimpleNamespace(f_flag=os.ST_NOEXEC)),
                  patch.object(replay, "run_owned") as owner):
                with self.assertRaisesRegex(ValueError, "original native executions"):
                    replay.cold_replay(output, runtime_directory=runtime)
                owner.assert_not_called()
            self.assertFalse(output.exists())
            self.assertFalse(output.with_suffix(".cold").exists())
            self.assertFalse(runtime.exists())

    def test_cold_runtime_directory_replacement_after_owned_call_refuses_publication(self):
        with self._cold_runtime_fixture() as (replay, _, _, destination):
            output = destination / "result.json"
            runtime = destination / "runtime"
            displaced = destination / "moved-runtime"
            def replace_runtime(command, **options):
                result = self._cold_runtime_owner(command, **options)
                runtime.rename(displaced)
                runtime.mkdir(mode=0o700)
                return result
            with patch.object(replay, "run_owned", side_effect=replace_runtime) as owner:
                with self.assertRaisesRegex(ValueError, "identity changed"):
                    replay.cold_replay(output, runtime_directory=runtime)
                owner.assert_called_once()
            self.assertFalse(output.exists())
            self.assertTrue((displaced / "qualification.json").is_file())
            self.assertEqual(list(runtime.iterdir()), [])

    def test_cold_runtime_permissions_or_mount_change_refuses_publication(self):
        for mutation in ("mode", "mount"):
            with self.subTest(mutation=mutation), self._cold_runtime_fixture() as (replay, _, _, destination):
                output = destination / "result.json"
                runtime = destination / "runtime"
                changed = False
                original_statvfs = os.statvfs
                def observe_mount(path):
                    actual = original_statvfs(path)
                    if changed and mutation == "mount":
                        return SimpleNamespace(f_flag=actual.f_flag ^ os.ST_NOSUID)
                    return actual
                def mutate_runtime(command, **options):
                    nonlocal changed
                    result = self._cold_runtime_owner(command, **options)
                    if mutation == "mode":
                        runtime.chmod(0o755)
                    changed = True
                    return result
                with (patch.object(replay.os, "statvfs", side_effect=observe_mount),
                      patch.object(replay, "run_owned", side_effect=mutate_runtime) as owner):
                    with self.assertRaisesRegex(ValueError, "owned, private, and on its original mount"):
                        replay.cold_replay(output, runtime_directory=runtime)
                    owner.assert_called_once()
                self.assertFalse(output.exists())
                self.assertTrue((runtime / "qualification.json").is_file())

    def test_cold_runtime_late_report_never_changes_timeout_or_cleanup_hold(self):
        for status in ("QUALIFICATION_TIMEOUT", "CLEANUP_HOLD"):
            with self.subTest(status=status), self._cold_runtime_fixture() as (replay, _, _, destination):
                output = destination / "result.json"
                runtime = destination / "runtime"
                def late_report(command, **options):
                    result = self._cold_runtime_owner(command, **options)
                    result.update(status=status, returncode=-9, timed_out=True,
                                  exit_observed_before_deadline=False,
                                  cleanup={"complete": status != "CLEANUP_HOLD"})
                    return result
                with patch.object(replay, "run_owned", side_effect=late_report) as owner:
                    result = replay.cold_replay(output, runtime_directory=runtime)
                owner.assert_called_once()
                self.assertEqual(result["status"], "FAIL")
                self.assertEqual(result["process_owner"]["status"], status)
                self.assertEqual(len(result["checks"]), 11)
                self.assertFalse(result["checks"]["nested_process_exit_zero"])
                self.assertFalse(result["checks"]["nested_full_qualification_pass"])
                self.assertIsNone(result["nested_report_sha256"])
                self.assertEqual(result["generation_sha256"], [])
                self.assertEqual(result["modified_generation_sha256"], [])
                self.assertEqual(result["qualification_wall_limit_seconds"], 180)
                self.assertEqual(result["cleanup_wall_limit_seconds"], 3)
                self.assertTrue((runtime / "qualification.json").is_file())

    def test_cold_runtime_cli_default_and_explicit_argument_are_unambiguous(self):
        import io
        import sys
        from tools import replay_hia_selfhost_cold as replay
        fixture = {"status": "COLD_SELFHOST_REPLAY_PASS", "checks": {"finite_fixture": True},
                   "generation_sha256": [], "modified_generation_sha256": []}
        for explicit in (False, True):
            with self.subTest(explicit=explicit):
                argv = ["replay_hia_selfhost_cold.py", "--output", "/tmp/result.json"]
                if explicit:
                    argv.extend(["--runtime-directory", "/tmp/new-explicit-runtime"])
                with (patch.object(sys, "argv", argv),
                      patch.object(sys, "stdout", io.StringIO()) as stdout,
                      patch.object(replay, "cold_replay", return_value=fixture) as replay_call):
                    with self.assertRaises(SystemExit) as stopped:
                        replay.main()
                    self.assertEqual(stopped.exception.code, 0)
                replay_call.assert_called_once_with(
                    Path("/tmp/result.json"),
                    runtime_directory=Path("/tmp/new-explicit-runtime") if explicit else None)
                self.assertEqual(json.loads(stdout.getvalue())["status"], "COLD_SELFHOST_REPLAY_PASS")


def cold_failure_diagnostic(output, result):
    """Retain actual bounded child diagnosis before temporary cleanup."""
    return cold_failure_evidence(output, result, destination=os.environ.get(EVIDENCE_ENV))


@unittest.skipUnless(platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
                     and shutil.which("ld"), "Linux x86-64 and GNU ld required")
class SelfhostColdReplayTests(unittest.TestCase):
    def test_source_only_clean_rebuild_has_original_and_modified_fixed_points(self):
        with tempfile.TemporaryDirectory(prefix="hia-cold-replay-test-") as temporary:
            output = Path(temporary) / "cold.json"
            result = cold_replay(output)
            self.assertEqual(result["status"], "COLD_SELFHOST_REPLAY_PASS", cold_failure_diagnostic(output, result))
            self.assertEqual(len(result["checks"]), 11)
            self.assertTrue(result["checks"]["owned_process_tree_cleanup_confirmed"])
            self.assertEqual(result["qualification_wall_limit_seconds"], 180)
            self.assertEqual(result["cleanup_wall_limit_seconds"], 3)
            self.assertEqual(result["process_owner"]["status"], "OWNED_PROCESS_COMPLETED")
            self.assertTrue(result["process_owner"]["cleanup"]["observed_echild"])
            self.assertTrue(result["process_owner"]["cleanup"]["leader_reaped"])
            self.assertEqual(len(set(result["generation_sha256"])), 1)
            first, second, third = result["modified_generation_sha256"]
            self.assertNotEqual(first, second)
            self.assertEqual(second, third)
            self.assertNotEqual(third, result["generation_sha256"][0])
            self.assertFalse(result["isolation"]["virtual_machine"])
            with self.assertRaisesRegex(ValueError, "new report"):
                cold_replay(output)


if __name__ == "__main__":
    unittest.main()
