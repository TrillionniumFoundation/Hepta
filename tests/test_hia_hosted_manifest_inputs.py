"""The real reference-wheel input capture covers its explicit packaged sources."""
from hashlib import sha256
import ast
from pathlib import Path
import unittest

from tools.build_hia_default_release import _inputs
from tools.hia_selfhost_contract import CONTRACT_PATH, file_digests


def _setup_resources(root):
    """Evaluate the actual data-list helpers without running setup or a build."""
    tree = ast.parse((root / 'setup.py').read_bytes())
    space = {'ROOT': root, 'Path': Path, 'ast': ast}
    helpers = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
    exec(compile(ast.Module(body=helpers, type_ignores=[]),
                 str(root / 'setup.py'), 'exec'), space)
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id.endswith('_RESOURCES')):
            space[node.targets[0].id] = ast.literal_eval(node.value)
    owner, = [node for node in tree.body
              if isinstance(node, ast.ClassDef) and node.name == 'AgentResourceBuild']
    run, = [node for node in owner.body
            if isinstance(node, ast.FunctionDef) and node.name == 'run']
    for node in run.body:
        if isinstance(node, ast.Assign) and all(isinstance(target, ast.Name) for target in node.targets):
            value = eval(compile(ast.Expression(node.value), str(root / 'setup.py'), 'eval'), space)
            for target in node.targets:
                space[target.id] = value
    loop, = [node for node in run.body if isinstance(node, ast.For)
             and isinstance(node.target, ast.Name) and node.target.id == 'name']
    resources = tuple(eval(compile(ast.Expression(loop.iter), str(root / 'setup.py'), 'eval'), space))
    call, = [node.value for node in tree.body if isinstance(node, ast.Expr)
             and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
             and node.value.func.id == 'setup']
    data, = [keyword.value for keyword in call.keywords if keyword.arg == 'package_data']
    package_data = ast.literal_eval(data)
    resources += tuple(package.replace('.', '/') + '/' + name
                       for package, names in package_data.items() for name in names)
    if any(type(name) is not str or not name or Path(name).is_absolute()
           or '..' in Path(name).parts or any(char in name for char in '*?[') for name in resources):
        raise ValueError('package resources must retain explicit local source paths')
    return resources


class HostedManifestInputTests(unittest.TestCase):
    def test_complete_current_package_inputs_are_captured_from_declared_sources(self):
        root = Path(__file__).resolve().parents[1]
        # This exercises source capture only; it does not synthesize or admit a
        # cold qualification. The real wheel gate still requires that report.
        sources = file_digests()
        sources[CONTRACT_PATH] = sha256((root / CONTRACT_PATH).read_bytes()).hexdigest()
        captured = _inputs(sources)
        members = {'setup.py', 'pyproject.toml', 'MANIFEST.in'}
        members.update(line.removeprefix('include ')
                       for line in (root / 'MANIFEST.in').read_text().splitlines()
                       if line.startswith('include '))
        members.update(_setup_resources(root))
        self.assertFalse(members - captured.keys(), sorted(members - captured.keys()))
        self.assertFalse(members - sources.keys(), sorted(members - sources.keys()))
        for name, raw in captured.items():
            self.assertEqual(sha256(raw).hexdigest(), sources[name], name)
            self.assertEqual((root / name).read_bytes(), raw, name)


class HostedInstalledWheelCustodyTests(unittest.TestCase):
    def _fixture(self, directory):
        import zipfile
        root = Path(directory)
        installed = root / 'installed'
        members = {'hepta/owner.py': b'owner-source\n',
                   'hia_core-0.3.0.data/scripts/HIA_SELFHOST_CORE_SUPPORT.json': b'{"source":"exact"}\n',
                   'hia_core-0.3.0.dist-info/RECORD': b''}
        wheel = root / 'fixture.whl'
        from tests.hia_distribution_fixture import installed_wheel_path
        with zipfile.ZipFile(wheel, 'x') as archive:
            for name, raw in members.items():
                archive.writestr(name, raw)
                target = installed_wheel_path(installed, name)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
        return installed, wheel, [{'name': name} for name in members]

    def _terminal(self, installed, wheel, rows):
        # Execute the actual final full-inventory readback from the installed
        # fixture, without running its unrelated Worker construction again.
        import zipfile
        from tests.hia_distribution_fixture import installed_wheel_path
        path = Path(__file__).resolve().parents[1] / 'tests/hia_artifact_delivery_installed.py'
        raw = path.read_bytes()
        tree = ast.parse(raw)
        run, = [node for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name == '_run']
        reads = [node for node in run.body if isinstance(node, ast.With)
                 and len(node.items) == 1 and isinstance(node.items[0].context_expr, ast.Call)
                 and isinstance(node.items[0].context_expr.func, ast.Attribute)
                 and isinstance(node.items[0].context_expr.func.value, ast.Name)
                 and node.items[0].context_expr.func.value.id == 'zipfile'
                 and node.items[0].context_expr.func.attr == 'ZipFile']
        self.assertEqual(len(reads), 2)
        scope = {'zipfile': zipfile, 'installed': installed, 'wheel': wheel,
                 'wheel_records': rows, 'installed_wheel_path': installed_wheel_path}
        exec(compile(ast.Module(body=[reads[-1]], type_ignores=[]), str(path), 'exec'), scope)
        self.assertEqual(path.read_bytes(), raw)

    def test_final_inventory_reads_actual_pip_target_layout(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            self._terminal(*self._fixture(directory))

    def test_final_inventory_rejects_changed_installed_script_despite_archive_path_copy(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            installed, wheel, rows = self._fixture(directory)
            name = rows[1]['name']
            actual = installed / 'bin/HIA_SELFHOST_CORE_SUPPORT.json'
            alias = installed / name
            alias.parent.mkdir(parents=True)
            alias.write_bytes(actual.read_bytes())
            actual.write_bytes(actual.read_bytes() + b' ')
            with self.assertRaises(AssertionError):
                self._terminal(installed, wheel, rows)

    def test_final_inventory_rejects_missing_installed_script_despite_archive_path_copy(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            installed, wheel, rows = self._fixture(directory)
            name = rows[1]['name']
            actual = installed / 'bin/HIA_SELFHOST_CORE_SUPPORT.json'
            alias = installed / name
            alias.parent.mkdir(parents=True)
            alias.write_bytes(actual.read_bytes())
            actual.unlink()
            with self.assertRaises(FileNotFoundError):
                self._terminal(installed, wheel, rows)


if __name__ == '__main__':
    unittest.main()
