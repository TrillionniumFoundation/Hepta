"""Keep explicit whole-package wheel copy fixtures complete as roles grow.

This static regression detects the actual omitted role lists seen in wire and
worker-report fixtures. It is not a replacement for executing installed wheels.
"""
import ast
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]


class InstalledFixtureRoleInventoryTests(unittest.TestCase):
    def test_explicit_whole_package_copy_fixtures_cover_all_current_roles(self):
        module=ast.parse((ROOT/'hepta/hia_agent_contract.py').read_text())
        # Derive roles from the installation identity's actual resource inputs.
        # A name-only *_BUILD_FILES rule omitted OBJECT_VALIDATION_FILES while
        # the installed worker and setup.py both required that resource group.
        groups={target.id for node in module.body if isinstance(node,ast.Assign)
            and isinstance(node.value,ast.Tuple)
            and all(isinstance(item,ast.Constant) and type(item.value) is str
                    for item in node.value.elts)
            for target in node.targets if isinstance(target,ast.Name)}
        manifests=[node for node in module.body if isinstance(node,ast.FunctionDef)
                   and node.name=='installation_manifest']
        self.assertEqual(len(manifests),1)
        needed={node.id for node in ast.walk(manifests[0])
                if isinstance(node,ast.Name)}&groups
        setup=ast.parse((ROOT/'setup.py').read_text())
        packagers=[node for node in setup.body if isinstance(node,ast.FunctionDef)
                   and node.name=='agent_resources']
        self.assertEqual(len(packagers),1)
        packaged={node.value for node in ast.walk(packagers[0])
                  if isinstance(node,ast.Constant) and type(node.value) is str}&groups
        self.assertEqual(needed,packaged,
                         'installation identity and wheel resources must use the same roles')
        self.assertTrue({'DISCOVERY_FILES','NATIVE_SOURCE_FILES','OBJECT_VALIDATION_FILES',
                         'MACHINE_OBJECT_BUILD_FILES','EXECUTION_OBSERVATION_BUILD_FILES'
                         }.issubset(needed))
        observed=[]
        for file in sorted((ROOT/'tests').glob('*.py')):
            tree=ast.parse(file.read_text())
            strings={n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and type(n.value) is str}
            names={n.id for n in ast.walk(tree) if isinstance(n,ast.Name)}|{
                n.attr for n in ast.walk(tree) if isinstance(n,ast.Attribute)}
            copies=any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
                and n.func.attr in ('copytree','copyfile') for n in ast.walk(tree))
            used=needed&(strings|names)
            if copies and 'setup.py' in strings and used:
                observed.append(file.name)
                with self.subTest(fixture=file.name):self.assertEqual(needed-used,set())
        self.assertIn('test_hia_json_wire_native.py',observed)
        self.assertIn('test_hia_worker_report_native.py',observed)
        self.assertGreaterEqual(len(observed),25)


if __name__=='__main__':unittest.main()
