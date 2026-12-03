package org.hepta.directarm64;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.util.AtomicFile;
import android.widget.TextView;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.concurrent.TimeUnit;

/** Closed test application. Business SHA executes only in the packaged HIA ELF. */
public final class MainActivity extends Activity {
    private TextView screen;
    private static final int MAX_BYTES = 4 << 20;
    private static byte[] read(InputStream input) throws Exception {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] block = new byte[8192]; int n;
        while ((n = input.read(block)) != -1) {
            if (n > MAX_BYTES - out.size()) throw new IOException("bounded output exceeded");
            out.write(block, 0, n);
        }
        return out.toByteArray();
    }
    private static String hex(byte[] raw) {
        StringBuilder out = new StringBuilder(raw.length * 2);
        for (byte b : raw) out.append(String.format(java.util.Locale.ROOT, "%02x", b & 255));
        return out.toString();
    }
    private static byte[] unhex(String value) throws Exception {
        require(value.length() % 2 == 0 && value.length() <= MAX_BYTES * 2, "hex extent");
        byte[] raw = new byte[value.length() / 2];
        for (int n = 0; n < raw.length; ++n) {
            int a = Character.digit(value.charAt(2*n),16), b = Character.digit(value.charAt(2*n+1),16);
            require(a >= 0 && b >= 0, "hex digit"); raw[n] = (byte)((a << 4) | b);
        }
        return raw;
    }
    private static String hash(byte[] raw) throws Exception {
        return hex(MessageDigest.getInstance("SHA-256").digest(raw));
    }
    private static void require(boolean value, String reason) throws IOException {
        if (!value) throw new IOException(reason);
    }
    private byte[] file(String name) throws Exception {
        try (InputStream in = new AtomicFile(new File(getFilesDir(),name)).openRead()) { return read(in); }
    }
    private void save(String name, byte[] raw) throws Exception {
        AtomicFile file = new AtomicFile(new File(getFilesDir(), name));
        FileOutputStream out = file.startWrite();
        try { out.write(raw); file.finishWrite(out); }
        catch (Exception e) { file.failWrite(out); throw e; }
    }
    private void saveJson(String name, JSONObject value) throws Exception {
        save(name, (value.toString() + "\n").getBytes(StandardCharsets.UTF_8));
    }
    @Override public void onCreate(Bundle bundle) {
        super.onCreate(bundle);screen = new TextView(this);screen.setPadding(32,32,32,32);
        screen.setText("HIA Direct Arm64");setContentView(screen);submit(getIntent());
    }
    @Override protected void onNewIntent(Intent intent) { super.onNewIntent(intent);setIntent(intent);submit(intent); }
    private void submit(final Intent intent) {
        new Thread(() -> {
            JSONObject result;
            try { result = execute(intent); }
            catch (Exception e) {
                result = new JSONObject();
                try { result.put("status","FAIL");result.put("error",e.getClass().getSimpleName()+": "+e.getMessage()); }
                catch (Exception ignored) { }
            }
            try { saveJson("latest.json",result); } catch (Exception ignored) { }
            final String text = result.optString("status") + "\n" + result.optString("operation") + "\n" +
                    result.optString("digest", result.optString("error",""));
            runOnUiThread(() -> screen.setText(text));
        }, "hia-request").start();
    }
    private synchronized JSONObject execute(Intent intent) throws Exception {
        byte[] manifestRaw;
        try (InputStream input = getAssets().open("android-manifest.json")) { manifestRaw = read(input); }
        JSONObject manifest = new JSONObject(new String(manifestRaw,StandardCharsets.UTF_8));
        require("hepta.hia.direct-android-apk-input.v1".equals(manifest.getString("schema")), "manifest schema");
        String bundleHash = hash(manifestRaw);
        JSONObject state;
        try { state = new JSONObject(new String(file("state.json"),StandardCharsets.UTF_8)); }
        catch (FileNotFoundException e) {
            state = new JSONObject().put("bundle_sha256",bundleHash).put("version",8).put("generation",0)
                    .put("requests",new JSONObject());
            saveJson("state.json",state);
        }
        require(bundleHash.equals(state.getString("bundle_sha256")), "installed bundle differs from persisted state");
        String operation = intent.getStringExtra("operation");
        if (operation == null) operation = "status";
        JSONObject answer = new JSONObject().put("operation",operation).put("bundle_sha256",bundleHash);
        if ("status".equals(operation))
            return answer.put("status","READY").put("version",state.getInt("version"))
                    .put("generation",state.getLong("generation")).put("pending",state.opt("pending"))
                    .put("completed_requests",state.getJSONObject("requests").length());
        if ("select".equals(operation)) {
            require(!state.has("pending"),"unresolved native outcome");
            int version = intent.getIntExtra("version",-1);
            require(version == 8 || version == 9,"version must be packaged v8 or v9");
            long expected = intent.getLongExtra("expected_generation",-1);
            require(expected == state.getLong("generation"),"selection generation conflict");
            state.put("version",version).put("generation",expected+1);saveJson("state.json",state);
            return answer.put("status","SELECTED").put("version",version).put("generation",expected+1);
        }
        require("run".equals(operation),"closed operation");
        String id = intent.getStringExtra("request_id");
        require(id != null && id.matches("[A-Za-z0-9_-]{1,64}"),"request identity");
        int byteValue = intent.getIntExtra("byte",-1), size = intent.getIntExtra("size",-1);
        require(byteValue >= 0 && byteValue <= 255 && size >= 0 && size <= 1024,"request bounds");
        JSONObject requests = state.getJSONObject("requests");
        if (requests.has(id)) {
            JSONObject retained = requests.getJSONObject(id);
            require(retained.getInt("byte") == byteValue && retained.getInt("size") == size,"old request conflict");
            byte[] original = file("request-"+id+".json");
            require(hash(original).equals(retained.getString("receipt_sha256")),"retained receipt changed");
            JSONObject receipt = new JSONObject(new String(original,StandardCharsets.UTF_8));
            return answer.put("status","REPLAYED").put("cached",true).put("request_id",id)
                    .put("receipt_sha256",hash(original)).put("digest",receipt.getString("digest"))
                    .put("version",receipt.getInt("version"));
        }
        require(!state.has("pending"),"PENDING_EXECUTION_OUTCOME_UNKNOWN");
        require(requests.length() < 128,"bounded retained request inventory");
        int version = state.getInt("version");
        JSONObject image = manifest.getJSONObject("images").getJSONObject(Integer.toString(version));
        File executable = new File(getApplicationInfo().nativeLibraryDir,"libhia_sha_v"+version+".so");
        byte[] executableBytes;
        try (InputStream input = new FileInputStream(executable)) { executableBytes = read(input); }
        require(hash(executableBytes).equals(image.getString("final_elf_sha256")),"installed ELF changed");
        state.put("pending",new JSONObject().put("request_id",id).put("version",version)
                .put("byte",byteValue).put("size",size));saveJson("state.json",state);
        long started = System.nanoTime();
        Process process = new ProcessBuilder(executable.getAbsolutePath(),Integer.toString(byteValue),Integer.toString(size)).start();
        final byte[][] errorBytes = new byte[1][];
        final Exception[] readerError = new Exception[1];
        Thread errors = new Thread(() -> {
            try { errorBytes[0] = read(process.getErrorStream()); }
            catch (Exception e) { readerError[0] = e; }
        },"hia-stderr");
        errors.start();
        final byte[][] outputBytes = new byte[1][];
        Thread outputs = new Thread(() -> {
            try { outputBytes[0] = read(process.getInputStream()); }
            catch (Exception e) { readerError[0] = e; }
        },"hia-stdout");
        outputs.start();
        boolean ended = process.waitFor(5,TimeUnit.SECONDS);
        if (!ended) process.destroyForcibly();
        outputs.join(1000);errors.join(1000);
        require(ended && !outputs.isAlive() && !errors.isAlive() && readerError[0] == null &&
                process.exitValue() == 0 && errorBytes[0] != null && errorBytes[0].length == 0 &&
                outputBytes[0] != null,"native owner execution");
        String[] lines = new String(outputBytes[0],StandardCharsets.UTF_8).trim().split("\\n");
        require(lines.length == 2,"complete child and owner records");
        JSONObject child = new JSONObject(lines[0]), owner = new JSONObject(lines[1]);
        require("child".equals(child.getString("kind")) && "aarch64".equals(child.getString("machine")) &&
                "owner".equals(owner.getString("kind")) && "PASS_CHILD".equals(owner.getString("status")) &&
                child.getLong("pid") == owner.getLong("child_pid") && child.getLong("ppid") == owner.getLong("pid") &&
                owner.getInt("returncode") == 0 && !owner.getBoolean("timed_out") &&
                owner.getLong("wall_limit_ns") == 3000000000L && owner.getLong("wall_ns") <= 3000000000L,
                "actual child custody and original wall budget");
        for (String key : new String[]{"cpu_limit_seconds","address_space_limit_bytes","core_limit_bytes"}) {
            JSONArray limits = child.getJSONArray(key);
            long expected = key.equals("cpu_limit_seconds") ? 2 : key.equals("address_space_limit_bytes") ? 268435456 : 0;
            require(limits.length() == 2 && limits.getLong(0) == expected && limits.getLong(1) == expected,"original limits");
        }
        require(child.getInt("byte") == byteValue && child.getInt("size") == size &&
                child.getBoolean("readback_before_entry") && child.getBoolean("readback_after_entry") &&
                "r-xp".equals(child.getString("protection")) &&
                child.getLong("payload_file_offset") == image.getLong("payload_file_offset") &&
                child.getLong("payload_vaddr") == image.getLong("payload_vaddr") &&
                child.getLong("payload_bytes") == image.getLong("payload_bytes") &&
                child.getLong("payload_address") == child.getLong("load_bias") + image.getLong("payload_vaddr") &&
                child.getLong("entry_address") == child.getLong("load_bias") +
                    image.getJSONObject("public_entry_vaddrs").getLong("digest"),"loaded payload and actual entry metadata");
        byte[] before = unhex(child.getString("payload_before_hex")), after = unhex(child.getString("payload_after_hex"));
        require(before.length == image.getLong("payload_bytes") && java.util.Arrays.equals(before,after) &&
                hash(before).equals(image.getString("payload_sha256")),"complete loaded business bytes");
        byte[] input = new byte[size];java.util.Arrays.fill(input,(byte)byteValue);
        String expectedDigest = hash(input);
        require(expectedDigest.equals(child.getString("digest")),"independent complete SHA oracle");
        try (InputStream in = new FileInputStream(executable)) {
            require(java.util.Arrays.equals(executableBytes,read(in)),"installed ELF changed during call");
        }
        JSONObject receipt = answer.put("status","EXECUTED").put("cached",false).put("request_id",id)
                .put("version",version).put("generation",state.getLong("generation")).put("byte",byteValue)
                .put("size",size).put("digest",expectedDigest).put("child",child).put("owner",owner)
                .put("app_wall_ns",System.nanoTime()-started).put("native_stdout_sha256",hash(outputBytes[0]));
        byte[] encoded = (receipt.toString()+"\n").getBytes(StandardCharsets.UTF_8);
        save("request-"+id+".json",encoded);
        requests.put(id,new JSONObject().put("byte",byteValue).put("size",size).put("version",version)
                .put("receipt_sha256",hash(encoded)));
        state.remove("pending");saveJson("state.json",state);return receipt;
    }
}
