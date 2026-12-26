package org.trillionnium.hia.audit;

import android.app.Activity;
import android.os.Bundle;
import android.widget.TextView;

public final class ProbeActivity extends Activity {
    static volatile ProbeActivity current;
    volatile String phase = "NEW";
    int instance;
    String token;
    boolean restored;
    private void mark(String value) {
        ProbeState.record(this, instance, value, token, restored);
        phase = value;
    }
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        instance = ProbeState.nextId();
        restored = saved != null;
        token = restored ? saved.getString("hia_state") : getIntent().getStringExtra("hia_state");
        current = this;
        TextView view = new TextView(this);
        view.setText("HIA lifecycle validation");
        setContentView(view);
        mark("CREATE");
    }
    @Override public void onStart() { super.onStart(); mark("START"); }
    @Override public void onResume() { super.onResume(); mark("RESUME"); }
    @Override public void onPause() { mark("PAUSE"); super.onPause(); }
    @Override public void onStop() { mark("STOP"); super.onStop(); }
    @Override public void onRestart() { super.onRestart(); mark("RESTART"); }
    @Override public void onSaveInstanceState(Bundle state) {
        state.putString("hia_state", token);
        ProbeState.record(this, instance, "SAVE", token, restored);
        super.onSaveInstanceState(state);
    }
    @Override public void onDestroy() { mark("DESTROY"); super.onDestroy(); }
}
