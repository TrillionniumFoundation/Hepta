package org.hepta.affinedemo;

import android.app.Activity;
import android.os.Bundle;
import android.widget.TextView;
import org.hepta.scalar.NativeAffine;

public final class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        TextView result = new TextView(this);
        result.setText("HIA affine = " + NativeAffine.smokeTest());
        setContentView(result);
    }
}
