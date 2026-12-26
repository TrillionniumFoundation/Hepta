package org.trillionnium.hia.audit;

import android.content.Context;
import android.os.Process;
import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileReader;
import java.io.PrintStream;
import java.security.MessageDigest;
import org.json.JSONArray;
import org.json.JSONObject;
import org.trillionnium.hia.NativeLeaf;

final class NativeCheck {
    static void require(boolean value, String message) {
        if (!value) throw new IllegalStateException(message);
    }
    static String digest(File file) throws Exception {
        require(file.isFile() && file.length() == 49152, "Native library size differs");
        MessageDigest sha = MessageDigest.getInstance("SHA-256");
        int total = 0;
        try (FileInputStream input = new FileInputStream(file)) {
            byte[] chunk = new byte[8192];
            int n;
            while ((n = input.read(chunk)) != -1) {
                total += n;
                require(total <= 49152, "Native library grew during read");
                sha.update(chunk, 0, n);
            }
        }
        require(total == 49152, "Native library read is incomplete");
        StringBuilder hex = new StringBuilder();
        for (byte value : sha.digest()) hex.append(String.format(java.util.Locale.ROOT, "%02x", value & 255));
        return hex.toString();
    }
    static JSONObject run(Context context, boolean negative) throws Exception {
        require(Process.is64Bit(), "A 64-bit application process is required");
        File library = new File(context.getApplicationInfo().nativeLibraryDir, "libhialeaf.so").getCanonicalFile();
        String actual = digest(library);
        String arm = "ddfd5dd8bd4ab6e4a53153d6cb9c5d1474bdfa9e12c53e2751b72402f9e962a8";
        String x86 = "c622b71eb42c186f3cfafe0e9f2d9496cde0e92e4032e31ac93cdffce2dac9c0";
        require(actual.equals(arm) || actual.equals(x86), "Unrecognized native artifact");
        JSONObject result = new JSONObject();
        result.put("abi", actual.equals(arm) ? "arm64-v8a" : "x86_64");
        result.put("library_sha256", actual);
        result.put("library_bytes", 49152);
        result.put("library_path", library.toString());
        String expected = negative ? "0" + actual.substring(1) : actual;
        if (!actual.equals(expected)) {
            require(negative, "Artifact identity mismatch");
            result.put("status", "EXPECTED_ARTIFACT_IDENTITY_REJECTION");
            result.put("native_suite_invoked", false);
            result.put("native_calls", 0);
            return result;
        }
        require(!negative, "Negative control did not reject");
        ByteArrayOutputStream captured = new ByteArrayOutputStream();
        PrintStream original = System.out;
        try (PrintStream output = new PrintStream(captured, true, "UTF-8")) {
            System.setOut(output);
            NativeLeaf.main(new String[] { library.toString() });
        } finally { System.setOut(original); }
        String stdout = captured.toString("UTF-8");
        require(stdout.length() < 16384 && stdout.contains("HIA_JNI_OK 12 65536 786432 "), "Original JNI observer did not complete");
        require(digest(library).equals(actual), "Native artifact changed during execution");
        JSONArray maps = new JSONArray();
        boolean executable = false, relro = false;
        try (BufferedReader input = new BufferedReader(new FileReader("/proc/self/maps"))) {
            String line;
            while ((line = input.readLine()) != null) {
                if (!line.endsWith(" " + library.toString())) continue;
                String[] fields = line.split("\\s+", 6);
                require(fields.length == 6, "Incomplete native mapping");
                String permissions = fields[1];
                long offset = Long.parseLong(fields[2], 16);
                require(!(permissions.contains("w") && permissions.contains("x")), "Writable executable mapping");
                if (permissions.contains("x")) {
                    require(offset == 16384 && !permissions.contains("w"), "Unexpected executable segment");
                    executable = true;
                }
                if (offset == 32768) { require(!permissions.contains("w"), "RELRO segment remained writable"); relro = true; }
                maps.put(new JSONObject().put("permissions", permissions).put("offset", offset));
            }
        }
        require(executable && relro, "Required native mappings were not observed");
        result.put("status", "PASS");
        result.put("native_suite_invoked", true);
        result.put("native_calls", 786432);
        result.put("cases_per_function", 65536);
        result.put("functions", 12);
        result.put("original_observer_stdout", stdout);
        result.put("mappings", maps);
        return result;
    }
}
