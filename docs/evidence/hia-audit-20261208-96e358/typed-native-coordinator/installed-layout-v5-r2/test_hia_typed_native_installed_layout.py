"""Installed-package regression: mechanical binding without authoring modules.

These two hosted controls import exact production modules in a fresh package
copy. They never execute a HIA image, assembler, coordinator or payload.
"""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULES = ('__init__.py', 'hia_typed_native_coordinator.py',
           'hia_typed_native_product.py', 'hia_nominal_program_native.py',
           'hia_loaded_source.py', 'hia_native_admission_io.py')
PACKER = 'examples/hia_bootstrap/typed_native_coordinator_packer.hepta'
ADAPTER = 'tools/hia_typed_native_coordinator.S'

PROBE = r'''
import importlib.util
from pathlib import Path
import sys
sys.path.insert(0, sys.argv[1])
assert importlib.util.find_spec('tools') is None
from hepta import hia_typed_native_coordinator as owner
from hepta import hia_typed_native_product as product
from hepta.hia_loaded_source import loaded_source_identity
root = Path(sys.argv[1])
packer = (root / 'fixture-packer.hepta').read_bytes()
adapter = (root / 'fixture-adapter.S').read_bytes()
binding = owner._read_adapter_binding(packer, adapter, calls=8)
assert len(binding[0]) == 32 and 0 < binding[1] < 65536 - 176
assert len(binding[2]) == len(set(binding[2])) == 8
assert len(product.NATIVE_SOURCE_FILES) == 38
loaded_source_identity(owner.__name__, ('hia_typed_native_coordinator.py',
                                      'hia_typed_native_product.py'))
if sys.argv[2] == 'placement-entry':
    # The old implementation imports tools before inspecting these arguments.
    # Its actual ModuleNotFoundError must not be mistaken for a refusal.
    try:
        owner.inspect_placement(b'', roles={}, nominal={}, sources={})
    except ValueError:
        pass
    else:
        raise AssertionError('invalid ELF did not reach the installed inspector')
elif sys.argv[2] == 'binding-refusals':
    marker = b'\nfn adapter_binding() -> () effects() entry(entry)\nblock entry()\n'
    start = packer.index(marker) + len(marker)
    first_end = packer.index(b'\n', start) + 1
    changes = (
        (packer + packer, adapter),
        (packer[:-1], adapter),
        (packer, adapter + b'changed'),
        (packer[:start] + b'  word0:u64 = const() {"value":18446744073709551616}\n'
         + packer[first_end:], adapter),
        (packer.replace(b'  ret()\nend\n', b'  _ = call() {"function":"untrusted"}\n  ret()\nend\n'), adapter),
    )
    for changed, changed_adapter in changes:
        try:
            owner._read_adapter_binding(changed, changed_adapter, calls=8)
        except ValueError:
            pass
        else:
            raise AssertionError('changed canonical adapter binding was admitted')
else:
    raise AssertionError('unknown private probe')
assert importlib.util.find_spec('tools') is None
assert not any(name == 'tools' or name.startswith('tools.') for name in sys.modules)
assert 'hepta.hia_agent_assembly' not in sys.modules
print('HOST_LAYOUT_ONLY_OK')
'''


class TypedNativeInstalledLayoutTests(unittest.TestCase):
    def probe(self, mode):
        source_paths = {('hepta/' + name): ROOT/'hepta'/name for name in MODULES}
        source_paths.update({'fixture-packer.hepta': ROOT/PACKER,
                             'fixture-adapter.S': ROOT/ADAPTER})
        captured = {name: path.read_bytes() for name, path in source_paths.items()}
        with TemporaryDirectory(prefix='hia-installed-layout-') as directory:
            isolated = Path(directory)
            for name, raw in captured.items():
                target = isolated/name; target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(raw)
            completed = subprocess.run(
                [sys.executable, '-I', '-B', '-S', '-c', PROBE, str(isolated), mode],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                cwd=isolated, env={'PATH': ''}, timeout=20)
            self.assertEqual(completed.returncode, 0, completed.stderr.decode(errors='replace'))
            self.assertEqual(completed.stdout, b'HOST_LAYOUT_ONLY_OK\n')
            self.assertEqual(completed.stderr, b'')
            self.assertEqual(set(p.relative_to(isolated).as_posix()
                                 for p in isolated.rglob('*') if p.is_file()), set(captured))
            for name, original in captured.items():
                self.assertEqual((isolated/name).read_bytes(), original)
        for name, original in captured.items():
            self.assertEqual(sha256(source_paths[name].read_bytes()).digest(), sha256(original).digest())

    def test_installed_layout_entry_needs_no_tools_or_host_HIA_parser(self):
        self.probe('placement-entry')

    def test_installed_binding_retains_canonical_and_source_refusals(self):
        self.probe('binding-refusals')


if __name__ == '__main__':
    unittest.main(verbosity=2)
