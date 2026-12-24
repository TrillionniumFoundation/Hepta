"""Verify candidate differs only in optional bounded leader wake and unchanged status logic."""
import ast,errno,importlib.util,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
D=Path(__file__).resolve().parent
def load(path):
    spec=importlib.util.spec_from_file_location("candidate_owner",path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
owner=load(D/"candidate/tools/hia_selfhost_process_owner.py")
class WakeTests(unittest.TestCase):
    def test_exact_original_control_ast_except_wake(self):
        orig=ast.parse((D/"original/tools/hia_selfhost_process_owner.py").read_bytes());candidate=ast.parse((D/"candidate/tools/hia_selfhost_process_owner.py").read_bytes())
        candidate.body=[n for n in candidate.body if not isinstance(n,ast.ClassDef) or n.name!="_LeaderWake"]
        def find_func(m,name):return next(n for n in m.body if isinstance(n,ast.FunctionDef) and n.name==name)
        f=find_func(candidate,"supervise");outer=next(n for n in f.body if isinstance(n,ast.Try))
        branch=next(n for n in outer.body if isinstance(n,ast.If) and ast.dump(n.test)==ast.dump(ast.parse('now >= request["deadline_ns"]',mode="eval").body))
        # Only new assignment/try-finally and the wake call itself are removed.
        new=branch.orelse;assign,wrapped=new[-2:];self.assertEqual(ast.unparse(assign),"wake = _LeaderWake(process.pid)")
        self.assertEqual(ast.unparse(wrapped.finalbody[0]),"wake.close()")
        w=wrapped.body[0];self.assertIsInstance(w,ast.While)
        self.assertEqual(ast.dump(w.body[-1],include_attributes=False),ast.dump(ast.parse('wake.wait(min(0.01, (request["deadline_ns"] - now) / 1e9))').body[0],include_attributes=False))
        # AST unparse formatting may vary; compare actual original wait exact AST.
        old_f=find_func(orig,"supervise");old_outer=next(n for n in old_f.body if isinstance(n,ast.Try));old_if=next(n for n in old_outer.body if isinstance(n,ast.If) and ast.dump(n.test)==ast.dump(ast.parse('now >= request["deadline_ns"]',mode="eval").body))
        old_w=old_if.orelse[-1];w.body[-1]=old_w.body[-1];new[-2:]=[w]
        self.assertEqual(ast.dump(orig,include_attributes=False),ast.dump(candidate,include_attributes=False))
    def test_unavailable_uses_original_sleep(self):
        with patch.object(owner.os,"pidfd_open",side_effect=OSError(errno.ENOSYS,"unavailable")),patch.object(owner.time,"sleep") as sleep,patch.object(owner.os,"close") as close,patch.object(owner.os,"waitid",side_effect=AssertionError("wake must not observe")):
            w=owner._LeaderWake(123);w.wait(.01);w.close();sleep.assert_called_once_with(.01);close.assert_not_called()
    def test_timeout_then_notification_only_one_wake_and_close(self):
        with patch.object(owner.os,"pidfd_open",return_value=11),patch.object(owner.select,"select",side_effect=[([],[],[]),([11],[],[])]) as select,patch.object(owner.os,"close") as close,patch.object(owner.time,"sleep") as sleep,patch.object(owner.os,"waitid",side_effect=AssertionError("wake must not observe")):
            w=owner._LeaderWake(123);w.wait(.01);w.wait(.003);w.wait(.004);w.close()
            self.assertEqual([x.args for x in select.call_args_list],[([11],[],[],.01),([11],[],[],.003)])
            close.assert_called_once_with(11);sleep.assert_called_once_with(.004)
    def test_bad_optional_notification_or_select_error_waits_only_remaining(self):
        for result in (OSError(errno.EIO,"optional select unavailable"),ValueError("fd range"),([99],[],[]),([],[11],[])):
            kw={"side_effect":result} if isinstance(result,Exception) else {"return_value":result}
            with patch.object(owner.os,"pidfd_open",return_value=11),patch.object(owner.select,"select",**kw),patch.object(owner.os,"close") as close,patch.object(owner.time,"sleep") as sleep,patch.object(owner.time,"monotonic_ns",side_effect=[100000000,103000000]):
                w=owner._LeaderWake(123);w.wait(.01);w.close();close.assert_called_once_with(11);sleep.assert_called_once_with(.007)
    def test_close_failure_not_retried_or_ignored(self):
        with patch.object(owner.os,"pidfd_open",return_value=11),patch.object(owner.os,"close",side_effect=OSError(errno.EIO,"close")) as close:
            w=owner._LeaderWake(123)
            with self.assertRaises(OSError):w.close()
            w.close();close.assert_called_once_with(11)
if __name__=="__main__":unittest.main()
