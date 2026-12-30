"""Finite protocol, effect and input-domain controls for installation authors.

The small model below is a grammar fixture. It cannot grant source, compiler,
installation, or execution qualification. The outer current-source control
also generates recipes against its independently captured current model.
"""
from __future__ import annotations
import copy
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import os
import tempfile
import struct
import unittest

from tools import generate_hia_worker_install_recipes as author
from tools import hia_current_worker_manifest as manifest
from tools.hia_native_worker_recipe import (
    MAX_NODES, MAX_HANDLES, MAX_ARGUMENTS, MAX_PUBLICATIONS, MAX_RECIPE_BYTES,
    NativeWorkerRecipe, capsule, generate_recipe,
)
from tools.hia_native_worker_capsule_roles import KINDS
from tools.hia_worker_install_recipe_admission import decode_installation_recipe
from tools.hia_worker_installation_declarations import RELEASE_ALIASES, ALL_WORKSPACE_ALIASES


def fixture_model():
    helpers = [dict(role=1, name="fixture-helper", selector="HEPTA_HIA_FIXTURE_MANIFEST",
        source="examples/hia_bootstrap/fixture_helper.hepta", schema="hepta.hia.fixture.v1",
        installed=True, image_path="fixture_helper.image.bin")]
    reports = [dict(role=i, name=name, source="examples/hia_bootstrap/" + source + ".hepta",
        schema="hepta.hia.fixture-report.v1", image_path=source.replace("_", "-") + ".image.bin")
        for i, name, source in ((1, "policy", "worker_report"), (2, "wire", "json_wire"))]
    families, ordinal = [], 1
    for i, name in enumerate(manifest.FAMILY_NAMES, 1):
        module = name.replace("-", "_")
        units = []
        for unit in (module + "_pool", module + "_unit"):
            units.append(dict(role=ordinal, name=unit,
                source="examples/hia_bootstrap/" + unit + ".hepta",
                image_path=unit + ".image.bin", schema="hepta.hia.fixture-unit.v1"))
            ordinal += 1
        abi = dict(units=[units[1]["name"]], modes={"fixture": {"number": 1, "arity": 2}},
            workspace_bytes=4096, output_bytes=4096, pool_bytes=4096, literal_count=1)
        families.append(dict(role=i, name=name, module=module,
            abi_source="examples/hia_bootstrap/" + module + "_abi.json",
            abi_sha256="0" * 64, schema="hepta.hia.fixture-policy.v1",
            unit_schema="hepta.hia.fixture-unit.v1", units=units, abi=abi))
    paths = set(manifest.NATIVE_CONTINUATION_RUNTIME)
    paths.update(h["source"] for h in helpers)
    paths.update(r["source"] for r in reports)
    for family in families:
        paths.add(family["abi_source"])
        paths.update(u["source"] for u in family["units"])
    paths = sorted(paths)
    model = dict(schema=manifest.MODEL_SCHEMA, protocol=manifest.PROTOCOL,
        core="0" * 40, core_tree="0" * 40, helpers=helpers, reports=reports, families=families,
        helpers_schema="hepta.hia.native-helpers.v1", target="linux-x86_64-lp64",
        abi="hia-byte-six-argument-v1", continuation_resources=list(manifest.NATIVE_CONTINUATION_RUNTIME),
        continuation_runtime=list(manifest.NATIVE_CONTINUATION_RUNTIME),
        runtime_files=[p for p in paths if PurePosixPath(p).suffix in manifest.SOURCE_SUFFIXES],
        native_source_authority={"schema": manifest.AUTHORITY_SCHEMA, "paths": paths,
            "source_pins": {p: {"bytes": 1, "sha256": "0" * 64} for p in paths}},
        complete_worker_authority=False, worker_release_qualified=False,
        installed_execution_qualified=False, request_recovery_qualified=False)
    manifest.validate_model(model)
    return model


def raw_nodes(nodes, publications):
    raw = bytearray(struct.pack("<8s2Q", b"HIASTD01", len(nodes), publications))
    for operation, identity, args, payload in nodes:
        raw += struct.pack("<4Q", operation, identity, len(args), len(payload))
        raw += struct.pack("<" + "Q" * len(args), *args) + payload
    return bytes(raw)


