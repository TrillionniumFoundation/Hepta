"""Build and statically validate a self-contained arm64-v8a JNI AAR."""

from io import BytesIO
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_STORED
from common import HERE, NAMES, ARITY, ANDROID, APPLE, sha, need, zip_bytes, unzip
from class_contract import parse, CLASS, METHODS, LIBRARY
from native_contract import resolve

WRITER = "5de61dd4d97d902708392a7916686b7ae02548c9b688ee20f07fa79f77fae30c"
LIB = "lib" + LIBRARY + ".so"
SO = "jni/arm64-v8a/" + LIB
ASSET = "assets/org/hepta/wsp/cases.bin"
KEEP = b"-keep class org.hepta.wsp.HiaWsp { *; }\n-keep class org.hepta.wsp.HiaWspVectors { *; }\n"
ENV = dict(PATH="/usr/bin:/bin", LC_ALL="C", LANG="C")


def writer(root):
    # Only load the pure object writer from the approved Hepta revision.
    raw = (root / "hepta/hia_machine_aarch64_elf.py").read_bytes()
    need(sha(raw) == WRITER, "Hepta ELF writer identity")
    table = {"__name__": "hia_machine_aarch64_elf"}
    exec(compile(raw, "hia_machine_aarch64_elf.py", "exec"), table)
    return table["write_elf_object"]


def jni_name(i):
    return "Java_" + CLASS.replace("/", "_") + "_" + METHODS[i]


def jni_object(emit):
    # JNIEnv* and jclass consume x0 and x1. Only the original x2..x7 are moved.
    code = bytearray()
    definitions = []
    fixups = []
    for i, (name, n) in enumerate(zip(NAMES, ARITY, strict=True)):
        start = len(code)
        pre = [
            0xA9BF7BFD,
            0x910003FD,
            *[0xAA0003E0 | ((j + 2) << 16) | j for j in range(n)],
        ]
        post = [0x94000000, 0xA8C17BFD, 0xD65F03C0]
        words = pre + post
        code.extend(struct.pack("<%dI" % len(words), *words))
        fixups.append(
            dict(offset=start + len(pre) * 4, type=283, addend=0, symbol=name)
        )
        definitions.append(
            {
                "name": jni_name(i),
                "offset": start,
                "size": len(words) * 4,
                "global": True,
            }
        )
    return emit(bytes(code), definitions, fixups)


def command(work, *args):
    return subprocess.run(
        args,
        cwd=work,
        capture_output=True,
        env={**ENV, "HOME": str(work), "TMPDIR": str(work)},
        check=True,
        timeout=40,
    ).stdout


def java(work, vector_sha):
    javac = (
        "java",
        "-Djava.io.tmpdir=.",
        "-XX:-UsePerfData",
        "--module",
        "jdk.compiler/com.sun.tools.javac.Main",
    )
    version = command(work, *javac, "--version").decode().strip()
    need(version == "javac 21.0.13.1", "expected OpenJDK compiler")
    need(
        vector_sha.encode() in (HERE / "HiaWspVectors.java").read_bytes(),
        "vector client identity",
    )
    command(
        work,
        *javac,
        "-source",
        "8",
        "-target",
        "8",
        "-Xlint:-options",
        "-proc:none",
        "-g:none",
        "-h",
        "headers",
        "-d",
        "classes",
        HERE / "HiaWsp.java",
        HERE / "HiaWspVectors.java",
    )
    header = " ".join(
        (work / "headers" / (CLASS.replace("/", "_") + ".h")).read_text().split()
    )
    need(header.count("JNIEXPORT") == len(NAMES), "JNI header count")
    for i, n in enumerate(ARITY):
        sig = (
            "JNIEXPORT jlong JNICALL "
            + jni_name(i)
            + " (JNIEnv *, jclass"
            + ", jlong" * n
            + ");"
        )
        need(sig in header and "Signature: (" + "J" * n + ")J" in header, "JNI header")
    data = {
        f.relative_to(work / "classes").as_posix(): f.read_bytes()
        for f in (work / "classes").rglob("*.class")
    }
    need(
        set(data) == {CLASS + ".class", CLASS + "Vectors.class"}
        and all(b[:8] == bytes.fromhex("cafebabe00000034") for b in data.values()),
        "Java 8 classes",
    )
    api = parse(data[CLASS + ".class"])
    listing = command(
        work,
        "java",
        "-Djava.io.tmpdir=.",
        "-XX:-UsePerfData",
        "--module",
        "jdk.jdeps/com.sun.tools.javap.Main",
        "-c",
        "-p",
        "-classpath",
        "classes",
        CLASS.replace("/", ".") + "Vectors",
    ).decode()
    for method, descriptor in api["signatures"].items():
        need(
            listing.count(f"Method {CLASS}.{method}:{descriptor}") == 1,
            "Java vector caller",
        )
    need(vector_sha in listing, "Java client vector pin")
    jar = zip_bytes(data, store=True)
    (work / "classes.jar").write_bytes(jar)
    command(
        work,
        *javac,
        "-source",
        "8",
        "-target",
        "8",
        "-Xlint:-options",
        "-proc:none",
        "-g:none",
        "-classpath",
        "classes.jar",
        "-d",
        "example",
        HERE / "HiaWspExample.java",
    )
    return jar, version


