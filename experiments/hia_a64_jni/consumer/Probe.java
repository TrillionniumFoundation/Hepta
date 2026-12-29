package org.hepta.demo;

import android.app.Application;
import org.hepta.hia.HiaCombine;

public final class Probe extends Application {
    @Override public void onCreate() {
        super.onCreate();
        if (HiaCombine.combine(250, 10) != 4 || HiaCombine.combine(-1, 1) != 0) {
            throw new AssertionError("u8 addition");
        }
    }
}
