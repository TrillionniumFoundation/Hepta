package org.hepta.pair;

import android.app.Activity;
import android.app.Instrumentation;
import android.os.Build;
import android.os.Bundle;
import android.os.Process;
import java.io.InputStream;
import java.security.MessageDigest;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/** Single-package, on-demand ART acceptance. No app permissions or remote inputs. */
public final class Acceptance extends Instrumentation {
    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        start();
    }

    private String libraryDigest() throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        try (ZipFile file = new ZipFile(getTargetContext().getApplicationInfo().sourceDir)) {
            ZipEntry lib = file.getEntry("lib/arm64-v8a/libhiapair.so");
            if (lib == null || lib.getMethod() != ZipEntry.STORED ||
                lib.getSize() <= 0 || lib.getSize() > (1 << 20)) {
                throw new AssertionError("missing or unexpected packaged library");
            }
            try (InputStream input = file.getInputStream(lib)) {
                byte[] buffer = new byte[8192];
                int n;
                while ((n = input.read(buffer)) != -1) digest.update(buffer, 0, n);
            }
        }
        StringBuilder result = new StringBuilder();
        for (byte b : digest.digest()) result.append(Integer.toHexString(256 + (b & 255)).substring(1));
        return result.toString();
    }

    @Override public void onStart() {
        Bundle result = new Bundle();
        try {
            String arch = System.getProperty("os.arch");
            if (!Process.is64Bit() || !("aarch64".equals(arch) || "arm64".equals(arch))) {
                throw new AssertionError("arm64-v8a required");
            }
            result.putString("arch", arch);
            result.putString("vm", System.getProperty("java.vm.name"));
            result.putString("sdk", Integer.toString(Build.VERSION.SDK_INT));
            result.putString("packaged_so_sha256", libraryDigest());
            result.putString("checks", PairSmoke.run());
            result.putString("hia_status", "PASS");
            finish(Activity.RESULT_OK, result);
        } catch (Throwable failure) {
            result.putString("hia_status", "FAIL");
            result.putString("reason", failure.toString());
            finish(Activity.RESULT_CANCELED, result);
        }
    }
}
