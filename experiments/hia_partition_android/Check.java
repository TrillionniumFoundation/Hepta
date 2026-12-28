package org.hepta.partition;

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
import android.os.SystemClock;

import java.io.*;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

public final class Check extends Instrumentation {
    static { System.loadLibrary("hia_partition"); }
    static native byte[] invoke(byte[] input, int seed);
    static native byte[] instructions();
    static final CountDownLatch closed = new CountDownLatch(1);
    static final CountDownLatch connected = new CountDownLatch(1);
    static final CountDownLatch stopped = new CountDownLatch(1);
    static volatile int trial;
    static volatile boolean screen;
    static volatile Gate gate;
    static String codeHash, answersHash;

    static void require(boolean passed, String msg) {
        if (!passed) throw new AssertionError(msg);
    }
    static String sha(byte[] raw) throws Exception {
        StringBuilder buf = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest(raw)) {
            buf.append(Character.forDigit((b >> 4) & 15, 16));
            buf.append(Character.forDigit(b & 15, 16));
        }
        return buf.toString();
    }
    static byte[] block(DataInputStream in, int limit) throws IOException {
        int size = in.readInt();
        require(size > 0 && size <= limit, "frame");
        byte[] bytes = new byte[size];
        in.readFully(bytes);
        return bytes;
    }
    static byte[] run(Context ctx, int phase, boolean first) throws Exception {
        require(codeHash.equals(sha(instructions())), "linked code before");
        ByteArrayOutputStream result = new ByteArrayOutputStream(201140);
        try (DataInputStream requests = new DataInputStream(ctx.getAssets().open("requests.bin"));
             DataInputStream answers = new DataInputStream(ctx.getAssets().open("answers.bin"));
             DataOutputStream out = new DataOutputStream(result)) {
            require(requests.readInt() == 62 && answers.readInt() == 62, "count");
            out.writeInt(first ? 1 : 62);
            int total = 0;
            for (int j = 0; j < (first ? 1 : 62); ++j) {
                byte[] request = block(requests, 1048576);
                byte[] expected = block(answers, 80000);
                require(request[0] == 4 && (j != 0 || request.length == 569967), "planner input");
                byte[] actual = invoke(request, phase + trial + j);
                require(Arrays.equals(actual, expected), "case " + j);
                out.writeInt(actual.length);
                out.write(actual);
                total += actual.length;
            }
            if (!first) require(requests.read() == -1 && answers.read() == -1 && total == 200888, "EOF");
        }
        require(codeHash.equals(sha(instructions())), "linked code after");
        return result.toByteArray();
    }
    public static final class Screen extends Activity {
        @Override protected void onCreate(Bundle state) {
            super.onCreate(state);
            try {
                screen = run(this, 5, true).length == 42068;
            } catch (Throwable failed) {
                screen = false;
            } finally { finish(); }
        }
        @Override protected void onDestroy() {
            super.onDestroy();
            closed.countDown();
        }
    }
    public static final class Gate extends Binder {
        private final Worker owner;
        Gate(Worker owner) { this.owner = owner; }
        byte[] again() throws Exception { return run(owner, 2, false); }
    }
    public static final class Worker extends Service {
        @Override public IBinder onBind(Intent intent) { return new Gate(this); }
        @Override public void onDestroy() {
            super.onDestroy();
            stopped.countDown();
        }
    }
    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        trial = Integer.parseInt(args.getString("trial"));
        codeHash = args.getString("code");
        answersHash = args.getString("answers");
        start();
    }
    @Override public void onStart() {
        Bundle results = new Bundle();
        int status = Activity.RESULT_CANCELED;
        try {
            final Context ctx = getTargetContext();
            require(Process.myUid() >= 10000 && Process.myUid() == ctx.getApplicationInfo().uid, "private UID");
            SharedPreferences prior = ctx.getSharedPreferences("state", Context.MODE_PRIVATE);
            require(prior.getInt("trial", 0) == trial-1 &&
                    prior.getInt("pid", -1) != Process.myPid(), "new process");
            File archive = new File(ctx.getFilesDir(), "answers.bin");
            require(archive.exists() == (trial == 2), "private file state");
            long start = SystemClock.elapsedRealtimeNanos();
            byte[] initial = run(ctx, 0, false);
            long initialNs = SystemClock.elapsedRealtimeNanos() - start;
            require(answersHash.equals(sha(initial)), "full initial output");
            if (trial == 2) {
                try (DataInputStream stream = new DataInputStream(ctx.openFileInput("answers.bin"))) {
                    byte[] saved = new byte[initial.length];
                    stream.readFully(saved);
                    require(stream.read() == -1 && Arrays.equals(saved, initial), "cold readback");
                }
            } else {
                try (FileOutputStream stream = ctx.openFileOutput("answers.bin", Context.MODE_PRIVATE)) {
                    stream.write(initial);
                    stream.getFD().sync();
                }
            }
            ServiceConnection conn = new ServiceConnection() {
                public void onServiceConnected(ComponentName name, IBinder binder) {
                    if (binder instanceof Gate && binder.isBinderAlive()) gate = (Gate)binder;
                    connected.countDown();
                }
                public void onServiceDisconnected(ComponentName name) {}
            };
            require(ctx.bindService(new Intent(ctx, Worker.class), conn, Context.BIND_AUTO_CREATE), "bind");
            long repeatNs;
            try {
                require(connected.await(12, TimeUnit.SECONDS) && gate != null, "service");
                start = SystemClock.elapsedRealtimeNanos();
                byte[] warm = gate.again();
                repeatNs = SystemClock.elapsedRealtimeNanos() - start;
                require(Arrays.equals(initial, warm), "warm repeat");
            } finally { ctx.unbindService(conn); }
            require(stopped.await(12, TimeUnit.SECONDS), "service destroy");
            ctx.startActivity(new Intent(ctx, Screen.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            require(closed.await(12, TimeUnit.SECONDS) && screen, "activity");
            require(prior.edit().putInt("trial", trial).putInt("pid", Process.myPid()).commit(), "persist");
            results.putString("verified", trial + " 62 200888 42060 " + sha(initial) + " " +
                              sha(instructions()) + " " + initialNs + " " + repeatNs);
            status = Activity.RESULT_OK;
        } catch (Throwable problem) {
            results.putString("reason", problem.getClass().getSimpleName() + "-" + problem.getMessage());
        }
        finish(status, results);
    }
}
