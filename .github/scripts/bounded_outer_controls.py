"""Real subprocess controls for the isolated experiment observer, not native qualification."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'zero_table_experiment.py'
spec = importlib.util.spec_from_file_location('bounded_outer_control_component', SOURCE)
outer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(outer)
EVIDENCE = Path(os.environ.get('BOUNDED_OUTER_CONTROL_OUTPUT', str(ROOT / 'controls-frozen'))).absolute()
EVIDENCE.mkdir(exist_ok=True)
ROWS = []


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def load_code():
    return ('import importlib.util,sys,json,os,signal,time\nfrom pathlib import Path\n'
            'spec=importlib.util.spec_from_file_location("actual",'+repr(str(SOURCE))+')\n'
            'm=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)\n')


def wait_ready(path, process, seconds=3):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if path.exists():
            return path.read_text()
        if process.poll() is not None:
            raise AssertionError('control process exited before readiness')
        time.sleep(.005)
    raise AssertionError('control readiness deadline')


class BoundedOuterControls(unittest.TestCase):
    def directory(self, name):
        return Path(tempfile.mkdtemp(prefix=name+'-', dir=EVIDENCE))

    def check_cleanup(self, row):
        self.assertTrue(row['leader_reaped'])
        self.assertTrue(row['group_absent'])
        cleanup = row['observer_cleanup']
        self.assertTrue(cleanup['complete'], cleanup)
        self.assertEqual(cleanup['budget_nanoseconds'], '3000000000')
        self.assertLessEqual(int(cleanup['elapsed_nanoseconds']), 3000000000)
        self.assertEqual(int(cleanup['deadline_monotonic_ns']) - int(cleanup['started_monotonic_ns']), 3000000000)
        self.assertTrue(outer.absent(row['pid']))

    def test_success_full_raw_streams_and_reaped_identity(self):
        root = self.directory('success')
        code = 'import os;os.write(1,b"o"*1048576);os.write(2,b"e"*8192)'
        row = outer.run([sys.executable, '-I', '-B', '-c', code], root, 'work', time.monotonic()+5)
        self.assertEqual(row['returncode'], 0)
        self.assertEqual((root/'work.stdout').read_bytes(), b'o'*1048576)
        self.assertEqual((root/'work.stderr').read_bytes(), b'e'*8192)
        self.check_cleanup(row)
        ROWS.append({'test': self.id(), 'row': row})

    def test_nonzero_retains_actual_stdout_stderr_and_status(self):
        root = self.directory('failure')
        with self.assertRaises(RuntimeError):
            outer.run([sys.executable, '-I', '-B', '-c',
                       'import os;os.write(1,b"before-out");os.write(2,b"before-err");raise SystemExit(7)'],
                      root, 'work', time.monotonic()+5)
        row = json.loads((root/'work.outer.json').read_text())
        self.assertEqual(row['returncode'], 7)
        self.assertEqual((root/'work.stdout').read_bytes(), b'before-out')
        self.assertEqual((root/'work.stderr').read_bytes(), b'before-err')
        self.check_cleanup(row)
        ROWS.append({'test': self.id(), 'row': row})

    def cancellation(self, signum):
        root = self.directory('cancel-'+signal.Signals(signum).name)
        ready = root/'ready'
        entry = root/'entry.py'
        entry.write_text('import os,signal,time\nfrom pathlib import Path\n'
                         'signal.signal(signal.SIGTERM,signal.SIG_IGN)\n'
                         'os.write(1,b"ready-out");os.write(2,b"ready-err")\n'
                         'Path('+repr(str(ready))+').write_text(str(os.getpid()))\n'
                         'while True:time.sleep(1)\n')
        wrapper = root/'wrapper.py'
        wrapper.write_text(load_code()+
            'saved={s:signal.getsignal(s) for s in (signal.SIGTERM,signal.SIGHUP,signal.SIGINT,signal.SIGALRM)}\n'
            'caught=None\n'
            'try:m.run([sys.executable,"-I","-B",'+repr(str(entry))+'],Path('+repr(str(root))+'),"work",time.monotonic()+10)\n'
            'except BaseException as e:caught={"type":type(e).__name__,"message":str(e)}\n'
            'Path('+repr(str(root/'wrapper-terminal.json'))+').write_text(json.dumps({"caught":caught,"handlers_restored":all(signal.getsignal(s)==v for s,v in saved.items()),"timer":signal.getitimer(signal.ITIMER_REAL)}))\n'
            'raise SystemExit(0 if caught is not None else 9)\n')
        with (root/'wrapper.stdout').open('xb') as stdout, (root/'wrapper.stderr').open('xb') as stderr:
            process = subprocess.Popen([sys.executable, '-I', '-B', str(wrapper)], stdout=stdout, stderr=stderr)
            try:
                actual_pid = int(wait_ready(ready, process))
                sent = time.monotonic()
                os.kill(process.pid, signum)
                self.assertEqual(process.wait(timeout=4), 0)
                elapsed = time.monotonic()-sent
            finally:
                if process.poll() is None:
                    process.kill(); process.wait(timeout=1)
        row = json.loads((root/'work.outer.json').read_text())
        self.assertEqual(row['pid'], actual_pid)
        self.assertEqual(row['returncode'], -signal.SIGKILL)
        self.assertIn(signal.Signals(signum).name, row['observer_cancellation_signals'])
        self.assertEqual((root/'work.stdout').read_bytes(), b'ready-out')
        self.assertEqual((root/'work.stderr').read_bytes(), b'ready-err')
        self.check_cleanup(row)
        self.assertLess(elapsed, 3.5)
        self.assertTrue(json.loads((root/'wrapper-terminal.json').read_text())['handlers_restored'])
        ROWS.append({'test': self.id(), 'row': row, 'signal_to_terminal_seconds': elapsed})

    def test_real_sigalrm_cancellation_after_entry_ready(self):
        self.cancellation(signal.SIGALRM)

    def test_real_sigterm_cancellation_after_entry_ready(self):
        self.cancellation(signal.SIGTERM)

    def test_real_sighup_cancellation_after_entry_ready(self):
        self.cancellation(signal.SIGHUP)

    def test_real_sigint_cancellation_after_entry_ready(self):
        self.cancellation(signal.SIGINT)

    def test_absolute_phase_alarm_retains_raw_and_kills_ignoring_entry(self):
        root = self.directory('deadline')
        row = {'observer_cancellation_signals': [], 'status': 'HOLD'}
        code = 'import signal,os,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);os.write(1,b"started");time.sleep(20)'
        deadline = time.monotonic()+.25
        with self.assertRaises(RuntimeError):
            with outer.phase_boundary(row, deadline):
                outer.run([sys.executable, '-I', '-B', '-c', code], root, 'work', deadline)
        actual = json.loads((root/'work.outer.json').read_text())
        self.assertTrue(actual['timed_out'])
        self.assertEqual((root/'work.stdout').read_bytes(), b'started')
        self.check_cleanup(actual)
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0, 0))
        ROWS.append({'test': self.id(), 'row': actual})

    def test_sigchld_ignore_refuses_before_any_child(self):
        root = self.directory('bad-sigchld')
        old = signal.signal(signal.SIGCHLD, signal.SIG_IGN)
        try:
            with self.assertRaises(RuntimeError):
                outer.run([sys.executable, '-I', '-B', '-c', 'raise AssertionError("must not run")'],
                          root, 'work', time.monotonic()+5)
        finally:
            signal.signal(signal.SIGCHLD, old)
        row = json.loads((root/'work.outer.json').read_text())
        self.assertIsNone(row['pid']); self.assertIsNone(row['observer_cleanup'])
        self.assertFalse((root/'work.stdout').exists())
        ROWS.append({'test': self.id(), 'row': row})

    def test_nonmain_thread_refuses_before_any_child(self):
        root = self.directory('bad-thread')
        errors = []
        def invoke():
            try:
                outer.run([sys.executable, '-I', '-B', '-c', 'raise AssertionError("must not run")'],
                          root, 'work', time.monotonic()+5)
            except BaseException as exc:
                errors.append(type(exc).__name__)
        thread = threading.Thread(target=invoke)
        thread.start(); thread.join(2)
        self.assertFalse(thread.is_alive()); self.assertEqual(errors, ['RuntimeError'])
        row = json.loads((root/'work.outer.json').read_text())
        self.assertIsNone(row['pid']); self.assertIsNone(row['observer_cleanup'])
        ROWS.append({'test': self.id(), 'row': row})

    def test_actual_main_keeps_multimegabyte_report_off_stdout(self):
        root = self.directory('large-report')
        observer = root/'observer'; script = observer/'.github/scripts'; script.mkdir(parents=True)
        component = script/'zero_table_experiment.py'; component.write_bytes(SOURCE.read_bytes())
        (script/'run_opcode_source.py').write_bytes((ROOT/'run_opcode_source.py').read_bytes())
        child = script/'run_zero_table_native.py'
        child.write_text('import argparse,json\nfrom pathlib import Path\n'
                         'p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a,_=p.parse_known_args()\n'
                         'a.output.mkdir();(a.output/"report.json").write_text(json.dumps({"passed":True,"padding":"x"*3500000}))\n')
        (script/'opcode_process_owner.py').write_text('# synthetic child accepts an identity argument; never native\n')
        manifest = {'.github/scripts/'+p.name: pin(p.read_bytes()) for p in script.iterdir()}
        manifest_raw = (json.dumps(manifest, sort_keys=True)+'\n').encode()
        (observer/'observer-pins.json').write_bytes(manifest_raw)
        work = root/'work'; work.mkdir()
        command = [sys.executable, '-I', '-B', str(component), '--mode', 'compare',
                   '--root', str(work), '--source', str(root/'source'), '--data', str(root/'data'),
                   '--observer', str(observer), '--self-sha256', pin(component.read_bytes())['sha256'],
                   '--pins-sha256', pin(manifest_raw)['sha256']]
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=8)
        (root/'actual.stdout').write_bytes(result.stdout); (root/'actual.stderr').write_bytes(result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertLessEqual(len(result.stdout), 4096)
        self.assertNotIn(b'BASE64', result.stdout)
        retained = (work/'compare/report.json').read_bytes()
        self.assertGreater(len(retained), 3500000)
        terminal = json.loads((work/'compare-terminal.json').read_text())
        self.assertEqual(terminal['report'], pin(retained)); self.assertTrue(terminal['passed'])
        self.assertEqual(terminal['status'], 'OUTER_PHASE_COMPLETE')
        self.assertFalse((work/'compare-HOLD.json').exists())
        self.check_cleanup(terminal['child_rows'][0])
        ROWS.append({'test': self.id(), 'terminal': terminal, 'stdout': pin(result.stdout), 'retained_report': pin(retained)})

    def test_cleanup_second_visit_does_not_restart_three_seconds(self):
        row = {'observer_termination_requests': [], 'observer_cancellation_signals': [], 'observer_cleanup': None}
        child = subprocess.Popen([sys.executable, '-I', '-B', '-c', 'import time;time.sleep(20)'], start_new_session=True)
        outer.cleanup_observed_child(child, row)
        first = json.dumps(row['observer_cleanup'], sort_keys=True)
        outer.cleanup_observed_child(child, row)
        self.assertEqual(json.dumps(row['observer_cleanup'], sort_keys=True), first)
        self.assertTrue(row['observer_cleanup']['complete'])
        self.assertTrue(outer.absent(child.pid))
        ROWS.append({'test': self.id(), 'row': row})

    def test_hard_supervisor_bounds_a_blocked_summary_pipe(self):
        root = self.directory('blocked-pipe')
        wrapper = root/'blocked.py'
        marker = root/'alarm-held.json'
        wrapper.write_text(load_code()+
            'import fcntl\nflags=fcntl.fcntl(1,fcntl.F_GETFL);fcntl.fcntl(1,fcntl.F_SETFL,flags|os.O_NONBLOCK)\n'
            'try:\n while True:os.write(1,b"z"*4096)\n'
            'except BlockingIOError:pass\n'
            'fcntl.fcntl(1,fcntl.F_SETFL,flags)\n'
            'row={"observer_cancellation_signals":[],"status":"HOLD"}\n'
            'try:\n with m.phase_boundary(row,time.monotonic()+.2):\n  m.emit_terminal_summary("compare",{"bytes":3500000,"sha256":"0"*64},0,{"pid":1,"returncode":0,"group_absent":True,"leader_reaped":True,"cleanup_seconds":0})\n'
            'except BaseException as e:\n Path('+repr(str(marker))+').write_text(json.dumps({"held":True,"type":type(e).__name__,"row":row}))\n print("HOLD",flush=True)\n')
        started = time.monotonic()
        process = subprocess.Popen(['timeout','--signal=TERM','--kill-after=3s','.5s',sys.executable,'-I','-B',str(wrapper)],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            status = process.wait(timeout=4)
            elapsed = time.monotonic()-started
            stdout, stderr = process.communicate(timeout=1)
        finally:
            if process.poll() is None:
                process.kill(); process.wait(timeout=1)
        self.assertEqual(status, 124)
        self.assertLess(elapsed, 3.5)
        self.assertTrue(json.loads(marker.read_text())['held'])
        (root/'actual.stdout').write_bytes(stdout); (root/'actual.stderr').write_bytes(stderr)
        ROWS.append({'test':self.id(),'status':status,'elapsed_seconds':elapsed,'stdout':pin(stdout),'stderr':pin(stderr)})


if __name__ == '__main__':
    before = pin(SOURCE.read_bytes())
    own_before = pin(Path(__file__).read_bytes())
    helper_before = pin((ROOT / 'run_opcode_source.py').read_bytes())
    started = time.monotonic()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BoundedOuterControls)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {'schema':'hepta.full170-bounded-outer-controls.v1','passed':result.wasSuccessful(),
              'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
              'skipped':len(result.skipped),'seconds':time.monotonic()-started,
              'source_before':before,'source_after':pin(SOURCE.read_bytes()),'rows':ROWS,
              'controls_before':own_before,'controls_after':pin(Path(__file__).read_bytes()),
              'helper_before':helper_before,'helper_after':pin((ROOT / 'run_opcode_source.py').read_bytes()),
              'actual_native_executed':False,'full170_qualified':False}
    assert report['source_before'] == report['source_after']
    assert report['controls_before'] == report['controls_after']
    assert report['helper_before'] == report['helper_after']
    (EVIDENCE/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    raise SystemExit(0 if report['passed'] else 1)
