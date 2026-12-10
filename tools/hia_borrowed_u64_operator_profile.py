"""Retain the complete native construction while binding explicit ABI consent.

The operator metadata changes one descriptive field. Its bounded common-data
successor adds one explicit linker-support field. The complete previous u64
helper, phase plans, graph bodies, budgets and qualification claims remain byte
pinned. This source selection grants no execution qualification.
"""
from hashlib import sha256
import json
from pathlib import Path

from tools import hia_borrowed_u64_cold_profile as retained

ROOT = retained.ROOT
PROFILE = retained.PROFILE
RETAINED_SOURCE = (17233, "51a87b38247b76b2ce940a1fa481b68645107193e8ca7ed199fe5077dc7b3eba")
OPERATOR_METADATA = (141140, "1404e9d2c8278a5f6d2b96d837e068fdb9deb74e30c60420d894bd90c0f94744")
COMMON_METADATA = (142625, "03dbb90872448479c3fcb53ef9eb29348253e9d6ff4bd22dfc59922c71c86c8c")


def metadata_pre_common(raw):
    """Recover the complete operator declaration before bounded common data."""
    if retained.pin(raw) in (retained.CURRENT_METADATA, OPERATOR_METADATA):
        return raw
    retained.require(retained.pin(raw) == COMMON_METADATA,
                     "unreviewed complete common-data metadata")
    previous = json.loads(raw)
    del previous["native_static_elf_linker"]
    encoded = (json.dumps(previous, indent=2, sort_keys=True) + "\n").encode()
    retained.require(retained.pin(encoded) == OPERATOR_METADATA,
                     "complete common-data metadata inverse differs")
    return encoded


def metadata_retained(raw):
    """Recover the entire prior declaration; reject unknown complete bytes."""
    raw = metadata_pre_common(raw)
    if retained.pin(raw) == retained.CURRENT_METADATA:
        return raw
    retained.require(retained.pin(raw) == OPERATOR_METADATA,
                     "unreviewed complete operator ABI metadata")
    previous = json.loads(raw)
    previous["agent_stdio_application"]["output_profile_selection"] = (
        "fixed build-time flat/elf/exec or an explicit invocation option in the portable build; never inferred from payload")
    encoded = (json.dumps(previous, indent=2, sort_keys=True) + "\n").encode()
    retained.require(retained.pin(encoded) == retained.CURRENT_METADATA,
                     "complete operator ABI metadata inverse differs")
    return encoded


def metadata_predecessor(raw):
    return retained.metadata_predecessor(metadata_retained(raw))


def _selected():
    """Run every original definition with only its metadata reader selected."""
    path = Path(retained.__file__)
    raw = path.read_bytes()
    retained.require((len(raw), sha256(raw).hexdigest()) == RETAINED_SOURCE,
                     "complete original u64 construction author differs")
    scope = {"__file__": str(path), "__name__": "_hia_explicit_operator_profile",
             "__package__": "tools"}
    exec(compile(raw, str(path), "exec"), scope)
    scope["metadata_predecessor"] = metadata_predecessor
    retained.require(path.read_bytes() == raw,
                     "original u64 construction author changed during selection")
    return scope


def checked_sources(root=ROOT):
    return _selected()["checked_sources"](root)


def graph(root=ROOT, *, entry=True):
    return _selected()["graph"](root, entry=entry)


def generate(root=ROOT, entry=True):
    return _selected()["generate"](root, entry=entry)


def main():
    return _selected()["main"]()


if __name__ == "__main__":
    main()
