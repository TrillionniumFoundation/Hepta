"""Exercise the actual selected workspace CLI, object API and isolated Agent worker."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import Observe, block, builder, inputs, need, pin, read
from tests import test_hia_core_workspace_pipeline as workspace
from tests import test_hia_complete_pipeline_source as source
from tests import test_hia_complete_pipeline_agent as agent
from tools.run_hia_unittest_gate import complete_result


def main(work):
    compiler, cold, options = inputs(work)
    observed = work / 'selected/hia-workspace-compile'
    sha = pin(observed)
    original = builder.build
    starts, builds, ids = [], [], []
    observer = Observe()
    setup = workspace.CoreWorkspacePipelineNativeTests.setUpClass

    def count(event, args):
        if event == 'subprocess.Popen' and str(observed) in args[1]:
            starts.append(True)

    def selected(*args, **kwargs):
        if args[2] != cold:
            return original(*args, **kwargs)
        with ExitStack() as stack:
            block(observer, stack)
            path = original(*args, **kwargs, **options)
        need(path.read_bytes() == observed.read_bytes() and
             (path.parent / 'build.json').read_bytes() == (observed.parent / 'build.json').read_bytes(),
             'qualified API product changed')
        builds.append(pin(path))
        return path

    def use_selected(cls):
        setup()
        need(cls.executable.read_bytes() == observed.read_bytes(), 'independent native packer differs')
        cls.executable = observed

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            ids.append(test.id())
            super().startTest(test)

    sys.addaudithook(count)
    paths = {'HEPTA_HIA_CORE_MODULE_GRAPH_COLD_REPORT': str(cold),
             'HEPTA_HIA_COMPLETE_PIPELINE_SOURCE_EVIDENCE': str(work / 'source-public'),
             'HEPTA_HIA_COMPLETE_PIPELINE_AGENT_EVIDENCE': str(work / 'worker-public')}
    with ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ, paths))
        stack.enter_context(patch.object(workspace.CoreWorkspacePipelineNativeTests, 'setUpClass', classmethod(use_selected)))
        stack.enter_context(patch.object(builder, 'build', selected))
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in (workspace, source, agent))
        total = suite.countTestCases()
        result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
    need(complete_result(result, total) and len(set(ids)) == total and starts and builds == [sha]*3
         and pin(observed) == sha and len(observer.starts) == 3 * 53, 'missing tests, starts or changed image')
    native = read(work / 'worker-public/native-result.json')
    public = read(work / 'source-public/native-result.json')
    observations = [{k: r[k] for k in ('label', 'returncode', 'native_compiler_exec_count',
                                       'request_sha256', 'stdout_sha256', 'stderr_sha256', 'trace_sha256')}
                    for r in native['worker_observations']]
    print(json.dumps({'schema': 'hepta.hia.native-workspace-consumers.v1', 'status': 'PASS',
                      'tests': sorted(ids), 'test_count': total, 'selected_api_builds': len(builds),
                      'direct_or_traced_starts': len(starts), 'product_sha256': sha,
                      'worker_status': native['status'], 'public_status': public['status'],
                      'worker_observations': observations, 'mcp_transport_qualified': False,
                      'whole_worker_self_hosted': False}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
