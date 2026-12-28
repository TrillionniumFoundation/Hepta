"""Strict checked-release fixture under both operators and the existing scalar owner."""
from hashlib import sha256
from pathlib import Path
import sys
import unittest

from hepta.hia_scalar_call_execution_scope import BORROWED_PROFILES
from tests.test_hia_agent_checked_release import checked_borrowed_case, checked_encoding_case
from tools.run_hia_unittest_gate import run_suite

manifest = Path(sys.argv[1]).resolve(strict=True)
if sha256(manifest.read_bytes()).hexdigest() != "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e":
    raise SystemExit("wrong fixture")
for profile in BORROWED_PROFILES:
    print(profile, flush=True)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(checked_borrowed_case(manifest, profile))
    if not run_suite(suite):
        raise SystemExit(1)
print("scalar-call-loaded-execution-v1", flush=True)
if not run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(checked_encoding_case(manifest))):
    raise SystemExit(1)
