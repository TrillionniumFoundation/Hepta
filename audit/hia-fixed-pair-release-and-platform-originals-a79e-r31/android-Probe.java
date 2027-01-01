package org.hepta.qualification;

import android.app.Activity;
import android.app.Instrumentation;
import android.app.Service;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.ServiceConnection;
import android.content.SharedPreferences;
import android.os.Binder;
import android.os.Bundle;
import android.os.IBinder;
import android.os.Process;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

public final class Probe extends Instrumentation {
    static { System.loadLibrary("hia_probe"); }
    static native int check(int seed);
    static final CountDownLatch closed = new CountDownLatch(1);
    static final CountDownLatch connected = new CountDownLatch(1);
    static final CountDownLatch stopped = new CountDownLatch(1);
    static volatile int activity, service, round;
    static volatile boolean created, bound;

    public static final class Screen extends Activity {
        @Override protected void onCreate(Bundle b) {
            super.onCreate(b);
            activity = check(10 + round);
            finish();
        }
        @Override protected void onDestroy() {
            super.onDestroy();
            closed.countDown();
        }
    }
    public static final class Counter extends Service {
        @Override public void onCreate() {
            super.onCreate();
            created = true;
        }
        @Override public IBinder onBind(Intent intent) {
            service = check(20 + round);
            return new Binder();
        }
        @Override public void onDestroy() {
            super.onDestroy();
            stopped.countDown();
        }
    }

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        round = Integer.parseInt(args.getString("trial"));
        start();
    }
    static void need(boolean value, String reason) {
        if (!value) throw new AssertionError(reason);
    }
    @Override public void onStart() {
        Bundle results = new Bundle();
        int status = Activity.RESULT_CANCELED;
        try {
            final Context context = getTargetContext();
            need(Process.myUid() >= 10000 && Process.myUid() == context.getApplicationInfo().uid, "uid");
            android.content.pm.PackageInfo installed =
                context.getPackageManager().getPackageInfo(context.getPackageName(), 0);
            need(context.getPackageName().equals(Generation.PACKAGE)
                 && installed.getLongVersionCode() == Generation.VERSION, "installed version");
            need(round >= 1 && round <= 6
                 && Generation.MARKER.equals(new String[]{"A","A","B","B","A","A"}[round-1]),
                 "generation sequence");
            SharedPreferences data = context.getSharedPreferences("receipt", Context.MODE_PRIVATE);
            final String previous = data.getString("generation", "");
            need(previous.equals(new String[]{"","A","A","B","B","A"}[round-1]), "version state reopen");
            need(data.getInt("last", 0) == round - 1 && data.getInt("owner", -1) != Process.myPid(),
                 "process or durable state");
            need(check(round) == 234, "initial");
            ServiceConnection conn = new ServiceConnection() {
                public void onServiceConnected(ComponentName n, IBinder b) {
                    bound = b.isBinderAlive();
                    connected.countDown();
                }
                public void onServiceDisconnected(ComponentName n) {}
            };
            need(context.bindService(new Intent(context, Counter.class), conn, Context.BIND_AUTO_CREATE), "bind");
            try {
                need(connected.await(12, TimeUnit.SECONDS) && bound && created && service == 234, "service");
            } finally {
                context.unbindService(conn);
            }
            need(stopped.await(12, TimeUnit.SECONDS), "destroy service");
            Intent i = new Intent(context, Screen.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            context.startActivity(i);
            need(closed.await(12, TimeUnit.SECONDS) && activity == 234, "activity");
            need(check(30 + round) == 234, "final");
            need(data.edit().putInt("last",round).putInt("owner",Process.myPid())
                 .putString("generation",Generation.MARKER).commit(), "state");
            results.putString("verified", "round-" + round + "-checks-936");
            results.putString("generation", Generation.MARKER);
            results.putString("version", Long.toString(installed.getLongVersionCode()));
            results.putString("source", Generation.CORE);
            results.putString("package", context.getPackageName());
            results.putString("previous", previous);
            results.putString("uid", Integer.toString(Process.myUid()));
            results.putString("pid", Integer.toString(Process.myPid()));
            status = Activity.RESULT_OK;
        } catch (Throwable problem) {
            results.putString("reason", problem.getClass().getSimpleName() + "-" + problem.getMessage());
        }
        finish(status, results);
    }
}
