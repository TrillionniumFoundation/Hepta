"""Finite protocol controls for the fixed ordinary notification envelope."""
import ast,hashlib,json,pathlib,unittest
BASE=pathlib.Path("/home/agent/maintenance-client-provider-20261205-b1359")
def functions(path):
    original=path.read_bytes()
    tree=ast.parse(original)
    names={"need","pin","observe_notification"}
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes}==names
    namespace={"sha256":hashlib.sha256,"record":{"notifications":[]}}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),"exec"),namespace)
    return namespace
class EnvelopeControls(unittest.TestCase):
    def fresh(self):
        return functions(BASE/"configuration_driver.py")
    def invoke(self,row):
        scope=self.fresh()
        raw=json.dumps(row,separators=(",",":")).encode()
        scope["observe_notification"](row,raw)
        return scope["record"]
    def test_exact_pinned_envelopes_reject_on_old_and_pass_on_new(self):
        for method in ("account/updated","configWarning","remoteControl/status/changed","account/gatewayOAuth/changed"):
            row={"method":method,"params":{},"emittedAtMs":1796436600000}
            old=functions(BASE/"preparation_driver.py")
            with self.subTest(method=method):
                with self.assertRaises(ValueError):old["observe_notification"](row,b"fixture")
                self.assertEqual(self.invoke(row)["notifications"][0]["method"],method)
    def test_optional_timestamp_absent_is_accepted_as_documented(self):
        self.assertEqual(len(self.invoke({"method":"account/updated","params":{}})["notifications"]),1)
    def test_current_wire_names_only(self):
        for method in ("remoteControl/statusChanged","account/gatewayOAuth/updated"):
            with self.subTest(method=method),self.assertRaises(ValueError):
                self.invoke({"method":method,"params":{},"emittedAtMs":1})
    def test_server_request_id_is_never_a_notification(self):
        with self.assertRaises(ValueError):
            self.invoke({"id":7,"method":"account/updated","params":{},"emittedAtMs":1})
    def test_unknown_fields_are_refused(self):
        with self.assertRaises(ValueError):
            self.invoke({"method":"account/updated","params":{},"unknown":1})
    def test_unknown_method_is_refused(self):
        with self.assertRaises(ValueError):
            self.invoke({"method":"turn/started","params":{},"emittedAtMs":1})
    def test_timestamp_exact_integer(self):
        for stamp in (True,1.0,"1",-1,None):
            with self.subTest(stamp=stamp),self.assertRaises(ValueError):
                self.invoke({"method":"account/updated","params":{},"emittedAtMs":stamp})
    def test_parameters_are_object(self):
        for value in (None,[],1,True):
            with self.subTest(value=value),self.assertRaises(ValueError):
                self.invoke({"method":"account/updated","params":value,"emittedAtMs":1})
    def test_outer_object_is_exact(self):
        for value in (None,[],1,True):
            with self.subTest(value=value),self.assertRaises(ValueError):self.invoke(value)
    def test_complete_wire_pin_keeps_timestamp(self):
        row={"method":"account/updated","params":{},"emittedAtMs":1}
        wire=json.dumps(row,separators=(",",":")).encode()+b"\n"
        self.assertEqual(self.invoke(row)["notifications"][0]["pin"],{"bytes":len(wire),"sha256":hashlib.sha256(wire).hexdigest()})
    def test_notification_bound_is_preserved(self):
        scope=self.fresh();row={"method":"account/updated","params":{},"emittedAtMs":1}
        for _ in range(64):scope["observe_notification"](row,b"fixture")
        with self.assertRaises(ValueError):scope["observe_notification"](row,b"fixture")
if __name__=="__main__":
    unittest.main(verbosity=2)
