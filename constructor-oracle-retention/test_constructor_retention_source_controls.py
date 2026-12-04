"""Source/data controls for constructor oracle retention; never executes native bytes."""
from pathlib import Path
from hashlib import sha256
from contextlib import contextmanager
import ast
import json
import sys
import tempfile
import types
import unittest
from unittest import mock

BASE = Path(__file__).resolve().parent
BOOTSTRAP = "examples/hia_bootstrap/"
BEFORE = BASE / "before/tools/build_hia_core_static.py"
AFTER = BASE / "after/tools/build_hia_core_static.py"
NATIVE_SOURCE = BASE / "original-stage-source.py"
CONSTRUCTOR_SOURCE = BASE / "original-constructor-source.py"
ORACLES = ("owner", "render", "types")


def function(path, name):
    raw = path.read_bytes()
    node, = [n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef) and n.name == name]
    env = {"Path": Path, "sha256": sha256, "BOOTSTRAP": BOOTSTRAP}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), env)
    return env[name]


def constructor_constants():
    wanted = {"ADAPTER", "PUBLICATION_ADAPTER", "ASSEMBLY_ADAPTER", "TRANSPORT_TEMPLATES",
              "TRANSPORT_ROLES", "NOMINAL_IMAGE_LABELS", "COMPONENTS", "CONSTRUCTOR_IMAGES"}
    nodes = [n for n in ast.parse(CONSTRUCTOR_SOURCE.read_bytes()).body
             if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in wanted for t in n.targets)]
    env = {}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(CONSTRUCTOR_SOURCE), "exec"), env)
    return {name: env[name] for name in wanted}


ORIGINAL_STAGE = function(NATIVE_SOURCE, "_stage_nominal_constructor")


class Model:
    """Only replace machine-call boundaries; execute the complete original host stage."""
    def __init__(self):
        self.constants = constructor_constants()
        self.paths = {Path(self.constants["COMPONENTS"][role]).name:
                      self.constants["COMPONENTS"][role].removeprefix(BOOTSTRAP)
                      for role in self.constants["CONSTRUCTOR_IMAGES"]}
        self.sources = {name: ("explicit synthetic source: " + name).encode() for name in self.paths}
        self.images = {name: b"flat-image\0" + name.encode() + bytes(range(32)) for name in self.paths}
        self.wire = b"original compile return wire\0"
        self.compiled = (self.wire, self.images, self.sources)
        self.admitted = {BOOTSTRAP + relative: sha256(self.sources[name]).hexdigest()
                         for name, relative in self.paths.items()}
        self.calls, self.verifications, self.returned = [], [], []
        self.compile_hook = self.link_hook = None
        self.directory = None
        self.seed = object()
        self.call = lambda *args: (_ for _ in ()).throw(AssertionError("native call attempted"))
        self.tools = self.seed, self.compile_sources, self.call

    def compile_sources(self, named):
        self.calls.append(named)
        if self.compile_hook:
            self.compile_hook(self)
        return self.compiled

    def adapter(self, template, ordinal, name, **kwargs):
        return b"adapter object " + str((template, ordinal, name, kwargs)).encode()

    def embed(self, kind, ordinal, data):
        return b"embedded source " + kind + str(ordinal).encode() + data

    def link(self, kind, objects):
        if self.link_hook:
            self.link_hook(self)
        return b"synthetic linked data " + kind + b"".join(objects) + b"".join(self.images.values())

    def sqlite_tools(self, seed, linker, compile_sources, call, admitted):
        assert seed is self.seed and linker == b"linker sentinel"
        assert compile_sources == self.compile_sources and call is self.call and admitted is self.admitted
        return self.adapter, self.embed, self.link

    def stage(self, directory, compile_sources, publish, tools):
        self.directory = directory
        def observe_return(named):
            result = compile_sources(named)
            assert result is self.compiled
            self.returned.append(result)
            return result
        return ORIGINAL_STAGE(directory, observe_return, publish, tools)

    @contextmanager
    def modules(self):
        tools = types.ModuleType("tools")
        tools.__path__ = []
        linker = types.ModuleType("tools.build_hia_core_edit_link")
        def source_linker(selected):
            assert selected is self.tools
            return b"linker sentinel"
        linker.source_linker = source_linker
        release = types.ModuleType("tools.build_hia_native_store_release")
        release._sqlite_build_tools = self.sqlite_tools
        release._stage_nominal_constructor = self.stage
        constructor = types.ModuleType("tools.build_hia_nominal_constructor")
        constructor.__dict__.update(self.constants)
        pager = types.ModuleType("tools.build_hia_sqlite_pager")
        pager.verify_executable = lambda executable, image: self.verifications.append((executable, image))
        with mock.patch.dict(sys.modules, {m.__name__: m for m in (tools, linker, release, constructor, pager)}):
            yield

    def run(self, root, *, before=False):
        self.directory = root / "constructor"
        with self.modules():
            return function(BEFORE if before else AFTER, "source_constructor")(
                self.directory, self.tools, self.admitted)


