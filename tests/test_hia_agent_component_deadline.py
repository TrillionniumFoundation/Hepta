"""Apply the original deadline cases to the composed component dispatcher.

The nine existing methods and all their assertions remain inherited unchanged.
Only the entry point differs: these cases exercise the component implementation
used by a real Agent service, including its finite/reference selection path.
"""
import unittest

from hepta.hia_agent_service import HIAAgentService
from tests import test_hia_agent_native_tools as original


class ComponentEquivalenceBudgetTests(original.EquivalenceBudgetTests):
    def equivalence(self, timeout_ms=100, *, original=None, revised=None):
        return HIAAgentService._behavior_equivalence_with_components(
            None, original or self.original, revised or self.revised, timeout_ms)


if __name__ == "__main__":
    unittest.main()
