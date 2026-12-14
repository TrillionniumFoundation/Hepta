"""Keep component inspection inside its admitted context and backend."""
import unittest
from unittest.mock import Mock, patch
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected


class InspectionComponentProfileTests(unittest.TestCase):
    def service(self, **selection):
        service = object.__new__(HIAAgentService)
        for name in ("typed_workspace", "hosted_scalar", "producer"):
            setattr(service, name, selection.get(name))
        service._program = Mock(return_value=object())
        service._context = Mock(side_effect=AssertionError("refuse before context/emission"))
        return service

    def test_selected_profiles_refuse_before_wrong_backend(self):
        codes = {"typed_workspace": "E_HIA_TYPED_WORKSPACE_PROFILE",
                 "hosted_scalar": "E_HIA_HOSTED_SCALAR_PROFILE",
                 "producer": "E_HIA_SELFHOST_PROFILE"}
        args = {"program": {"id": "candidate"}, "context": {"id": "context"}, "view": "lowering"}
        for profile, code in codes.items():
            service = self.service(**{profile: object()})
            with self.subTest(profile=profile), patch(
                    "hepta.hia_program_native.emit_program_machine",
                    side_effect=AssertionError("wrong backend reached")) as emit:
                with self.assertRaises(AgentRejected) as caught:
                    HIAAgentService._hia_inspect_with_components(service, args)
                self.assertEqual(caught.exception.code, code)
                service._program.assert_called_once_with(args["program"], context=args["context"])
                service._context.assert_not_called()
                emit.assert_not_called()

    def test_foreign_context_is_refused_before_inspection(self):
        service = self.service()
        context = {"id": "admitted-context"}
        def check(program, *, context=None):
            if context != {"id": "admitted-context"}:
                raise AssertionError("inspection omitted context binding")
            raise AgentRejected("E_HIA_CONTEXT", "candidate belongs to another context", "context")
        service._program = Mock(side_effect=check)
        args = {"program": {"id": "foreign-candidate"}, "context": context, "view": "summary"}
        with patch("hepta.hia_program_tools.inspect_program",
                   side_effect=AssertionError("foreign program inspected")) as inspect:
            with self.assertRaises(AgentRejected) as caught:
                HIAAgentService._hia_inspect_with_components(service, args)
            self.assertEqual(caught.exception.code, "E_HIA_CONTEXT")
            inspect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
