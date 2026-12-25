"""Produce an offline, test-only ARM64 Android consumer with a disposable signing key."""
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

PKG = "org.trillionnium.hia.audit.scalar"
NAME = "HIA-ScalarCheck-arm64-test.apk"
LIB = "lib/arm64-v8a/libhia_scalars.so"
AAR = "8ad885189cc152cebbb094aaf951846bbd0e9a4def1dffb98a38cafc7f0a30f5"
IMAGE = "937a9a40ba93dc74d92fe9840012bc361b6882de737250299651c53748d2ee6f"
MANIFEST = f"""<manifest xmlns:android="http://schemas.android.com/apk/res/android"
 package="{PKG}" android:versionCode="1" android:versionName="1.0">
 <uses-sdk android:minSdkVersion="24" android:targetSdkVersion="35"/>
 <application android:label="HIA Scalar Check" android:theme="@android:style/Theme.Material.Light.NoActionBar"
  android:allowBackup="false" android:extractNativeLibs="false" android:testOnly="true">
  <activity android:name=".ScalarCheck" android:exported="true">
   <intent-filter>
    <action android:name="android.intent.action.MAIN"/>
    <category android:name="android.intent.category.LAUNCHER"/>
   </intent-filter>
  </activity>
 </application>
</manifest>
"""


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def examine(apk):
    raw = apk.read_bytes()
    with zipfile.ZipFile(apk) as z:
        require(len(z.namelist()) == 3 and set(z.namelist()) == {
            "classes.dex", "AndroidManifest.xml", LIB}, "APK entries")
        image, dex = z.read(LIB), z.read("classes.dex")
        entry = z.getinfo(LIB)
        sizes = struct.unpack_from("<HH", raw, entry.header_offset + 26)
        offset = entry.header_offset + 30 + sum(sizes)
        require(entry.compress_type == zipfile.ZIP_STORED and offset % 16384 == 0
                and raw[offset:offset + len(image)] == image and digest(image) == IMAGE,
                "embedded loadable image")
        require(dex[:4] == b"dex\n" and b"Lorg/trillionnium/hia/ScalarDemo;" in dex
                and b"Lorg/trillionnium/hia/audit/scalar/ScalarCheck;" in dex
                and b"selfCheck\0" in dex and b"runCheck\0" in dex, "DEX references")
        return {"apk_sha256": digest(raw), "apk_bytes": len(raw), "image_sha256": digest(image),
                "image_offset": offset, "dex_sha256": digest(dex),
                "binary_manifest_sha256": digest(z.read("AndroidManifest.xml"))}


def build(sdk, aar, src, output):
    require(digest(aar.read_bytes()) == AAR, "input AAR")
    platform = sdk / "platforms/android-35/android.jar"
    bins = sdk / "build-tools/36.1.0"
    output.mkdir(mode=0o700, exist_ok=False)
    with TemporaryDirectory(dir=output) as work:
        temp = Path(work)

        def run(*args, env=None):
            return subprocess.run(args, check=True, stdout=subprocess.PIPE, cwd=work,
                                  text=True, env=env).stdout

        with zipfile.ZipFile(aar) as bundle:
            jar = bundle.read("classes.jar")
            lib = bundle.read("jni/arm64-v8a/libhia_scalars.so")
        require(digest(lib) == IMAGE, "AAR native library")
        (temp / "classes.jar").write_bytes(jar)
        (temp / "AndroidManifest.xml").write_text(MANIFEST)
        run("javac", "-encoding", "UTF-8", "-source", "8", "-target", "8", "-bootclasspath", platform,
            "-classpath", "classes.jar", "-g:none", "-d", ".", src)
        run(bins / "d8", "--release", "--min-api", "24", "--lib", platform, "--output", ".",
            "classes.jar", "org/trillionnium/hia/audit/scalar/ScalarCheck.class")
        run(bins / "aapt2", "link", "-I", platform, "--manifest", "AndroidManifest.xml", "-o", "manifest.apk")
        with zipfile.ZipFile(temp / "manifest.apk") as linked:
            manifest = linked.read("AndroidManifest.xml")
        with zipfile.ZipFile(temp / "input.apk", "w") as package:
            for name, raw in (("AndroidManifest.xml", manifest),
                              ("classes.dex", (temp / "classes.dex").read_bytes()), (LIB, lib)):
                package.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), raw)
        run(bins / "zipalign", "-P", "16", "4", "input.apk", "aligned.apk")
        env = {**os.environ, "HIA_TEMP_PASS": secrets.token_hex(32)}
        run("keytool", "-genkeypair", "-alias", "test", "-keystore", "one-use.p12",
            "-storetype", "PKCS12", "-storepass:env", "HIA_TEMP_PASS", "-keyalg", "RSA",
            "-keysize", "3072", "-validity", "365", "-dname", "CN=HIA Local Test Only", env=env)
        run(bins / "apksigner", "sign", "--ks", "one-use.p12", "--ks-pass", "env:HIA_TEMP_PASS",
            "--v1-signing-enabled", "false", "--v2-signing-enabled", "true", "--v3-signing-enabled",
            "true", "--v4-signing-enabled", "false", "--out", NAME, "aligned.apk", env=env)
        (temp / "one-use.p12").unlink()
        verified = run(bins / "apksigner", "verify", "--verbose", "--min-sdk-version", "24", NAME)
        require(all("Verified using v" + v + " scheme (APK Signature Scheme v" + v + "): true"
                    in verified for v in ("2", "3")), "signature check")
        run(bins / "zipalign", "-c", "-P", "16", "4", NAME)
        pkg = run(bins / "aapt", "dump", "badging", NAME)
        require("package: name='" + PKG + "'" in pkg and "sdkVersion:'24'" in pkg
                and "targetSdkVersion:'35'" in pkg and "native-code: 'arm64-v8a'" in pkg
                and "launchable-activity: name='" + PKG + ".ScalarCheck'" in pkg
                and "uses-permission" not in pkg, "package or permission set")
        xml = run(bins / "aapt", "dump", "xmltree", NAME, "AndroidManifest.xml")
        for field, value in (("testOnly", "0xffffffff"), ("extractNativeLibs", "0x0"), ("allowBackup", "0x0")):
            require(any("android:" + field + "(" in line and line.endswith(value)
                        for line in xml.splitlines()), field)
        info = examine(temp / NAME)
        require(digest(manifest) == info["binary_manifest_sha256"], "manifest replaced")
        info.update(aar_sha256=AAR, activity_sha256=digest(src.read_bytes()),
                    driver_sha256=digest(Path(__file__).read_bytes()), jar_sha256=digest(jar),
                    aligned_unsigned_sha256=digest((temp / "aligned.apk").read_bytes()),
                    manifest_source_sha256=digest(MANIFEST.encode()), package=PKG,
                    min_api=24, target_api=35, abi="arm64-v8a", permission_count=0, test_only=True,
                    checked_signatures=["v2", "v3"], installer_tested=False, android_execution_observed=False)
        (temp / NAME).rename(output / NAME)
        (output / "android-apk.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n")
        print(info["apk_sha256"], info["apk_bytes"], info["aligned_unsigned_sha256"])


if __name__ == "__main__":
    os.umask(0o077)
    build(*(Path(v).resolve() for v in sys.argv[1:]))