def payload(emit, lld, members, records, vectors):
    with TemporaryDirectory(dir=HERE) as tmp:
        work = Path(tmp)
        (work / "jni.o").write_bytes(jni_object(emit))
        outputs = []
        for name in NAMES:
            entry = records[name]
            obj = members[APPLE[0][0], name]
            text = obj[320 : 320 + entry["text_bytes"]]
            need(sha(text) == entry["text_sha256"], "unapproved HIA text")
            elf = emit(
                text,
                [{"name": name, "global": True, "offset": 0, "size": len(text)}],
                [],
            )
            need(
                sha(elf) == entry["objects"][ANDROID],
                "expected identical Android ET_REL",
            )
            outputs.append(name + ".o")
            (work / outputs[-1]).write_bytes(elf)
        exports = "; ".join(jni_name(i) for i in range(5))
        (work / "exports.map").write_text("{ global: " + exports + "; local: *; };\n")
        command(
            work,
            lld,
            "-flavor",
            "gnu",
            "-m",
            "aarch64elf",
            "-shared",
            "--no-undefined",
            "-z",
            "noexecstack",
            "-z",
            "now",
            "-z",
            "relro",
            "-z",
            "max-page-size=16384",
            "-z",
            "common-page-size=16384",
            "--hash-style=both",
            "--version-script=exports.map",
            "-soname",
            LIB,
            "-o",
            LIB,
            "jni.o",
            *outputs,
        )
        report = command(work, "readelf", "-W", "--dyn-syms", LIB).decode("ascii")
        for i in range(5):
            need(report.count(jni_name(i)) == 1, "GNU readelf export")
        raw = (work / LIB).read_bytes()
        jar, version = java(work, sha(vectors))
        files = {
            "AndroidManifest.xml": (HERE / "AndroidManifest.xml").read_bytes(),
            "classes.jar": jar,
            "proguard.txt": KEEP,
            "R.txt": b"",
            SO: raw,
            ASSET: vectors,
        }
        return zip_bytes(files, align=SO), version


def inspect(raw, records, vectors):
    files = unzip(raw)
    need(
        set(files)
        == {"AndroidManifest.xml", "classes.jar", "proguard.txt", "R.txt", SO, ASSET},
        "AAR inventory",
    )
    need(
        files["AndroidManifest.xml"] == (HERE / "AndroidManifest.xml").read_bytes()
        and files["proguard.txt"] == KEEP
        and not files["R.txt"],
        "manifest and consumer rules",
    )
    need(files[ASSET] == vectors, "vectors")
    jar = unzip(files["classes.jar"])
    need(set(jar) == {CLASS + ".class", CLASS + "Vectors.class"}, "class inventory")
    java_api = parse(jar[CLASS + ".class"])
    with ZipFile(BytesIO(raw)) as z:
        meta = z.getinfo(SO)
        pos = meta.header_offset
        n, x = struct.unpack_from("<HH", raw, pos + 26)
        offset = pos + 30 + n + x
        need(
            meta.compress_type == ZIP_STORED
            and offset % 16384 == 0
            and raw[offset : offset + meta.file_size] == files[SO],
            "ZIP alignment",
        )
    return dict(
        java=java_api,
        classes_jar_sha256=sha(files["classes.jar"]),
        native_sha256=sha(files[SO]),
        native_payload_offset=offset,
        native_bytes=len(files[SO]),
        jni=resolve(files[SO], java_api, LIB, records),
        target_execution=False,
    )
