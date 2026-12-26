package org.trillionnium.hia;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;

/** Standalone JNI observer. No Android API, Android app, or native helper. */
public final class NativeLeaf {
    private static native long id8(long a, long b, long c, long d);
    private static native long alu8(long a, long b, long c, long d);
    private static native long mix8(long a, long b, long c, long d);
    private static native long deep8(long a, long b, long c, long d);
    private static native long id32(long a, long b, long c, long d);
    private static native long alu32(long a, long b, long c, long d);
    private static native long mix32(long a, long b, long c, long d);
    private static native long deep32(long a, long b, long c, long d);
    private static native long id64(long a, long b, long c, long d);
    private static native long alu64(long a, long b, long c, long d);
    private static native long mix64(long a, long b, long c, long d);
    private static native long deep64(long a, long b, long c, long d);

    private static long step(long x) {
        return x * 6364136223846793005L + 1442695040888963407L;
    }

    private static long reference(int count, long a, long b, long c, long d) {
        long v = 0xfedcba9876543211L;
        for (int j = 1; j < count; ++j) {
            long operand = (j & 3) == 0 ? a : (j & 3) == 1 ? b : (j & 3) == 2 ? c : d;
            switch ((j - 1) % 6) {
                case 0: v += operand; break;
                case 1: v -= operand; break;
                case 2: v *= operand; break;
                case 3: v &= operand; break;
                case 4: v |= operand; break;
                default: v ^= operand;
            }
        }
        return v;
    }

    private static long compare(long sum, long value, long expected, int iteration, String name) {
        if (value != expected) {
            throw new AssertionError(name + " at " + iteration + " got " + value + " expected " + expected);
        }
        return (sum ^ value) * 0x100000001b3L;
    }

    private static void mappings(String path) throws Exception {
        BufferedReader in = new BufferedReader(new FileReader("/proc/self/maps"));
        try {
            String row;
            while ((row = in.readLine()) != null) {
                if (row.endsWith(" " + path)) {
                    String[] fields = row.split("\\s+");
                    System.out.println("HIA_MAP " + fields[1] + " " + fields[2]);
                    if (fields[1].contains("wx")) throw new AssertionError("writable code");
                }
            }
        } finally {
            in.close();
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 1) throw new IllegalArgumentException("provide a library path");
        String path = new File(args[0]).getCanonicalPath();
        System.load(path);
        mappings(path);
        long x = 0x0123456789abcdefL, sum = 0xcbf29ce484222325L;
        long[] edge = {0, 1, -1, 127, 128, 255, 256, 0xffffffffL, 0x100000000L,
                       Long.MIN_VALUE, Long.MAX_VALUE, 0x5555555555555555L, 0xaaaaaaaaaaaaaaaaL};
        for (int i = 0; i < 65536; ++i) {
            long a, b, c, d;
            if (i < edge.length) {
                a = edge[i];
                b = edge[(i + 1) % edge.length];
                c = edge[(i + 3) % edge.length];
                d = edge[(i + 7) % edge.length];
            } else {
                a = x = step(x);
                b = x = step(x);
                c = x = step(x);
                d = x = step(x);
            }
            long r = reference(7, a, b, c, d);
            long m = (a * b + c) ^ d;
            long z = reference(64, a, b, c, d);
            sum = compare(sum, id8(a,b,c,d), a & 255, i, "id8");
            sum = compare(sum, alu8(a,b,c,d), r & 255, i, "alu8");
            sum = compare(sum, mix8(a,b,c,d), m & 255, i, "mix8");
            sum = compare(sum, deep8(a,b,c,d), z & 255, i, "deep8");
            sum = compare(sum, id32(a,b,c,d), a & 0xffffffffL, i, "id32");
            sum = compare(sum, alu32(a,b,c,d), r & 0xffffffffL, i, "alu32");
            sum = compare(sum, mix32(a,b,c,d), m & 0xffffffffL, i, "mix32");
            sum = compare(sum, deep32(a,b,c,d), z & 0xffffffffL, i, "deep32");
            sum = compare(sum, id64(a,b,c,d), a, i, "id64");
            sum = compare(sum, alu64(a,b,c,d), r, i, "alu64");
            sum = compare(sum, mix64(a,b,c,d), m, i, "mix64");
            sum = compare(sum, deep64(a,b,c,d), z, i, "deep64");
        }
        System.out.println("HIA_JNI_OK 12 65536 786432 " + Long.toHexString(sum));
    }
}
