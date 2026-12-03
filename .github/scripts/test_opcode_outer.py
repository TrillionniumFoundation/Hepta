"""Actual outer stream/deadline/owned-descendant controls; no target compiler."""
import importlib.util,json,os,signal,sys,tempfile,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
import opcode_experiment as o
class OuterControls(unittest.TestCase):
    def test_complete_stdout_stderr_and_terminal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);row=o.run([sys.executable,"-I","-B","-c","import sys;print('out');sys.stderr.write('err')"],root,"done",time.monotonic()+5)
            self.assertEqual(row["returncode"],0);self.assertTrue(row["group_absent"] and row["leader_reaped"])
            self.assertEqual((root/"done.stdout").read_bytes(),b"out\n");self.assertEqual((root/"done.stderr").read_bytes(),b"err")
    def test_nonzero_preserves_actual_raw_streams(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaises(RuntimeError):o.run([sys.executable,"-I","-B","-c","import sys;print('before',flush=True);sys.stderr.write('failure');sys.exit(17)"],root,"bad",time.monotonic()+5)
            row=json.loads((root/"bad.outer.json").read_bytes())
            self.assertEqual(row["returncode"],17);self.assertTrue(row["leader_reaped"] and row["group_absent"])
            self.assertEqual((root/"bad.stdout").read_bytes(),b"before\n");self.assertEqual((root/"bad.stderr").read_bytes(),b"failure")
    def test_timeout_preserves_stream_prefix_and_reaps_owned_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaises(RuntimeError):o.run([sys.executable,"-I","-B","-c","import sys,time;print('prefix',flush=True);sys.stderr.write('errprefix');sys.stderr.flush();time.sleep(10)"],root,"timeout",time.monotonic()+.25)
            row=json.loads((root/"timeout.outer.json").read_bytes())
            self.assertTrue(row["timed_out"] and row["leader_reaped"] and row["group_absent"])
            self.assertLessEqual(row["cleanup_seconds"],3)
            self.assertEqual((root/"timeout.stdout").read_bytes(),b"prefix\n");self.assertEqual((root/"timeout.stderr").read_bytes(),b"errprefix")
    def test_child_signal_cleanup_reaps_separate_owned_descendant(self):
        code="""import os,signal,subprocess,sys,time
child=subprocess.Popen([sys.executable,'-I','-B','-c','import time;time.sleep(10)'],start_new_session=True)
def stop(signum,frame):
    os.kill(child.pid,signal.SIGKILL)
    child.wait(timeout=1)
    print('descendant-reaped',flush=True)
    raise SystemExit(0)
signal.signal(signal.SIGTERM,stop)
print(child.pid,flush=True)
time.sleep(10)
"""
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaises(RuntimeError):o.run([sys.executable,"-I","-B","-c",code],root,"nested",time.monotonic()+.3)
            row=json.loads((root/"nested.outer.json").read_bytes());lines=(root/"nested.stdout").read_text().splitlines()
            self.assertEqual(lines[1:],[ "descendant-reaped" ])
            self.assertTrue(row["timed_out"] and row["leader_reaped"] and row["group_absent"])
            with self.assertRaises(ProcessLookupError):os.kill(int(lines[0]),0)
