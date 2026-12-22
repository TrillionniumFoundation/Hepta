"""Run the original ordinary-worker object protocol with explicit M3 selection.

The original harness executes the real worker once per tool request and retains
its complete compiler subject, f0 refusal, object-only limits and original
process/context budgets. This grants no native-target execution permission.
"""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.hia_compiler_modules_v9_worker.run_worker_qualification import run
from hepta import hia_module_compiler_v9_generation_producer as policy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    policy.require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and
                   not any(key.startswith(("HEPTA_", "HIA_")) for key in os.environ),
                   "isolated no-site no-bytecode observer without ambient selection required")
    policy.require(args.manifest.is_absolute() and args.manifest.resolve(strict=True) == args.manifest and
                   args.output.is_absolute() and args.output.resolve() == args.output and
                   args.output != ROOT and ROOT not in args.output.parents,
                   "canonical selected manifest and fresh external observer output required")
    run(args.manifest, args.manifest_sha256, args.output, generational=True)


if __name__ == "__main__":
    main()
