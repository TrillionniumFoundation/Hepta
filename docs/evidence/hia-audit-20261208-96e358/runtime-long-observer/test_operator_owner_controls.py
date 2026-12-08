"""Four non-HIA controls for exact nested operator functions, in private processes.

No source checkout, native/Rust product, SSH endpoint, installation, or protocol
campaign is used. The original 30/300-second failure limits are not shortened.
Only each test command's own short deadline is deliberately driven to expiry.
"""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import os
import re
import signal
import stat
import subprocess
import sys
import textwrap
import time
import traceback

RUNNER = (46711, "49dfdf5e54ed900d760334fa72572fdf1f80ebbaa258ac817fdaecf229489ea5")
READER = (13579, "d410d558b18d4bba8fe1791fc5711be10e823579f22841b82013ce1483414cf2")
OWNER = (7896, "62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f")
CASES = ("normal_zero", "term_cooperative_descendant", "term_ignored_setsid_descendant", "fifo_log_preserves_execution_error")
FUNCTIONS = ("mark_failure", "error_record", "save", "write_new", "run", "completed_output")
SELF_EXPECTED = None


def require(value, message):
    if not value:
        raise AssertionError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def identity(value):
    return tuple(getattr(value, name) for name in ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns"))


def fixed(path, expected):
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size == expected[0], "not the fixed regular input")
        raw = stream.read(expected[0] + 1)
        after = os.fstat(stream.fileno())
    require(identity(before) == identity(after) == identity(path.lstat()), "fixed input physical identity changed")
    require((len(raw), hashlib.sha256(raw).hexdigest()) == expected, "fixed input bytes changed")
    return raw, {**pin(raw), "physical": identity(before)}


def source_inputs(root):
    values, captures = {}, {}
    for name, expected in (("final_native_operator.py", RUNNER), ("native_operator_inputs.py", READER),
                           ("runtime_workflow_owner_v2.py", OWNER), (Path(__file__).name, SELF_EXPECTED)):
        values[name], captures[name] = fixed(root / name, expected)
    return values, captures


def modules(values):
    reader = {"__name__": "control_fixed_reader", "__file__": "native_operator_inputs.py"}
    owner = {"__name__": "control_fixed_owner", "__file__": "runtime_workflow_owner_v2.py"}
    exec(compile(values["native_operator_inputs.py"], "native_operator_inputs.py", "exec", dont_inherit=True), reader)
    exec(compile(values["runtime_workflow_owner_v2.py"], "runtime_workflow_owner_v2.py", "exec", dont_inherit=True), owner)
    return reader, owner


def factory(values, reader, owner_namespace):
    source = values["final_native_operator.py"].decode()
    tree = ast.parse(source)
    main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
    definitions = {node.name: node for node in main.body if isinstance(node, ast.FunctionDef)}
    segments = {name: ast.get_source_segment(source, definitions[name]) for name in FUNCTIONS}
    constants = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ("FAILED_EVIDENCE_SECONDS", "OUTER_TERM_GRACE_SECONDS"):
                constants[node.targets[0].id] = ast.literal_eval(node.value)
    require(constants == {"FAILED_EVIDENCE_SECONDS": 300, "OUTER_TERM_GRACE_SECONDS": 30}, "original new observer constants changed")
    setup = '''def make_case(case_root):
    need = reader["require"]
    read = reader["read_regular"]
    r = reader
    check = reader["check_time"]
    runtime = case_root
    out = case_root / "out"
    out.mkdir(mode=0o700)
    (out / "logs").mkdir(mode=0o700)
    began = time.monotonic()
    deadline = began + 120
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
    owner_ns = owner_namespace
    owner = owner_ns["WorkflowProcessOwner"]()
    sequence = 0
    result_sequence = 0
    failed_at = None
    report = {"schema": "hepta.audit.native-operator-owner-unit-command.v1", "commands": []}
'''
    setup += "\n\n".join(textwrap.indent(textwrap.dedent(segments[name]), "    ") for name in FUNCTIONS)
    setup += '''
    def state():
        return {"report": report, "failed_at": failed_at, "failure_deadline": None if failed_at is None else failed_at + FAILED_EVIDENCE_SECONDS}
    return run, owner, state, mark_failure, completed_output
'''
    generated = {node.name: node for node in ast.parse(setup).body[0].body if isinstance(node, ast.FunctionDef)}
    require(all(ast.dump(generated[name], include_attributes=False) == ast.dump(definitions[name], include_attributes=False)
                for name in FUNCTIONS), 'controlled nested function AST differs from the frozen operator')
    namespace = {**globals(), **constants, "reader": reader, "owner_namespace": owner_namespace}
    exec(compile(setup, "exact_nested_operator_control_factory.py", "exec", dont_inherit=True), namespace)
    return namespace["make_case"], {name: pin(textwrap.dedent(raw).encode()) for name, raw in segments.items()}


