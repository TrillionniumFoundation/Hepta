"""Package the pinned Agent discovery and native-app source resources.

This is a development Python wheel build hook, not native build orchestration.
It copies only explicit source-owned resources; it imports no product modules.
"""
from pathlib import Path
import ast
import shutil
from setuptools import setup
from setuptools.command.build_py import build_py
from setuptools.command.sdist import sdist
import json
# Load the exact local build helper even under python -I / isolated wheels.
from importlib.util import spec_from_file_location, module_from_spec
_mechanical_spec = spec_from_file_location(
    '_hepta_slot_mechanical_build', Path(__file__).resolve().parent / 'hepta/native/slot_mechanical_build.py')
_mechanical_build = module_from_spec(_mechanical_spec)
_mechanical_spec.loader.exec_module(_mechanical_build)
MechanicalBuildExt, extensions = _mechanical_build.MechanicalBuildExt, _mechanical_build.extensions

ROOT=Path(__file__).resolve().parent

# Explicit independent VM arithmetic resource; no helper registry/default switch.
VM_INTEGER_DIVREM_RESOURCES = ('examples/hia_bootstrap/vm_integer_divrem.hepta',)
VM_INTEGER_ARITHMETIC_RESOURCES = ('examples/hia_bootstrap/vm_integer_arithmetic.hepta',)
VM_INTEGER_SCALAR_RESOURCES = ('examples/hia_bootstrap/vm_integer_scalar.hepta',)
NOMINAL_BYTE_BOUNDARY_RESOURCES = (
    'examples/hia_bootstrap/core_json_bytes.hepta',
    'examples/hia_bootstrap/nominal_tokens.hepta',
)
CARRIER_POLICY_RESOURCES = (
    'examples/hia_bootstrap/carrier_image_policy.hepta',
    'examples/hia_bootstrap/carrier_cell_policy.hepta',
)
# Source custody for the independently selected borrowed-byte compiler. This
# copies data only; its manifest and native executable use a separate wheel.
SELFHOST_BORROWED_RESOURCES = (
    'examples/hia_bootstrap/selfhost.hepta',
    'examples/hia_bootstrap/selfhost_borrowed_projector.hepta',
    'examples/hia_bootstrap/selfhost_borrowed_adapter.hepta',
    'examples/hia_bootstrap/selfhost_borrowed_packer.hepta',
    'examples/hia_bootstrap/elf_shared_linker.hepta',
    'tools/hia_selfhost_borrowed_coordinator.S',
    'docs/HIA_SELFHOST_BORROWED_CONTAINER.json',
    'hepta/hia_selfhost_borrowed_native.py',
)

# Explicit raw-source resources for the current budgeted Core component.
# This copies source data only and does not select or execute native code.
CURRENT_BUDGETED_CORE_RESOURCES = ('examples/hia_bootstrap/current_budgeted_core_frontend.hepta', 'examples/hia_bootstrap/current_budgeted_core_object.hepta', 'examples/hia_bootstrap/current_budgeted_core_linker.hepta')

def agent_resources():
    tree=ast.parse((ROOT/'hepta/hia_agent_contract.py').read_text())
    values={}
    for symbol in ('DISCOVERY_FILES','NATIVE_SOURCE_FILES','SOURCE_BUILD_FILES','COMPILER_BUILD_FILES','SCALAR_LEAF_BUILD_FILES','PUBLICATION_BUILD_FILES','BACKEND_BUILD_FILES','EMITTER_BUILD_FILES','BYTE_WRAPPER_BUILD_FILES','MACHINE_OBJECT_BUILD_FILES','EXECUTION_OBSERVATION_BUILD_FILES','CONTINUATION_BUILD_FILES','OBJECT_VALIDATION_FILES'):
        declarations=[node for node in tree.body if isinstance(node,ast.Assign)
                      and any(isinstance(target,ast.Name) and target.id==symbol for target in node.targets)]
        if len(declarations)!=1:raise ValueError('one explicit Agent resource list required: '+symbol)
        names=ast.literal_eval(declarations[0].value)
        if type(names)is not tuple or any(type(n)is not str or not n for n in names):
            raise ValueError('invalid Agent resource names')
        values[symbol]=names
    if any(Path(n).name!=n for n in values['DISCOVERY_FILES']):
        raise ValueError('invalid Agent discovery resource filenames')
    names=tuple('docs/'+n for n in values['DISCOVERY_FILES'])+values['NATIVE_SOURCE_FILES']+values['SOURCE_BUILD_FILES']+values['COMPILER_BUILD_FILES']+values['SCALAR_LEAF_BUILD_FILES']+values['PUBLICATION_BUILD_FILES']+values['BACKEND_BUILD_FILES']+values['EMITTER_BUILD_FILES']+values['BYTE_WRAPPER_BUILD_FILES']+values['MACHINE_OBJECT_BUILD_FILES']+values['EXECUTION_OBSERVATION_BUILD_FILES']+values['CONTINUATION_BUILD_FILES']+values['OBJECT_VALIDATION_FILES']
    if len(names)!=len(set(names)) or any(Path(n).is_absolute() or '..' in Path(n).parts for n in names):
        raise ValueError('invalid or duplicate Agent resource paths')
    return names

def executable_capture_resources(existing):
    """Explicit data for an independently selected component; no product import."""
    path = ROOT / 'hepta/hia_executable_capture.py'
    tree = ast.parse(path.read_text())
    declarations = [node for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'PACKAGE_RESOURCES'
                            for target in node.targets)]
    if len(declarations) != 1:
        raise ValueError('one executable-capture package resource tuple is required')
    names = ast.literal_eval(declarations[0].value)
    if (type(names) is not tuple or any(type(name) is not str or not name
            or Path(name).is_absolute() or '..' in Path(name).parts for name in names)
            or len(names) != len(set(names)) or set(names) & set(existing)):
        raise ValueError('invalid or duplicate executable-capture package resources')
    return names

