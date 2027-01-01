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
from experiments.hia_compiler_modules_v9_generations import run as generation


def require_observer_environment():
    policy.require(sys.flags.isolated and not sys.flags.no_site and sys.dont_write_bytecode and
                   not generation.ambient_selectors_present(),
                   "isolated normal-site no-bytecode observer without ambient selection required")
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise policy.SelfhostBuildRejected("E_HIA_MODULE_GENERATION_INSTALLATION",
            "jsonschema Draft202012Validator and its dependencies are required before any worker dispatch") from exc
    policy.require(callable(Draft202012Validator),
                   "jsonschema Draft202012Validator is required before any worker dispatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require_observer_environment()
    policy.require(args.manifest.is_absolute() and args.manifest.resolve(strict=True) == args.manifest and
                   args.output.is_absolute() and args.output.resolve() == args.output and
                   args.output != ROOT and ROOT not in args.output.parents,
                   "canonical selected manifest and fresh external observer output required")
    run(args.manifest, args.manifest_sha256, args.output, generational=True)


if __name__ == "__main__":
    main()
