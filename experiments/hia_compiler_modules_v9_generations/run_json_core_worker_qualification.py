"""Observe the ordinary object worker with explicit private M3 JSON/Core owners.

The normal-site host observer retains its schema dependency. Construction and
native control children remain isolated no-site owners with their own limits.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.hia_compiler_modules_v9_generations.run_worker_qualification import require_observer_environment
from experiments.hia_compiler_modules_v9_worker.capacity_v97.run_worker_qualification import run_generation
from hepta import hia_module_compiler_v9_generation_json_producer as policy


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
                   "canonical selected M3 JSON/Core manifest and fresh external observer output required")
    run_generation(args.manifest, args.manifest_sha256, args.output, profile=policy.WORKER_PROFILE)


if __name__ == "__main__":
    main()