def nominal_program_resources(existing):
    """Copy the complete nominal program's explicit source custody resources."""
    tree = ast.parse((ROOT / 'hepta/hia_nominal_selection.py').read_text())
    declarations = [node for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'PACKAGE_RESOURCES'
                            for target in node.targets)]
    if len(declarations) != 1:
        raise ValueError('one complete-nominal package resource tuple is required')
    names = ast.literal_eval(declarations[0].value)
    if (type(names) is not tuple or any(type(name) is not str or not name
            or Path(name).is_absolute() or '..' in Path(name).parts for name in names)
            or len(names) != len(set(names)) or set(names) & set(existing)):
        raise ValueError('invalid or duplicate complete-nominal package resources')
    return names


def typed_program_resources(existing):
    """Copy exact whole-product source data, without selecting executable code."""
    tree = ast.parse((ROOT / 'hepta/hia_agent_contract.py').read_text())
    declarations = [node for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'TYPED_PROGRAM_BUILD_FILES'
                            for target in node.targets)]
    if len(declarations) != 1:
        raise ValueError('one typed-program package resource tuple is required')
    names = ast.literal_eval(declarations[0].value)
    if (type(names) is not tuple or any(type(name) is not str or not name
            or Path(name).is_absolute() or '..' in Path(name).parts for name in names)
            or len(names) != len(set(names))):
        raise ValueError('invalid or duplicate typed-program package resources')
    # Existing nominal and single-image lists own their overlapping resources.
    return tuple(name for name in names if name not in existing)


def public_selfhost_resources(existing):
    """Copy the exact complete native public owner's source custody data."""
    tree = ast.parse((ROOT / 'hepta/hia_public_selfhost_native.py').read_text())
    declarations = [node for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'PACKAGE_RESOURCES'
                            for target in node.targets)]
    if len(declarations) != 1:
        raise ValueError('one complete-public package resource tuple is required')
    names = ast.literal_eval(declarations[0].value)
    if (type(names) is not tuple or any(type(name) is not str or not name
            or Path(name).is_absolute() or '..' in Path(name).parts for name in names)
            or len(names) != len(set(names))):
        raise ValueError('invalid or duplicate complete-public package resources')
    return tuple(name for name in names if name not in existing)


class AgentResourceBuild(build_py):
    def run(self):
        super().run()
        self._agent_outputs=[]
        names = agent_resources()
        names = (names + executable_capture_resources(names) + nominal_program_resources(names)
                 + VM_INTEGER_DIVREM_RESOURCES + VM_INTEGER_ARITHMETIC_RESOURCES
                 + VM_INTEGER_SCALAR_RESOURCES + NOMINAL_BYTE_BOUNDARY_RESOURCES)
        names = names + typed_program_resources(names)
        names = names + public_selfhost_resources(names)
        names = names + tuple(name for name in CURRENT_BUDGETED_CORE_RESOURCES if name not in names)
        for name in names + tuple(name for name in SELFHOST_BORROWED_RESOURCES if name not in names):
            source=ROOT/name
            if not source.is_file():raise ValueError('missing Agent package resource: '+name)
            target=Path(self.build_lib)/'hepta/_data'/name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,target)
            self._agent_outputs.append(str(target))

    def get_outputs(self,include_bytecode=True):
        return super().get_outputs(include_bytecode)+getattr(self,'_agent_outputs',[])

class ColdSourceDistribution(sdist):
    """Include the source needed to reproduce the installed native command from an sdist."""

    def run(self):
        super().run()
        helper_spec = spec_from_file_location(
            '_hepta_native_sdist_build', ROOT / 'tools/hia_native_sdist.py')
        helper = module_from_spec(helper_spec)
        helper_spec.loader.exec_module(helper)
        for archive in self.archive_files:
            helper.stamp_source_distribution(Path(archive), root=ROOT)

    def make_release_tree(self, base_dir, files):
        contract = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
        manifest = json.loads((ROOT / contract).read_bytes())['source_identity']['files']
        helper_spec = spec_from_file_location(
            '_hepta_native_sdist_build', ROOT / 'tools/hia_native_sdist.py')
        helper = module_from_spec(helper_spec)
        helper_spec.loader.exec_module(helper)
        super().make_release_tree(
            base_dir, sorted(set(files) | set(manifest) | {contract} | set(helper.REQUIRED)))


setup(cmdclass={'build_py':AgentResourceBuild, 'build_ext':MechanicalBuildExt, 'sdist':ColdSourceDistribution},
      ext_modules=extensions(),
      package_data={'hepta': ['native/slot_mechanical.c', 'native/slot_mechanical_build.py',
                             'hia_bounded_read_abi.json', 'hia_core_compare_abi.json',
                             'hia_core_integer_abi.json', 'hia_core_unpack_abi.json',
                             'native/carrier_image_abi.c', 'native/carrier_image_dispatch.inc',
                             'native/carrier_cell_abi.c', 'native/carrier_cell_dispatch.inc',
                             'native/native_carrier_build.py', 'hia_carrier_image_abi.json',
                             'hia_carrier_cell_abi.json',
                             'native/core_exception_mechanical.c',
                             'native/verified_record_mechanical.c',
                             'native/CORE_EXCEPTION_CPYTHON_NOTICE.txt',
                             'native/VERIFIED_RECORD_CPYTHON_NOTICE.txt',
                             'native/CPYTHON_LICENSE.txt']})
