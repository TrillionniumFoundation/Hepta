"""Rebuild, inspect or package exactly the reviewed WSP mobile targets."""

from pathlib import Path
import json
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import android  # noqa: E402
import apple  # noqa: E402
import controls  # noqa: E402
from common import (  # noqa: E402
    NAMES,
    ROW,
    ARITY,
    APPLE,
    COUNTS,
    SOURCE,
    EVIDENCE,
    INPUTS,
    zip_bytes,
    unzip,
    inputs,
    need,
    sha,
)

AAR = "hia-wsp.aar"
XC = "HIAWSP.xcframework.zip"
SDK = "apple-accept.zip"
RECEIPT = "apple-sdk.json"
PINS = {
    AAR: "a877995f9eee44c678a42a8d05174634b98b97fdc25764a6d95c595d4289df33",
    XC: "4522fdbceae5f52b0bc616d267a560b5a0316a111389889b2b0b4c80f34ac46e",
    SDK: "3f492e2340025e0d47473c15f7e718505786c8825aede4be46e33caf4ea3c766",
    RECEIPT: "848698918b701cc3362e994826c89c07b709031c8ce8c49585fa48b9fb0be14f",
}
LLD = "5b224e53ad32986a5bf2e349addbe00c5ef37814a6a5584a9f2e3d03bb524306"


def validate_sdk(xc, receipt):
    receipt = json.loads(receipt)
    need(
        receipt["xcframework_sha256"] == sha(xc)
        and receipt["xcodebuild_roundtrip"]
        and receipt["case_count"] == 892
        and not receipt["signature"]
        and not receipt["target_execution"],
        "Apple receipt",
    )
    for key, platform, _ in APPLE:
        item = receipt["targets"][key]
        lib = unzip(xc)[apple.XC + "/" + key + "/" + apple.LIB]
        need(
            item["crossed_header_refused"]
            and item["sdk"] == "27.3"
            and item["archive_sha256"] == sha(lib),
            "SDK library",
        )
        for lang in ("C", "Swift"):
            need(
                item["compile_and_link"][lang]
                == dict(
                    exports=sorted(NAMES),
                    minimum_os="16.0",
                    platform=platform,
                    text_checked=5,
                ),
                "Apple linked bodies",
            )


def check_cases(aar, examples, vectors):
    blocks = examples["WSPCases.inc"].decode("ascii").splitlines()
    need(len(blocks) == sum(COUNTS), "C rows")
    for line, (k, n, want, *args) in zip(
        blocks, ROW.iter_unpack(unzip(aar)[android.ASSET]), strict=True
    ):
        need(
            re.fullmatch(r"\{(?:0x[0-9a-f]+ULL,){7}0x[0-9a-f]+ULL\},", line),
            "C row format",
        )
        cols = [int(t, 16) for t in re.findall(r"0x([0-9a-f]+)ULL", line)]
        need(
            n == ARITY[k] and cols == [k, want, *args] and not any(args[n:]),
            "fixture mismatch",
        )
    need(unzip(aar)[android.ASSET] == vectors, "shared cases")


def bundle(items, examples, sources, meta):
    contents = {
        "README.md": (HERE / "GUIDE.md").read_bytes(),
        "android/" + AAR: items[AAR],
        "apple/" + XC: items[XC],
        "apple/" + RECEIPT: items[RECEIPT],
        "provenance.json": json.dumps(meta, sort_keys=True, indent=2).encode() + b"\n",
        **sources,
    }
    for key in ("HiaWspExample.java", "check_apk.py"):
        contents["android/" + key] = (HERE / key).read_bytes()
    contents.update({"apple/" + k: v for k, v in examples.items()})
    contents["SHA256SUMS"] = "".join(
        sha(v) + "  " + k + "\n" for k, v in sorted(contents.items())
    ).encode()
    out = zip_bytes(contents)
    need(unzip(out) == contents, "delivery ZIP")
    return out


def review(paths):
    members, records, vectors, sources = inputs()
    xc, examples, sdk = apple.payload(members, records, vectors)
    receipt = (HERE / RECEIPT).read_bytes()
    detail = {}
    if paths:
        h, lld = (Path(p).resolve(strict=True) for p in paths)
        need(sha(lld.read_bytes()) == LLD, "LLD binary")
        need(
            subprocess.check_output(
                [lld, "-flavor", "gnu", "--version"], env=android.ENV, timeout=15
            ).startswith(b"LLD 20.1.8 "),
            "lld version",
        )
        aar, version = android.payload(
            android.writer(h), lld, members, records, vectors
        )
        detail = dict(
            lld_version="20.1.8",
            lld_sha256=LLD,
            javac=version,
            elf_writer_sha256=android.WRITER,
            local_apple_lld=apple.links(lld, xc, members, records),
            generated_headers_checked=5,
            javap_calls=5,
            java_example_compiled=True,
        )
    else:
        aar = (HERE / AAR).read_bytes()
    items = {AAR: aar, XC: xc, SDK: sdk, RECEIPT: receipt}
    need(
        {key: sha(payload) for key, payload in items.items()} == PINS,
        "published byte identity",
    )
    if not paths:
        need(
            all((HERE / k).read_bytes() == b for k, b in items.items()),
            "published file differs",
        )
    validate_sdk(xc, receipt)
    check_cases(aar, examples, vectors)
    native = android.inspect(aar, records, vectors)
    denied = controls.controls(aar, xc, native, records, vectors, members)
    need(len(denied) == 42, "regression count")
    meta = dict(
        hepta=SOURCE,
        evidence_revision=EVIDENCE,
        inputs_sha256=INPUTS,
        artifacts_sha256={k: PINS[k] for k in (AAR, XC, RECEIPT)},
        records=records,
        android=native,
        case_fixture=dict(
            sha256=sha(vectors),
            row_bytes=64,
            total=892,
            original_wsp=884,
            extra_examples=8,
            case_counts=dict(zip(NAMES, COUNTS, strict=True)),
        ),
        apple_sdk=dict(
            receipts_supplied=2,
            both_sha256=PINS[RECEIPT],
            stored_identical_copies=1,
            ios_arm64_minimum="16.0",
            clang_and_swift_linked=True,
            device_run=False,
            simulator_run=False,
        ),
        target_execution=False,
        apk_built=False,
        ndk_tested=False,
        signature=False,
    )
    release = bundle(items, examples, sources, meta)
    report = dict(
        provenance=meta,
        rebuild=detail,
        sdk_package_sha256=sha(sdk),
        negative_controls=denied,
        delivery_bytes=len(release),
        delivery_sha256=sha(release),
    )
    return items, release, report


def main(args):
    need(
        __debug__
        and sys.flags.isolated
        and sys.dont_write_bytecode
        and sys.flags.no_site,
        "use python3 -I -S -B",
    )
    if args in (["--inspect"], ["--bundle"]):
        paths = []
        mode = args[0]
    else:
        need(
            len(args) in (2, 3),
            "build.py HEPTA LLD [--aar|--xcframework|--sdk] or --inspect or --bundle",
        )
        paths = args[:2]
        mode = args[2] if len(args) == 3 else ""
        need(mode in ("", "--aar", "--xcframework", "--sdk"), "mode")
    items, delivery, summary = review(paths)
    if mode == "--bundle":
        sys.stdout.buffer.write(delivery)
    elif mode in ("--aar", "--xcframework", "--sdk"):
        sys.stdout.buffer.write(
            items[{"--aar": AAR, "--xcframework": XC, "--sdk": SDK}[mode]]
        )
    else:
        print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
