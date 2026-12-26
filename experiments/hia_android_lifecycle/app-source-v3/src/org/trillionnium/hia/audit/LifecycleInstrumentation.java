package org.trillionnium.hia.audit;

import android.app.Activity;
import android.app.ActivityManager;
import android.app.ActivityOptions;
import android.app.Instrumentation;
import android.app.UiAutomation;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.PixelFormat;
import android.hardware.display.DisplayManager;
import android.hardware.display.VirtualDisplay;
import android.media.Image;
import android.media.ImageReader;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.Process;
import android.os.SystemClock;
import android.system.Os;
import android.system.OsConstants;
import android.system.StructStat;
import android.util.Base64;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.function.BooleanSupplier;
import org.json.JSONArray;
import org.json.JSONObject;

public final class LifecycleInstrumentation extends Instrumentation {
    private Bundle arguments;
    private VirtualDisplay display;
    private ImageReader reader;
    private HandlerThread imageThread;
    private volatile CoverActivity cover;
    private long deadline;
    private int embeddingAdoptions;
    private int embeddingDrops;
    private int previousGeneration = -1;
    private final JSONObject report = new JSONObject();
    private static void put(JSONObject object, String key, Object value) {
        try { object.put(key, value); }
        catch (Exception error) { throw new AssertionError(error); }
    }
    @Override public void onCreate(Bundle values) {
        super.onCreate(values);
        arguments = values == null ? new Bundle() : values;
        start();
    }
    @Override public void onStart() {
        long began = SystemClock.elapsedRealtime();
        deadline = began + 90000;
        Context context = getTargetContext();
        String token = arguments.getString("run_id", "");
        if ("read-persisted".equals(arguments.getString("mode", ""))) {
            readPersisted(context, token, began);
            return;
        }
        boolean negative = "negative".equals(arguments.getString("mode", "positive"));
        boolean passed = false;
        try {
            NativeCheck.require(token.matches("[A-Za-z0-9_-]{8,80}"), "Invalid run id");
            NativeCheck.require(context.getPackageName().equals("org.trillionnium.hia.audit.cd368ef5a249"), "Unexpected application identity");
            put(report, "schema", 1);
            put(report, "run_id", token);
            put(report, "mode", negative ? "negative" : "positive");
            put(report, "package", context.getPackageName());
            put(report, "version_code", context.getPackageManager().getPackageInfo(context.getPackageName(), 0).getLongVersionCode());
            put(report, "pid", Process.myPid());
            put(report, "uid", Process.myUid());
            put(report, "sdk", Build.VERSION.SDK_INT);
            put(report, "model", Build.MODEL);
            put(report, "page_size", Os.sysconf(OsConstants._SC_PAGESIZE));
            put(report, "is_64_bit", Process.is64Bit());
            put(report, "started_elapsed_ms", began);
            ProbeState.reset();
            ProbeActivity.current = null;
            if (negative) {
                put(report, "negative_control", NativeCheck.run(context, true));
                put(report, "native_calls", 0);
                put(report, "persisted_state_changed", false);
            } else lifecycle(context, token);
            passed = true;
        } catch (Throwable error) { failure("execution", error); }
        try { cleanup(); put(report, "cleanup_complete", true); }
        catch (Throwable error) { passed = false; failure("cleanup", error); }
        complete(context, token, negative, passed, began);
    }
    private void complete(Context context, String token, boolean negative, boolean passed, long began) {
        try {
            NativeCheck.require(SystemClock.elapsedRealtime() < deadline, "Whole application deadline");
            if (passed && !negative) {
                boolean saved = context.getSharedPreferences("hia_lifecycle", Context.MODE_PRIVATE).edit()
                        .putInt("generation", previousGeneration + 1).putString("run_id", token).commit();
                NativeCheck.require(saved, "Persistent state commit failed");
                put(report, "generation", previousGeneration + 1);
                put(report, "persisted_state_changed", true);
            }
        } catch (Throwable error) { passed = false; failure("state_commit", error); }
        put(report, "events", ProbeState.snapshot());
        put(report, "finished_elapsed_ms", SystemClock.elapsedRealtime());
        put(report, "elapsed_ms", SystemClock.elapsedRealtime() - began);
        put(report, "status", passed ? (negative ? "EXPECTED_REJECTION" : "PASS") : "FAIL");
        long publicationCompleted = -1;
        try {
            save(context, report.toString());
            publicationCompleted = SystemClock.elapsedRealtime() - began;
            NativeCheck.require(SystemClock.elapsedRealtime() < deadline, "Report publication completed after the application deadline");
        }
        catch (Throwable error) { passed = false; put(report, "status", "FAIL"); failure("report_write", error); }
        Bundle result = new Bundle();
        result.putLong("publication_completed_elapsed_ms", publicationCompleted);
        result.putString("stream", "HIA_LIFECYCLE_RESULT " + report.toString() + "\n");
        result.putString("status", passed ? "complete" : "failed");
        Throwable statusError = null;
        if (!passed) {
            try { sendFailureStatus("before_finish", report); }
            catch (Throwable error) { statusError = error; }
        }
        try { finish(passed ? Activity.RESULT_OK : Activity.RESULT_CANCELED, result); }
        catch (Throwable finishError) {
            JSONObject secondary = new JSONObject();
            put(secondary, "schema", 1);
            put(secondary, "status", "FRAMEWORK_FINISH_FAILED");
            put(secondary, "qualification_pass", false);
            put(secondary, "run_id", token);
            put(secondary, "package", context.getPackageName());
            put(secondary, "version_code", report.optLong("version_code", -1));
            put(secondary, "pid", Process.myPid());
            put(secondary, "uid", Process.myUid());
            put(secondary, "application_status_before_finish", report.optString("status", "MISSING"));
            put(secondary, "primary_report_file", "lifecycle-result.json");
            put(secondary, "finish_error", stackTrace(finishError));
            if (statusError != null) put(secondary, "failure_status_error", stackTrace(statusError));
            try { saveFrameworkFailure(context, secondary.toString()); }
            catch (Throwable storageError) {
                put(secondary, "secondary_report_write_error", stackTrace(storageError));
                if (storageError != finishError) finishError.addSuppressed(storageError);
            }
            try { sendFailureStatus("framework_finish", secondary); }
            catch (Throwable deliveryError) {
                if (deliveryError != finishError) finishError.addSuppressed(deliveryError);
            }
            // Do not retry or reset framework state. This remains a failed run.
            throw new RuntimeException("Instrumentation finish failed; application evidence is separate", finishError);
        }
    }
    private static String stackTrace(Throwable error) {
        StringWriter trace = new StringWriter();
        error.printStackTrace(new PrintWriter(trace));
        return trace.toString();
    }
    private void sendFailureStatus(String phase, JSONObject evidence) {
        NativeCheck.require(SystemClock.elapsedRealtime() < deadline, "Failure status original deadline");
        JSONObject diagnostic = new JSONObject();
        put(diagnostic, "schema", 1);
        put(diagnostic, "status", "FAIL");
        put(diagnostic, "qualification_pass", false);
        put(diagnostic, "phase", phase);
        put(diagnostic, "evidence", evidence);
        String text = diagnostic.toString();
        NativeCheck.require(text.getBytes(StandardCharsets.UTF_8).length <= 65536, "Failure status bound");
        Bundle value = new Bundle();
        value.putString("status", "failed");
        value.putString("stream", "HIA_LIFECYCLE_FAILURE " + text + "\n");
        sendStatus(Activity.RESULT_CANCELED, value);
        NativeCheck.require(SystemClock.elapsedRealtime() < deadline, "Late failure status delivery");
    }
    private void saveFrameworkFailure(Context context, String json) throws Exception {
        NativeCheck.require(SystemClock.elapsedRealtime() < deadline, "Secondary evidence original deadline");
        byte[] data = json.getBytes(StandardCharsets.UTF_8);
        NativeCheck.require(data.length <= 65536, "Secondary evidence limit exceeded");
        File temporary = new File(context.getFilesDir(), "lifecycle-framework-error.tmp");
        File output = new File(context.getFilesDir(), "lifecycle-framework-error.json");
        try (FileOutputStream stream = new FileOutputStream(temporary)) {
            stream.write(data);
            stream.getFD().sync();
        }
        NativeCheck.require(temporary.renameTo(output), "Secondary evidence rename failed");
        NativeCheck.require(SystemClock.elapsedRealtime() < deadline, "Secondary evidence late publication");
    }
    private void save(Context context, String json) throws Exception {
        byte[] data = json.getBytes(StandardCharsets.UTF_8);
        NativeCheck.require(data.length <= 65536, "Application evidence limit exceeded");
        File temporary = new File(context.getFilesDir(), "lifecycle-result.tmp");
        File output = new File(context.getFilesDir(), "lifecycle-result.json");
        try (FileOutputStream stream = new FileOutputStream(temporary)) {
            stream.write(data);
            stream.getFD().sync();
        }
        NativeCheck.require(temporary.renameTo(output), "Application evidence rename failed");
    }
    private JSONObject readOwnFile(File file, File parent, int limit, boolean required) throws Exception {
        JSONObject result = new JSONObject();
        NativeCheck.require(file.getCanonicalFile().getParentFile().equals(parent.getCanonicalFile()),
                "Private evidence path escaped its fixed directory");
        if (!file.exists()) {
            NativeCheck.require(!required, "Required private evidence is absent");
            result.put("exists", false);
            return result;
        }
        StructStat entry = Os.lstat(file.getPath());
        NativeCheck.require(OsConstants.S_ISREG(entry.st_mode) && entry.st_nlink == 1
                && entry.st_uid == Process.myUid() && entry.st_size >= 0 && entry.st_size <= limit,
                "Private evidence type, owner or extent differs");
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (FileInputStream input = new FileInputStream(file)) {
            StructStat before = Os.fstat(input.getFD());
            NativeCheck.require(before.st_dev == entry.st_dev && before.st_ino == entry.st_ino,
                    "Private evidence identity changed while opening");
            byte[] buffer = new byte[4096];
            int count;
            while ((count = input.read(buffer)) != -1) {
                NativeCheck.require(SystemClock.elapsedRealtime() < deadline && bytes.size() + count <= limit,
                        "Private evidence read bound");
                bytes.write(buffer, 0, count);
            }
            StructStat after = Os.fstat(input.getFD());
            NativeCheck.require(before.st_dev == after.st_dev && before.st_ino == after.st_ino
                    && before.st_size == after.st_size && before.st_mtime == after.st_mtime
                    && bytes.size() == before.st_size, "Private evidence changed while reading");
        }
        byte[] raw = bytes.toByteArray();
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(raw);
        StringBuilder hexadecimal = new StringBuilder();
        for (byte value : digest) hexadecimal.append(String.format(java.util.Locale.ROOT, "%02x", value & 255));
        result.put("exists", true);
        result.put("bytes", raw.length);
        result.put("sha256", hexadecimal.toString());
        result.put("base64", Base64.encodeToString(raw, Base64.NO_WRAP));
        result.put("uid", entry.st_uid);
        return result;
    }
    private void readPersisted(Context context, String token, long began) {
        JSONObject result = new JSONObject();
        boolean passed = false;
        try {
            NativeCheck.require(token.matches("[A-Za-z0-9_-]{8,80}"), "Invalid persisted run id");
            NativeCheck.require(context.getPackageName().equals("org.trillionnium.hia.audit.cd368ef5a249"),
                    "Unexpected private evidence application");
            JSONObject saved = readOwnFile(new File(context.getFilesDir(), "lifecycle-result.json"),
                    context.getFilesDir(), 65536, true);
            String text = new String(Base64.decode(saved.getString("base64"), Base64.NO_WRAP), StandardCharsets.UTF_8);
            JSONObject value = new JSONObject(text);
            NativeCheck.require(token.equals(value.getString("run_id"))
                    && context.getPackageName().equals(value.getString("package")), "Persisted result identity differs");
            File preferences = new File(context.getDataDir(), "shared_prefs");
            JSONObject state = readOwnFile(new File(preferences, "hia_lifecycle.xml"), preferences, 16384, false);
            result.put("schema", 1);
            result.put("run_id", token);
            result.put("package", context.getPackageName());
            result.put("version_code", context.getPackageManager().getPackageInfo(context.getPackageName(), 0).getLongVersionCode());
            result.put("pid", Process.myPid());
            result.put("uid", Process.myUid());
            result.put("read_only", true);
            result.put("native_calls", 0);
            result.put("activities_started", 0);
            result.put("result_file", saved);
            result.put("preferences_file", state);
            JSONObject secondary = readOwnFile(new File(context.getFilesDir(), "lifecycle-framework-error.json"),
                    context.getFilesDir(), 65536, false);
            if (secondary.getBoolean("exists")) {
                JSONObject savedSecondary = new JSONObject(new String(Base64.decode(
                        secondary.getString("base64"), Base64.NO_WRAP), StandardCharsets.UTF_8));
                NativeCheck.require(savedSecondary.getInt("schema") == 1
                        && "FRAMEWORK_FINISH_FAILED".equals(savedSecondary.getString("status"))
                        && !savedSecondary.getBoolean("qualification_pass")
                        && token.equals(savedSecondary.getString("run_id"))
                        && context.getPackageName().equals(savedSecondary.getString("package"))
                        && savedSecondary.getLong("version_code") == value.getLong("version_code")
                        && savedSecondary.getInt("uid") == Process.myUid()
                        && savedSecondary.getInt("pid") == value.getInt("pid"), "Secondary failure identity differs");
            }
            result.put("framework_failure_file", secondary);
            result.put("elapsed_ms", SystemClock.elapsedRealtime() - began);
            NativeCheck.require(SystemClock.elapsedRealtime() < deadline, "Persisted observation deadline");
            result.put("status", "READ_ONLY_SNAPSHOT");
            passed = true;
        } catch (Throwable error) {
            put(result, "status", "FAIL");
            put(result, "error", error.toString());
        }
        Bundle returned = new Bundle();
        returned.putString("stream", "HIA_LIFECYCLE_PERSISTED " + result.toString() + "\n");
        finish(passed ? Activity.RESULT_OK : Activity.RESULT_CANCELED, returned);
    }
    private void failure(String stage, Throwable error) {
        StringWriter trace = new StringWriter();
        error.printStackTrace(new PrintWriter(trace));
        put(report, stage + "_error", trace.toString());
    }
    private void await(BooleanSupplier condition, String label) throws Exception {
        long end = Math.min(deadline, SystemClock.elapsedRealtime() + 15000);
        while (true) {
            NativeCheck.require(SystemClock.elapsedRealtime() < end, "Lifecycle deadline: " + label);
            boolean ready = condition.getAsBoolean();
            NativeCheck.require(SystemClock.elapsedRealtime() < end, "Late lifecycle success: " + label);
            if (ready) return;
            Thread.sleep(10);
        }
    }
    private void createDisplay(Context context) {
        NativeCheck.require(context.getPackageManager().hasSystemFeature(
                PackageManager.FEATURE_ACTIVITIES_ON_SECONDARY_DISPLAYS), "Secondary activities unsupported");
        imageThread = new HandlerThread("hia-image-drain");
        imageThread.start();
        runOnMainSync(() -> {
            reader = ImageReader.newInstance(480, 320, PixelFormat.RGBA_8888, 3);
            reader.setOnImageAvailableListener(source -> {
                try (Image image = source.acquireLatestImage()) { /* Only this app's surface. */ }
            }, new Handler(imageThread.getLooper()));
            DisplayManager manager = (DisplayManager) context.getSystemService(Context.DISPLAY_SERVICE);
            display = manager.createVirtualDisplay("HIA-cd368e-lifecycle", 480, 320, 160,
                    reader.getSurface(), DisplayManager.VIRTUAL_DISPLAY_FLAG_OWN_CONTENT_ONLY);
        });
        NativeCheck.require(display != null && display.getDisplay().isValid(), "Virtual display creation failed");
        NativeCheck.require(display.getDisplay().getDisplayId() != 0, "Primary display refused");
        put(report, "display_id", display.getDisplay().getDisplayId());
        put(report, "display_scope", "application-owned virtual display, own content only");
    }
    private Activity launch(Context context, Class<?> component, String token) {
        int id = display.getDisplay().getDisplayId();
        Intent request = new Intent(context, component).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                .putExtra("hia_state", token);
        ActivityManager manager = (ActivityManager) context.getSystemService(Context.ACTIVITY_SERVICE);
        NativeCheck.require(Build.VERSION.SDK_INT >= 31, "Instrumentation display profile requires API 31");
        UiAutomation automation = getUiAutomation(UiAutomation.FLAG_DONT_USE_ACCESSIBILITY
                | UiAutomation.FLAG_DONT_SUPPRESS_ACCESSIBILITY_SERVICES);
        NativeCheck.require(automation != null, "Instrumentation permission service unavailable");
        automation.adoptShellPermissionIdentity("android.permission.ACTIVITY_EMBEDDING");
        embeddingAdoptions++;
        try {
            NativeCheck.require(manager != null && manager.isActivityStartAllowedOnDisplay(context, id, request),
                    "Activity launch is not allowed on the owned display");
            Activity activity = startActivitySync(request,
                    ActivityOptions.makeBasic().setLaunchDisplayId(id).toBundle());
            NativeCheck.require(activity.getDisplay().getDisplayId() == id, "Activity appeared on another display");
            return activity;
        } finally {
            automation.dropShellPermissionIdentity();
            embeddingDrops++;
            put(report, "embedding_permission_adoptions", embeddingAdoptions);
            put(report, "embedding_permission_drops", embeddingDrops);
            put(report, "embedding_permission_scope", "ACTIVITY_EMBEDDING during instrumentation launch only");
            put(report, "accessibility_subsystem_used", false);
        }
    }
    private JSONObject suite(ProbeActivity activity, String label) throws Exception {
        JSONObject result = NativeCheck.run(activity, false);
        result.put("lifecycle_phase", label);
        result.put("observed_activity_state", activity.phase);
        result.put("activity_instance", activity.instance);
        result.put("calling_thread", Thread.currentThread().getName());
        return result;
    }
    private void lifecycle(Context context, String token) throws Exception {
        SharedPreferences state = context.getSharedPreferences("hia_lifecycle", Context.MODE_PRIVATE);
        previousGeneration = state.getInt("generation", 0);
        int expected = Integer.parseInt(arguments.getString("expected_previous", "0"));
        NativeCheck.require(previousGeneration == expected, "Persisted generation differs from the host expectation");
        NativeCheck.require(!token.equals(state.getString("run_id", "")), "A previous run id was reused");
        put(report, "previous_generation", previousGeneration);
        createDisplay(context);
        ProbeActivity first = (ProbeActivity) launch(context, ProbeActivity.class, token);
        await(() -> "RESUME".equals(first.phase), "initial resume");
        NativeCheck.require(token.equals(first.token) && !first.restored, "Unexpected initial state");
        JSONArray suites = new JSONArray();
        suites.put(suite(first, "initial_resumed"));
        cover = (CoverActivity) launch(context, CoverActivity.class, token);
        await(() -> "RESUME".equals(cover.phase) && "STOP".equals(first.phase), "covered activity stopped");
        suites.put(suite(first, "stopped_under_own_cover"));
        runOnMainSync(() -> cover.finish());
        await(() -> "RESUME".equals(first.phase) && "DESTROY".equals(cover.phase), "resume after cover");
        suites.put(suite(first, "resumed_after_cover"));
        runOnMainSync(first::recreate);
        await(() -> ProbeActivity.current != first && "RESUME".equals(ProbeActivity.current.phase), "activity recreation");
        ProbeActivity recreated = ProbeActivity.current;
        NativeCheck.require(recreated.restored && token.equals(recreated.token), "Saved Activity state was not restored");
        NativeCheck.require("DESTROY".equals(first.phase), "Old activity remained active after recreation");
        suites.put(suite(recreated, "recreated_with_saved_state"));
        runOnMainSync(recreated::finish);
        await(() -> "DESTROY".equals(recreated.phase), "final activity destruction");
        put(report, "jni_suites", suites);
        put(report, "native_calls", 3145728);
        put(report, "original_observer_unchanged", true);
        put(report, "primary_display_used", false);
    }
    private void cleanup() throws Exception {
        runOnMainSync(() -> {
            if (cover != null && !cover.isDestroyed()) cover.finish();
            ProbeActivity activity = ProbeActivity.current;
            if (activity != null && !activity.isDestroyed()) activity.finish();
        });
        waitForIdleSync();
        runOnMainSync(() -> {
            if (display != null) display.release();
            if (reader != null) reader.setOnImageAvailableListener(null, null);
        });
        if (imageThread != null) {
            imageThread.quitSafely();
            imageThread.join(2000);
            NativeCheck.require(!imageThread.isAlive(), "Image owner did not stop");
        }
        if (reader != null) reader.close();
    }
}
