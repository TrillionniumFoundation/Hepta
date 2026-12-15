"""Real consumption of the explicitly qualified initialized keyword compiler.

This gate requires current-source cold and complete keyword-module passes.
It never substitutes a development image, an invented receipt, or a bare
semantic component. The existing classic producer remains explicit.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from hepta import hia_program_selfhost as native
from hepta.hia_compiler_producer import SelfhostProducer
from hepta.hia_core_api import build_core
from hepta.hia_program import verify_program
from tests.test_hia_agent_entry import fixture

ROOT = Path(__file__).resolve().parents[1]
COLD = "HEPTA_HIA_KEYWORD_COMPILER_COLD_REPORT"
QUALIFICATION = "HEPTA_HIA_KEYWORD_COMPILER_QUALIFICATION"
IMAGE = "HEPTA_HIA_KEYWORD_COMPILER_IMAGE"
EVIDENCE = "HEPTA_HIA_KEYWORD_COMPILER_EVIDENCE"
EXPECTED_TESTS = {
    "test_complete_initialized_bundle_builds_frontend_packer_and_public_api_object",
    "test_selected_keyword_producer_retains_actual_identity_and_receipt",
    "test_installed_wheel_uses_keyword_resources_and_native_consumer",
    "test_bare_semantic_and_missing_keyword_selection_do_not_fall_back",
    "test_classic_v1_builder_and_consumer_remain_explicit_and_compatible",
}


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    return digest(path)


def clean_environment(**extra):
    result = {key: value for key, value in os.environ.items()
              if not key.startswith("HEPTA_") and key != "PYTHONPATH"}
    result.update(PYTHONDONTWRITEBYTECODE="1", **extra)
    return result


@contextmanager
def forbid_host_codegen():
    with ExitStack() as stack:
        for name in ("hepta.hia_program_native.build_program_machine",
                     "hepta.hia_program_native.emit_program_machine",
                     "hepta.hia_machine_elf.write_elf_object"):
            stack.enter_context(patch(name, side_effect=AssertionError("hosted codegen entered: " + name)))
        stack.enter_context(patch("subprocess.run", side_effect=AssertionError("external build tool entered")))
        yield


@unittest.skipUnless(sys.platform == "linux" and platform.machine().lower() in {"x86_64", "amd64"},
                     "qualified keyword compiler delivery requires Linux x86-64")
class KeywordCompilerProducerNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        choices = {name: os.environ.get(name) for name in (COLD, QUALIFICATION, IMAGE)}
        if not any(choices.values()):
            raise unittest.SkipTest("requires explicit matching cold and complete keyword qualification")
        if not all(choices.values()):
            raise ValueError("keyword producer gate requires cold, qualification and initialized image together")
        cls.temporary = None
        selected = os.environ.get(EVIDENCE)
        if selected:
            cls.directory = Path(selected).absolute()
            cls.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-keyword-producer-")
            cls.directory = Path(cls.temporary.name)
            cls.addClassCleanup(cls.temporary.cleanup)
        cls.observations, cls.processes, cls.inputs = [], [], {}
        cls.addClassCleanup(cls.finish_evidence)
        cls.cold_report = Path(choices[COLD]).resolve(strict=True)
        cls.qualification = Path(choices[QUALIFICATION]).resolve(strict=True)
        cls.compiler = Path(choices[IMAGE]).resolve(strict=True)
        cold = json.loads(cls.cold_report.read_bytes())
        keyword = json.loads(cls.qualification.read_bytes())
        if cold.get("status") != "COLD_SELFHOST_REPLAY_PASS" or keyword.get("status") != "KEYWORD_MODULE_QUALIFICATION_PASS":
            raise AssertionError("actual completed cold and keyword qualifications are required")
        classic_nested_path = Path(cold["nested_report"])
        keyword_nested_path = Path(keyword["nested_report_path"])
        classic_nested = json.loads(classic_nested_path.read_bytes())
        cls.keyword_nested = json.loads(keyword_nested_path.read_bytes())
        cls.predecessor = Path(classic_nested["generations"][-1]["produced_image"])
        cls.generation = cls.keyword_nested["original_generations"][-1]
        if (cls.generation["label"] != "B3"
                or digest(cls.compiler) != cls.generation["bundle"]["sha256"]
                or cls.compiler.read_bytes() != Path(cls.generation["bundle"]["path"]).read_bytes()):
            raise AssertionError("selected compiler is not the complete qualified B3 initialized bundle")
        cls.semantic = Path(cls.generation["components"]["semantic"]["path"])
        paths = (cls.cold_report, cls.qualification, cls.compiler, cls.predecessor,
                 classic_nested_path, keyword_nested_path,
                 *(ROOT / name for name in native.KEYWORD_SOURCE_FILES))
        cls.inputs = {str(path): digest(path) for path in paths}
        cls.program = fixture()
        cls.checked = verify_program(cls.program)
        cls.keyword_directory = cls.directory / "keyword-compiler"
        cls.classic_directory = cls.directory / "classic-compiler"
        base = [sys.executable, "-B", str(ROOT / "tools/build_hia_core_json_cli.py"),
                "--cold-report", str(cls.cold_report), "--output-profile", "elf"]
        # This exercises the actual public builder option in a fresh process.
        cls.command("build-keyword", base + ["--compiler", str(cls.compiler),
            "--keyword-qualification", str(cls.qualification), "--output", str(cls.keyword_directory)])
        cls.command("build-classic", base + ["--compiler", str(cls.predecessor),
            "--output", str(cls.classic_directory)])
        cls.manifest = cls.keyword_directory / "compiler-manifest.json"
        cls.manifest_value = json.loads(cls.manifest.read_bytes())
        cls.pin = digest(cls.manifest)
        cls.classic_manifest = cls.classic_directory / "compiler-manifest.json"
        cls.classic_value = json.loads(cls.classic_manifest.read_bytes())
        cls.classic_pin = digest(cls.classic_manifest)

    @classmethod
    def command(cls, label, argv, *, cwd=ROOT, env=None, timeout=180):
        result = subprocess.run(argv, cwd=cwd, env=clean_environment() if env is None else env,
                                capture_output=True, timeout=timeout)
        (cls.directory / (label + ".stdout.log")).write_bytes(result.stdout)
        (cls.directory / (label + ".stderr.log")).write_bytes(result.stderr)
        cls.processes.append({"label": label, "argv": list(map(str, argv)),
            "returncode": result.returncode, "stdout_sha256": sha256(result.stdout).hexdigest(),
            "stderr_sha256": sha256(result.stderr).hexdigest()})
        write_json(cls.directory / "processes.json", cls.processes)
        if result.returncode != 0:
            raise AssertionError({"label": label, "returncode": result.returncode,
                                  "stderr": result.stderr[-4096:].decode("utf-8", "replace")})
        return result

    @classmethod
    def finish_evidence(cls):
        observed = {name: digest(name) for name in cls.inputs}
        preserved = observed == cls.inputs
        complete = (len(cls.observations) == len(EXPECTED_TESTS)
                    and {row["test"] for row in cls.observations} == EXPECTED_TESTS)
        write_json(cls.directory / "report.json", {
            "schema": "hepta.hia.keyword-compiler-producer-native.v1",
            "status": "PASS_NATIVE_KEYWORD_COMPILER_CONSUMER" if preserved and complete else "HOLD",
            "scope": "MATCHING_SOURCE_COLD_AND_COMPLETE_KEYWORD_QUALIFICATION",
            "input_sha256_before": cls.inputs, "input_sha256_after": observed,
            "original_inputs_preserved": preserved, "observations": cls.observations,
            "processes": cls.processes, "whole_native_delivery_qualified": False,
            "production_activated": False,
        })
        if not preserved:
            raise AssertionError("qualified source or compiler inputs changed")

    def setUp(self):
        self.case = self.directory / self._testMethodName
        self.case.mkdir(mode=0o700)

    def record(self, **value):
        self.observations.append({"test": self._testMethodName, **value})

    def keyword_object(self, name="keyword.o"):
        output = self.case / name
        with forbid_host_codegen():
            receipt = build_core(self.program, output, backend="selfhost",
                                 manifest=self.manifest, manifest_sha256=self.pin)
        write_json(self.case / (name + ".receipt.json"), receipt)
        self.assertEqual(receipt["compiler_executable_sha256"], self.manifest_value["executable_sha256"])
        self.assertEqual(receipt["compiler_provenance"]["compiler_family"], native.KEYWORD_FAMILY)
        self.assertEqual(receipt["compiler_provenance"]["keyword_bundle"], self.manifest_value["keyword_bundle"])
        self.assertEqual(receipt["artifact_sha256"], digest(output))
        self.assertEqual(receipt["capture"]["returncode"], 0)
        self.assertTrue(receipt["capture"]["leader_reaped"])
        self.assertEqual(receipt["capture"]["execution"], "sealed-memfd-exec")
        for name in ("python_emitter_used", "external_linker_used", "fallback_used",
                     "generated_program_executed", "whole_native_delivery_qualified"):
            self.assertIs(receipt["claims"][name], False)
        return output, receipt

    def test_complete_initialized_bundle_builds_frontend_packer_and_public_api_object(self):
        value = self.manifest_value
        self.assertEqual(value["schema"], native.KEYWORD_SCHEMA)
        self.assertEqual(value["compiler_family"], native.KEYWORD_FAMILY)
        self.assertEqual(set(value["source_sha256"]), set(native.KEYWORD_SOURCE_FILES))
        self.assertNotIn("examples/hia_bootstrap/selfhost.hepta", value["source_sha256"])
        bundle = value["keyword_bundle"]
        self.assertEqual(bundle["qualification_report_sha256"], digest(self.qualification))
        self.assertEqual(bundle["predecessor_compiler_sha256"], digest(self.predecessor))
        self.assertEqual(bundle["bundle_sha256"], digest(self.compiler))
        self.assertEqual(bundle["bundle_bytes"], self.compiler.stat().st_size)
        self.assertEqual(bundle["initialization"], "private-workspace-initializer-before-semantic")
        self.assertEqual(value["compiler_sha256"], digest(self.compiler))
        executable = self.keyword_directory / value["executable_path"]
        self.assertEqual(executable.read_bytes()[-bundle["bundle_bytes"]:], self.compiler.read_bytes())
        for component, source in native.KEYWORD_COMPONENT_SOURCES:
            self.assertEqual(bundle["components"][component]["source_sha256"], digest(ROOT / source))
            self.assertEqual(bundle["components"][component]["image_sha256"],
                             self.generation["components"][component]["sha256"])
        build = json.loads((self.keyword_directory / "build.json").read_bytes())
        frontend = json.loads((self.keyword_directory / "frontend/build.json").read_bytes())
        self.assertEqual(build["native_compile_receipt"]["artifact_sha256"], digest(self.compiler))
        self.assertEqual(frontend["native_compile_receipt"]["artifact_sha256"], digest(self.compiler))
        self.assertEqual(build["native_compile_receipt"]["produced_sha256"], value["packer_sha256"])
        self.assertEqual(frontend["native_compile_receipt"]["produced_sha256"], value["frontend_sha256"])
        self.assertEqual(build["native_pack_receipt"]["image_sha256"], value["packer_sha256"])
        output, receipt = self.keyword_object()
        self.assertEqual(receipt["exports"], ["calculate", "caller"])
        # C supplies an independent ABI caller after the selected HIA compiler
        # has emitted the object; it does not translate the HIA program.
        caller = self.case / "caller.c"
        caller.write_text("#include <stdint.h>\nextern uint32_t calculate(uint32_t);\n"
                          "extern uint32_t caller(uint32_t);\nint main(void) {\n"
                          "if (calculate(0) != 1 || calculate(1) != 2 || calculate(UINT32_MAX) != 0) return 1;\n"
                          "if (caller(0) != 1 || caller(1) != 2 || caller(UINT32_MAX) != 0) return 2;\n"
                          "return 0;\n}\n")
        cc = shutil.which("cc")
        self.assertIsNotNone(cc, "independent native ABI control requires the existing C caller toolchain")
        linked = self.case / "caller"
        self.command("keyword-independent-caller-link", [cc, "-std=c11", "-Werror", str(caller),
            str(output), "-Wl,-z,defs,-z,noexecstack", "-o", str(linked)], timeout=20)
        executed = self.command("keyword-independent-caller-execution", [str(linked)], timeout=5)
        self.assertEqual((executed.stdout, executed.stderr), (b"", b""))
        self.record(manifest_sha256=self.pin, compiler_sha256=digest(self.compiler),
                    object_sha256=digest(output), independent_caller_returncode=executed.returncode)

    def test_selected_keyword_producer_retains_actual_identity_and_receipt(self):
        producer = SelfhostProducer(self.manifest, self.pin)
        description = producer.description()
        self.assertEqual(description["manifest_schema"], native.KEYWORD_SCHEMA)
        self.assertEqual(description["compiler_family"], native.KEYWORD_FAMILY)
        self.assertEqual(description["compiler_provenance"]["keyword_bundle"], self.manifest_value["keyword_bundle"])
        self.assertEqual(description["qualification"], "builder_observed_keyword_qualification_identity_not_consumer_replay")
        output = self.case / "selected-producer.o"
        with forbid_host_codegen():
            receipt = producer.build(self.checked, output, kind="object", machine_plan=None, timeout_seconds=20)
        producer.check_receipt(receipt, self.checked, output.read_bytes())
        classic = SelfhostProducer(self.classic_manifest, self.classic_pin)
        worker = sha256(b"keyword-consumer-gate-worker-identity").hexdigest()
        self.assertNotEqual(producer.backend_identity(worker), classic.backend_identity(worker))
        write_json(self.case / "receipt.json", receipt)
        write_json(self.case / "producer.json", description)
        self.record(producer=description, object_sha256=digest(output), receipt_checked=True)

    def test_bare_semantic_and_missing_keyword_selection_do_not_fall_back(self):
        from tools.build_hia_core_json_cli import build
        cases = (("bare-semantic", self.semantic, {"keyword_qualification": self.qualification}),
                 ("missing-keyword-selection", self.compiler, {}))
        rows = []
        with patch("subprocess.Popen", side_effect=AssertionError("unexpected compiler child")):
            for name, compiler, options in cases:
                output = self.case / name
                with self.assertRaises(ValueError):
                    build(output, compiler, self.cold_report, output_profile="elf", **options)
                self.assertFalse(output.exists())
                rows.append({"case": name, "rejected": True, "output_created": False})
        self.record(refusals=rows)

    def test_classic_v1_builder_and_consumer_remain_explicit_and_compatible(self):
        self.assertEqual(self.classic_value["schema"], native.SCHEMA)
        self.assertEqual(set(self.classic_value["source_sha256"]), set(native.SOURCE_FILES))
        self.assertNotIn("compiler_family", self.classic_value)
        self.assertNotIn("keyword_bundle", self.classic_value)
        self.assertEqual(self.classic_value["compiler_sha256"], digest(self.predecessor))
        self.assertNotEqual(self.classic_value["executable_sha256"], self.manifest_value["executable_sha256"])
        output = self.case / "classic.o"
        with forbid_host_codegen():
            receipt = build_core(self.program, output, backend="selfhost",
                                 manifest=self.classic_manifest, manifest_sha256=self.classic_pin)
        keyword, _ = self.keyword_object()
        self.assertEqual(output.read_bytes(), keyword.read_bytes())
        description = SelfhostProducer(self.classic_manifest, self.classic_pin).description()
        self.assertEqual(description["manifest_schema"], native.SCHEMA)
        self.assertNotIn("compiler_family", description)
        self.assertNotIn("keyword_bundle", receipt["compiler_provenance"])
        write_json(self.case / "classic.receipt.json", receipt)
        self.record(classic_manifest_sha256=self.classic_pin, classic_object_sha256=digest(output),
                    keyword_object_sha256=digest(keyword), same_actual_object=True)

    def test_installed_wheel_uses_keyword_resources_and_native_consumer(self):
        from hepta import hia_agent_contract as resources
        source, wheels, installed = (self.case / name for name in ("source", "wheels", "installed"))
        source.mkdir(mode=0o700)
        shutil.copytree(ROOT / "hepta", source / "hepta", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        names = tuple("docs/" + name for name in resources.DISCOVERY_FILES)
        for symbol in ("NATIVE_SOURCE_FILES", "SOURCE_BUILD_FILES", "COMPILER_BUILD_FILES",
                       "SCALAR_LEAF_BUILD_FILES", "PUBLICATION_BUILD_FILES", "BACKEND_BUILD_FILES",
                       "EMITTER_BUILD_FILES", "BYTE_WRAPPER_BUILD_FILES", "MACHINE_OBJECT_BUILD_FILES",
                       "EXECUTION_OBSERVATION_BUILD_FILES", "CONTINUATION_BUILD_FILES", "OBJECT_VALIDATION_FILES"):
            names += getattr(resources, symbol)
        self.assertTrue(set(native.KEYWORD_SOURCE_FILES) <= set(names))
        for name in (*names, "setup.py", "pyproject.toml", "MANIFEST.in"):
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        packaging_python = os.environ.get("HEPTA_HIA_TEST_PACKAGING_PYTHON", sys.executable)
        self.command("keyword-wheel-build", [packaging_python, "-B", "-m", "pip", "wheel",
            "--no-cache-dir", "--no-deps", "--no-index", "--no-build-isolation",
            "--wheel-dir", str(wheels), str(source)])
        wheel, = wheels.glob("*.whl")
        with zipfile.ZipFile(wheel) as archive:
            for name in native.KEYWORD_SOURCE_FILES:
                self.assertEqual(archive.read("hepta/_data/" + name), (ROOT / name).read_bytes())
            self.assertFalse(any(name.startswith(("tools/", "tests/", "examples/")) for name in archive.namelist()))
        self.command("keyword-wheel-install", [packaging_python, "-B", "-m", "pip", "install",
            "--no-cache-dir", "--no-deps", "--no-index", "--target", str(installed), str(wheel)])
        bundle = self.case / "selected"
        bundle.mkdir(mode=0o700)
        shutil.copyfile(self.manifest, bundle / self.manifest.name)
        executable_name = self.manifest_value["executable_path"]
        shutil.copyfile(self.keyword_directory / executable_name, bundle / executable_name)
        input_path = self.case / "input.json"
        write_json(input_path, self.program)
        child = self.case / "installed-consumer.py"
        child.write_text(INSTALLED_CHILD)
        result = self.command("keyword-installed-consumer", [sys.executable, "-I", "-S", "-B",
            str(child), str(installed), str(bundle / self.manifest.name), self.pin,
            str(input_path), str(self.case / "installed.o")], cwd=self.case,
            env=clean_environment(PATH="", PYTHONPATH=""))
        observed = json.loads(result.stdout)
        self.assertEqual(observed["status"], "PASS_INSTALLED_KEYWORD_COMPILER_CONSUMER")
        self.assertEqual(observed["source_sha256"], self.manifest_value["source_sha256"])
        self.assertEqual(observed["producer"]["manifest_schema"], native.KEYWORD_SCHEMA)
        self.assertEqual(observed["producer"]["compiler_family"], native.KEYWORD_FAMILY)
        self.assertEqual(observed["changed_keyword_source_refusal"], "E_HIA_SELFHOST_SOURCE")
        self.assertTrue(observed["isolated_without_site"])
        self.assertTrue(observed["empty_PATH"])
        self.assertTrue(observed["resources_restored"])
        write_json(self.case / "installed-report.json", observed)
        self.record(wheel_sha256=digest(wheel), installed=observed)


INSTALLED_CHILD = r'''
from hashlib import sha256
import importlib.abc
import json,os,sys
from pathlib import Path
from unittest.mock import patch
installed,manifest,pin,input_path,output=map(str,sys.argv[1:])
installed=Path(installed).resolve()
sys.path.insert(0,str(installed))
class NoCheckout(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.',1)[0] in {'tools','tests','examples'}:
            raise AssertionError('checkout module entered: '+fullname)
sys.meta_path.insert(0,NoCheckout())
import hepta
from hepta import hia_program_selfhost as native
from hepta.hia_core_api import build_core
from hepta.hia_compiler_producer import SelfhostProducer
assert Path(hepta.__file__).resolve().is_relative_to(installed)
metadata=json.loads(Path(manifest).read_bytes())
assert metadata['schema']==native.KEYWORD_SCHEMA
resource_root=installed/'hepta/_data'
actual_resource=native._source_resource_path
source_paths={}
def resource(name):
    assert name in native.KEYWORD_SOURCE_FILES,name
    assert name!='examples/hia_bootstrap/selfhost.hepta'
    result=actual_resource(name).resolve()
    assert result.is_relative_to(resource_root),(name,str(result))
    source_paths[name]=result
    return result
native._source_resource_path=resource
def forbidden(*args,**kwargs):
    raise AssertionError('hosted codegen or external build tool entered')
program=json.loads(Path(input_path).read_bytes())
with patch('hepta.hia_program_native.build_program_machine',forbidden), \
     patch('hepta.hia_program_native.emit_program_machine',forbidden), \
     patch('hepta.hia_machine_elf.write_elf_object',forbidden), \
     patch('subprocess.run',forbidden):
    receipt=build_core(program,output,backend='selfhost',manifest=manifest,manifest_sha256=pin)
    producer=SelfhostProducer(manifest,pin).description()
assert set(source_paths)==set(native.KEYWORD_SOURCE_FILES)
hashes={name:sha256(path.read_bytes()).hexdigest() for name,path in source_paths.items()}
assert hashes==metadata['source_sha256']
assert receipt['compiler_provenance']['keyword_bundle']==metadata['keyword_bundle']
assert receipt['compiler_executable_sha256']==metadata['executable_sha256']
assert receipt['capture']['returncode']==0 and receipt['capture']['leader_reaped'] is True
assert receipt['capture']['execution']=='sealed-memfd-exec'
assert receipt['claims']['python_emitter_used'] is False
assert receipt['claims']['external_linker_used'] is False
assert receipt['claims']['fallback_used'] is False
changed=source_paths['examples/hia_bootstrap/selfhost_keyword_table.hepta']
original=changed.read_bytes()
refusal=None
refused=Path(output).with_name('source-refused.o')
try:
    changed.write_bytes(original+b'\n')
    with patch('subprocess.Popen',forbidden):
        try:
            build_core(program,refused,backend='selfhost',manifest=manifest,manifest_sha256=pin)
        except native.SelfhostBuildRejected as error:
            refusal=error.code
        else:
            raise AssertionError('changed installed keyword source accepted')
finally:
    changed.write_bytes(original)
assert refusal=='E_HIA_SELFHOST_SOURCE' and not refused.exists()
restored=all(sha256(path.read_bytes()).hexdigest()==hashes[name] for name,path in source_paths.items())
assert restored and sys.flags.isolated and sys.flags.no_site and os.environ['PATH']==''
assert not any(name.split('.',1)[0] in {'tools','tests','examples'} for name in sys.modules)
print(json.dumps({'status':'PASS_INSTALLED_KEYWORD_COMPILER_CONSUMER','producer':producer,
    'receipt':receipt,'source_sha256':hashes,'source_paths':{k:str(v) for k,v in source_paths.items()},
    'changed_keyword_source_refusal':refusal,'resources_restored':restored,
    'isolated_without_site':bool(sys.flags.isolated and sys.flags.no_site),'empty_PATH':os.environ['PATH']=='',
    'whole_native_delivery_qualified':False},sort_keys=True))
'''


if __name__ == "__main__":
    unittest.main()
