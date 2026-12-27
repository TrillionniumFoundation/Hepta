"""Build and drive one closed HIA u32 pair-select encoder on Linux x86-64.

A two-byte request selects eq/ne/lt/le/gt/ge and direct/reversed operands.
HIA owns the instruction choices. This fixture does not load the returned
text or authorize it for execution. The host verifies a fresh fixed point
and the exact encoder identity before invoking the HIA executable.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

from tools.qualify_hia_selfhost import SOURCE as COMPILER_SOURCE, build_seed, compile_stage
from tools.qualify_hia_selfhost_cli import execute, inspect_executable


SOURCE = Path(__file__).resolve().with_name("pair_select8.hepta")
ENCODER_SHA256 = "b563f4ebb167b2a5333791215a0b3f943295dc968e2a509953ae15896b4ae035"
ENCODER_BYTES = 2291
TEXT_BYTES = 8


def _image(encoder: Path) -> bytes:
    with Path(encoder).open("rb") as stream:
        image = stream.read(ENCODER_BYTES + 1)
    if len(image) != ENCODER_BYTES or sha256(image).hexdigest() != ENCODER_SHA256:
        raise ValueError("pair-select encoder differs from the reviewed HIA image")
    inspect_executable(image)
    return image


def build_encoder(directory: Path) -> Path:
    """Keep the fresh seed, three generations, encoder and receipts under directory."""
    directory = Path(directory)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    work = Path(mkdtemp(prefix="pair-select-", dir=directory)).resolve()
    compiler_source = COMPILER_SOURCE.read_bytes()
    source = SOURCE.read_bytes()
    previous, _ = build_seed(work, compiler_source)
    images = []
    for label in ("B1", "B2", "B3"):
        previous, _ = compile_stage(
            work, label, previous, compiler_source,
            image_format="seed-shared" if label == "B1" else "flat-x86-64",
            workspace_fill=0x5a if label == "B3" else 0)
        images.append(previous.read_bytes())
    if not images[0] == images[1] == images[2]:
        raise ValueError("pair-select compiler fixed point failed")
    encoder, _ = compile_stage(work, "pair-select", previous, source, output_extension=".elf")
    _image(encoder)
    if COMPILER_SOURCE.read_bytes() != compiler_source or SOURCE.read_bytes() != source:
        raise ValueError("pair-select build inputs changed")
    encoder.chmod(0o500)
    return encoder


def encode(encoder: Path, request: bytes) -> bytes:
    """Return fixed-profile text only. No caller-provided instruction bytes."""
    if type(request) is not bytes or len(request) != 2:
        raise ValueError("pair-select requires exactly two bytes")
    image = _image(encoder)
    with TemporaryDirectory(prefix="hia-pair-select-") as temp:
        root = Path(temp)
        program = root / "encoder.elf"
        with program.open("xb") as stream:
            stream.write(image)
        program.chmod(0o500)
        receipt, text = execute(root, "encode", program, request, empty_path=True)
    if (receipt["cleanup"]["complete"] is not True or receipt["stderr_hex"]
            or receipt["executable_sha256"] != ENCODER_SHA256
            or receipt["input_sha256"] != sha256(request).hexdigest()):
        raise RuntimeError("pair-select encoder execution was not confirmed")
    if receipt["returncode"] == 2 and receipt["status"] == "QUALIFICATION_FAILED" and not text:
        raise ValueError("pair-select relation or direction out of range")
    if (receipt["returncode"] != 0 or receipt["status"] != "OWNED_PROCESS_COMPLETED"
            or len(text) != TEXT_BYTES or request[0] >= 6 or request[1] >= 2):
        raise RuntimeError("pair-select encoder returned an invalid result")
    cc = (0x44, 0x45, 0x42, 0x46, 0x47, 0x43)[request[0]]
    no, yes = ((0xf0, 0xc7), (0xf8, 0xc6))[request[1]]
    if text != bytes((0x89, no, 0x39, 0xf7, 0x0f, cc, yes, 0xc3)):
        raise ValueError("unexpected short pair body")
    return text