DESCENDANTS = r'''
import json, os, signal, subprocess, sys, time
from pathlib import Path
mode, ready = sys.argv[1], Path(sys.argv[2])
def identity(pid):
    raw = Path('/proc/%d/stat' % pid).read_text()
    fields = raw[raw.rfind(')') + 2:].split()
    return {'pid': pid, 'start_ticks': int(fields[19])}
child_code = "import signal,time,sys; from pathlib import Path; signal.signal(signal.SIGTERM, signal.SIG_IGN if sys.argv[1]=='ignore' else lambda *_:sys.exit(0)); Path(sys.argv[2]).write_text('ready'); time.sleep(120)"
child_ready = ready.with_suffix('.child-ready')
child = subprocess.Popen([sys.executable, '-I', '-B', '-c', child_code, mode, str(child_ready)], start_new_session=True)
if mode == 'ignore':
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
else:
    def stop(*_):
        child.terminate()
        child.wait(timeout=2)
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, stop)
until = time.monotonic() + 2
while not child_ready.exists():
    if time.monotonic() >= until:
        raise RuntimeError('descendant not ready')
    time.sleep(0.005)
ready.write_text(json.dumps({'leader': identity(os.getpid()), 'descendant': identity(child.pid)}))
time.sleep(120)
'''


def original_pid_not_alive(item):
    path = Path('/proc/%d/stat' % item['pid'])
    try:
        raw = path.read_text()
    except FileNotFoundError:
        return True
    fields = raw[raw.rfind(')') + 2:].split()
    return int(fields[19]) != item['start_ticks']


