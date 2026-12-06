"""Exact foreground-window adaptation for one finite Android LAN session.

Only this Activity's flags are set. Keyguard is never dismissed, global device
settings remain outside the app, and the original persisted deadline is reused.
"""
from __future__ import annotations

MEMBERS = b'''
    private final HiaVisibleSession visibleSession = new HiaVisibleSession();
    private final android.os.Handler visibleHandler = new android.os.Handler(android.os.Looper.getMainLooper());
    private volatile boolean visibleFlagsApplied;
    private volatile boolean visibleRecordFailed;
    private volatile long visibleOriginalDeadline;
    private void visibleFlags(boolean enabled, String reason) {
        int keep = android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON;
        if (enabled) getWindow().addFlags(keep); else getWindow().clearFlags(keep);
        if (android.os.Build.VERSION.SDK_INT >= 27) {
            setShowWhenLocked(enabled);setTurnScreenOn(enabled);
        } else {
            int oldFlags = android.view.WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED |
                    android.view.WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON;
            if (enabled) getWindow().addFlags(oldFlags); else getWindow().clearFlags(oldFlags);
        }
        visibleFlagsApplied = enabled;
        try {
            boolean keepActual = (getWindow().getAttributes().flags & keep) != 0;
            require(keepActual == enabled,"actual Activity screen flag");
            saveJson("activity-visibility.json",new JSONObject()
                    .put("schema","hepta.hia.android-visible-session.v1")
                    .put("process_id",android.os.Process.myPid()).put("process_uid",android.os.Process.myUid())
                    .put("session_sha256",hash(visibleSession.session().getBytes(StandardCharsets.US_ASCII)))
                    .put("original_deadline_elapsed_ns",visibleSession.deadline())
                    .put("observed_elapsed_ns",SystemClock.elapsedRealtimeNanos())
                    .put("active",enabled).put("keep_screen_on",keepActual)
                    .put("show_when_locked_requested",enabled).put("turn_screen_on_requested",enabled)
                    .put("keyguard_dismissed",false).put("reason",reason));
            visibleRecordFailed = false;
        } catch (Exception failed) {
            visibleRecordFailed = true;android.util.Log.e("HIAVisibility","visibility publication failed",failed);
        }
    }
    private void visibleExpiry(final long generation) {
        if (visibleSession.generation() != generation) return;
        long remaining = visibleSession.remainingMillis(SystemClock.elapsedRealtimeNanos());
        if (remaining == 0) { visibleFlags(false,"expiry");return; }
        visibleHandler.postDelayed(() -> visibleExpiry(generation),remaining);
    }
    private void acquireVisibleSession(JSONObject config) throws Exception {
        final String selected = config.getString("session");
        final long started = config.getLong("started_elapsed_ns"), deadline = config.getLong("deadline_elapsed_ns");
        final java.util.concurrent.CountDownLatch completed = new java.util.concurrent.CountDownLatch(1);
        final java.util.concurrent.atomic.AtomicBoolean abandoned = new java.util.concurrent.atomic.AtomicBoolean(false);
        final Exception[] failure = new Exception[1];
        runOnUiThread(() -> {
            try {
                if (abandoned.get()) return;
                require(!isFinishing() && !isDestroyed(),"live Activity owns the visible session");
                visibleSession.acquire(selected,started,deadline,SystemClock.elapsedRealtimeNanos());
                visibleOriginalDeadline = deadline;visibleFlags(true,"acquire");
                visibleExpiry(visibleSession.generation());
            } catch (Exception error) { failure[0] = error;visibleSession.releaseAll();visibleFlags(false,"acquire_failed"); }
            finally { completed.countDown(); }
        });
        long remaining = Math.min(2000000000L,deadline-SystemClock.elapsedRealtimeNanos());
        boolean acknowledged = remaining>0 && completed.await(remaining,TimeUnit.NANOSECONDS);
        if (!acknowledged) { abandoned.set(true);releaseVisibleSession(selected); }
        require(acknowledged,"visible session UI handoff within original interval");
        if (failure[0] != null) throw failure[0];
        require(visibleFlagsApplied && !visibleRecordFailed && visibleOriginalDeadline==deadline,"actual visible session flags");
    }
    private void releaseVisibleSession(final String selected) {
        runOnUiThread(() -> {
            if (visibleSession.release(selected)) visibleFlags(false,"listener_closed");
        });
    }
    private void stopVisibleSession() throws Exception {
        final java.util.concurrent.CountDownLatch completed = new java.util.concurrent.CountDownLatch(1);
        runOnUiThread(() -> {
            visibleSession.releaseAll();visibleHandler.removeCallbacksAndMessages(null);visibleFlags(false,"stop");
            completed.countDown();
        });
        require(completed.await(2000000000L,TimeUnit.NANOSECONDS) && !visibleFlagsApplied && !visibleRecordFailed,
                "actual session flags released");
    }
    @Override protected void onResume() {
        super.onResume();
        if (!visibleSession.isLive(SystemClock.elapsedRealtimeNanos())) visibleFlags(false,"resume_inactive");
    }
'''


def replacements():
    return (
        (b"public final class MainActivity extends Activity {\n",
         b"public final class MainActivity extends Activity {\n" + MEMBERS),
        (b"    @Override protected void onDestroy() {\n",
         b"    @Override protected void onDestroy() {\n"
         b"        visibleSession.releaseAll();visibleHandler.removeCallbacksAndMessages(null);visibleFlags(false,\"destroy\");\n"),
        (b'.put("process_id",android.os.Process.myPid()).put("max_connections",LAN_MAX_CONNECTIONS)',
         b'.put("process_id",android.os.Process.myPid()).put("process_uid",android.os.Process.myUid())\n'
         b'                .put("activity_visibility_active",visibleFlagsApplied)\n'
         b'                .put("activity_visibility_deadline_ns",visibleOriginalDeadline)\n'
         b'                .put("keyguard_dismissed",false).put("max_connections",LAN_MAX_CONNECTIONS)'),
        (b'            return publicLan(previous);\n',
         b'            acquireVisibleSession(previous);return publicLan(previous);\n'),
        (b'            saveJson("lan-session-private.json",config);\n            LanServer server = new LanServer(listener,config);',
         b'            saveJson("lan-session-private.json",config);\n            acquireVisibleSession(config);\n'
         b'            LanServer server = new LanServer(listener,config);'),
        (b'            validateLanConfig(config,bundleHash);\n            require(config.getInt("connections") < LAN_MAX_CONNECTIONS',
         b'            validateLanConfig(config,bundleHash);\n            acquireVisibleSession(config);\n'
         b'            require(config.getInt("connections") < LAN_MAX_CONNECTIONS'),
        (b'            } finally { close(); }\n',
         b'            } finally { close();releaseVisibleSession(session); }\n'),
        (b'            return answer.put("status","LAN_STOPPED");\n',
         b'            stopVisibleSession();\n'
         b'            return answer.put("status","LAN_STOPPED").put("activity_visibility_active",visibleFlagsApplied);\n'),
    )


def java_source(original):
    raw = original
    for old, new in replacements():
        if raw.count(old) != 1:
            raise ValueError("one exact Activity visibility adaptation")
        raw = raw.replace(old, new)
    if inverse(raw) != original:
        raise ValueError("whole original Activity inverse")
    return raw


def inverse(raw):
    for old, new in reversed(replacements()):
        if raw.count(new) != 1:
            raise ValueError("one exact Activity visibility inverse")
        raw = raw.replace(new, old)
    return raw