class ConstructorOracleRetentionSourceControls(unittest.TestCase):
    def test_00_original_host_stage_retains_exact_three_from_one_original_twenty_component_compile(self):
        with tempfile.TemporaryDirectory() as d:
            model = Model()
            result = model.run(Path(d))
            self.assertEqual(result, model.directory / "hia-nominal-constructor")
            self.assertEqual(len(model.calls), 1)
            self.assertEqual(model.calls[0], model.paths)
            self.assertEqual(len(model.paths), 20)
            self.assertEqual(model.returned, [model.compiled])
            self.assertIs(model.returned[0], model.compiled)
            self.assertEqual([image for _, image in model.verifications], list(model.images.values()))
            self.assertEqual(len(model.verifications), 20)
            self.assertEqual({p.name for p in model.directory.iterdir()},
                {"hia-nominal-constructor", "owner.image.bin", "render.image.bin", "types.image.bin"})
            for role in ORACLES:
                alias = Path(model.constants["COMPONENTS"][role]).name
                self.assertEqual((model.directory / (role + ".image.bin")).read_bytes(), model.images[alias])

    def test_01_original_wrapper_does_not_retain_the_three_oracle_files(self):
        with tempfile.TemporaryDirectory() as d:
            model = Model()
            model.run(Path(d), before=True)
            self.assertEqual(len(model.calls), 1)
            self.assertEqual(len(model.verifications), 20)
            self.assertEqual({p.name for p in model.directory.iterdir()}, {"hia-nominal-constructor"})

    def test_02_each_changed_role_path_is_rejected_before_compile(self):
        for role in ORACLES:
            with self.subTest(role=role), tempfile.TemporaryDirectory() as d:
                model = Model()
                model.constants["COMPONENTS"][role] = BOOTSTRAP + "wrong/" + Path(
                    model.constants["COMPONENTS"][role]).name
                with self.assertRaisesRegex(ValueError, "source mapping differs"):
                    model.run(Path(d))
                self.assertEqual(model.calls, [])
                self.assertEqual(list(model.directory.iterdir()), [])

    def test_03_all_three_sources_are_admitted_and_images_exact_nonempty_bytes_before_writes(self):
        for role in ORACLES:
            for mutation in ("wrong-source", "mutable-source", "missing-admission", "empty-image", "mutable-image"):
                with self.subTest(role=role, mutation=mutation), tempfile.TemporaryDirectory() as d:
                    model = Model()
                    alias = Path(model.constants["COMPONENTS"][role]).name
                    if mutation == "wrong-source":
                        model.sources[alias] += b" altered"
                    elif mutation == "mutable-source":
                        model.sources[alias] = bytearray(model.sources[alias])
                    elif mutation == "missing-admission":
                        del model.admitted[BOOTSTRAP + model.paths[alias]]
                    elif mutation == "empty-image":
                        model.images[alias] = b""
                    else:
                        model.images[alias] = bytearray(model.images[alias])
                    with self.assertRaises(ValueError):
                        model.run(Path(d))
                    self.assertEqual(len(model.calls), 1)
                    self.assertEqual(list(model.directory.iterdir()), [])
                    self.assertEqual(model.verifications, [])

    def test_04_existing_regular_file_and_dangling_symlink_are_never_overwritten(self):
        for role in ORACLES:
            for kind in ("regular", "symlink"):
                with self.subTest(role=role, kind=kind), tempfile.TemporaryDirectory() as d:
                    model = Model()
                    old = b"unrelated retained evidence"
                    target = Path(d) / "absent-target"
                    def create_collision(m):
                        destination = m.directory / (role + ".image.bin")
                        if kind == "regular":
                            destination.write_bytes(old)
                        else:
                            destination.symlink_to(target)
                    model.compile_hook = create_collision
                    with self.assertRaises(FileExistsError):
                        model.run(Path(d))
                    destination = model.directory / (role + ".image.bin")
                    if kind == "regular":
                        self.assertEqual(destination.read_bytes(), old)
                    else:
                        self.assertTrue(destination.is_symlink())
                        self.assertEqual(destination.readlink(), target)
                        self.assertFalse(target.exists())
                    self.assertEqual(model.verifications, [])

    def test_05_real_readback_detects_bytes_changed_after_creation(self):
        with tempfile.TemporaryDirectory() as d:
            model = Model()
            original = Path.open
            class Writer:
                def __init__(self, path, *args, **kwargs):
                    self.path = path
                    self.stream = original(path, *args, **kwargs)
                def __enter__(self):
                    return self
                def write(self, raw):
                    return self.stream.write(raw)
                def __exit__(self, *args):
                    self.stream.close()
                    with original(self.path, "ab") as stream:
                        stream.write(b" changed after write")
            def opened(path, mode="r", *args, **kwargs):
                if mode == "xb" and path.name == "owner.image.bin":
                    return Writer(path, mode, *args, **kwargs)
                return original(path, mode, *args, **kwargs)
            with mock.patch.object(Path, "open", opened):
                with self.assertRaisesRegex(ValueError, "image readback differs"):
                    model.run(Path(d))
            self.assertTrue((model.directory / "owner.image.bin").read_bytes().endswith(b" changed after write"))
            self.assertEqual(model.verifications, [])

    def test_06_late_oracle_mutation_is_rejected_at_original_final_capture(self):
        for role in ORACLES:
            with self.subTest(role=role), tempfile.TemporaryDirectory() as d:
                model = Model()
                def change(m):
                    path = m.directory / (role + ".image.bin")
                    path.write_bytes(path.read_bytes() + b" late change")
                model.link_hook = change
                with self.assertRaisesRegex(ValueError, "image changed before capture"):
                    model.run(Path(d))
                self.assertEqual(len(model.calls), 1)
                self.assertEqual(len(model.verifications), 20)
                self.assertTrue((model.directory / "hia-nominal-constructor").is_file())

    def test_07_original_compile_exception_is_preserved_without_retry(self):
        with tempfile.TemporaryDirectory() as d:
            model = Model()
            error = RuntimeError("original compile failure")
            def fail(m):
                raise error
            model.compile_hook = fail
            with self.assertRaises(RuntimeError) as observed:
                model.run(Path(d))
            self.assertIs(observed.exception, error)
            self.assertEqual(len(model.calls), 1)
            self.assertEqual(list(model.directory.iterdir()), [])
            self.assertEqual(model.verifications, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
