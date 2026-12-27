"""Negative layout, call, symbol, cross-slice, fixture and archive controls."""

from io import BytesIO
import struct
from zipfile import ZipFile

import android
import apple
import apple_check
import check_apk
from class_contract import CLASS, parse
from common import NAMES, APPLE, need, unzip, zip_bytes


def flip(data, at):
    return data[:at] + bytes([data[at] ^ 1]) + data[at + 1 :]


def controls(aar, xc, report, records, vectors, members):
    refused = {}

    def deny(name, expected, fn, *args):
        try:
            fn(*args)
        except ValueError as e:
            need(
                expected in str(e), "unexpected diagnostic for " + name + ": " + str(e)
            )
            refused[name] = str(e)
        else:
            raise ValueError("accepted " + name)

    data = unzip(aar)
    so = data[android.SO]
    jar = unzip(data["classes.jar"])
    code = jar[CLASS + ".class"]
    deny("class_version", "Java 8", parse, flip(code, 7))
    deny(
        "jni_descriptor", "descriptor", parse, code.replace(b"(JJJJJJ)J", b"(IJJJJJ)J")
    )
    deny("load_library", "library", parse, code.replace(b"hia_wsp", b"hia_bad"))
    deny(
        "missing_keep",
        "consumer",
        android.inspect,
        zip_bytes({**data, "proguard.txt": b""}, align=android.SO),
        records,
        vectors,
    )
    deny(
        "compressed_library",
        "alignment",
        android.inspect,
        zip_bytes(data),
        records,
        vectors,
    )
    deny(
        "changed_vectors",
        "vectors",
        android.inspect,
        zip_bytes({**data, android.ASSET: flip(vectors, 24)}, align=android.SO),
        records,
        vectors,
    )
    deny(
        "wrong_abi_folder",
        "inventory",
        android.inspect,
        zip_bytes({k.replace("arm64-v8a", "x86_64"): v for k, v in data.items()}),
        records,
        vectors,
    )

    def badso(label, at, reason):
        deny(
            label,
            reason,
            android.resolve,
            flip(so, at),
            report["java"],
            android.LIB,
            records,
        )

    rx = 64 + 56 * 2
    badso("elf_machine", 18, "AArch64")
    badso("rx_flags", rx + 4, "permissions")
    badso("segment_alignment", rx + 48, "congruence")
    badso("wrong_soname", so.index(android.LIB.encode()), "SONAME")
    base, va = struct.unpack_from("<QQ", so, rx + 8)
    for n in NAMES:
        row = report["jni"]["symbols"][n]
        at = base + row["bridge_va"] - va
        # Flip the source register of the first MOV, retaining a valid opcode.
        badso(n + "_move", at + 8 + 2, "argument order")
        badso(
            n + "_branch",
            at + row["bridge_bytes"] - 12,
            "invalid dynamic address" if n == "merge_bits" else "linked HIA body",
        )
        badso(n + "_frame", at + row["bridge_bytes"] - 8, "saved frame")
        badso(n + "_body", base + row["body_va"] - va, "linked HIA body")
    apple_files = unzip(xc)
    for k, platform, target in APPLE:
        objects = {n: members[k, n] for n in NAMES}
        lib = apple_files[apple.XC + "/" + k + "/" + apple.LIB]
        deny(
            k + "_crossed",
            "slice",
            apple.check_archive,
            lib,
            objects,
            9 - platform,
            records,
        )
        deny(
            k + "_ranlib",
            "symbol index",
            apple.check_archive,
            flip(lib, 88),
            objects,
            platform,
            records,
        )
        deny(
            k + "_minimum",
            "version",
            apple_check.image,
            flip(objects["weighted"], 196),
            platform,
            1,
        )
        deny(
            k + "_archive_tail",
            "trailer",
            apple.check_archive,
            lib + b"\n",
            objects,
            platform,
            records,
        )
    # Exercise the real library ZIP entry independently. Do not manufacture a DEX,
    # APK, binary manifest, or installation receipt.
    blob = zip_bytes({check_apk.LIB: so}, align=check_apk.LIB)

    def entry(raw):
        with ZipFile(BytesIO(raw)) as z:
            f = z.getinfo(check_apk.LIB)
            check_apk.validate_name(f)
            _, content = check_apk.entry(raw, f, z.start_dir)
            need(content == so, "ZIP identity")

    entry(blob)
    deny("apk_payload_crc", "CRC", entry, flip(blob, 16384))
    deny("apk_compressed", "stored", entry, zip_bytes({check_apk.LIB: so}))
    deny(
        "apk_unaligned", "alignment", entry, zip_bytes({check_apk.LIB: so}, store=True)
    )
    return refused