def case_main(root, case, destination):
    require(sys.version_info[:3] == (3, 12, 14) and sys.flags.isolated and sys.dont_write_bytecode, "real original Python 3.12.14 -I -B required")
    values, before = source_inputs(root)
    reader, owner_namespace = modules(values)
    build, function_pins = factory(values, reader, owner_namespace)
    run, owner, state, mark_failure, completed_output = build(destination)
    result = {"schema": "hepta.audit.native-operator-owner-control.v1", "case": case, "passed": False,
              "python": sys.version, "source_before": before, "exact_nested_function_pins": function_pins,
              "original_failure_limits": {"TERM_grace_seconds": 30, "evidence_seconds": 300},
              "HIA_Rust_SSH_or_product_execution": False}
    began = time.monotonic()
    caught = None
    try:
        if case == 'normal_zero':
            out, err, row = run(case, [sys.executable, '-I', '-B', '-c', "print('normal zero')"], end=time.monotonic() + 10, graceful=True)
            require(row['status'] == 'PASSED' and row['exit_code'] == 0 and state()['failed_at'] is None, 'normal child did not pass')
            require(completed_output(out, row, 'stdout', time.monotonic() + 2) == b'normal zero\n', 'normal complete log differs')
        else:
            ready = destination / 'ready.json'
            if case in ('term_cooperative_descendant', 'term_ignored_setsid_descendant'):
                mode = 'cooperate' if case == 'term_cooperative_descendant' else 'ignore'
                command = [sys.executable, '-I', '-B', '-c', DESCENDANTS, mode, ready]
                end, graceful = time.monotonic() + 3, True
            else:
                fifo = destination / 'out/logs/000-fifo_log_preserves_execution_error.stdout'
                command = [sys.executable, '-I', '-B', '-c', "import os,sys;os.unlink(sys.argv[1]);os.mkfifo(sys.argv[1]);raise SystemExit(7)", fifo]
                end, graceful = time.monotonic() + 10, False
            try:
                run(case, command, end=end, graceful=graceful)
            except BaseException as error:
                caught = error
                result['expected_exception'] = {'type': type(error).__name__, 'message': str(error)}
            require(caught is not None and len(state()['report']['commands']) == 1, 'negative command unexpectedly passed or lost its record')
            row = state()['report']['commands'][0]
            require(row['status'] == 'FAILED' and state()['failed_at'] is not None, 'negative command upgraded to success')
            first_failure = state()['failed_at']
            first_end = state()['failure_deadline']
            require(mark_failure() == first_end and state()['failed_at'] == first_failure and first_end - first_failure == 300, 'evidence budget restarted or changed')
            if case == 'fifo_log_preserves_execution_error':
                require(type(caught) is AssertionError and 'exit 7' in str(caught), 'FIFO observation replaced the original execution error')
                require(row['exit_code'] == 7 and len(row.get('log_observation_errors', [])) == 1, 'FIFO refusal was not retained independently')
                require(row['log_observation_errors'][0]['stream'] == 'stdout' and row['log_observation_errors'][0]['type'] == 'ValueError', 'FIFO did not reach the regular-file refusal')
                require(stat.S_ISFIFO(fifo.lstat().st_mode) and time.monotonic() - began < 10, 'FIFO observer blocked beyond the case bound')
            else:
                require(isinstance(caught, subprocess.TimeoutExpired) and row['timed_out'] is True, 'original short command deadline was not enforced')
                require(row['failure_only_grace']['seconds'] == 30 and row['failure_only_grace']['target'] == 'held_pidfd', 'exact grace changed')
                identities = json.loads(ready.read_bytes())
                require(all(original_pid_not_alive(item) for item in identities.values()), 'an original controlled PID remains alive')
                result['controlled_identities'] = identities
                if case == 'term_cooperative_descendant':
                    require(row['exit_code'] == 0 and not row['process_ownership']['live_children_killed'], 'cooperative descendant required a forced kill')
                else:
                    require(row['exit_code'] == -signal.SIGKILL and len(row['process_ownership']['live_children_killed']) == 2, 'ignoring leader/setsid descendant did not reach exact owned cleanup')
                    require(row['failure_only_grace']['error']['type'] == 'TimeoutExpired', 'ignoring TERM did not consume the unchanged grace')
        row = state()['report']['commands'][0]
        require(row['process_ownership']['complete'] and row['process_ownership']['observed_echild'], 'command tree did not close with ECHILD')
        result['observed_command'] = row
        result['passed'] = True
    except BaseException as error:
        result['error'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
    finally:
        result['final_owner'] = owner.finish()
        result['elapsed_seconds'] = time.monotonic() - began
        try:
            _, after = source_inputs(root)
            require(after == before, 'exact operator/reader/owner bytes or physical identities changed')
            result['source_after'] = after
        except BaseException as error:
            result['source_error'] = {'type': type(error).__name__, 'message': str(error)}
            result['passed'] = False
        last = result['final_owner']
        result['passed'] = bool(result['passed'] and last['complete'] and last['observed_echild'] and not last['live_children_killed'] and not last['errors'] and not owner.signals)
        with (destination / 'CASE.json').open('x') as stream:
            stream.write(json.dumps(result, indent=2, sort_keys=True) + '\n')
        print(json.dumps({'case': case, 'passed': result['passed'], 'elapsed_seconds': result['elapsed_seconds'], 'error': result.get('error')}), flush=True)
    return 0 if result['passed'] else 1


def main():
    global SELF_EXPECTED
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--case', choices=CASES)
    parser.add_argument('--harness-bytes', type=int, required=True)
    parser.add_argument('--harness-sha256', required=True)
    args = parser.parse_args()
    require(0 < args.harness_bytes <= 65536 and re.fullmatch('[0-9a-f]{64}', args.harness_sha256), 'complete external harness pin required')
    SELF_EXPECTED = (args.harness_bytes, args.harness_sha256)
    root = Path(__file__).absolute().parent
    if args.case:
        return case_main(root, args.case, args.output)
    require(sys.version_info[:3] == (3, 12, 14) and sys.flags.isolated and sys.dont_write_bytecode, 'actual Python 3.12.14 -I -B required')
    require(not args.output.exists(), 'control output must be new')
    args.output.mkdir(mode=0o700)
    values, before = source_inputs(root)
    reader, owner_namespace = modules(values)
    owner = owner_namespace['WorkflowProcessOwner']()
    started = time.monotonic()
    deadline = started + 120
    report = {'schema': 'hepta.audit.native-operator-owner-controls.v1', 'status': 'RUNNING', 'cases': [],
              'python': sys.version, 'source_before': before, 'owner_control_budget_seconds': 120,
              'product_execution': False, 'final_native_baseline_qualified': False}
    try:
        for case in CASES:
            destination = args.output / case
            destination.mkdir(mode=0o700)
            row = {'case': case}
            try:
                with (destination / 'stdout.log').open('xb') as stdout, (destination / 'stderr.log').open('xb') as stderr:
                    owner_namespace['run_owned_workflow_step'](owner,
                        [sys.executable, '-I', '-B', __file__, '--output', str(destination), '--case', case,
                         '--harness-bytes', str(SELF_EXPECTED[0]), '--harness-sha256', SELF_EXPECTED[1]],
                        cwd=root, env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'},
                        stdout=stdout, stderr=stderr, deadline=deadline, row=row)
                _, raw = reader['read_regular'](destination / 'CASE.json', deadline=deadline, collect=True)
                case_result = json.loads(raw)
                require(case_result['passed'] is True, 'case did not pass its new observer assertions')
                row['case_result'] = pin(raw)
                row['passed'] = True
            except BaseException as error:
                row['passed'] = False
                row['error'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
            report['cases'].append(row)
            if owner.hold or time.monotonic() >= deadline:
                break
    finally:
        report['final_owner'] = owner.finish()
        _, after = source_inputs(root)
        report['source_after'] = after
        report['source_unchanged'] = after == before
        report['elapsed_seconds'] = time.monotonic() - started
        last = report['final_owner']
        passed = bool(len(report['cases']) == len(CASES) and all(row['passed'] for row in report['cases'])
                      and after == before and report['elapsed_seconds'] <= 120 and last['complete']
                      and last['observed_echild'] and not last['live_children_killed'] and not last['errors'] and not owner.signals)
        report['passed'] = passed
        report['status'] = 'FOUR_OWNER_CONTROLS_PASS' if passed else 'HOLD'
        raw = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()
        with (args.output / 'RESULT.json').open('xb') as stream:
            stream.write(raw)
        print(json.dumps({'status': report['status'], 'passed': passed, 'executed_cases': len(report['cases']),
                          'elapsed_seconds': report['elapsed_seconds'], 'result': pin(raw)}), flush=True)
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