class InstallationRecipeControls(unittest.TestCase):
    def fresh(self):
        return author.WorkerRecipe(fixture_model())

    def alias(self, row=RELEASE_ALIASES[0]):
        r = self.fresh()
        source, name, mode = row
        value = r.import_product(source)
        digest = r.digest(value)
        r.publish_release_alias(source, name, value, mode, digest)
        return r, value, digest

    def test_all_six_aliases_retain_original_source_mode_and_digest(self):
        for row in (*RELEASE_ALIASES, *ALL_WORKSPACE_ALIASES):
            with self.subTest(row=row):
                r, value, digest = self.alias(row)
                r.release_dead_views()
                plan = decode_installation_recipe(r.binary())
                node, = [n for n in plan["nodes"] if n[0] == 23]
                self.assertEqual(node[2], (value, row[2], digest))
                self.assertEqual(plan["outputs"], (row[1],))
                self.assertEqual(plan["remaining_handles"], ())

    def test_unknown_alias_refused(self):
        r = self.fresh()
        value = r.import_product("unknown")
        with self.assertRaises(ValueError):
            r.publish_release_alias("unknown", "unknown", value, 0o500, r.digest(value))

    def test_alias_zero_expected_digest_refused(self):
        r = self.fresh()
        source, name, mode = RELEASE_ALIASES[0]
        with self.assertRaises(ValueError):
            r.publish_release_alias(source, name, r.import_product(source), mode, 0)

    def test_alias_wrong_digest_provenance_refused(self):
        r, value, digest = self.alias()
        other = r.literal(bytes(32))
        r.nodes = [(op, identity, (value, args[1], other) if op == 23 else args, payload)
                   for op, identity, args, payload in r.nodes]
        with self.assertRaises(ValueError):
            decode_installation_recipe(raw_nodes(r.nodes, len(r.published)))

    def test_alias_different_live_product_refused(self):
        r = self.fresh()
        source, name, mode = RELEASE_ALIASES[0]
        r.import_product(source)
        other = r.import_product("different-program")
        r.node(23, (other, mode, r.digest(other)), source.encode() + b"\0" + name.encode())
        r.published.append(name)
        with self.assertRaises(ValueError):
            r.binary()

    def test_alias_unregistered_mode_refused(self):
        r, value, digest = self.alias()
        r.nodes = [(op, identity, (value, 0o400, digest) if op == 23 else args, payload)
                   for op, identity, args, payload in r.nodes]
        with self.assertRaises(ValueError):
            decode_installation_recipe(raw_nodes(r.nodes, len(r.published)))

    def test_alias_ambiguous_delimiter_refused(self):
        r, _, _ = self.alias()
        r.nodes = [(op, identity, args, payload + b"\0extra" if op == 23 else payload)
                   for op, identity, args, payload in r.nodes]
        with self.assertRaises(ValueError):
            decode_installation_recipe(raw_nodes(r.nodes, len(r.published)))

    def test_alias_duplicate_destination_refused(self):
        r, value, digest = self.alias()
        source, name, mode = RELEASE_ALIASES[0]
        r.publish_release_alias(source, name, value, mode, digest)
        with self.assertRaises(ValueError):
            r.binary()

    def test_only_original_protocol_03_is_authored(self):
        for protocol in ("01", "02", "04", 3, None):
            with self.subTest(protocol=protocol), self.assertRaises(ValueError):
                author.WorkerRecipe(fixture_model(), protocol)

    def test_installed_entry_full_relation_references_all_six_inputs(self):
        r = self.fresh()
        handles = tuple(r.import_product("fixture-" + str(i)) for i in range(6))
        r.node(10, (2, 3, *handles))
        r.publish("entry", handles[0], 0o500)
        r.release_dead_views()
        plan = decode_installation_recipe(r.binary())
        node, = [n for n in plan["nodes"] if n[0] == 10]
        self.assertEqual(node, (10, 0, (2, 3, *handles), b""))
        self.assertEqual(plan["remaining_handles"], ())

    def test_installed_entry_short_relation_refused(self):
        r = self.fresh()
        with self.assertRaises(ValueError):
            r.node(10, (2, 3, r.literal(b"ELF")))

    def test_installed_entry_wrong_adapter_relation_refused(self):
        r = self.fresh()
        h = r.literal(b"fixture")
        with self.assertRaises(ValueError):
            r.node(10, (1, 3, h, h, h, h, h, h))

    def test_installed_entry_released_input_refused(self):
        r = self.fresh()
        h = r.literal(b"fixture")
        r.node(22, (h,))
        r.node(10, (2, 3, h, h, h, h, h, h))
        r.publish("entry", r.literal(b"other"), 0o500)
        with self.assertRaises(ValueError):
            r.binary()

    def test_original_six_capsule_dags_are_byte_identical(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                r = self.fresh()
                capsule(r, kind)
                r.release_dead_views()
                self.assertEqual(r.binary(), generate_recipe(kind))

    def test_current_manifest_complete_piece_count_required(self):
        r = self.fresh()
        h = r.literal(b"fixture")
        with self.assertRaises(ValueError):
            r.manifest(1, 1, h, h)
        with self.assertRaises(ValueError):
            r.manifest(1, 99, h, h, h)
        with self.assertRaises(ValueError):
            r.manifest(True, 1, h, h, h)

    def test_current_manifest_04_and_explicit_table_are_captured(self):
        r = self.fresh()
        h = r.literal(b"fixture")
        value = r.manifest(1, 1, h, h, h)
        r.publish("manifest.json", value)
        r.release_dead_views()
        p = decode_installation_recipe(r.binary())
        paths = {path for _, path in p["captures"]}
        self.assertIn(manifest.SOURCE_PATH, paths)
        self.assertIn(manifest.TABLE_PATH, paths)
        literals = [payload for op, _, _, payload in p["nodes"] if op == 12]
        self.assertIn(struct.pack("<8s3Q", b"HIAWMF04", 1, 1, 4), literals)
        self.assertFalse(any(b"HIAWMF03" in value for value in literals))

    def test_native_limits_are_not_increased(self):
        self.assertEqual((MAX_NODES, MAX_HANDLES, MAX_ARGUMENTS, MAX_PUBLICATIONS, MAX_RECIPE_BYTES),
                         (8192, 2048, 128, 768, 1048576))

    def test_trailing_recipe_data_refused(self):
        r, _, _ = self.alias()
        with self.assertRaises(ValueError):
            decode_installation_recipe(r.binary() + b"\0")

    def test_qualification_flags_cannot_enter_model(self):
        model = fixture_model()
        model["worker_release_qualified"] = True
        with self.assertRaises(ValueError):
            author.WorkerRecipe(model)

    def test_original_seventeen_stage_order_and_closed_views(self):
        expected = ("helpers", "report", "execution_observation", "core_lowering", "core_emitter",
            "byte_wrapper", "machine_object", "profile", "identity", "read", "readonly", "native",
            "evaluate_replay", "evaluate_intake", "evaluate_full", "entry", "service_slot_lease")
        recipes = author.recipes(fixture_model())
        self.assertEqual(tuple(recipes), expected)
        for recipe in recipes.values():
            self.assertEqual(decode_installation_recipe(recipe.binary())["remaining_handles"], ())

    def test_stage_order_missing_machine_plan_refused(self):
        model = fixture_model()
        required = author.requirements(model)["required_initial_products"]
        self.assertIn("machine-plan.image.bin", required)
        self.assertNotIn("machine-plan/machine-plan.image.bin", required)
        with self.assertRaises(ValueError):
            author.bind_stage_order(model, [n for n in required if n != "machine-plan.image.bin"])
        self.assertEqual(author.bind_stage_order(model, required)["stages"], author.requirements(model)["stages"])

    def test_report_and_profile_bind_current_scheduling(self):
        recipes = author.recipes(fixture_model())
        report = decode_installation_recipe(recipes["report"].binary())
        profile = decode_installation_recipe(recipes["profile"].binary())
        self.assertEqual(report["outputs"], ("report/policy/worker-report.image.bin",
            "report/policy/manifest.json", "report/wire/json-wire.image.bin", "report/wire/manifest.json",
            "report/manifest.json", "report.json"))
        self.assertEqual(profile["outputs"][0], "schedulers.json")
        self.assertEqual(profile["outputs"][-1], "worker.json")
        self.assertFalse(any("page-worker" in n or n.startswith("page/")
            for n in (*report["imports"], *report["outputs"], *profile["imports"], *profile["outputs"])))

    def test_entry_selects_current_fourteen_and_twelve_tool_metadata(self):
        recipe = author.recipes(fixture_model())["entry"]
        literals = b"\n".join(payload for op, _, _, payload in recipe.nodes if op == 12)
        self.assertIn(b'"default_public_tool_count":14', literals)
        self.assertIn(b'"compatibility_public_tool_count":12', literals)
        self.assertNotIn(b'"default_public_tool_count":16', literals)
        self.assertEqual(sum(op == 10 for op, _, _, _ in recipe.nodes), 1)
        self.assertEqual(sum(op == 23 for op, _, _, _ in recipe.nodes), 6)

    def test_publication_flag_and_stage_path_are_explicit(self):
        report = author.requirements(fixture_model())
        self.assertEqual(report["manifest_protocol"], "HIAWMF04")
        for flag in author.FALSE_FLAGS:
            self.assertIs(report[flag], False)
        for row in report["stages"]:
            self.assertEqual(row["path"], "examples/hia_bootstrap/worker_install_" + row["kind"] + ".hiastd")
        for kind in ("configuration", "unknown", "../entry", 0):
            with self.assertRaises(ValueError):
                author.recipe_path("03", kind)



class InstallationOutputDirectoryControls(unittest.TestCase):
    @staticmethod
    def identity(path):
        value = path.stat()
        return tuple(getattr(value, name) for name in ("st_dev", "st_ino", "st_mode", "st_nlink",
            "st_uid", "st_gid", "st_size", "st_mtime_ns", "st_ctime_ns"))

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-install-author-output-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.core = self.root / "Core"
        self.core.mkdir(mode=0o700)

    def test_new_and_existing_empty_directories_are_accepted(self):
        for name, existing in (("new", False), ("existing", True)):
            target = self.root / name
            if existing:
                target.mkdir(mode=0o700)
            with author.output_directory(target, self.core) as actual:
                self.assertEqual(actual, target)
                self.assertTrue(actual.is_dir())
                with (actual / "new-source.hepta").open("xb") as stream:
                    stream.write(b"finite source only\n")
            self.assertEqual((target / "new-source.hepta").read_bytes(), b"finite source only\n")

    def test_nonempty_directory_is_rejected_without_replacing_leaf(self):
        target = self.root / "existing"
        target.mkdir(mode=0o700)
        leaf = target / "original";leaf.write_bytes(b"preserve")
        before = self.identity(leaf)
        with self.assertRaises(ValueError), author.output_directory(target, self.core):
            self.fail("nonempty output admitted")
        self.assertEqual(leaf.read_bytes(), b"preserve")
        self.assertEqual(self.identity(leaf), before)

    def test_symlink_directory_and_symlink_parent_are_rejected(self):
        ordinary = self.root / "ordinary";ordinary.mkdir(mode=0o700)
        link = self.root / "link";link.symlink_to(ordinary, target_is_directory=True)
        for target in (link, link / "new", self.root / "dangling"):
            if target.name == "dangling":target.symlink_to(self.root / "missing", target_is_directory=True)
            with self.subTest(path=str(target)), self.assertRaises(ValueError), author.output_directory(target, self.core):
                self.fail("symbolic output admitted")
        self.assertEqual(list(ordinary.iterdir()), [])

    def test_core_equal_descendant_and_ancestor_are_rejected(self):
        for target in (self.core, self.core / "inside", self.root):
            with self.subTest(path=str(target)), self.assertRaises(ValueError), author.output_directory(target, self.core):
                self.fail("Core overlap admitted")
        self.assertFalse((self.core / "inside").exists())

    def test_group_other_write_special_and_missing_owner_access_are_rejected(self):
        for mode in (0o720, 0o702, 0o1770, 0o4700, 0o500):
            target = self.root / ("mode-" + oct(mode));target.mkdir(mode=0o700);target.chmod(mode)
            try:
                with self.subTest(mode=mode), self.assertRaises(ValueError), author.output_directory(target, self.core):
                    self.fail("unsafe directory permission admitted")
            finally:target.chmod(0o700)

    def test_actual_foreign_owner_is_rejected(self):
        target = Path("/usr")
        self.assertNotEqual(target.stat().st_uid, os.geteuid(), "finite owner must be the original non-root user")
        with self.assertRaises(ValueError), author.output_directory(target, self.core, check=True):
            self.fail("foreign-owned output admitted")

    def test_regular_file_fifo_and_noncanonical_path_are_rejected(self):
        file = self.root / "file";file.write_bytes(b"preserve")
        fifo = self.root / "fifo";os.mkfifo(fifo, 0o600)
        nested = self.root / "nested";nested.mkdir(mode=0o700)
        for target in (file, fifo, nested / ".." / "alias", Path("relative")):
            with self.subTest(path=str(target)), self.assertRaises(ValueError), author.output_directory(target, self.core):
                self.fail("nonordinary output admitted")
        self.assertEqual(file.read_bytes(), b"preserve")

    def test_check_mode_is_readonly_and_rejects_missing_directory(self):
        target = self.root / "checked";target.mkdir(mode=0o700)
        leaf = target / "source";leaf.write_bytes(b"actual")
        before = (self.identity(target), self.identity(leaf))
        with author.output_directory(target, self.core, check=True) as actual:
            self.assertEqual((actual / "source").read_bytes(), b"actual")
        self.assertEqual((self.identity(target), self.identity(leaf)), before)
        with self.assertRaises(ValueError), author.output_directory(self.root / "absent", self.core, check=True):
            self.fail("missing checked output admitted")
        self.assertFalse((self.root / "absent").exists())

    def test_directory_replacement_is_rejected_at_exit(self):
        target = self.root / "bound";target.mkdir(mode=0o700)
        with self.assertRaises(ValueError), author.output_directory(target, self.core):
            target.rename(self.root / "original-bound")
            target.mkdir(mode=0o700)


class CurrentIdentityOutputControls(unittest.TestCase):
    def setUp(self):
        from contextlib import ExitStack
        from unittest import mock
        from tools import generate_hia_worker_install_identity as identity
        from tools import hia_native_worker_source_authority as authority
        self.identity_author = identity
        self.authority_reader = authority
        self.mock = mock
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.directory = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.authority_path = self.directory / author.NATIVE_SOURCE_AUTHORITY_PATH
        self.authority_path.parent.mkdir()
        self.names = sorted([author.NATIVE_SOURCE_AUTHORITY_PATH, "examples/hia_bootstrap/fixture.hepta"])
        self.write_authority(self.names)
        self.rows = {author.NATIVE_SOURCE_AUTHORITY_PATH: {"bytes": len(self.authority_path.read_bytes()),
            "sha256": sha256(self.authority_path.read_bytes()).hexdigest()}}
        self.supplied = {name: {"bytes": 1, "sha256": "0" * 64} for name in self.names}
        self.pins = {}
        def current(capture, root, rows, name, pins):
            self.assertEqual(root, self.directory)
            self.assertEqual(name, author.NATIVE_SOURCE_AUTHORITY_PATH)
            raw = (root / name).read_bytes()
            pins[name] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
            return raw
        def selected(capture, root, rows, name, pins):
            return {"tools.generate_hia_worker_install_identity": identity,
                "tools.hia_native_worker_source_authority": authority}[name]
        self.current = current
        self.stack.enter_context(mock.patch.object(manifest, "_current", side_effect=current))
        self.stack.enter_context(mock.patch.object(manifest, "_current_import", side_effect=selected))

    def write_authority(self, names, schema="hepta.hia.native-source-authority.v1"):
        self.authority_path.write_text(json.dumps({"schema": schema, "paths": names}, sort_keys=True))

    def run_identity(self):
        return author.current_identity_products(object(), self.directory, self.rows, self.supplied, self.pins)

    def test_identity_actual_pair_preserves_complete_authority_and_table_bytes(self):
        before = self.authority_path.read_bytes()
        expected = self.identity_author.outputs(self.authority_path)
        products, record = self.run_identity()
        self.assertEqual(products, expected)
        self.assertEqual(set(products), {author.IDENTITY_SOURCE_PATH, author.IDENTITY_TABLE_PATH})
        self.assertEqual(products[author.IDENTITY_TABLE_PATH], self.identity_author.table_bytes(self.authority_path))
        self.assertEqual(record["paths"], self.names)
        self.assertEqual(record["authority_sha256"], sha256(before).hexdigest())
        self.assertEqual(record["authority_bytes"], len(before))
        self.assertEqual(self.authority_path.read_bytes(), before)
        self.assertTrue(all(record[key] is False for key in author.FALSE_FLAGS))
        for name, raw in products.items():
            self.assertEqual(record["products"][name], {"bytes": len(raw), "sha256": sha256(raw).hexdigest()})

    def test_identity_missing_supplied_source_is_refused(self):
        self.supplied.pop(self.names[-1])
        with self.assertRaisesRegex(ValueError, "complete supplied native source authority"):
            self.run_identity()

    def test_identity_extra_supplied_source_is_refused(self):
        self.supplied["examples/hia_bootstrap/unlisted.hepta"] = {"bytes": 1, "sha256": "0" * 64}
        with self.assertRaisesRegex(ValueError, "complete supplied native source authority"):
            self.run_identity()

    def test_identity_outputs_cannot_shadow_either_core_path(self):
        for name in (author.IDENTITY_SOURCE_PATH, author.IDENTITY_TABLE_PATH):
            with self.subTest(name=name):
                self.rows[name] = {"bytes": 1, "sha256": "0" * 64}
                with self.assertRaisesRegex(ValueError, "may not shadow"):
                    self.run_identity()
                del self.rows[name]

    def test_identity_outputs_cannot_shadow_supplied_dynamic_input(self):
        for name in (author.IDENTITY_SOURCE_PATH, author.IDENTITY_TABLE_PATH):
            with self.subTest(name=name):
                self.write_authority(sorted(self.names + [name]))
                self.supplied[name] = {"bytes": 1, "sha256": "0" * 64}
                with self.assertRaisesRegex(ValueError, "may not shadow"):
                    self.run_identity()
                del self.supplied[name]

    def test_identity_authority_schema_remains_closed(self):
        self.write_authority(self.names, schema="hepta.hia.current-native-worker-manifest-sources.v1")
        with self.assertRaises(ValueError):
            self.run_identity()

    def test_identity_product_domain_types_and_original_limit_are_closed(self):
        good = {author.IDENTITY_SOURCE_PATH: b"source", author.IDENTITY_TABLE_PATH: b"table"}
        variants = [[], {}, {author.IDENTITY_SOURCE_PATH: b"source"},
            dict(good, extra=b"extra"), {**good, author.IDENTITY_SOURCE_PATH: "source"},
            {**good, author.IDENTITY_TABLE_PATH: bytearray(b"table")},
            {**good, author.IDENTITY_SOURCE_PATH: b""},
            {**good, author.IDENTITY_SOURCE_PATH: b"x" * ((1 << 20) + 1)}]
        for values in variants:
            with self.subTest(shape=type(values).__name__), self.mock.patch.object(self.identity_author,
                    "outputs", return_value=values), self.assertRaisesRegex(ValueError, "complete bounded identity"):
                self.run_identity()

    def test_identity_path_table_changed_byte_is_refused(self):
        values = self.identity_author.outputs(self.authority_path)
        table = bytearray(values[author.IDENTITY_TABLE_PATH]);table[-1] ^= 1
        values[author.IDENTITY_TABLE_PATH] = bytes(table)
        with self.mock.patch.object(self.identity_author, "outputs", return_value=values), \
                self.assertRaisesRegex(ValueError, "table differs"):
            self.run_identity()

    def test_identity_authority_change_during_generation_is_refused(self):
        reads = 0
        def changed(*arguments):
            nonlocal reads
            reads += 1
            raw = self.current(*arguments)
            return raw if reads == 1 else raw + b" "
        with self.mock.patch.object(manifest, "_current", side_effect=changed), \
                self.assertRaisesRegex(ValueError, "changed during authoring"):
            self.run_identity()


class ActualCurrentInstallationSourceControls(unittest.TestCase):
    """Exercise real declarations and actual captures, not fixture_model.

    Only the transport boundary is supplied locally; this is not Git admission.
    Every declaration, generated source and seventeen-stage recipe is real.
    """
    @classmethod
    def setUpClass(cls):
        import subprocess
        from unittest.mock import patch
        from tools.generate_hia_current_worker_capsule_recipes import Capture
        from tools import generate_hia_worker_install_identity as identity
        root = Path(manifest.__file__).resolve().parents[1]
        environment = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
        def git(value):
            return subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", value],
                env=environment, check=True, capture_output=True, text=True, timeout=10).stdout.strip()
        core = {"root": str(root), "head": git("HEAD^{commit}"), "tree": git("HEAD^{tree}")}
        context = {"core": core}
        paths = identity.paths(root / author.NATIVE_SOURCE_AUTHORITY_PATH)
        names = set(paths)
        names.update(path.relative_to(root).as_posix() for folder in ("tools", "hepta")
                     for path in (root / folder).glob("*.py"))
        from hashlib import sha1
        capture = Capture()
        try:
            raw = {name: capture.read(root / name) for name in sorted(names)}
            rows = {name: {"mode": "100644", "bytes": len(data), "sha256": sha256(data).hexdigest(),
                          "blob": sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()}
                    for name, data in raw.items()}
            native = {name: {"bytes": rows[name]["bytes"], "sha256": rows[name]["sha256"]} for name in paths}
            with patch.object(manifest, "core_inputs", side_effect=lambda *_: (root, rows, dict(native))):
                source, table, spec, stats, generated = manifest.render(capture, context)
                identity_products, identity_record = author.current_identity_products(capture, root, rows, native, {})
                capsule_products, capsule_record = author.current_capsule_products(capture, root, rows, native, {})
            cls.model = spec["sources"]
            cls.products = {manifest.SOURCE_PATH: source.encode(), manifest.TABLE_PATH: table,
                            **generated, **identity_products, **capsule_products}
            cls.report, cls.relation = author.source_capture_relation(cls.model, cls.products)
            cls.identity_record, cls.capsule_record, cls.manifest_stats = identity_record, capsule_record, stats
            cls.root, cls.paths = root, paths
        finally:
            capture.close()

    def test_actual_current_sources_close_every_decoded_stage_capture(self):
        self.assertEqual(tuple(row["kind"] for row in self.report["stages"]), author.STAGES)
        self.assertEqual(len(self.relation["stages"]), 17)
        self.assertEqual(self.relation["missing"], {})
        self.assertEqual(len(self.products), 10)
        self.assertEqual(self.manifest_stats["current_helper_count"], len(self.model["helpers"]))
        self.assertEqual(self.manifest_stats["current_family_count"], len(self.model["families"]))
        for kind, recipe in author.recipes(self.model).items():
            plan = decode_installation_recipe(recipe.binary())
            actual = {name for _, name in plan["captures"]}
            relation = next(row for row in self.relation["stages"] if row["kind"] == kind)
            self.assertEqual(actual, set(relation["source_paths"]))
            self.assertEqual(actual, set(relation["native_inputs"]) | set(relation["generated_inputs"]))
            for name in actual:
                self.assertTrue(name in self.products or (self.root / name).is_file(), name)
        for kind, record in self.capsule_record["kinds"].items():
            if kind == "evaluate-full":
                self.assertTrue(record["retained"])
                self.assertNotIn(record["path"], self.products)
            else:
                self.assertFalse(record["retained"])
                self.assertFalse((self.root / record["path"]).exists())
                self.assertEqual(record["source"]["sha256"], sha256(self.products[record["path"]]).hexdigest())

    def test_original_five_missing_checkers_are_reported_together(self):
        missing = {author.CAPSULE_SOURCE_PATHS[kind] for kind in author.KINDS if kind != "evaluate-full"}
        values = {name: raw for name, raw in self.products.items() if name not in missing}
        with self.assertRaisesRegex(ValueError, "source capture domain is incomplete") as caught:
            author.source_capture_relation(self.model, values)
        for name in missing:
            self.assertIn(name, str(caught.exception))
        for kind in ("read", "readonly", "native", "evaluate_replay", "evaluate_intake"):
            self.assertIn('"' + kind + '"', str(caught.exception))

    def test_real_identity_and_shared_frontend_bytes_are_required(self):
        for name in (author.IDENTITY_SOURCE_PATH, author.IDENTITY_TABLE_PATH):
            values = dict(self.products);del values[name]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "source capture domain is incomplete"):
                author.source_capture_relation(self.model, values)
        overlap = set(self.products).intersection(self.model["native_source_authority"]["source_pins"])
        self.assertTrue(overlap)
        for name in overlap:
            values = dict(self.products);values[name] += b"\0"
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "differs from its declared native input"):
                author.source_capture_relation(self.model, values)


if __name__ == "__main__":
    unittest.main()
