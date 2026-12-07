"""Explicit compact AArch64 development profile; no cold authority implied.

Source, output, image and workspace keep the original one-MiB ceiling. A
transport frame has four additional u64 fields; its 32 bytes never enlarge
the HIA compiler's source, output or workspace admission limit.
"""
PROFILE = "hepta.hia.aarch64-compact-1m-construction.v1"
SOURCE_BYTES = 1 << 20
WORKSPACE_BYTES = 1 << 20
IMAGE_BYTES = 1 << 20
PACK_BYTES = IMAGE_BYTES + 32
PACK_MAGIC = b"HIAACM01"


def profile_value():
    return {"schema": PROFILE, "source_bytes": SOURCE_BYTES,
            "workspace_bytes": WORKSPACE_BYTES, "image_bytes": IMAGE_BYTES,
            "output_bytes": IMAGE_BYTES, "packing_bytes": PACK_BYTES,
            "native_cpu_seconds": 10, "invocation_wall_seconds": 20,
            "core_instructions": 8192, "core_blocks": 1536, "core_functions": 128,
            "original_one_mib_profile_qualified": False}


def execution_profile():
    return {"schema": "hepta.hia.aarch64-compact-linux-native-limits.v1",
            "cpu_seconds": 10, "address_bytes": 256 << 20,
            "stack_bytes": 8 << 20, "file_bytes": 16 << 20,
            "descriptor_count": 32, "core_dumpable": False,
            "enforcement": "freestanding prlimit64 set-and-readback before mmap or input",
            "wall_seconds": 20, "wall_owner": "external bounded process owner"}
