"""Complete execution controls in the explicitly selected current-v2 domain.

Nine methods and all compiler, owner and session fixtures are inherited without
changes. The sole descriptor slot uses the separately qualified current-v2
method. The original module still exposes all ten original v1 controls, including
its strict refusal when a current-v2 image is presented to its v1 decoder.
"""
from __future__ import annotations

import unittest

from tests import test_hia_agent_selfhost_execution as original
from tests import test_hia_agent_selfhost_execution_current_v2 as current


DOMAIN = "EXPLICIT_CURRENT_V2_COMPLETE_SELFHOST_EXECUTION_SUITE"


class CurrentV2ExecutionSelectionTests(original.ExecutionSelectionTests):
    """Both original selection methods and their inputs remain unchanged."""


class CurrentV2SelfhostExecutionTests(original.SelfhostExecutionTests):
    """Seven unchanged execution methods and one explicit current-v2 method."""

    @property
    def original_case(self):
        return self

    @property
    def fixture_type(self):
        return type(self)

    # Override exactly the original descriptor slot, so unittest discovers the
    # same complete ten-slot plan. This function's name and selected layout are
    # explicitly current_v2; the original v1 method is never changed or filtered.
    test_owned_memory_descriptor_rejects_wrong_closed_writable_and_inheritable_handles = (
        current.CurrentV2MemoryDescriptorTests
        .test_current_v2_owned_memory_descriptor_rejects_wrong_closed_writable_and_inheritable_handles
    )


if __name__ == "__main__":
    unittest.main()
