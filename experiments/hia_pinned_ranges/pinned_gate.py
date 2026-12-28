"""Run the explicit Agent word-profile controls with checked native encoder bytes."""
import json
from pathlib import Path
import sys
import unittest

from hepta.hia_machine_encoding_native import CheckedMachineEncoding
from hepta.hia_machine_x64 import _checked_encoding_scope
from tests.test_hia_agent_buffer_lifecycle import BorrowedRangesProofTests
from tools.run_hia_unittest_gate import run_suite

PIN = "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e"
IMAGE = "b684aaa4de74f6f2661b2454807f1601fb6156a1880c86d5d35e5220512c0445"


def main():
    enc = CheckedMachineEncoding(str(Path(sys.argv[1]).resolve(strict=True)), PIN)
    enc.check()
    if enc.owner.image_sha256 != IMAGE:
        raise ValueError("unexpected encoder image")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BorrowedRangesProofTests)
    count = suite.countTestCases()
    with _checked_encoding_scope(enc.owner):
        success = run_suite(suite)
    enc.check()
    print(json.dumps({"encoder": dict(enc.identity), "calls": dict(enc.owner.calls),
                      "tests": count, "complete": success}, sort_keys=True))
    if not success or count != 2 or enc.owner.calls["bswap"] < 4:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
