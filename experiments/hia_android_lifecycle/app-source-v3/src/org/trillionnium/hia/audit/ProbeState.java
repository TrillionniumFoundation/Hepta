package org.trillionnium.hia.audit;

import android.app.Activity;
import android.os.SystemClock;
import org.json.JSONArray;
import org.json.JSONObject;

final class ProbeState {
    private static JSONArray events = new JSONArray();
    private static int next = 0;
    static synchronized int nextId() { return ++next; }
    static synchronized void reset() { events = new JSONArray(); next = 0; }
    static synchronized void record(Activity activity, int instance, String phase,
                                    String token, boolean restored) {
        try {
            JSONObject event = new JSONObject();
            event.put("sequence", events.length());
            event.put("component", activity.getClass().getSimpleName());
            event.put("instance", instance);
            event.put("phase", phase);
            event.put("display", activity.getDisplay().getDisplayId());
            event.put("elapsed_ns", SystemClock.elapsedRealtimeNanos());
            event.put("token", token);
            event.put("restored", restored);
            events.put(event);
        } catch (Exception error) { throw new AssertionError(error); }
    }
    static synchronized JSONArray snapshot() {
        try { return new JSONArray(events.toString()); }
        catch (Exception error) { throw new AssertionError(error); }
    }
}
