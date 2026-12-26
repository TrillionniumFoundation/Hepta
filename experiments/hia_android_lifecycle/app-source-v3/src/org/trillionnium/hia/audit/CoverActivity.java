package org.trillionnium.hia.audit;

import android.app.Activity;
import android.os.Bundle;
import android.widget.TextView;

public final class CoverActivity extends Activity {
    volatile String phase = "NEW";
    int instance;
    private void mark(String value) {
        ProbeState.record(this, instance, value, "cover", false);
        phase = value;
    }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        instance = ProbeState.nextId();
        TextView view = new TextView(this);
        view.setText("HIA lifecycle transition");
        setContentView(view);
        mark("CREATE");
    }
    @Override public void onStart() { super.onStart(); mark("START"); }
    @Override public void onResume() { super.onResume(); mark("RESUME"); }
    @Override public void onPause() { mark("PAUSE"); super.onPause(); }
    @Override public void onStop() { mark("STOP"); super.onStop(); }
    @Override public void onDestroy() { mark("DESTROY"); super.onDestroy(); }
}
